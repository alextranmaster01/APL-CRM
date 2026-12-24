"""23/12 anh Alex: PO khách phải có pháp nhân (APL / CSG / OLP / NEXGA). Ưu tiên tự nhận, không nhận ra hoặc mâu thuẫn thì chọn tay.

Nguồn tự nhận: số báo giá nguồn của các dòng, tên công ty mình ghi trong file PO, tên khách dạng 'NEXGA-AJAX'.
Chỉ bắt cụm tên công ty: 'Apollo', 'Olympus' đứng riêng còn là tên dự án / hãng hàng nên không tính.
"""
import io
import re
import unicodedata

_NAMES = {
    "APL": r"apollo ?(?:hi ?tech|techno|viet ?nam)|cong nghe cao apollo",
    "CSG": r"creative solutions? global",
    "OLP": r"(?:phat trien )?ky thuat olympus|olympus (?:technical|technology|technique|engineering)|olympus otc",
    "NEXGA": r"nexga (?:co|company|corp|jsc|ltd|vina|viet ?nam|vn|technology)\b|(?:cong ty|cty) [a-z ]{0,40}\bnexga",
}


def _plain(v):
    s = unicodedata.normalize("NFD", str(v or "").casefold().replace("đ", "d"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s)


def from_text(text, allowed, customer=""):
    """Pháp nhân có tên công ty trong nội dung PO. Tên trùng với chính khách đặt hàng thì bỏ."""
    t, buyer = _plain(text), _plain(customer).split()
    return sorted(e for e in allowed if e in _NAMES and re.search(r"\b(?:" + _NAMES[e] + ")", t)
                  and not (e.casefold() in buyer and from_customer(customer, allowed) != [e]))


def from_quotes(quote_numbers, allowed):
    return sorted({p for q in quote_numbers if (p := str(q or "").split("-")[0].strip().upper()) in allowed})


def from_customer(customer, allowed):
    """'NEXGA-AJAX' = pháp nhân NEXGA + khách AJAX; khách tên đúng 'NEXGA' thì không."""
    m = re.match(r"^\s*(" + "|".join(map(re.escape, allowed)) + r")\s*-\s*\S", str(customer or ""), re.I)
    return [m[1].upper()] if m else []


def decide(*sources):
    """-> (pháp nhân, các pháp nhân mâu thuẫn). Mọi nguồn cùng chỉ 1 pháp nhân mới tự điền."""
    found = sorted({e for s in sources for e in s or ()})
    return (found[0], []) if len(found) == 1 else ("", found)


def file_text(name, data):
    """Chữ trong file PO (Excel / CSV / Word / PDF có chữ). Ảnh và PDF scan: lấy chữ từ lần OCR lúc đọc bảng hàng."""
    name = str(name or "").lower()
    try:
        if name.endswith((".xlsx", ".xls")):
            import pandas as pd
            sheets = pd.read_excel(io.BytesIO(data), header=None, dtype=str, sheet_name=None)
            return "\n".join(" ".join(r) for d in sheets.values() for r in d.fillna("").values.tolist())
        if name.endswith(".csv"):
            return data.decode("utf-8-sig", "ignore")
        if name.endswith(".docx"):
            import zipfile
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                parts = [z.read(n).decode("utf-8", "ignore") for n in z.namelist() if re.fullmatch(r"word/(?:document|header\d*|footer\d*)\.xml", n)]
            return re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", "\n".join(parts)))
        if name.endswith(".pdf"):
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages)
    except Exception:
        pass   # không đọc được chữ -> người dùng chọn tay
    return ""
