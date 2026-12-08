"""Archive an offline delivery print locally; no DB, network, receipt or stock operation."""
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile, BadZipFile

_SAFE_TOKEN = re.compile(r"[A-Za-z0-9_-]+\Z")
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def _component(value):
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("Thiếu thông tin để xác định thư mục lưu.")
    normalized = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw).strip(". ")
    reserved = normalized.split(".")[0].casefold() in _RESERVED
    if not normalized or reserved or normalized != raw or len(normalized) > 70:
        normalized = (normalized[:60] or "MUC") + "-" + sha256(raw.encode("utf-8")).hexdigest()[:8]
        if reserved:
            normalized = "_" + normalized
    return normalized


def local_print_number(entity, day, signature):
    if not _SAFE_TOKEN.fullmatch(str(entity)) or not isinstance(day, date) or not re.fullmatch(r"[a-f0-9]{64}", signature):
        raise ValueError("Không xác định được mã bản in Offline.")
    return f"BBGH-{entity}-{day:%Y%m%d}-LOCAL-{signature[:16]}"


def save_local_print(project_dir, *, entity, customer, po, day, number, workbook):
    """Return the verified path. Never overwrite a file or bypass linked folders."""
    if not _SAFE_TOKEN.fullmatch(number):
        raise ValueError("Mã bản in không hợp lệ.")
    try:
        with ZipFile(BytesIO(workbook)) as package:
            if "xl/workbook.xml" not in package.namelist() or package.testzip() is not None:
                raise ValueError("Excel bản in không hợp lệ.")
    except BadZipFile as exc:
        raise ValueError("Excel bản in không hợp lệ.") from exc
    project = Path(project_dir).resolve(strict=True)
    root = project / "CHUNG_TU_OFFLINE"
    folder = root.joinpath(_component(entity), str(day.year), _component(customer), _component(po))
    path = folder / (number + ".xlsx")
    # Reject symlinks/junctions that escape the canonical project folder.
    if not path.resolve().is_relative_to(root) or not root.resolve().is_relative_to(project):
        raise ValueError("Thư mục bản in không nằm trong dự án Offline.")
    folder.mkdir(parents=True, exist_ok=True)
    if not path.resolve().is_relative_to(root):
        raise ValueError("Không xác minh được thư mục đích.")
    try:
        with path.open("xb") as f:
            f.write(workbook)
    except FileExistsError:
        if path.read_bytes() != workbook:
            raise ValueError("Đã có tệp cùng mã; giữ nguyên tệp hiện có trong thư mục.")
    if path.read_bytes() != workbook:
        raise OSError("Không xác minh được tệp Excel sau khi lưu.")
    return path
