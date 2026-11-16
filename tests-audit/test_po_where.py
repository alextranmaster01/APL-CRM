"""16/11: cột 'Đang ở tab' của PO khách – mỗi trạng thái nhóm PO ra đúng tab đang xử lý."""
import ast, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(R + "/streamlit_app.py", encoding="utf-8").read()
g = {"re": re, "safe_str": lambda v: "" if v is None else str(v)}
exec(compile(ast.Module(body=[n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in ("placing_level", "po_where")] + [n for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PO_STAGE_ICON"], type_ignores=[]), "x", "exec"), g)
W = g["po_where"]

def test_cac_cong_doan():
    base = dict(stage="Ongoing", placing="Đã xác nhận 1/1 PO NCC", receiving="Đã nhận đủ", delivery="Đã giao đủ")
    assert W({**base, "placing": "Chưa đặt NCC"}) == "🟦 Đặt NCC"
    assert W({**base, "placing": "Đã xác nhận 1/2 PO NCC"}) == "🟦 Đặt NCC"
    assert W({**base, "receiving": "Chưa nhận"}) == "🟨 Hàng về"
    assert W({**base, "delivery": "Giao một phần"}) == "🟧 Giao khách"
    assert W(base) == "🟪 Thu tiền"
    assert W({**base, "stage": "Closed"}) == "🟩 Hoàn tất" == W(base, True)
    assert W({**base, "stage": "Chỉ doanh số / chưa theo dõi"}) == "⬜ Chỉ doanh số"
