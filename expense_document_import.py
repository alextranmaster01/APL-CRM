"""Read expense drafts from PDF, Word and images; never write from this module."""
import io
import re
import subprocess
import zipfile
from xml.etree import ElementTree as ET

FIELDS = {
    "tenkhachhang": "Tên khách hàng", "customer": "Tên khách hàng",
    "phanloai": "Phân loại", "category": "Phân loại",
    "chitiet": "Chi tiết", "noidung": "Chi tiết", "detail": "Chi tiết",
    "sotien": "Số tiền", "dongia": "Số tiền", "amount": "Số tiền",
    "soluong": "Số lượng", "quantity": "Số lượng",
    "ngaychi": "Ngày chi", "date": "Ngày chi",
    "pokhach": "PO khách", "customerpo": "PO khách",
    "chiphicho": "Chi phí cho", "hachtoan": "Hạch toán",
    "thamchieupobill": "Tham chiếu PO/bill",
}


def _key(value):
    import unicodedata
    normalized = unicodedata.normalize("NFKD", str(value or "").lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]", "", normalized)


def _rows_from_table(table):
    for i, header in enumerate(table):
        labels = [FIELDS.get(_key(cell)) for cell in header]
        if "Chi tiết" not in labels or "Số tiền" not in labels:
            continue
        if len([label for label in labels if label]) != len({label for label in labels if label}):
            raise ValueError("Bảng có cột khoản chi trùng; không thể chọn chắc chắn.")
        out = []
        for line in table[i + 1:]:
            row = {label: str(line[j] or "").strip() for j, label in enumerate(labels)
                   if label and j < len(line)}
            if any(row.values()):
                out.append(row)
        return out
    return []


def _word_xml(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entry = archive.getinfo("word/document.xml")
        if entry.file_size > 8_000_000:
            raise ValueError("Nội dung văn bản đã giải nén quá lớn.")
        return ET.fromstring(archive.read(entry))


def _word_tables(root):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    return [[["".join(t.text or "" for t in cell.findall(".//w:t", ns)).strip()
              for cell in row.findall("w:tc", ns)] for row in table.findall("w:tr", ns)]
            for table in root.findall(".//w:tbl", ns)]


def _labeled_text(text):
    result = {}
    for line in text.splitlines():
        match = re.match(r"\s*([^:：]{2,40})\s*[:：]\s*(.*?)\s*$", line)
        if match:
            label = FIELDS.get(_key(match.group(1)))
            if label:
                if label in result:
                    raise ValueError(f"Trường {label} lặp trong tài liệu; không thể chọn chắc chắn.")
                result[label] = match.group(2)
    return [result] if result else []


def read_document(data, name):
    """Return (draft rows, OCR flag). OCR requires explicit amount confirmation in UI."""
    if not data or len(data) > 10_000_000:
        raise ValueError("Tệp rỗng hoặc vượt 10 MB.")
    ext = name.lower().rsplit(".", 1)[-1]
    tables, text, ocr = [], "", False
    try:
        if ext == "docx":
            root = _word_xml(data)
            tables = _word_tables(root)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            text = "\n".join("".join(t.text or "" for t in p.findall(".//w:t", ns))
                             for p in root.findall(".//w:p", ns))
        elif ext == "doc":
            # Legacy Word needs LibreOffice; the same converter is used for PO imports.
            from shutil import which
            import tempfile
            from pathlib import Path
            office = which("soffice") or which("libreoffice")
            if not office:
                raise ValueError("Máy chủ chưa có LibreOffice để đọc .doc; hãy dùng .docx hoặc PDF.")
            with tempfile.TemporaryDirectory() as folder:
                src = Path(folder) / "expense.doc"
                src.write_bytes(data)
                subprocess.run([office, "-env:UserInstallation=" + (Path(folder) / "profile").as_uri(),
                                "--headless", "--convert-to", "pdf", "--outdir", folder, str(src)],
                               check=True, capture_output=True, timeout=60)
                return read_document((Path(folder) / "expense.pdf").read_bytes(), "expense.pdf")
        elif ext == "pdf":
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                if len(pdf.pages) > 5:
                    raise ValueError("Tệp PDF tối đa 5 trang.")
                for page in pdf.pages:
                    tables.extend(page.extract_tables() or [])
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                if not text.strip():
                    import pytesseract
                    ocr = True
                    if any(page.width * page.height * (200/72)**2 > 20_000_000 for page in pdf.pages):
                        raise ValueError("Trang PDF quá lớn để đọc ảnh.")
                    text = "\n".join(pytesseract.image_to_string(page.to_image(resolution=200).original,
                                                                    lang="vie+eng", timeout=20) for page in pdf.pages)
        elif ext in {"png", "jpg", "jpeg", "webp"}:
            from PIL import Image
            import pytesseract
            image = Image.open(io.BytesIO(data))
            if image.width * image.height > 20_000_000:
                raise ValueError("Ảnh quá lớn.")
            ocr = True
            text = pytesseract.image_to_string(image, lang="vie+eng", timeout=20)
        else:
            raise ValueError("Chỉ nhận PDF, Word (.doc/.docx) và ảnh JPG/PNG/WebP.")
        rows = [row for table in tables for row in _rows_from_table(table)]
        if not rows:
            rows = _labeled_text(text)
        if not rows:
            raise ValueError("Không thấy bảng hoặc trường khoản chi rõ ràng trong tệp.")
        return rows, ocr
    except (OSError, KeyError, RuntimeError, zipfile.BadZipFile, ET.ParseError, subprocess.SubprocessError) as exc:
        raise ValueError("Không đọc được nội dung tệp.") from exc
