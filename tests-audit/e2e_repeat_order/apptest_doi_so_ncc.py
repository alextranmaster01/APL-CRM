"""23/12 anh Alex: PO đặt bằng số tạm thì số PO NCC theo số tạm; sau đó đổi được số PO NCC. DB giả trong RAM.
Chạy: TZ=ICT-7 python3 tests-audit/e2e_repeat_order/apptest_doi_so_ncc.py"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, seed as SD, rpc_doi_so
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db; SD.seed(db); rpc_doi_so.install(c)
rpc_doi_so.password(db, "audit")
import streamlit as st
from streamlit.testing.v1 import AppTest


def app(po, user="audit_sales", kw=None):
    st.cache_data.clear(); st.cache_resource.clear()   # test sửa thẳng DB giả
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
    a.query_params["s"] = f"tok-{user}"; a.session_state["_pending_nav"] = "Quản lý PO"; a.session_state["_po_mode_next"] = "PO khách"
    if kw: a.session_state["_po_kw_next"] = kw
    else: a.session_state["_po_focus_select"] = po
    a.run(); return a


def press(a, **by): next(b for b in a.button if all(getattr(b, k) == v or k == "key" and str(b.key).endswith(v) for k, v in by.items())).click(); a.run()
def rename_open(po, user="audit_sales"):
    a = app(po, user); press(a, key="po_rename_actions"); return a
def pick_ncc(a, ref): a.radio(key="po_rename_target").set_value(ref); a.run()
fld = lambda a, end: next(t for t in a.text_input if str(t.key).startswith("ncc_rename_") and str(t.key).endswith(end))
errs = lambda a: " | ".join(str(e.value) for e in a.error)
res = {}

a = app("PO-CU-11"); press(a, key="po_repeat_actions"); press(a, label="Tạo PO bằng số tạm")
tam = next(r["po_number"] for r in reversed(db["db_customer_orders"]) if r["po_number"].startswith("TAM-"))
refs = sorted({r["po_number"] for r in db["db_supplier_orders"] if r["customer_po"] == tam})
res["so_NCC_theo_so_tam"] = len(refs) == 2 and all(f"-{tam}-" in r for r in refs)
res["tracking_NCC_theo_so_tam"] = set(refs) <= {r["po_no"] for r in db["crm_tracking"]}
one = refs[0]

for r in [*db["db_customer_orders"], *db["db_supplier_orders"], *db["crm_shared_history"], *db["crm_tracking"]]:   # PO khách đã có số chính thức (RPC V8)
    for k in ("po_number", "customer_po", "quote_no", "po_no"):
        if r.get(k) == tam: r[k] = "HP-KH1-2612-09"
db.setdefault("crm_po_files", []).append({"id": 1, "supplier_po": one, "file_name": one.replace("/", "-") + ".xlsx", "file_link": "https://x/f", "customer": "KH1", "customer_po": "HP-KH1-2612-09"})
a = rename_open("HP-KH1-2612-09"); res["mac_dinh_la_PO_khach"] = a.radio(key="po_rename_target").value == ""
pick_ncc(a, one); new = fld(a, "_new").value
res["goi_y_so_moi"] = new == one.replace(tam, "2612-09")
press(a, key="_save"); res["can_mat_khau"] = "mật khẩu" in errs(a) and any(r["po_number"] == one for r in db["db_supplier_orders"])
fld(a, "_pw").set_value("audit"); fld(a, "_new").set_value(refs[1]); press(a, key="_save"); res["trung_so_bi_chan"] = "đã có dữ liệu" in errs(a)
fld(a, "_pw").set_value("audit"); fld(a, "_new").set_value(new); press(a, key="_save")
res["da_doi"] = not any(r["po_number"] == one for r in db["db_supplier_orders"]) and any(r["po_no"] == new for r in db["crm_tracking"]) and not errs(a)
if a.radio(key="po_supplier_pick").value != new: a.radio(key="po_supplier_pick").set_value(new); a.run()
res["nhac_xuat_lai_file"] = any("số PO NCC cũ" in str(w.value) for w in a.warning)
res["nhat_ky"] = [(r["old_po"], r["new_po"], r["actor"]) for r in db["crm_supplier_po_change_log"]] == [(one, new, "audit_sales")]
a = rename_open("HP-KH1-2612-09"); pick_ncc(a, new); res["Sales_het_quyen_khi_da_co_so_that"] = "Chỉ Admin/Giám đốc" in errs(a)

for r in db["db_supplier_orders"]:
    if r["po_number"] == refs[1]: r["qty_received"] = 1
a = rename_open("HP-KH1-2612-09", "audit_gd"); pick_ncc(a, refs[1]); fld(a, "_pw").set_value("audit"); fld(a, "_new").set_value("SO-NCC-9"); press(a, key="_save")
res["da_nhan_hang_hoi_ly_do"] = any("đã nhận hàng" in str(w.value) for w in a.warning) and len(db["crm_supplier_po_change_log"]) == 1
next(t for t in a.text_area if str(t.key).endswith("_reason")).set_value("NCC đã xác nhận số mới"); press(a, key="_save")
res["GD_doi_co_ly_do"] = db["crm_supplier_po_change_log"][-1]["reason"] == "NCC đã xác nhận số mới"
a = app(None, "audit_gd", kw=one)
res["tim_theo_so_cu"] = any("HP-KH1-2612-09" in d.value.to_string() for d in a.dataframe if hasattr(d.value, "to_string"))
a = app("HP-KH1-2612-09", "audit_gd"); res["hien_so_cu"] = any(str(x.value).startswith("Số cũ: ") and one in str(x.value) for x in a.caption)
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1)); print(refs, new, "errors:", errs(a), [str(e.message)[:900] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
