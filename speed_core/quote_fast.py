"""Tăng tốc quote_calculate bằng Rust (apl_quote_fast) – CHỈ dùng khi kết quả giống hệt Python.

Quy tắc (anh Alex 04/12): Rust chỉ được dùng ở chỗ so với Python giống tuyệt đối; chỗ nào lệch thì
chỗ đó dùng lại Python.

Cách bảo đảm:
1. Rust tự từ chối (trả None) mọi dữ liệu nó không phủ hết -> chạy hàm Python gốc.
2. Mỗi "loại tình huống" (có công thức ô hay không, chế độ TNDN, Nego, làm tròn giá) có kiểm tra bóng:
   N lần đầu chạy CẢ HAI bản, so từng ô (kể cả kiểu dữ liệu, NaN, dấu của số 0). Chỉ khi N lần đều giống
   hệt mới dùng Rust cho loại đó. Lệch 1 ô -> loại đó dùng Python vĩnh viễn (ghi log).
3. FAST_QUOTE_DISABLE=1 -> tắt hẳn, chạy 100% Python.
Không sửa công thức nào của app: phần hậu xử lý TNDN theo lãi dưới đây chép NGUYÊN VĂN từ quote_calculate.
"""
import logging
import math
import os
import sys

import numpy as np
import pandas as pd

log = logging.getLogger("quote_fast")
_HERE = os.path.dirname(os.path.abspath(__file__))
SHADOW_N = int(os.environ.get("FAST_QUOTE_SHADOW", "3"))


def frames_identical(a, b):
    """True khi 2 DataFrame giống tuyệt đối: cùng cột, thứ tự cột, index, kiểu dữ liệu, từng giá trị
    (so bit với số thực: NaN == NaN, -0.0 khác 0.0; ô object so cả kiểu Python)."""
    if a is None or b is None:
        return a is b
    if not isinstance(a, pd.DataFrame) or not isinstance(b, pd.DataFrame):
        return type(a) is type(b) and a == b
    if list(a.columns) != list(b.columns) or not a.index.equals(b.index) or list(a.dtypes) != list(b.dtypes):
        return False
    for col in a.columns:
        x, y = a[col].to_numpy(), b[col].to_numpy()
        if x.dtype.kind == "f":
            if not np.array_equal(x.view(np.int64), y.view(np.int64)):
                return False
        elif x.dtype == object:
            for u, v in zip(x, y):
                if not _same(u, v):
                    return False
        elif not np.array_equal(x, y):
            return False
    return True


def _same(u, v):
    if type(u) is not type(v):
        return False
    if isinstance(u, float):
        return np.float64(u).view(np.int64) == np.float64(v).view(np.int64)
    if isinstance(u, dict):
        return u.keys() == v.keys() and all(_same(u[k], v[k]) for k in u)
    try:
        return bool(u == v)
    except Exception:
        return False


class FastQuote:
    def __init__(self, core, import_cost, lib_dir=None):
        """core: module chứa hàm gốc (streamlit_app của app, hoặc quote_core khi đo)."""
        self.core = core
        self.original = core.quote_calculate
        self.verdict = {}        # loại tình huống -> số lần đã khớp (>= SHADOW_N: tin), hoặc False
        self.stats = {"rust": 0, "python": 0, "declined": 0, "mismatch": 0}
        self.ok = False
        self.hang_g = False
        if os.environ.get("FAST_QUOTE_DISABLE"):
            return
        lib_dir = lib_dir or os.path.join(_HERE, "lib")
        if lib_dir not in sys.path:
            sys.path.append(lib_dir)
        try:
            import apl_quote_fast as rs
        except ImportError as exc:
            log.warning("apl_quote_fast không nạp được, dùng Python: %s", exc)
            return
        from pandas.core.dtypes.cast import maybe_box_native
        rs.configure(core.parse_number, core.safe_str, core.is_true, core.quote_formula_deps,
                     core.eval_cell_formula, import_cost, maybe_box_native, *_hang_g_arg(rs, core))
        self.rs, self.ok = rs, True
        self.hang_g = bool(getattr(rs, "HANG_G", False)) and bool(_hang_g_arg(rs, core))

    @staticmethod
    def kind(records, params):
        has_f = any(isinstance(r.get("__formulas"), dict) and r.get("__formulas") for r in records)
        step = params.get("round_step")
        hg = any(isinstance(r.get("__hang_g"), (bool, int, np.bool_)) and bool(r.get("__hang_g")) for r in records)
        return (bool(has_f), bool(params.get("cit_on_sales")), bool(params.get("cit_on_profit")),
                bool(params.get("nego")), bool(step) and str(step) not in ("0", "0.0"), hg)   # hg: Hàng G kiểm tra bóng riêng

    def rust_calculate(self, df, params):
        """Bản Rust; None nếu Rust không phủ được dữ liệu này."""
        if df is None or df.empty:
            return df
        records = fast_records(self.rs, df)
        result = self.rs.calc_rows(records, params)
        if result is None:
            return None
        core = self.core
        # ---- NGUYÊN VĂN từ quote_calculate (main 63914d8), phần sau vòng lặp ----
        cit_on_profit = params.get("cit_on_profit") and not params.get("cit_on_sales")
        cit_rate = core.quote_cit_rate(params)
        if cit_on_profit:
            taxable_by_line = [row["Profit(VND)"] + core.quote_service_tax_addback(row) for row in result]
            taxable_profit = sum(taxable_by_line)
            positive_profit = sum(max(amount, 0) for amount in taxable_by_line)
            effective_rate = cit_rate * taxable_profit / positive_profit if taxable_profit > 0 else 0.0
            for row, taxable in zip(result, taxable_by_line):
                before_tax = row["Profit(VND)"]
                cit = max(taxable, 0) * effective_rate
                profit = before_tax - cit
                total = row["Total price(VND)"]
                row["TNDN(VND)"] = cit
                row["Profit(VND)"] = profit
                row["Profit(%)"] = f"{profit / total * 100 if total else 0:.2f}%"
                if total > 0 and row["Q'ty"] > 0 and row["GAP"] >= 0 and profit < .1 * total <= before_tax:
                    row["Cảnh báo"] = " | ".join(filter(None, (row["Cảnh báo"], "⚠️ (<10%)")))
                if total > 0 and row["Q'ty"] > 0 and row["GAP"] >= 0 and profit < 0 <= before_tax:
                    row["Cảnh báo"] = " | ".join(filter(None, (row["Cảnh báo"].replace("⚠️ (<10%)", "").strip(" |"), "🔴 LỖ")))
        return pd.DataFrame(result)

    def __call__(self, df, params):
        if not self.ok or df is None or df.empty or not isinstance(params, dict):
            self.stats["python"] += 1
            return self.original(df, params)
        if not self.hang_g and has_hang_g(df, self.core.is_true):   # Hàng G: bản Rust cũ chưa có -> Python
            self.stats["python"] += 1
            return self.original(df, params)
        kind = self.kind(fast_records(self.rs, df), params) if SHADOW_N else None
        v = self.verdict.get(kind, 0)
        if v is False:
            self.stats["python"] += 1
            return self.original(df, params)
        try:
            fast = self.rust_calculate(df, params)
        except Exception as exc:          # bất kỳ lỗi nào ở nhánh Rust -> Python
            log.warning("Rust lỗi, dùng Python: %r", exc)
            fast = None
        if fast is None:
            self.stats["declined"] += 1
            return self.original(df, params)
        if v < SHADOW_N:                  # kiểm tra bóng: chạy cả Python, so từng ô
            slow = self.original(df, params)
            if not frames_identical(fast, slow):
                self.verdict[kind] = False
                self.stats["mismatch"] += 1
                log.error("Rust lệch Python ở loại %s -> loại này dùng Python từ giờ", kind)
                return slow
            self.verdict[kind] = v + 1
            self.stats["python"] += 1
            return slow
        self.stats["rust"] += 1
        return fast


def _hang_g_arg(rs, core):
    """(hang_g_state,) để đưa vào rs.configure khi bản Rust có Hàng G và app có hàm gốc; ngược lại ()."""
    if not getattr(rs, "HANG_G", False):
        return ()
    try:
        return (core.hang_g_state,)
    except AttributeError:
        return ()


HANG_G_COLS = ("__hang_g", "__hang_g_amt", "__hang_g_reason")


def has_hang_g(df, is_true):
    """True khi bảng có dòng dùng Hàng G (bật / có số / có lý do) hoặc còn cảnh báo Hàng G cũ -> phần đó chỉ Python tính."""
    if not isinstance(df, pd.DataFrame):
        return False
    if "__hang_g" in df.columns and any(is_true(v) for v in df["__hang_g"].tolist()):
        return True
    for c in HANG_G_COLS[1:]:
        if c in df.columns and any(isinstance(v, str) and v.strip() for v in df[c].tolist()):
            return True
    return "Cảnh báo" in df.columns and any(isinstance(v, str) and "Hàng G" in v for v in df["Cảnh báo"].tolist())


def fast_records(rs, df):
    """= df.to_dict("records") (giống hệt), nhanh hơn. Kiểu cột lạ -> dùng luôn pandas."""
    cols = df.columns.tolist()
    if len(set(cols)) != len(cols):
        return df.to_dict("records")
    lists, is_obj = [], []
    for k in range(len(cols)):
        arr = df.iloc[:, k]._values
        if not isinstance(arr, np.ndarray) or arr.dtype.kind not in "fiubO":
            return df.to_dict("records")
        lists.append(arr.tolist()); is_obj.append(arr.dtype.kind == "O")
    out = rs.records(cols, lists, is_obj)
    return df.to_dict("records") if out is None else out


class FastSync:
    """quote_sync_editor bằng Rust + kiểm tra bóng (giống FastQuote). Mã dòng mới (uuid4 ngẫu nhiên) là phần duy nhất
    được phép khác khi so – mọi ô khác phải giống tuyệt đối."""

    def __init__(self, core, fq):
        self.core, self.fq, self.original = core, fq, core.quote_sync_editor
        self.verdict, self.stats = {}, {"rust": 0, "python": 0, "declined": 0, "mismatch": 0}

    def rust_sync(self, edited, current, params, customer_code="", default_category="Spare part"):
        rs = self.fq.rs
        rows = rs.sync_rows(fast_records(rs, edited), fast_records(rs, current), customer_code, default_category)
        if rows is None:
            return None
        return self.core.quote_calculate(pd.DataFrame(rows), params) if rows else pd.DataFrame(columns=current.columns)

    def __call__(self, edited, current, params, customer_code="", default_category="Spare part"):
        if not self.fq.ok:
            return self.original(edited, current, params, customer_code, default_category)
        if not self.fq.hang_g and (has_hang_g(current, self.core.is_true) or has_hang_g(edited, self.core.is_true)):
            self.stats["python"] += 1
            return self.original(edited, current, params, customer_code, default_category)
        kind = ("sync", bool(len(edited)), has_hang_g(current, self.core.is_true) or has_hang_g(edited, self.core.is_true))   # công thức / TNDN / Nego... đã được kiểm riêng ở FastQuote
        v = self.verdict.get(kind, 0)
        if v is False:
            self.stats["python"] += 1
            return self.original(edited, current, params, customer_code, default_category)
        try:
            fast = self.rust_sync(edited, current, params, customer_code, default_category)
        except Exception as exc:
            log.warning("Rust sync lỗi, dùng Python: %r", exc)
            fast = None
        if fast is None:
            self.stats["declined"] += 1
            return self.original(edited, current, params, customer_code, default_category)
        if v < SHADOW_N:
            slow = self.original(edited, current, params, customer_code, default_category)
            if not frames_identical_ids(fast, slow, current):
                self.verdict[kind] = False
                self.stats["mismatch"] += 1
                log.error("Rust sync lệch Python ở loại %s -> dùng Python từ giờ", kind)
                return slow
            self.verdict[kind] = v + 1
            self.stats["python"] += 1
            return slow
        self.stats["rust"] += 1
        return fast


def frames_identical_ids(fast, slow, current):
    """Như frames_identical, riêng __row_id của dòng MỚI (uuid4 hex 32 ký tự, không có trong bảng cũ) được phép khác."""
    if frames_identical(fast, slow):
        return True
    if not isinstance(fast, pd.DataFrame) or not isinstance(slow, pd.DataFrame) or "__row_id" not in fast or len(fast) != len(slow):
        return False
    old = set(current["__row_id"].astype(str)) if "__row_id" in current else set()
    is_new = lambda x: isinstance(x, str) and len(x) == 32 and all(ch in "0123456789abcdef" for ch in x) and x not in old
    a, b = fast["__row_id"].tolist(), slow["__row_id"].tolist()
    if any(x != y and not (is_new(x) and is_new(y)) for x, y in zip(a, b)):
        return False
    fast = fast.copy(); fast["__row_id"] = slow["__row_id"].values
    return frames_identical(fast, slow)


def install(core, import_cost=None):
    """Gắn vào module app: thay core.quote_calculate bằng bản có Rust + kiểm tra bóng. Trả về đối tượng FastQuote."""
    if import_cost is None:
        from erp_customs_profit import import_cost
    fq = FastQuote(core, import_cost)
    if fq.ok:
        core.quote_calculate = fq
        fq.sync = FastSync(core, fq)
        core.quote_sync_editor = fq.sync
    return fq


class _Globals:
    """Xem dict globals() của streamlit_app như 1 module (Streamlit chạy lại script = dict globals mới mỗi lượt)."""
    __slots__ = ("_g",)

    def __init__(self, g):
        object.__setattr__(self, "_g", g)

    def __getattr__(self, name):
        try:
            return self._g[name]
        except KeyError:
            raise AttributeError(name) from None

    def __setattr__(self, name, value):
        self._g[name] = value


_INSTALLED = {}


def install_globals(g, import_cost=None):
    """Gọi ở streamlit_app.py MỖI lượt chạy, sau khi đã định nghĩa quote_calculate / quote_sync_editor.
    Kết quả kiểm tra bóng (loại nào đã khớp / đã lệch) giữ qua các lượt chạy; hàm gốc luôn là bản của lượt hiện tại."""
    if isinstance(g.get("quote_calculate"), FastQuote):
        return g["quote_calculate"]
    core = _Globals(g)
    fq = _INSTALLED.get("fq")
    if fq is None:
        _INSTALLED["sig"] = _code_sig(g)
        fq = _INSTALLED["fq"] = install(core, import_cost)
        return fq
    if fq.ok:
        fq.core, fq.original = core, g["quote_calculate"]
        fq.sync.core, fq.sync.original = core, g["quote_sync_editor"]
        sig = _code_sig(g)
        if sig != _INSTALLED.get("sig"):
            # Code app đổi (server nạp lại file) -> gắn hàm mới, xoá bộ nhớ đệm và kiểm tra bóng lại từ đầu.
            from pandas.core.dtypes.cast import maybe_box_native
            if import_cost is None:
                from erp_customs_profit import import_cost
            fq.rs.configure(core.parse_number, core.safe_str, core.is_true, core.quote_formula_deps,
                            core.eval_cell_formula, import_cost, maybe_box_native, *_hang_g_arg(fq.rs, core))
            fq.hang_g = bool(getattr(fq.rs, "HANG_G", False)) and bool(_hang_g_arg(fq.rs, core))
            fq.verdict.clear(); fq.sync.verdict.clear()
            _INSTALLED["sig"] = sig
        g["quote_calculate"], g["quote_sync_editor"] = fq, fq.sync
    return fq


_SIG_FUNCS = ("parse_number", "safe_str", "is_true", "quote_formula_deps", "eval_cell_formula", "quote_calculate",
              "quote_sync_editor", "quote_import_cost", "hang_g_state", "hang_g_parse", "quote_row_active", "quote_cit_rate", "quote_service_tax_addback")


def _code_sig(g):
    out = []
    for name in _SIG_FUNCS:
        f = g.get(name)
        code = getattr(f, "__code__", None)
        out.append((name, code.co_code, repr(code.co_consts)) if code else (name, None))
    return tuple(out)
