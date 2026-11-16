"""Dựng lại CẤU TRÚC file NCC anh Alex import lỗi 16/11 (không chứa dữ liệu thật): sheet ẩn 'Sheet3' đứng ĐẦU (No | Supplier | Short name |
Supplier code | Phone and adress, short name toàn N/A), sheet thật 'Sheet1' = form chuẩn + cột Supplier, mọi ô khác 'N/A', 11 dòng trống cuối."""
import io, sys
from openpyxl import Workbook
NAMES = [f"{i:02d} NCC GROUP {i}" for i in range(1, 20)] + ["HELLER GREASE-OIL PO", "AP SEKETEC", "ASTK", "WAVE ERSA PARTS"]
def build():
    wb = Workbook(); h = wb.active; h.title = "Sheet3"
    h.append(["No", "Supplier", "Short name", "Supplier code", "Phone and adress"])
    for i, n in enumerate(NAMES, 1): h.append([i, n, "N/A", None, None])
    s = wb.create_sheet("Sheet1")
    s.append(["No", "Supplier", "short_name", "eng_name", "vn_name", "Address", "contact_person", "director", "phone", "fax", "tax_code",
              "Province", "payment_term", "misa_code", "is_epe"])
    for i, n in enumerate(NAMES, 1): s.append([i, n] + ["N/A"] * 13)
    for _ in range(11): s.append([None] * 15)
    h.sheet_state = "hidden"; wb.active = 1
    b = io.BytesIO(); wb.save(b); return b.getvalue()
if __name__ == "__main__": open(sys.argv[1], "wb").write(build())
