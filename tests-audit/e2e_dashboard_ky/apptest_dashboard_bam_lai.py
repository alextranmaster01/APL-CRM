"""Chạy: python tests-audit/e2e_dashboard_ky/apptest_dashboard_bam_lai.py — Dashboard (DB giả RAM): mở, bấm lại 2 lần, đổi Kỳ
(st.segmented_control chọn 1, key pt_kind) không lỗi 'content: "T" is not in list' (lỗi của AppTest, vá trong _ramdb)."""
import os, sys
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.dirname(S); sys.path[:0] = [S, R]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
class RPC(fake.RPC):
    def execute(self): return fake.Res("g") if self.name == "crm_recovery_generation" else fake.Res([])
fake.Client.rpc = lambda self, n, a=None, **k: RPC(n, a)
from streamlit.testing.v1 import AppTest
at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=600)
at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = "Dashboard"
bad = []
def check(name):
    exc = [str(e.message)[:200] for e in at.exception]; print(("PASS " if not exc else "FAIL ") + name, exc); bad.extend(exc)
at.run(timeout=600); check("mở Dashboard")
at.run(timeout=600); check("bấm lại lần 1")
at.run(timeout=600); check("bấm lại lần 2")
bg = next(w for w in at.get("button_group") if w.key == "pt_kind")
for k in ("Năm nay", "Tháng trước"):
    bg.set_value(k).run(timeout=600); check(f"đổi Kỳ = {k}")
    ok = at.session_state["pt_kind"] == k; print(("PASS " if ok else "FAIL ") + f"pt_kind = {k}"); bad += [] if ok else [k]
print("KẾT QUẢ:", "PASS hết" if not bad else f"FAIL {bad}"); sys.exit(1 if bad else 0)
