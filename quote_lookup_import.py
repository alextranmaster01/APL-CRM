"""Decode quote-lookup inputs without changing quotation matching or writing business data."""

import io
from pathlib import PurePath
import zipfile
from xml.etree import ElementTree

MAX_UPLOAD = 15 * 1024 * 1024
MAX_PAGES = 12
MAX_PIXELS = 18_000_000
MAX_LINES = 2000
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"}
UPLOAD_TYPES = ["xlsx", "pdf", "docx", "doc", "png", "jpg", "jpeg", "webp", "tif", "tiff"]


def _records(frame):
    return frame if isinstance(frame, list) else frame.to_dict("records")


def _memory_file(name, data):
    file = io.BytesIO(data)
    file.name = name
    return file


def _tag(rows, source):
    return [{**r, "codes": r.get("codes") if isinstance(r.get("codes"), dict) else {},
             "sheet": source, "excel_row": r.get("excel_row") or i}
            for i, r in enumerate(rows, 1)]


def _read_word(data, parse_table):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            member = z.getinfo("word/document.xml")
            if member.file_size > 6 * 1024 * 1024:
                raise ValueError("Nội dung Word quá lớn. Hãy chia tệp nhỏ hơn.")
            tree = ElementTree.fromstring(z.read(member))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise ValueError("Tệp Word không hợp lệ hoặc không đọc được.") from exc
    lines = []
    for i, table in enumerate(tree.findall(".//w:tbl", ns), 1):
        raw = [
            [" ".join("".join(t.text or "" for t in para.findall(".//w:t", ns)).strip()
                      for para in cell.findall("./w:p", ns)).strip()
             for cell in row.findall("./w:tc", ns)]
            for row in table.findall("./w:tr", ns)
        ]
        parsed, _ = parse_table(raw)
        lines.extend(_tag(_records(parsed), f"Bảng {i}"))
    return lines


def _word_labeled_item(text, parse_table):
    """Word one-item form, only with one explicit SKU and quantity; never guess free text."""
    import re
    code=[]; quantity=[]
    for line in text.splitlines():
        value=re.fullmatch(r"\s*(?:item\s+code|part\s+(?:no\.?|number)|mã\s+(?:hàng|vật\s+tư))\s*[:：]\s*(\S.{0,80})\s*", line, re.I)
        if value:
            code.append(value[1].strip())
        value=re.fullmatch(r"\s*(?:qty|quantity|số\s+lượng|sl)\s*[:：]\s*(\S.{0,24})\s*", line, re.I)
        if value:
            quantity.append(value[1].strip())
    if (len(code)!=1 or len(quantity)!=1 or
            not re.fullmatch(r"[A-Z0-9][A-Z0-9._/-]{1,63}",code[0],re.I) or
            not re.fullmatch(r"[1-9][0-9]{0,8}",quantity[0])):
        return []
    frame,_=parse_table([["Item code","Qty"],[code[0],quantity[0]]])
    return _records(frame)


def _read_pdf(data, parse_table, read_ocr, pdf_words, *, word_labels=False):
    import pdfplumber
    rows, warnings = [], []
    if len(data) > MAX_UPLOAD:
        raise ValueError("PDF sau khi chuyển đổi quá lớn. Hãy chia tệp nhỏ hơn.")
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ValueError(f"PDF có hơn {MAX_PAGES} trang. Hãy chia thành các tệp nhỏ hơn.")
        for number, page in enumerate(pdf.pages, 1):
            source = f"Trang {number}"
            page_rows = []
            for raw in page.extract_tables():
                frame, _ = parse_table([[cell or "" for cell in row] for row in raw if row])
                page_rows.extend(_records(frame))
            if not page_rows:
                raw = pdf_words(page)
                if raw:
                    frame, _ = parse_table(raw)
                    page_rows.extend(_records(frame))
            text = (page.extract_text() or "").strip() if not page_rows else ""
            if not page_rows and word_labels and text:
                page_rows = _word_labeled_item(text, parse_table)
            if not page_rows and not text:
                dpi = 225
                if page.width * page.height * (dpi / 72) ** 2 > MAX_PIXELS:
                    raise ValueError(f"{source}: khổ trang scan quá lớn để nhận dạng an toàn.")
                out = io.BytesIO()
                page.to_image(resolution=dpi).original.convert("RGB").save(out, format="PNG")
                frame, warning = read_ocr(_memory_file(f"page-{number}.png",out.getvalue()))
                page_rows.extend(_records(frame))
                warnings.append(f"{source}: {warning or 'Nhận dạng OCR, cần đối chiếu mã hàng.'}")
            if not page_rows:
                warnings.append(f"{source}: không nhận ra bảng hàng.")
            rows.extend(_tag(page_rows, source))
    return rows, "\n".join(warnings)


def read_lookup_file(upload, *, read_excel, parse_table, read_ocr, pdf_words, convert_word=None):
    """Return normalized rows for the existing matcher, plus a user-facing OCR note."""
    filename = PurePath(str(upload.name)).name
    ext = PurePath(filename).suffix.lower()
    if ext.removeprefix(".") not in UPLOAD_TYPES:
        raise ValueError("Chỉ nhận Excel, PDF, Word hoặc ảnh.")
    if getattr(upload,"size",0) > MAX_UPLOAD:
        raise ValueError("Tệp vượt 15 MB. Hãy chia thành các tệp nhỏ hơn.")
    data=upload.getvalue()
    if not data or len(data) > MAX_UPLOAD:
        raise ValueError("Tệp rỗng hoặc vượt 15 MB.")
    note = ""
    if ext == ".xlsx":
        rows = _records(read_excel(io.BytesIO(data)))
    elif ext == ".pdf":
        rows, note = _read_pdf(data, parse_table, read_ocr, pdf_words)
    elif ext in IMAGE_EXTS:
        from PIL import Image, UnidentifiedImageError
        try:
            with Image.open(io.BytesIO(data)) as pic:
                if pic.width * pic.height > MAX_PIXELS or getattr(pic,"n_frames",1) > 1:
                    raise ValueError("Ảnh quá lớn hoặc có nhiều khung. Hãy tải từng ảnh riêng.")
        except (UnidentifiedImageError, Image.DecompressionBombError) as exc:
            raise ValueError("Ảnh không hợp lệ hoặc quá lớn.") from exc
        frame, note = read_ocr(_memory_file(filename, data))
        rows = _tag(_records(frame), "Ảnh")
        note = note or "Nhận dạng OCR, cần kiểm tra lại mã hàng."
    else:
        rows = _read_word(data, parse_table) if ext == ".docx" else []
        if not rows:
            pdf = convert_word(data, ext) if convert_word else None
            if pdf:
                rows,note = _read_pdf(pdf, parse_table, read_ocr, pdf_words, word_labels=True)
            else:
                note = "Không thấy bảng hàng Word. Nếu tệp chỉ có ảnh hoặc là .doc cũ, hãy lưu thành PDF rồi thử lại."
    if len(rows) > MAX_LINES:
        raise ValueError(f"Tệp có hơn {MAX_LINES} dòng hàng. Hãy chia tệp để đối chiếu từng phần.")
    return rows, note


def apply_ocr_review(original, edited):
    """Preserve provenance but never leave the replaced OCR code as an alias."""
    if len(original) != len(edited):
        raise ValueError("Số dòng rà mã không khớp với tệp gốc.")
    out=[]
    for i,(row,change) in enumerate(zip(original,edited),1):
        values={k: str(change.get(k) or "").strip() for k in ("code","name","specs")}
        if not any(values.values()):
            raise ValueError(f"Dòng {i}: cần mã, tên hoặc quy cách.")
        revised={**row,**values}
        if values["code"] != str(row.get("code") or "").strip():
            revised["codes"]={}
        out.append(revised)
    return out
