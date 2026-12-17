"""Thử Trúng / Trượt / Bỏ trạng thái / Xoá báo giá (legacy_quote_history) trên báo giá TEST-WEBGRID-KQ rồi xoá sạch.
Chạy trong tiến trình (không cần server): E:\\LOCAL SERVER\\venv\\Scripts\\python.exe test_quote_outcome.py
Chỉ trong test: vai trò = Giám đốc, mật khẩu 'test-pw' được chấp nhận (không đụng tài khoản thật)."""
import json, logging, sys
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.WARNING)
import main, legacy_status, legacy_quote_history as H
main._startup()
legacy_status.user_role = lambda ns, user: "Giám đốc"
ns = H.ensure()
ns["verify_password"] = lambda pw: pw == "test-pw"
QNO, CUS, U = "TEST-WEBGRID-KQ", "4P", "webgrid-test"
B = dict(user=U, customer=CUS, quote_no=QNO)

def cleanup():
    sb = ns["supabase"]
    a = sb.table("crm_quotations_log").delete().eq("quote_no", QNO).eq("customer", CUS).execute().data or []
    b = sb.table("crm_quote_outcomes").delete().eq("quote_no", QNO).execute().data or []
    return len(a), len(b)

if len(sys.argv) > 1 and sys.argv[1] == "cleanup": print("cleanup", cleanup()); sys.exit()
params = {"end": 5, "buy": 3, "pay": 30, "mgmt": 2, "tax": 5, "vat": 10, "trans": 0, "rate": 0, "cit": 20, "round_step": 0, "hqm": 5, "vatr": 0}
rows = [{"No": i + 1, "Item code": f"TEST-ITEM-{i+1}", "Item name": "Hang test KQ", "Specs": "xoa sau test", "Q'ty": 2,
         "AP price(VND)": 100000, "Unit price(VND)": 130000, "Loại hàng": "Spare part", "ĐVT": "EA"} for i in range(2)]
try:
    calc = main.quote_calculate({"rows": rows, "params": params})
    print("LƯU:", main.quote_save({"user": U, "customer": CUS, "quote_no": QNO, "quote_type": "new", "entity": "APL", "params": params,
                                  "nondeduct": ["GAP", "End user", "Buyer"], "rows": calc["rows"], "skip_drive": True}).get("status"))
    o = H.outcomes(B); print("BAN ĐẦU:", [x["label"] for x in o["items"]], "xoá được:", o["can_delete"])
    print("TRƯỢT:", H.outcome(dict(B, action="lost", lines=[0], reason="Giá cao", note="test")))
    print("  ->", [x["label"] for x in H.outcomes(B)["items"]])
    try: H.outcome(dict(B, action="reset", lines=[0], password="sai")); print("!! reset sai mật khẩu vẫn chạy")
    except ValueError as e: print("RESET sai mật khẩu bị chặn:", e)
    print("RESET:", H.outcome(dict(B, action="reset", lines=[0], password="test-pw")))
    print("TRÚNG:", H.outcome(dict(B, action="won", lines=[1], po_no="TEST-WEBGRID-PO", qty={"1": 1})))
    o = H.outcomes(B); print("  ->", [x["label"] for x in o["items"]], "xoá được:", o["can_delete"], o["delete_msg"])
    try: H.delete(dict(B, password="test-pw")); print("!! xoá khi đã TRÚNG vẫn chạy")
    except ValueError as e: print("XOÁ bị khoá đúng:", e)
    H.outcome(dict(B, action="reset", lines=[1], password="test-pw"))
    try: H.delete(dict(B, password="sai")); print("!! xoá sai mật khẩu vẫn chạy")
    except ValueError as e: print("XOÁ sai mật khẩu bị chặn:", e)
    print("XOÁ:", H.delete(dict(B, user="alex", password="test-pw")))   # RPC kiểm vai trò thật của actor
    left = ns["fetch_all_rows"]("crm_quotations_log")
    print("Còn dòng BG test:", sum(1 for r in left if r.get("quote_no") == QNO))
finally:
    print("DỌN:", cleanup())
