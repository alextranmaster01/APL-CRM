"""16/11 anh Alex: nhập Excel tab Báo giá sai số lượng. Nguyên nhân: (1) ô số 1.125 đọc thành chuỗi rồi hiểu là 1125;
(2) không nhận tiêu đề tiếng Trung / 'Order Quantity' / 'Qnty' / 'Số lượng\\nQuantity'. Sửa: hdr_keys dùng chung mọi import
(Báo giá, PO, Kho, lịch sử giá, file theo dõi) + _xl_rows giữ ô số."""
import io, pytest
from openpyxl import Workbook, load_workbook
from _load import app


def _xlsx(rows, name="rfq.xlsx"):
    wb = Workbook(); ws = wb.active
    for r in rows: ws.append(r)
    b = io.BytesIO(); wb.save(b); b.seek(0); b.name = name
    return b


def _quote(rows):
    a = app(); a._ns.setdefault("load_workbook", load_workbook)
    df, msg = a.quote_read_file(_xlsx(rows))
    assert not df.empty, msg
    return list(df["qty"])


H = ["No", "Item code", "Item name", "Specs", "Q'ty", "Unit"]


def test_N01_decimal_qty_not_thousands():
    assert _quote([H, [1, "A1", "Day", "x", 1.125, "m"], [2, "A2", "Bi", "y", 12.345, "kg"], [3, "A3", "c", "z", 250, "pcs"]]) == [1.125, 12.345, 250]


def test_N02_text_qty_still_vietnamese():
    assert _quote([H, [1, "A1", "Van", "x", "1,000", "pcs"], [2, "A2", "Bi", "y", "1.000", "pcs"], [3, "A3", "c", "z", "10 pcs", ""]]) == [1000, 1000, 10]


@pytest.mark.parametrize("h", ["QTY", "qty", "Q'TY", "Q.ty", "Q’ty", "Qnty", "QUANTITY", "Order Quantity", "Req. Qty", "Qty Request",
                               "Số lượng", "SỐ LƯỢNG", "so luong", "S.L", "SL", "Số lượng (pcs)", "Số lượng\nQuantity",
                               "数量", "數量", "采购数量", "需求数量", "Qty/数量"])
def test_N03_qty_header_any_language(h):
    assert _quote([["No", "Item code", "Item name", "Unit", h], [1, "A1", "Van", "pcs", 9]]) == [9]


def test_N04_full_chinese_rfq():
    a = app()
    df, msg = a.read_po_file(_xlsx([["序号", "物料编码", "品名", "规格型号", "单位", "数量", "单价"], [1, "M-01", "气缸", "CDJ2B16", "个", 4, 1.5]]))
    r = df.iloc[0]
    assert (r["code"], r["name"], r["specs"], r["qty"], r["unit_price"]) == ("M-01", "气缸", "CDJ2B16", 4, 1.5), msg


def test_N05_kho_file_headers():
    a = app()
    data = _xlsx([["Mã hàng", "Tên hàng", "Quy cách", "Order Quantity", "供应商"], ["K1", "Van", "x", 2.125, "ABC"]]).getvalue()
    recs, info = a.read_kho_file(data)
    assert recs[0]["qty"] == 2.125 and recs[0]["supplier_name"] == "ABC", info


def test_N06_item_name_with_soluong_not_header():
    """Tên hàng dài có chữ 'số lượng' (Bộ đếm số lượng sản phẩm) không bị nhận là cột SL."""
    a = app()
    assert "qty" not in a._map_header_row(["1", "Bộ đếm số lượng sản phẩm", "cái"])
