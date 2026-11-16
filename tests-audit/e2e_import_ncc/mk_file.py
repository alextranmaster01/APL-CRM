"""File NCC kiểu WPS: kích thước khai sai A1:C3, tiêu đề tiếng Việt có dòng tiêu đề phụ, 1 dòng N/A, 1 dòng trùng AP FUJI có ô trống."""
import io, re, sys, zipfile
from openpyxl import Workbook
wb = Workbook(); ws = wb.active
ws.append(["DANH SÁCH NHÀ CUNG CẤP 2026"]); ws.append([])
ws.append(["STT", "Tên viết tắt", "Tên công ty (tiếng Anh)", "Địa chỉ", "Người liên hệ", "Điện thoại", "MST", "Điều khoản thanh toán"])
ws.append([1, "ap fuji", "", "", "Mr Fuji", "0911", "", ""])
for i in range(2, 21): ws.append([i, f"NCC TEST {i:02d}", f"Supplier {i:02d} Co., Ltd", f"No.{i} Road, Shenzhen", f"Ms {i}", f"+86 138{i:04d}", "", ""])
ws.append([21, "N/A", "", "", "", "", "", ""])
b = io.BytesIO(); wb.save(b)
zin, out = zipfile.ZipFile(io.BytesIO(b.getvalue())), zipfile.ZipFile(sys.argv[1], "w")
for it in zin.infolist():
    d = zin.read(it.filename)
    if it.filename.startswith("xl/worksheets/sheet"): d = re.sub(rb'<dimension ref="[^"]+"', b'<dimension ref="A1:C3"', d)
    out.writestr(it, d)
out.close()
