"""23/12 anh Alex: ô Pháp nhân khi tạo PO. DB giả trong RAM. Chạy: TZ=ICT-7 python3 tests-audit/e2e_phap_nhan_po/apptest_phap_nhan_po.py"""
import io, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).extend([{"id": 701, "short_name": "KHACH1", "cust_code": "K1", "eng_name": "KHACH1"},
                                           {"id": 702, "short_name": "NEXGA-AJAX", "cust_code": "NA", "eng_name": "NEXGA-AJAX"}])
db.setdefault("db_customer_orders", []).append({"id": 7100, "po_number": "PO-CU", "customer": "KHACH1", "order_date": "01/11/2026", "item_code": "X1",
    "item_name": "Hàng cũ", "specs": "", "qty": 1, "unit_price": 1000, "total_price": 1000, "quote_ref": "", "entity": "OLP"})
from streamlit.testing.v1 import AppTest
from streamlit.delta_generator import DeltaGenerator
UP = []
_orig_up = DeltaGenerator.file_uploader
DeltaGenerator.file_uploader = lambda self, label, *a, **k: list(UP) if str(label).startswith("Upload PO") else _orig_up(self, label, *a, **k)


def xlsx(name, head=(), po=None):
    cols = ["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"] + (["PO No"] if po else [])
    rows = [list(h) + [""] * (len(cols) - len(h)) for h in head] + [cols]
    rows += [[i + 1, f"PN-ZZ{i}7788", f"Van khí ZZ{i}", "", 2, 150000] + ([p] if po else []) for i, p in enumerate(po or [None])]
    b = io.BytesIO(); pd.DataFrame(rows).to_excel(b, index=False, header=False); b.seek(0); b.name = name; b.file_id = name; b.type = ""
    return b


def new_app():
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
    a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Quản lý PO"; UP.clear(); a.run()
    return a


btn = lambda a, k: next(b for b in a.button if b.key == k)
ent = lambda a: next(s for s in a.selectbox if s.key == "_po_load_entity_sel")
saved = lambda po: [r.get("entity") for r in db["db_customer_orders"] if r["po_number"] == po]


def load(a, po, cust, *files):
    UP[:] = files; a.session_state["_pending_po_no"] = po; a.session_state["_pending_po_cust"] = cust; a.run()
    btn(a, "btn_load_po_action").click(); a.run()


res = {}
a = new_app(); load(a, "PO-A", "KHACH1", xlsx("a.xlsx", [["Vendor: APOLLO HITECH VIETNAM CO., LTD"]]))
res["file_ghi_ten_cong_ty_tu_ra_APL"] = ent(a).value == "APL"
btn(a, "btn_po_sales_only").click(); a.run(); res["luu_APL"] = saved("PO-A") == ["APL"]

a = new_app(); load(a, "PO-B", "KHACH1", xlsx("b.xlsx"))
res["khong_nhan_ra_de_trong"] = ent(a).value == ""
btn(a, "btn_po_sales_only").click(); a.run()
res["chua_chon_thi_khong_luu"] = saved("PO-B") == [] and any("Pháp nhân" in str(e.value) for e in a.error)
ent(a).select("CSG").run(); btn(a, "btn_po_sales_only").click(); a.run(); res["chon_tay_CSG_luu_duoc"] = saved("PO-B") == ["CSG"]

a = new_app(); load(a, "PO-C", "NEXGA-AJAX", xlsx("c.xlsx")); res["ten_khach_NEXGA_AJAX"] = ent(a).value == "NEXGA"
a = new_app(); load(a, "PO-D", "NEXGA-AJAX", xlsx("d.xlsx", [["To: CREATIVE SOLUTION GLOBAL CO.,LTD"]]))
res["mau_thuan_de_trong_va_canh_bao"] = ent(a).value == "" and any("nhiều pháp nhân" in str(w.value) for w in a.warning)
ent(a).select("CSG").run(); a.run(); res["chon_tay_khong_bi_de"] = ent(a).value == "CSG"

a = new_app(); a.session_state["_po_edit_identity"] = ("KHACH1", "PO-CU")
a.session_state["po_main_df"] = pd.DataFrame([{"No": 1, "Item code": "X1", "Item name": "Hàng cũ", "SPECS": "", "Q'ty": 1.0, "Unit price(VND)": 1000.0}])
a.session_state["_pending_po_no"] = "PO-CU"; a.session_state["_pending_po_cust"] = "KHACH1"; a.run()
res["mo_PO_cu_hien_OLP"] = ent(a).value == "OLP"

a = new_app(); load(a, "", "KHACH1", xlsx("m.xlsx", po=["PO-M1", "PO-M2"]))
save = lambda: next(b for b in a.button if b.label == "Lưu PO mới vào doanh số")
save().click(); a.run(); res["nhieu_PO_chua_chon_bi_chan"] = saved("PO-M1") == [] and any("Pháp nhân" in str(e.value) for e in a.error)
picks = [s for s in a.selectbox if str(s.key).startswith("po_batch_entity_")]
if len(picks) == 2: picks[0].select("APL"); picks[1].select("CSG"); a.run(); save().click(); a.run()
res["nhieu_PO_moi_PO_mot_phap_nhan"] = saved("PO-M1") == ["APL"] and saved("PO-M2") == ["CSG"]
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1)); print("errors:", [str(e.value)[:300] for e in a.error], [str(e.message)[:500] for e in a.exception])
sys.exit(0 if all(res.values()) else 1)
