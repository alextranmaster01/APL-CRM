"""16/11: cột 'Đang ở tab' của PO khách – mỗi trạng thái nhóm PO ra đúng tab đang xử lý."""
import ast, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(R + "/streamlit_app.py", encoding="utf-8").read()
g = {"re": re, "safe_str": lambda v: "" if v is None else str(v)}
exec(compile(ast.Module(body=[n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in ("placing_level", "po_where")], type_ignores=[]), "x", "exec"), g)
W = g["po_where"]

def test_cac_cong_doan():
    base = dict(stage="Ongoing", placing="Đã xác nhận 1/1 PO NCC", receiving="Đã nhận đủ", delivery="Đã giao đủ")
    assert W({**base, "placing": "Chưa đặt NCC"}).startswith("Quản lý PO · đặt NCC")
    assert W({**base, "placing": "Đã xác nhận 1/2 PO NCC"}).startswith("Quản lý PO")
    assert W({**base, "receiving": "Chưa nhận"}) == "→ Tracking · chờ hàng về"
    assert W({**base, "delivery": "Giao một phần"}) == "→ Tracking · giao khách"
    assert W(base) == "→ Hóa đơn & Chứng từ · thu tiền"
    assert W({**base, "stage": "Closed"}).startswith("✅ Hoàn tất") and W(base, True).startswith("✅ Hoàn tất")
    assert W({**base, "stage": "Chỉ doanh số / chưa theo dõi"}).endswith("chỉ doanh số")
