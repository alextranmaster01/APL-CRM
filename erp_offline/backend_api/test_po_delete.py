"""Tự kiểm tra luồng tab Quản lý PO mới: Lưu PO nháp (nút 💾 Lưu PO gốc) -> Danh sách (po_register_groups) -> Hồ sơ (4 sub-tab)
-> 🗑️ Xóa PO (po_delete_btn -> quick_delete gốc -> RPC crm_recover_data). Chỉ dùng bản ghi TEST-WEBGRID-*.
Mật khẩu: test không biết mật khẩu người dùng -> kiểm 1 lần với mật khẩu SAI (phải bị chặn), rồi TẠM coi verify_password = đúng
(chỉ trong tiến trình test) để chạy đúng phần xoá gốc với tài khoản Giám đốc (RPC tự kiểm vai trò trong crm_users).
Telegram / Drive / kho chứng từ tạm tắt như test_po_save.py. Chạy: E:\\LOCAL SERVER\\venv\\Scripts\\python.exe test_po_delete.py <user Giám đốc>"""
import json, logging, sys
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.WARNING)
from pathlib import Path
from streamlit import config
config.set_option("secrets.files", [str(Path(__file__).resolve().parent.parent / "frontend" / ".streamlit" / "secrets.toml")])
import legacy_po, legacy_po_register as R
import test_po_save as T

ACTOR = sys.argv[1] if len(sys.argv) > 1 else "alex"
PO, CUS = T.PO, T.CUS
ns = legacy_po.ensure(); R.ensure()
for n in ("upload_to_drive_structured", "upload_to_drive_simple"): ns[n] = lambda *a, **k: ("", "")
ns["store_supplier_po_file"] = lambda *a, **k: ""
ns["tg_event"] = lambda *a, **k: None
ns["doc_link_po"] = lambda *a, **k: (True, "")

assert not T.snapshot()["db_customer_orders"], "đã có bản test cũ – chạy: test_po_save.py cleanup"
import urllib.request
calc = lambda rows: json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8010/api/po/calculate",
                     json.dumps({"rows": rows}).encode(), {"Content-Type": "application/json"}), timeout=120).read())["rows"]
rows = calc([{"No": 1, "Item code": "TEST-ITEM-PO", "Item name": "Hang test PO", "SPECS": "xoa sau test", "Q'ty": 2,
              "Buying price(RMB)": 10, "Exchange rate": 3600, "Buying price(VND)": 36000, "AP price(VND)": 50000, "Unit price(VND)": 60000,
              "Supplier": T.SUP, "Leadtime": "2-4WKS", "Logo": "Không logo", "Khai báo": "DHL", "Loại hàng": "Spare part",
              **{c: 0 for c in ("End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)")}}])
ok = False
try:
    r = legacy_po.save({"mode": "full", "user": ACTOR, "customer": CUS, "po_no": PO, "po_date": "29/11/2026", "rows": rows})
    print("1) 💾 LƯU PO:", r.get("ok"), r.get("message") or r.get("error"))
    ns["_bump"]("db_customer_orders"); ns["_bump"]("crm_shared_history"); ns["_bump"]("db_supplier_orders")
    reg = R.register()["rows"]
    me = next((x for x in reg if x["number"] == PO), None)
    print("2) DANH SÁCH:", len(reg), "PO · PO test:", me and {k: me[k] for k in ("customer_full", "items", "stage", "status", "value", "profit")})
    d = R.detail(CUS, PO)
    print("3) HỒ SƠ: items", len(d["items"]), "· chi phí", d["cost"]["has_cost"], "· PO NCC", len(d["ship"]["ncc"]), "· lịch sử", len(d["history"]))
    bad = R.delete(CUS, PO, ACTOR, "mat-khau-sai-" + "x" * 8)
    print("4) XOÁ với mật khẩu SAI:", bad)
    assert not bad["ok"] and T.snapshot()["db_customer_orders"], "mật khẩu sai mà vẫn xoá!"
    real_verify = ns["verify_password"]; ns["verify_password"] = lambda pw: True
    try: good = R.delete(CUS, PO, ACTOR, "(test)")
    finally: ns["verify_password"] = real_verify
    print("5) XOÁ (po_delete_btn gốc):", good)
    left = {t: len(v) for t, v in T.snapshot().items() if isinstance(v, list)}
    print("   DB còn lại:", left)
    ok = good.get("ok") and not any(left.values())
finally:
    if not ok:
        print("DỌN bản ghi test còn sót:", T.cleanup(), "dòng")
print("KẾT QUẢ:", "✅ ĐẠT" if ok else "❌ CHƯA ĐẠT")
