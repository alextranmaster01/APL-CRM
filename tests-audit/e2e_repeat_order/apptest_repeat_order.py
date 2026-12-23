"""23/12 anh Alex: nút ↻ Repeat order trong Quản lý PO. DB giả trong RAM. Chạy: TZ=ICT-7 python3 tests-audit/e2e_repeat_order/apptest_repeat_order.py"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, seed as SD
supabase.create_client = fake.create_client
db = fake.create_client().db
SD.seed(db)
from streamlit.testing.v1 import AppTest
from streamlit.elements.widgets.data_editor import DataEditorMixin
from streamlit.delta_generator import DeltaGenerator
EDIT = {}   # AppTest không gõ được vào data_editor -> sửa bảng trả về
_orig = DataEditorMixin.data_editor
def editor(self, data, *a, **k):
    out = _orig(self, data, *a, **k)
    if str(k.get("key", "")).startswith("po_repeat_") and EDIT:
        out = out.copy()
        for (i, c), v in EDIT.items(): out[c] = out[c].astype(object); out.at[i, c] = v
    return out
DeltaGenerator.data_editor = editor
import streamlit as st
st.data_editor = lambda *a, **k: editor(st._main, *a, **k)

def app(po, user="audit_gd"):
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
    a.query_params["s"] = f"tok-{user}"; a.session_state["_pending_nav"] = "Quản lý PO"
    a.session_state["_po_mode_next"] = "PO khách"; a.session_state["_po_focus_select"] = po
    EDIT.clear(); a.run()
    return a

btn = lambda a, label: next(b for b in a.button if b.label == label)
def panel(po, user="audit_gd"):
    a = app(po, user); next(b for b in a.button if b.key == "po_repeat_actions").click(); a.run(); return a
box = lambda items, end: next(x for x in items if str(x.key).startswith("po_repeat_") and str(x.key).endswith(end))
orders = lambda po: [r for r in db["db_customer_orders"] if r["po_number"] == po]
ncc = lambda po: [r for r in db.get("db_supplier_orders", []) if r["customer_po"] == po]
errs = lambda a: " | ".join(str(e.value) for e in a.error)
res = {}
old = json.dumps(orders("PO-CU-11"), default=str)

a = panel("PO-CU-11"); res["phap_nhan_chep_PO_cu"] = box(a.selectbox, "_ent").value == "OLP"
btn(a, "Tạo PO").click(); a.run(); res["thieu_so_PO_bi_chan"] = "số PO mới" in errs(a)
box(a.text_input, "_no").set_value("po-cu-11"); btn(a, "Tạo PO").click(); a.run()
res["so_PO_da_co_bi_chan"] = "đã có" in errs(a) and json.dumps(orders("PO-CU-11"), default=str) == old
box(a.text_input, "_no").set_value("PO-ABC"); btn(a, "Tạo PO").click(); a.run(); res["so_PO_khong_co_chu_so_bi_chan"] = "chữ số" in errs(a) and not orders("PO-ABC")
box(a.text_input, "_no").set_value("PO-MOI-26"); btn(a, "Tạo PO").click(); a.run()
n, s = orders("PO-MOI-26"), ncc("PO-MOI-26")
res["ca_PO_1_nut"] = [(r["item_code"], r["specs"], r["qty"], r["unit_price"], r["entity"], r["has_logo"], r["customs_method"]) for r in n] == [
    ("RP-A", "DN20 [Original]", 2, 1500000, "OLP", "Có logo", "DHL"), ("RP-B", "DN20 [Copy]", 4, 700000, "OLP", "Có logo", "DHL"), ("RP-C", "24V", 1, 900000, "OLP", "Có logo", "DHL")]
res["gia_mua_NCC"] = sorted((r["item_code"], r["supplier"], r["buying_price_rmb"], r["buying_price_vnd"]) for r in s) == [
    ("RP-A", "SMC", 0, 1000000), ("RP-B", "OMRON", 100, 350000), ("RP-C", "SMC", 0, 500000)]
res["bao_da_tao"] = any("tạo PO PO-MOI-26 từ PO PO-CU-11" in str(x.value) for x in a.success)
res["co_chi_phi_va_tracking"] = any(r["quote_no"] == "PO-MOI-26" for r in db["crm_shared_history"]) and any(r["po_no"] == "PO-MOI-26" for r in db["crm_tracking"])
res["PO_cu_khong_doi"] = json.dumps(orders("PO-CU-11"), default=str) == old
res["chi_luu_1_lan"] = len(n) == 3 and len(s) == 3 and "_po_load_repeat" not in a.session_state

res["ket_qua_giu_lai_co_nut_xem_PO"] = a.session_state["_po_save_feedback"][:2] == (("KH1", "PO-MOI-26"), "ok") and any(b.key == "po_saved_open" for b in a.button)

# 23/12 anh Alex: số PO khác chữ nhưng cùng chữ số -> trùng số PO NCC: phải báo rõ ở đầu trang, không được im lặng
a = panel("PO-CU-11"); box(a.text_input, "_no").set_value("PX-MOI-26"); btn(a, "Tạo PO").click(); a.run()
fail = lambda: [str(e.value) for e in a.error if "Chưa tạo PO PX-MOI-26 từ PO PO-CU-11" in str(e.value) and "trùng" in str(e.value)]
res["khong_luu_duoc_thi_bao_ro"] = len(fail()) == 1 and not orders("PX-MOI-26")
res["loi_giu_lai"] = a.session_state["_po_save_feedback"][1] == "error" and "đang thuộc PO PO-MOI-26" in fail()[0]

a = panel("PO-CU-11"); EDIT.update({(0, "✅"): False, (2, "✅"): False, (1, "SL đặt"): 10}); before = {r["po_number"] for r in db["db_customer_orders"]}
btn(a, "Tạo PO bằng số tạm").click(); a.run()
tam = ({r["po_number"] for r in db["db_customer_orders"]} - before) or {""}; tam = tam.pop(); n = orders(tam)
res["so_tam_1_dong_SL_10"] = tam.startswith("TAM-") and [(r["item_code"], r["qty"], r["unit_price"], r["total_price"]) for r in n] == [("RP-B", 10, 700000, 7000000)]
res["SL_10_gia_mua_giu"] = [(r["qty"], r["buying_price_rmb"], r["total_vnd"]) for r in ncc(tam)] == [(10, 100, 3500000)]
count = len(db["db_customer_orders"]); a = panel("PO-CU-11"); btn(a, "Tạo PO bằng số tạm").click(); a.run()
res["2_so_tam_cung_ngay_cung_NCC"] = len(db["db_customer_orders"]) == count + 3
full = json.loads(next(r for r in db["crm_shared_history"] if r["quote_no"] == tam)["config_data"])["full_data"][0]
# GAP = 10×(700k−600k); End 2% AP; Buyer 1%; Thuế, quản lý theo %; vận chuyển 20k/cái
res["chi_phi_tinh_lai"] = (full["GAP"], full["End user(%)"], full["Buyer(%)"], full["Management fee(%)"], full["Transportation"], full["Payback(%)"]) == (1000000, 120000, 70000, 210000, 200000, 100000)

a = panel("PO-DS"); box(a.text_input, "_no").set_value("PO-DS2"); btn(a, "Tạo PO").click(); a.run()
res["thieu_gia_mua_NCC_phap_nhan_bi_hoi"] = all(t in errs(a) for t in ("thiếu giá mua", "thiếu nhà cung cấp", "Logo", "Khai báo", "Pháp nhân")) and not orders("PO-DS2")
EDIT.update({(0, "Giá mua"): 250000, (0, "NCC"): "SMC", (0, "Logo"): "Không logo", (0, "Khai báo"): "OZ"}); box(a.selectbox, "_ent").select("CSG")
btn(a, "Tạo PO").click(); a.run()
res["dien_du_thi_tao"] = [(r["entity"], r["has_logo"]) for r in orders("PO-DS2")] == [("CSG", "Không logo")] and [r["buying_price_vnd"] for r in ncc("PO-DS2")] == [250000]

a = panel("PO-CU-11", "audit_sales"); btn(a, "Tạo PO bằng số tạm").click(); a.run()
mine = next(r["po_number"] for r in reversed(db["db_customer_orders"]) if r["created_by"] == "audit_sales" and r["po_number"].startswith("TAM-"))
def rename_open(po):
    a = app(po, "audit_sales"); next(b for b in a.button if b.key == "po_rename_actions").click(); a.run(); return a
res["Sales_doi_duoc_so_tam_cua_minh"] = any(t.key == "po_final_number" for t in rename_open(mine).text_input)
res["Sales_khong_doi_so_tam_nguoi_khac"] = "chỉ dành cho Admin" in errs(rename_open(tam))
res["Sales_khong_doi_PO_chinh_thuc"] = "chỉ dành cho Admin" in errs(rename_open("PO-CU-11"))
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", errs(a), [str(e.message)[:600] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
