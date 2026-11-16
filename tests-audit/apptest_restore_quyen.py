"""Chạy: python tests-audit/apptest_restore_quyen.py — APP THẬT (Supabase giả RAM), Quản lý PO > Danh sách PO > Lưu trữ:
khôi phục PO lưu trữ chỉ Giám đốc / Admin (cùng quyền Xoá PO). Sales/Kế toán không thấy ô mật khẩu/nút, không gọi crm_restore_po."""
import os, sys
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(S); sys.path.insert(0, S); sys.path.insert(0, R); os.chdir(R)
import _ramdb as realfake, supabase
supabase.create_client = realfake.create_client
from streamlit.testing.v1 import AppTest
calls = []
class RPC(realfake.RPC):
    def execute(self):
        calls.append(self.name)
        if self.name == "crm_recovery_generation": return realfake.Res("g-test")
        if self.name == "crm_restore_po": return realfake.Res(None)
        return super().execute()
realfake.Client.rpc = lambda self, name, args=None, **k: RPC(name, args)
_orig = realfake.create_client
def _mk(*a, **k):
    c = _orig(*a, **k)
    c.db.setdefault("crm_po_archive", [])
    if not c.db["crm_po_archive"]:
        c.db["crm_po_archive"].append({"id": 1, "customer": "ACME", "po_numbers": ["PO-OLD"], "snapshot": {"db_customer_orders": []}, "restored_at": None})
    return c
supabase.create_client = realfake.create_client = _mk
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info); (None if ok else bad.append(name))
for user, allowed in [("audit_sales", False), ("audit_kt", False), ("audit_gd", True)]:
    at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
    at.query_params["s"] = f"tok-{user}"; at.session_state["main_nav"] = "Quản lý PO"
    at.run(timeout=300)
    if not at.exception and [r for r in at.radio if r.key == "po_register_mode"]:
        at.radio(key="po_register_mode").set_value("🗑 Đã xoá").run(timeout=300)
        # 16/11: tab Đã xoá không còn ô tìm riêng; 1 bảng, tick 1 PO mới hiện khôi phục
        _tim = [w.label for w in [*at.text_input, *at.selectbox, *at.multiselect] if "Tìm" in str(w.label) and w.key != "gsearch"]
        check(f"{user}: Đã xoá không có ô tìm/chọn riêng (chỉ 🔍 chung)", not _tim, _tim)
        check(f"{user}: chưa tick thì chưa hiện ô mật khẩu", not any(t.key == "po_manage_pw" for t in at.text_input))
        at.session_state["_po_del_pick"] = ("arc", 1); at.run(timeout=300)
    check(f"{user}: mở Lưu trữ không lỗi", not at.exception, [str(e.message)[:200] for e in at.exception])
    has_pw = any(t.key == "po_manage_pw" for t in at.text_input)
    has_btn = any(b.key == "po_manage_restore" for b in at.button)
    nav_ok = "Quản lý PO" in str(at.session_state["main_nav"]) if "main_nav" in at.session_state else False
    if not nav_ok: print(f"{user}: không vào được Quản lý PO (ngoài vai) -> cũng không khôi phục được"); has_pw = has_btn = False
    check(f"{user}: ô mật khẩu + nút khôi phục {'có' if allowed else 'KHÔNG có'}", has_pw == allowed and has_btn == allowed, (has_pw, has_btn))
    if allowed and has_btn:
        at.text_input(key="po_manage_pw").set_value("x"); at.button(key="po_manage_restore").click().run(timeout=300)
    check(f"{user}: crm_restore_po không bị gọi khi chưa đúng mật khẩu", "crm_restore_po" not in calls, calls[-3:])
print("KẾT QUẢ:", "PASS hết" if not bad else f"FAIL {bad}"); sys.exit(1 if bad else 0)
