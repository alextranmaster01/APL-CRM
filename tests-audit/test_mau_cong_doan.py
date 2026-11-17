"""17/11 anh Alex: mọi thanh / chip / bảng gắn PO dùng cùng thang màu công đoạn (PO_STAGE_SCALE)."""
import ast, os, re
import numpy as np, pandas as pd
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(R + "/streamlit_app.py", encoding="utf-8").read()
tree = ast.parse(src).body
want_f = ("stage_chip", "_num_fmt", "po_tint", "po_stage_style")
want_a = ("PO_STAGE_SCALE", "PO_STAGE_ICON", "STEP_STAGE", "STAGE_RGB")
g = {"re": re, "np": np, "pd": pd, "safe_str": lambda v: "" if v is None else str(v), "po_key": lambda v: re.sub(r"[^A-Z0-9]", "", str(v or "").upper()),
     "_STAGE_LEGEND_DONE": [], "po_stage_legend": lambda: None}
exec(compile(ast.Module(body=[n for n in tree if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in want_a]
                        + [n for n in tree if isinstance(n, ast.FunctionDef) and n.name in want_f], type_ignores=[]), "x", "exec"), g)
import importlib.util, sys
sys.path.insert(0, R); PF = importlib.import_module("erp_po_flow")

def test_moi_buoc_co_mau_cong_doan():
    assert all(g["STEP_STAGE"].get(s) in g["STAGE_RGB"] for s in PF.STEPS)   # thanh 8 bước: bước nào cũng có màu

def test_chip():
    assert "Hàng về" in g["stage_chip"]("🟨 Hàng về") and "#0e7490" in g["stage_chip"]("Hàng về")
    assert g["stage_chip"]("Không có") == ""

def test_po_tint_va_so():
    g["po_stage_colors"] = lambda: {"AN3": "#0e7490", "NCCAN3": "#0e7490"}
    df = pd.DataFrame([{"PO": "AN-3", "SL": 2.0, "Giá": 1234567.0, "Ghi": None}])
    html = g["po_tint"](df, "AN-3").to_html()
    assert "#0e7490d9" in html and "1,234,567" in html and "2.000000" not in html
    assert g["po_tint"](df, "KHONG-CO") is df                     # PO không có công đoạn → bảng trơn
    obj = pd.DataFrame([{"PO NCC": "NCC-AN3", "SL": 2.0}, {"PO NCC": "Σ", "SL": ""}])   # cột lẫn số/chữ (dòng Σ)
    assert "2.000000" not in g["po_tint"](obj, "AN-3").to_html()
    many = pd.DataFrame([{"PO": "X-1, AN-3", "a": 1}])           # ô nhiều PO → lấy PO có màu
    assert "#0e7490d9" in g["po_stage_style"](many, ("PO",), legend=False).to_html()
