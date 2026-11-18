"""18/11 anh Alex: Báo giá – nút gạt Image (như Remark, mặc định TẮT). Như người dùng: bật Image → ảnh tự lấy từ Kho theo item,
cột Image hiện trên bảng; XUẤT BÁO GIÁ → file có cột Image + ảnh; Lịch sử lưu link ảnh + params.image; tắt → cột ẩn, file không có ảnh.
DB giả trong RAM, Drive/httpx giả. Chạy: TZ=ICT-7 python3 tests-audit/e2e_image_bao_gia/apptest_image.py"""
import os, sys, json, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase, openpyxl, httpx
from PIL import Image
supabase.create_client = fake.create_client
_b = io.BytesIO(); Image.new("RGB", (300, 200), (200, 30, 30)).save(_b, "PNG"); PNG = _b.getvalue()
class _Resp: status_code = 200; headers = {"content-type": "image/png"}; content = PNG
_orig_get = httpx.get; calls = []
httpx.get = lambda url, *a, **k: (calls.append(url), _Resp())[1] if "drive.google.com" in str(url) else _orig_get(url, *a, **k)
LINK = "https://drive.google.com/thumbnail?id=IMGKHO1234567890abcdefXYZ&sz=w1000"
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 501, "short_name": "TOREX", "cust_code": "TRX", "eng_name": "TOREX CO"})
db.setdefault("crm_purchases", []).append({"id": 9001, "item_code": "TX-1", "item_name": "Cảm biến", "specs": "S1", "image_path": LINK})
saved = []
_os = openpyxl.Workbook.save
def _cap(self, f):
    _os(self, f)
    if isinstance(f, io.BytesIO): saved.append(f.getvalue())
openpyxl.Workbook.save = _cap
from streamlit.testing.v1 import AppTest
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "TOREX"; a.session_state["_pending_q_no"] = "APL-TRX-077"
a.run()
a.session_state["quote_df"] = pd.DataFrame([
    {"Select": False, "No": 1, "Item code": "TX-1", "Item name": "Cảm biến", "Specs": "S1", "Q'ty": 2, "Buying price(VND)": 100000, "AP price(VND)": 120000, "Unit price(VND)": 150000},
    {"Select": False, "No": 2, "Item code": "TX-2", "Item name": "Rơ le", "Specs": "S2", "Q'ty": 1, "Buying price(VND)": 50000, "AP price(VND)": 60000, "Unit price(VND)": 80000}])
a.run()
def cols():
    return [list(e.proto.column_order) for e in a.get("arrow_data_frame") if "Item code" in list(e.proto.column_order)]
tg = lambda k: next(t for t in a.toggle if t.key == k)
r = {}
r["mac_dinh_tat"] = tg("q_image_on").value is False and not any("Image" in c for c in cols())
tg("q_image_on").set_value(True).run()
q = a.session_state["quote_df"]
r["bat_lay_anh_kho"] = q.loc[0, "Image"] == LINK and not str(q.loc[1, "Image"] or "")
c = cols()[0] if cols() else []
r["bat_co_cot_sau_specs"] = "Image" in c and c.index("Image") == c.index("Specs") + 1
a.run(); r["khong_lay_lai_moi_lan"] = a.session_state["quote_df"].loc[0, "Image"] == LINK
next(b for b in a.button if str(b.label).startswith("📤 XUẤT BÁO GIÁ")).click(); a.run()
rows = [x for x in db.get("crm_quotations_log", []) if x.get("customer") == "TOREX"]
cfg = next((json.loads(x["config_data"]) for x in rows if "full_data" in str(x.get("config_data"))), {})
r["lich_su_luu_anh"] = cfg.get("params", {}).get("image") is True and cfg["full_data"][0].get("Image") == LINK
ws = None
for d in reversed(saved):
    w = openpyxl.load_workbook(io.BytesIO(d)).active
    if any(str(c.value or "") == "Image" for rr in w.iter_rows() for c in rr): ws = w; break
r["file_co_cot_image"] = ws is not None
r["file_co_1_anh"] = ws is not None and len(ws._images) == 1
tg("q_image_on").set_value(False).run()
r["tat_an_cot"] = not any("Image" in c for c in cols())
r["tat_giu_link"] = a.session_state["quote_df"].loc[0, "Image"] == LINK
r["khong_loi"] = not a.exception
r = {k: bool(v) for k, v in r.items()}; print(json.dumps(r, ensure_ascii=False, indent=1)); print("exc:", [str(e.message)[:400] for e in a.exception], "err:", [str(e.value)[:200] for e in a.error])
sys.exit(0 if all(r.values()) else 1)
