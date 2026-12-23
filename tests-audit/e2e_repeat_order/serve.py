"""Server giả (DB trong RAM) để xem Repeat order bằng trình duyệt: TZ=ICT-7 streamlit run tests-audit/e2e_repeat_order/serve.py ; mở /?s=tok-audit_gd"""
import os, sys, runpy
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R, R + "/tests-audit"]; os.chdir(R)
import _ramdb as fake, supabase, seed as SD
supabase.create_client = fake.create_client
c = fake.create_client()
if not getattr(c, "_seeded", False): c._seeded = True; SD.seed(c.db)
runpy.run_path(R + "/streamlit_app.py", run_name="__main__")
