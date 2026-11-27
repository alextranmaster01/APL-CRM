"""20/11 anh Alex: khách repeat order 2 item của báo giá 10 item làm vài tháng trước -> Tải PO phải tự khớp TỪNG item
với báo giá gần nhất của khách đó (giá mua, NCC, chi phí); BG cũ (import, không có giá mua) -> lấy giá mua từ Kho.
DB giả trong RAM, bấm nút thật. Chạy: TZ=ICT-7 python3 tests-audit/e2e_matching_po_bg_cu/apptest_matching_po_bg_cu.py"""
import os, sys, json, io
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]; os.chdir(R)
import pandas as pd, _ramdb as fake, supabase
supabase.create_client = fake.create_client
db = fake.create_client().db
db.setdefault("crm_customers", []).append({"id": 601, "short_name": "REPEATCO", "cust_code": "RPT", "eng_name": "REPEAT CO"})
from streamlit.testing.v1 import AppTest
from streamlit.delta_generator import DeltaGenerator
UP = []   # file PO đang "upload" (AppTest không hỗ trợ file_uploader)
_orig_up = DeltaGenerator.file_uploader
DeltaGenerator.file_uploader = lambda self, label, *a, **k: list(UP) if str(label).startswith("Upload PO") else _orig_up(self, label, *a, **k)
res = {}
a = AppTest.from_file("streamlit_app.py", default_timeout=300)
a.secrets["supabase"] = {"url": "http://fake", "key": "fake"}; a.secrets["google_oauth"] = {"client_id": "x", "client_secret": "x", "refresh_token": "x"}
a.query_params["s"] = "tok-audit_gd"; a.session_state["_pending_nav"] = "Báo giá"; a.session_state["q_cust"] = "REPEATCO"
btn = lambda lb: next(b for b in a.button if str(b.label).startswith(lb) or b.key == lb)
hist = lambda qn: [r for r in db.get("crm_quotations_log", []) if r.get("quote_no") == qn]

def save_quote(qn, rows):
    a.session_state["quote_view_mode"] = "editor"   # 25/11 Báo giá có màn chọn (hub) -> vào thẳng màn soạn
    a.session_state["_pending_q_no"] = qn; a.run()
    a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i + 1, "Item code": c, "Item name": n, "Specs": "S" + c, "Q'ty": 10,
        "Buying price(VND)": b, "Unit price(VND)": u, "Total price(VND)": u * 10, "Supplier": s} for i, (c, n, b, u, s) in enumerate(rows)])
    a.run(); btn("💾 LƯU LỊCH SỬ").click(); a.run()

# 1) Báo giá 10 item (tháng 7) -> 2) báo giá mới chỉ TX-2 giá khác (tháng 9)
save_quote("BG-RPT-JUL", [(f"TX-{i}", f"Van khí {i}", 100000 * i, 150000 * i, f"NCC {i}") for i in range(1, 11)])
for r in hist("BG-RPT-JUL"): r["date"] = "2026-07-15"
save_quote("BG-RPT-SEP", [("TX-2", "Van khí 2 loại mới", 210000, 320000, "NCC MOI")])
for r in hist("BG-RPT-SEP"): r["date"] = "2026-09-10"
res["0_bg_10_item"] = len(hist("BG-RPT-JUL")) == 10 and len(hist("BG-RPT-SEP")) == 1
# 27/11 anh Alex: lưu xong Ở LẠI màn soạn, thấy ngay nút XUẤT Excel (không nhảy sang Lịch sử)
res["0_luu_xong_o_lai_xuat_excel"] = a.session_state["quote_view_mode"] == "editor" and any(str(b.label).startswith("📤 XUẤT BÁO GIÁ") for b in a.button)
# 3) Lịch sử import cũ (GIÁ CŨ, không có giá mua, cùng 1 lô import nhiều năm) + Kho có giá mua
for i, d in enumerate(("2024-03-01", "2025-05-01")):
    db["crm_quotations_log"].append({"id": 90000 + i, "history_id": "IMP-KHO-1", "date": d, "quote_no": "GIÁ CŨ", "customer": "REPEATCO",
        "item_code": "OLD-1", "item_name": "Xi lanh cũ", "specs": "CY-20", "qty": 2, "unit_price": 500000 + i * 10000,
        "total_price_vnd": (500000 + i * 10000) * 2, "config_data": json.dumps({"source": "import", "sheet": "KHO"})})
db.setdefault("crm_purchases", []).append({"id": 99001, "item_code": "", "item_name": "Xi lanh cũ", "specs": "CY-20", "buying_price_rmb": 50,
    "exchange_rate": 3600, "buying_price_vnd": 180000, "supplier_name": "NCC KHO", "po_date": "2025-05-01", "created_at": "2025-05-01T00:00:00"})

def load_po(po_no, lines):
    buf = io.BytesIO(); pd.DataFrame(lines, columns=["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price"]).to_excel(buf, index=False)
    buf.seek(0); buf.name = po_no + ".xlsx"; UP[:] = [buf]
    a.session_state["_pending_nav"] = "Quản lý PO"; a.run()
    a.session_state["_pending_po_no"] = po_no; a.session_state["_pending_po_cust"] = "REPEATCO"; a.run()
    btn("btn_load_po_action").click(); a.run()
    df = a.session_state["po_main_df"]
    return {safe(r["Item code"]): r for r in df.to_dict("records")}
safe = lambda v: "" if v is None else str(v)

# PO repeat 2 item: TX-2 (có BG mới hơn), TX-7 (chỉ có trong BG 10 item)
po = load_po("PO-RPT-1", [[1, "TX-2", "Van khí 2", "STX-2", 3, 320000], [2, "TX-7", "Van khí 7", "STX-7", 5, 1050000]])
t2, t7 = po.get("TX-2", {}), po.get("TX-7", {})
res["1_po_2_dong"] = len(po) == 2
res["1_tx7_khop_bg_10_item"] = t7.get("Báo giá nguồn") == "BG-RPT-JUL" and round(t7.get("Buying price(VND)", 0)) == 700000 and t7.get("Supplier") == "NCC 7"
res["1_tx2_lay_bg_gan_nhat"] = t2.get("Báo giá nguồn") == "BG-RPT-SEP" and round(t2.get("Buying price(VND)", 0)) == 210000 and t2.get("Supplier") == "NCC MOI"
res["1_canh_bao_khop"] = all("Khớp báo giá" in safe(r.get("Cảnh báo")) for r in (t2, t7))
res["1_co_cau_hinh_chi_phi"] = all(safe(r.get("_hidden_cfg")) for r in (t2, t7))
# PO item chỉ có trong lịch sử import (không giá mua) -> giá mua + NCC từ Kho, không báo "trùng"
po2 = load_po("PO-RPT-2", [[1, "OLD-1", "Xi lanh cũ", "CY-20", 1, 530000]])
o1 = po2.get("OLD-1", {})
res["2_old_khop_lich_su"] = o1.get("Báo giá nguồn") == "GIÁ CŨ" and "trùng" not in safe(o1.get("Cảnh báo"))
res["2_old_gia_mua_tu_kho"] = round(o1.get("Buying price(VND)", 0)) == 180000 and o1.get("Supplier") == "NCC KHO" and "lấy từ Kho" in safe(o1.get("Cảnh báo"))
# 20/11 (2) Lịch sử PO: item chưa báo giá, không có trong Kho, chỉ có trên PO NCC đã đặt -> lấy giá mua + NCC từ PO NCC.
# Kho có 2 giá: dòng import cũ (po_date chữ 'PO HY 04-Jan-2025') và giá mới lưu từ báo giá (po_date trống) -> phải lấy giá mới.
db.setdefault("db_supplier_orders", []).append({"id": 77001, "po_number": "NCCX-PO-OLD-1", "supplier": "NCC PO CU", "order_date": "15/08/2026",
    "item_code": "PONCC-9", "item_name": "Đầu hút 9", "specs": "N9", "qty": 4, "buying_price_rmb": 0, "exchange_rate": 0, "buying_price_vnd": 345000,
    "customer_po": "PO-RPT-OLD", "customer": "REPEATCO", "created_at": "2026-08-15T00:00:00"})
db["crm_purchases"] += [
    {"id": 99002, "item_code": "", "item_name": "Lọc khí 5", "specs": "F5", "buying_price_rmb": 25, "exchange_rate": 4000, "buying_price_vnd": 100000,
     "supplier_name": "NCC CU", "po_date": "PO HY 04-Jan-2025", "created_at": "2026-11-18T10:08:02"},
    {"id": 99003, "item_code": "", "item_name": "Lọc khí 5", "specs": "F5", "buying_price_rmb": 30, "exchange_rate": 4000, "buying_price_vnd": 120000,
     "supplier_name": "NCC MOI KHO", "po_date": None, "created_at": "2026-11-17T14:16:50"}]
po3 = load_po("PO-RPT-3", [[1, "PONCC-9", "Đầu hút 9", "N9", 2, 600000], [2, "", "Lọc khí 5", "F5", 1, 250000]])
p9, l5 = po3.get("PONCC-9", {}), po3.get("", {})
res["3_lich_su_po_ncc"] = round(p9.get("Buying price(VND)", 0)) == 345000 and p9.get("Supplier") == "NCC PO CU" and "PO NCC" in safe(p9.get("Cảnh báo"))
# 25/11 (ed8d20d, chốt chặn giá vốn): Kho có NHIỀU giá khác nhau -> không tự lấy, bắt xác nhận; giá mới nhất (NCC MOI KHO) đứng đầu danh sách
_w5 = safe(l5.get("Cảnh báo"))
res["3_kho_lay_gia_moi_nhat"] = "Có nhiều giá vốn" in _w5 and _w5.index("NCC MOI KHO") < _w5.index("NCC CU")
# 20/11 (3) ca thật anh Alex: BG ghi mã "213510\n (Vòi phun 3510)" / specs "Nozzle 2.0/4.5"; PO khách ghi mã 213510 + "Nozzle 2.0/4.5".
# "3510" là tên tắt của chính P/N -> không được coi là kích thước khác.
db["crm_quotations_log"].append({"id": 90100, "history_id": "RPT_NOZ", "date": "2026-11-01", "quote_no": "BG-RPT-NOZ", "customer": "REPEATCO",
    "item_code": "213510\n (Vòi phun 3510)", "item_name": "213510\n (Vòi phun 3510)", "specs": "Nozzle 2.0/4.5", "qty": 2, "unit_price": 3500000,
    "total_price_vnd": 7000000, "buying_price_rmb": 330, "exchange_rate": 4000, "buying_price_vnd": 1320000, "supplier_name": "01 AP TC SOURCE", "config_data": "{}"})
po4 = load_po("PO-RPT-4", [[1, "213510", "Nozzle 2.0/4.5", "", 3, 3500000]])
nz = po4.get("213510", {})
res["4_noz_khop_bg"] = nz.get("Báo giá nguồn") == "BG-RPT-NOZ" and round(nz.get("Buying price(VND)", 0)) == 1320000 and nz.get("Supplier") == "01 AP TC SOURCE"
res["khong_loi"] = not a.exception
print(json.dumps(res, ensure_ascii=False, indent=1))
print("canh_bao:", [safe(r.get("Cảnh báo")) for r in (t2, t7, o1, p9, l5, nz)])
print("exc:", [str(e.message)[:300] for e in a.exception], [str(e.value)[:200] for e in a.error])
sys.exit(0 if all(res.values()) else 1)
