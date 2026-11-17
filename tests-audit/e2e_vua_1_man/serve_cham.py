"""Server e2e chạy chậm 3s/lần (để chụp biểu tượng Running/Stop của Streamlit). Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_vua_1_man/serve_cham.py --server.port 8598 --server.headless true --client.toolbarMode viewer"""
import os, time, runpy
time.sleep(float(os.environ.get("CHAM", 3)))
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "e2e_hien_thi_du", "serve.py"), run_name="__main__")
