"""Chạy: python tests-audit/e2e_mo_ket_qua_tim_20261128/apptest_mo_ket_qua.py — APP THẬT (Supabase giả RAM), như người dùng (anh Alex 28/11):
🔍 KLJ-MC245-00 → kết quả Báo giá (dòng IMP-KHO, không có full_data, ẩn ở danh sách) → bấm "Mở Báo giá" phải VÀO THẲNG báo giá đó,
thấy bảng item, sửa nhanh được, ⋯ Nạp lại vào bảng soạn thảo được. Kết quả PO → "Mở Quản lý PO" phải mở hồ sơ PO."""
import os, sys
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
from streamlit.testing.v1 import AppTest
c = fake.create_client(); db = c.db
IMP = {"history_id": "IMP-KHO-1793631731", "date": "2026-09-26", "quote_no": "VTN00001461", "customer": "NEXGA", "qty": 5,
       "config_data": '{"source": "import", "sheet": "KHO"}', "supplier_name": None}
db["crm_quotations_log"] = [dict(IMP, item_code=n, item_name=n, specs=s, unit_price=p, total_price_vnd=5 * p) for n, s, p in (
    ("LEVER F 1216/ KLJ-MC245-00 / Thanh gạt F (MC245)", "LEVER F (MC245)", 120000),
    ("SPRING,CLAMP/ KHJ-MC18A-00 / Lò xo MC18A", "SPRING MC18A", 560000),
    ("HANDLE W/ KLJ-MC281-01 / Tay cầm", "HANDLE W", 720000))]
db["db_customer_orders"] = [{"id": 1, "customer": "NEXGA", "po_number": "TEST-GS-PO1", "order_date": "20/11/2026", "item_code": "KLJ-MC245-00",
                             "item_name": "LEVER F", "qty": 5, "unit_price": 120000, "total_price": 600000}]
db["crm_purchases"] = [{"id": 1, "item_code": "KLJ-MC245-00", "item_name": "LEVER F", "supplier_name": "AP TC", "buying_price_rmb": 15, "exchange_rate": 3600, "qty": 5, "buying_price_vnd": 54000, "total_buying_price_rmb": 75, "total_buying_price_vnd": 270000, "created_at": "2026-11-10T04:06:38"}]
db["crm_tracking"] = [{"id": 1, "po_no": "TEST-GS-PO1", "customer": "NEXGA", "partner": "NEXGA", "order_type": "KH", "status": "Đang đặt hàng", "item_code": "KLJ-MC245-00"}]
import json as _j
def _draft(key, owner, qno):
    rows = [{"No": "1", "Item code": "KLJ-MC245-00", "Item name": "LEVER F 1216", "Specs": "LEVER F (MC245)", "Q'ty": 2, "Unit price(VND)": 150000},
            {"No": "2", "Item code": "KHJ-MC18A-00", "Item name": "SPRING,CLAMP", "Specs": "SPRING MC18A", "Q'ty": 1, "Unit price(VND)": 560000}]
    return {"id": len(db.get("crm_quote_drafts", [])) + 1, "draft_key": key, "customer": "AJAX", "quote_no": qno, "quote_mode": "📦 BÁO GIÁ MỚI",
            "updated_at": "2026-11-28 07:50:00", "data": _j.dumps({"rows": rows, "customer": "AJAX", "quote_no": qno, "mode": "📦 BÁO GIÁ MỚI",
            "owner": owner, "inputs": {"input_end": "0"}, "params": {"end": 0.0}}, ensure_ascii=False)}
db["crm_customers"] = [{"id": 1, "short_name": "AJAX", "cust_code": "AJX"}, {"id": 2, "short_name": "NEXGA", "cust_code": "NXG"}]
db["crm_quote_drafts"] = [_draft("266db5999eca", "audit_gd", "AJAX-SPARE PART-20260910"), _draft("aaaa11112222", "nguoi_khac", "AJAX-KHAC-20260911")]
_rpc = fake.RPC.execute
def rpc(self):
    if self.name == "crm_recovery_generation": return fake.Res("ram-0")
    if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
    return _rpc(self)
fake.RPC.execute = rpc
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
def open_record(at, hit):
    """Bấm nút trong popup: st.dialog là fragment, trình duyệt chạy lại riêng popup (vẫn có _gs_record);
    AppTest luôn chạy cả script nên phải đặt lại _gs_record để popup được vẽ và nút trả True (như trình duyệt). Trình duyệt thật: robot.js."""
    btn = next(b for b in at.button if b.key == "gs_record_open")
    at.session_state["_gs_record"] = hit
    btn.click().run(timeout=300)
    return at
def new(page="Việc hôm nay"):
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = page
    return at.run(timeout=300)
err = lambda at: [str(e.message)[:300] for e in at.exception]
md = lambda at: "\n".join(m.value for m in at.markdown)
if os.environ.get("DBG"): at = new(); print(err(at)); print(md(at)[:800]); print([b.key for b in at.button][:30]); sys.exit()
from erp_global_search import search
hits = search("KLJ-MC245-00", lambda t: db.get(t, []), {"Báo giá", "Quản lý PO", "Kho hàng", "Tracking"})
print("Nhóm kết quả:", list(hits))
qh = hits["Báo giá"][0]
at = new(); at.session_state["_gs_record"] = qh; at.run(timeout=300)
b = next((b for b in at.button if b.key == "gs_record_open"), None)
check("Popup có nút Mở Báo giá", b is not None and b.label == "Mở Báo giá", [x.key for x in at.button][:20])
open_record(at, qh)
check("Không lỗi", not at.exception, err(at))
check("Vào đúng trang Báo giá", at.session_state["main_nav"] == "Báo giá")
check("Mở thẳng chi tiết VTN00001461 (không phải 'Không tìm thấy')", "#### VTN00001461" in md(at) and not any("Không tìm thấy báo giá" in c.value for c in at.caption), md(at)[:400])
ed = next((d for d in at.get("arrow_data_editor") if "Item name" in getattr(d, "value", {}).columns), None) if hasattr(at, "get") else None
keys = [b.key for b in at.button]
check("Có ✏️ Sửa nhanh + 📋 Nhân bản", "qh_quick_edit" in keys and "btn_clone_old_quote" in keys, keys)
check("Có ↻ Nạp lại vào bảng soạn thảo", "btn_load_old_quote" in keys, keys)
next(b for b in at.button if b.key == "qh_quick_edit").click().run(timeout=300)
check("Sửa nhanh mở không lỗi", not at.exception and "8 khoản chi phí" in md(at), err(at))
next(b for b in at.button if b.key == "btn_load_old_quote").click().run(timeout=300)
qdf = at.session_state["quote_df"] if "quote_df" in at.session_state else None
check("Nạp lại: bảng soạn thảo có 3 item, giá đúng", not at.exception and qdf is not None and len(qdf) == 3
      and list(qdf["Unit price(VND)"].astype(float))[:1] == [120000.0], (err(at), None if qdf is None else qdf.head()))
check("Nạp lại giữ số BG + khách", at.session_state["q_no"] == "VTN00001461" and at.session_state["q_cust"] == "NEXGA",
      (at.session_state["q_no"] if "q_no" in at.session_state else None))
# PO
ph = hits.get("PO khách", [None])[0]
if ph:
    at = new(); at.session_state["_gs_record"] = ph; at.run(timeout=300)
    open_record(at, ph)
    check("Mở Quản lý PO → hồ sơ đúng PO", not at.exception and at.session_state["main_nav"] == "Quản lý PO" and "TEST-GS-PO1" in md(at), (err(at), md(at)[:300]))
else: check("Có kết quả PO khách", False, list(hits))
# Kho hàng / Tracking: mở tab đích, dòng tìm thấy phải hiện ngay
for grp, page in (("Kho hàng", "Kho hàng"), ("Tracking", "Tracking")):
    h = (hits.get(grp) or [None])[0]
    if not h: check(f"Có kết quả {grp}", False, list(hits)); continue
    at = new(); at.session_state["_gs_record"] = h; at.run(timeout=300)
    open_record(at, h)
    seen = any("KLJ-MC245-00" in d.value.to_string() or "TEST-GS-PO1" in d.value.to_string() for d in at.dataframe) or "TEST-GS-PO1" in md(at)
    check(f"Mở {page} → thấy đúng dòng", not at.exception and at.session_state["main_nav"] == page and seen, (err(at), at.session_state["main_nav"], [m.value[:120] for m in at.markdown if not m.value.startswith("<")][:15], [b.label for b in at.button][-25:]))
# Nháp báo giá (anh Alex 28/11): popup gọn, chữ dễ hiểu, không lộ draft_key, nút Mở nháp vào thẳng bảng soạn
drafts = hits.get("Báo giá đang soạn", [])
check("Có kết quả nháp báo giá", len(drafts) == 2, list(hits))
mine = next(h for h in drafts if h["row"].get("draft_key") == "266db5999eca")
at = new("Kho hàng"); at.session_state["_gs_record"] = mine; at.run(timeout=300)
t = md(at)
check("Popup nháp: thấy Số báo giá, Khách, Số item, Người soạn", all(x in t for x in ("Số báo giá", "AJAX-SPARE PART-20260910", "Khách", "Số item", "Người soạn")), t[-600:])
check("Popup nháp: không lộ trường kỹ thuật", "draft_key" not in t and "266db5999eca" not in t and not any("draft_key" in d.value.to_string() for d in at.dataframe))
check("Popup nháp: ghi rõ là nháp", any("nháp" in c.value.lower() for c in at.caption))
b = next((b for b in at.button if b.key == "gs_record_open"), None)
check("Có nút Mở nháp báo giá", b is not None and b.label == "Mở nháp báo giá", [x.label for x in at.button if x.key == "gs_record_open"])
if b:
    open_record(at, mine); at.run(timeout=300)
    qdf = at.session_state["quote_df"] if "quote_df" in at.session_state else None
    check("Bấm → mở nháp trong bảng soạn đúng số BG + 2 item", not at.exception and at.session_state["main_nav"] == "Báo giá"
          and "q_no" in at.session_state and at.session_state["q_no"] == "AJAX-SPARE PART-20260910" and qdf is not None and len(qdf) == 2,
          (err(at), at.session_state["q_no"] if "q_no" in at.session_state else None))
other = next(h for h in drafts if h["row"].get("draft_key") == "aaaa11112222")
at = new("Kho hàng"); at.session_state["_gs_record"] = other; at.run(timeout=300)
check("Nháp của người khác: không có nút mở, có ghi chú", not any(b.key == "gs_record_open" for b in at.button) and any("nguoi_khac" in c.value for c in at.caption))
# Mọi loại kết quả: popup không lộ id/history_id, có nút Mở
for grp, hs in hits.items():
    h = hs[0]; at = new("Kho hàng"); at.session_state["_gs_record"] = h; at.run(timeout=300)
    t = md(at)
    check(f"Popup {grp}/{h.get('table')}: gọn, không lộ history_id/config_data, có nút", not at.exception and "history_id" not in t and "config_data" not in t
          and any(b.key == "gs_record_open" for b in at.button), (err(at), t[-300:]))
print("\nKẾT QUẢ:", "ĐẠT HẾT" if not bad else f"{len(bad)} LỖI: {bad}")
