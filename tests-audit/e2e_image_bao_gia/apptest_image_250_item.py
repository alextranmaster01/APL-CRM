"""18/11: Image bật + 250 item → XUẤT không chậm/timeout: ảnh Kho tự gắn 250 dòng, chỉ 1 dòng log mang full_data, file có 250 ảnh,
mỗi link chỉ tải 1 lần. Chạy: TZ=ICT-7 python3 tests-audit/e2e_image_bao_gia/apptest_image_250_item.py"""
import os, sys, json, io, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase, openpyxl, httpx
from PIL import Image
supabase.create_client = fake.create_client
_b = io.BytesIO(); Image.new("RGB", (300, 200), (20, 160, 60)).save(_b, "PNG"); PNG = _b.getvalue()
class _Resp: status_code = 200; headers = {"content-type": "image/png"}; content = PNG
calls = []; _g = httpx.get
httpx.get = lambda url, *a, **k: (calls.append(url), _Resp())[1] if "drive.google.com" in str(url) else _g(url, *a, **k)
N = 250
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
db.setdefault("crm_purchases", []).extend({"id": 9000 + i, "item_code": f"TX-{i}", "item_name": f"Hàng {i}", "specs": f"S{i}",
                                           "image_path": f"https://drive.google.com/thumbnail?id=IMG{i % 100:03d}abcdefghijklmnopqrstu&sz=w1000"} for i in range(N))
saved = []; _os = openpyxl.Workbook.save
def _cap(self, f):
    _os(self, f)
    if isinstance(f, io.BytesIO): saved.append(f.getvalue())
openpyxl.Workbook.save = _cap
from streamlit.testing.v1 import AppTest
a = AppTest.from_file("streamlit_app.py", default_timeout=600)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"; a.session_state["_pending_q_no"] = "APL-TRX-251"
a.run()
a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i + 1, "Item code": f"TX-{i}", "Item name": f"Hàng {i}", "Specs": f"S{i}", "Q'ty": 1,
                                             "Buying price(VND)": 100000, "AP price(VND)": 120000, "Unit price(VND)": 150000 + i} for i in range(N)])
a.run()
r = {}
t0 = time.time(); next(t for t in a.toggle if t.key == "q_image_on").set_value(True).run(); t_on = time.time() - t0
r["gan_du_250_anh"] = a.session_state["quote_df"]["Image"].astype(str).str.startswith("http").sum() == N
t0 = time.time(); next(b for b in a.button if str(b.label).startswith("📤 XUẤT BÁO GIÁ")).click(); a.run(); t_exp = time.time() - t0
rows = [x for x in db.get("crm_quotations_log", []) if x.get("customer") == "TOREX"]
r["luu_du_250_dong"] = len(rows) == N
r["chi_1_dong_full_data"] = sum("full_data" in json.loads(x["config_data"]) for x in rows) == 1
ws = next((w for w in (openpyxl.load_workbook(io.BytesIO(d)).active for d in reversed(saved)) if any(str(c.value or "") == "Image" for rr in w.iter_rows() for c in rr)), None)
r["file_250_anh"] = ws is not None and len(ws._images) == N
r["moi_link_tai_1_lan"] = len(calls) == 100
r["khong_loi"] = not a.exception
print(f"bật Image: {t_on:.1f}s · xuất: {t_exp:.1f}s · tải ảnh: {len(calls)} lần")
r = {k: bool(v) for k, v in r.items()}; print(json.dumps(r, ensure_ascii=False, indent=1)); print("exc:", [str(e.message)[:300] for e in a.exception])
sys.exit(0 if all(r.values()) else 1)
