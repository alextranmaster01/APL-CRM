"""04/12 – Chạy API nhiều tiến trình (uvicorn --workers N) mà vẫn giữ chống ghi đè như 1 tiến trình.

Trước: 1 tiến trình + khoá chung legacy_loader.LOCK -> 100 người xếp 1 hàng (p50 11 s, max 92 s).
Nay: N tiến trình, mỗi tiến trình có namespace + LOCK riêng -> ĐỌC (GET) và TÍNH (công thức thuần) chạy song song N đường.
Mọi yêu cầu GHI (POST/PATCH/PUT/DELETE không nằm trong danh sách tính thuần) đi qua 1 "cửa ghi" DÙNG CHUNG MỌI TIẾN TRÌNH
(khoá file của hệ điều hành) -> các lệnh ghi vẫn lần lượt từng lệnh y như khi API chỉ có 1 tiến trình:
kiểm trùng-rồi-ghi (thêm khách, cấp mã, lưu PO / báo giá...) không bị 2 tiến trình chen nhau.
Tiến trình chết giữa chừng -> hệ điều hành tự nhả khoá file (không kẹt).
Không đụng công thức / hàm gốc: chỉ quyết định yêu cầu nào phải xếp hàng.
"""
from __future__ import annotations

import os
import tempfile
import threading
import time
from pathlib import Path

import anyio

GATE_FILE = Path(os.environ.get("APL_API_GATE_FILE") or Path(tempfile.gettempdir()) / "apl_api_write_gate.lock")
WAIT_MAX = float(os.environ.get("APL_API_GATE_WAIT", "300"))   # giây chờ tối đa rồi báo 503 (trước: chờ vô hạn)
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

# POST chỉ TÍNH trên dữ liệu gửi lên (hàm công thức gốc), không đọc-sửa-ghi DB -> không cần xếp hàng ghi.
PURE_POST = frozenset({
    "/api/doc/version",
    "/api/quote/calculate", "/api/quote/after-tax", "/api/quote/nego/save", "/api/quote/nego/load",
    "/api/quote/sell-price", "/api/quote/checks",
    "/api/formula/eval", "/api/formula/parse", "/api/formula/quote-tab",
    "/api/utils/parse-number", "/api/utils/eta", "/api/fx/buy-price",
    "/api/po/calculate", "/api/po/line-calc", "/api/po/quote-check", "/api/po/row-pct",
    "/api/customs/import-cost", "/api/customs/net-profit", "/api/customs/item", "/api/customs/saved-rates",
    "/api/customs/po-items", "/api/customs/with-hq", "/api/customs/po-view", "/api/po/profit-actual",
})


# PATCH sửa 1 dòng có phiên bản: ghi bằng UPDATE ... WHERE id = ? AND xmin = ? (so-và-ghi nguyên tử ngay tại DB,
# lệch phiên bản -> 409) – an toàn khi nhiều tiến trình, không cần xếp hàng (inventory_master_delta.save_versioned,
# master_sku_delta.apply_sku_delta). Không cấp mã / không kiểm trùng.
import re  # noqa: E402
VERSIONED_PATCH = re.compile(r"^/api/(master/(customers|suppliers|skus)|inventory/rows)/\d+$")


def needs_gate(method: str, path: str) -> bool:
    method, path = method.upper(), path.rstrip("/")
    if method in SAFE_METHODS or path in PURE_POST:
        return False
    return not (method == "PATCH" and VERSIONED_PATCH.match(path))


class _FileGate:
    """Khoá liên tiến trình: khoá luồng trong tiến trình + khoá 1 byte của file chung (msvcrt / fcntl)."""

    def __init__(self, path: Path):
        self.path = path
        self._thread = threading.Lock()
        self._fh = None

    def _open(self):
        if self._fh is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(self.path, "a+b")
            if self._fh.seek(0, 2) == 0:
                self._fh.write(b"\0"); self._fh.flush()
        return self._fh

    def acquire(self, timeout: float) -> bool:
        end = time.monotonic() + timeout
        if not self._thread.acquire(timeout=max(0.0, timeout)):
            return False
        try:
            fh = self._open()
            delay = 0.002
            while True:
                if self._try_lock(fh):
                    return True
                if time.monotonic() >= end:
                    self._thread.release()
                    return False
                time.sleep(delay); delay = min(delay * 2, 0.05)
        except BaseException:
            self._thread.release()
            raise

    def release(self):
        try:
            self._unlock(self._fh)
        finally:
            self._thread.release()

    if os.name == "nt":
        @staticmethod
        def _try_lock(fh):
            import msvcrt
            fh.seek(0)
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1); return True
            except OSError:
                return False

        @staticmethod
        def _unlock(fh):
            import msvcrt
            fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        @staticmethod
        def _try_lock(fh):
            import fcntl
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB); return True
            except OSError:
                return False

        @staticmethod
        def _unlock(fh):
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


GATE = _FileGate(GATE_FILE)
# Luồng riêng cho việc CHỜ cửa ghi: không chiếm luồng của threadpool chạy endpoint (tránh kẹt khi nhiều người cùng chờ).
_WAITERS = anyio.CapacityLimiter(1000)


class WriteGateMiddleware:
    """ASGI middleware: giữ cửa ghi từ lúc nhận yêu cầu ghi tới khi trả xong phản hồi."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or not needs_gate(scope.get("method", "GET"), scope.get("path", "")):
            return await self.app(scope, receive, send)
        ok = await anyio.to_thread.run_sync(GATE.acquire, WAIT_MAX, limiter=_WAITERS)
        if not ok:
            body = '{"detail":"Máy chủ đang bận lưu dữ liệu của người khác – thử lại sau ít giây (chưa ghi gì)."}'.encode()
            await send({"type": "http.response.start", "status": 503,
                        "headers": [(b"content-type", b"application/json; charset=utf-8"), (b"retry-after", b"5")]})
            await send({"type": "http.response.body", "body": body})
            return
        try:
            await self.app(scope, receive, send)
        finally:
            GATE.release()
