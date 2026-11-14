"""Server giả cho e2e "hiển thị đủ chữ ở zoom 100%": dữ liệu như e2e_tu_an_sau_xong_viec/serve.py, rpc chưa giả lập trả [] để mọi tab mở được.
Chạy: cp .streamlit/secrets.toml giả; TZ=ICT-7 streamlit run tests-audit/e2e_hien_thi_du/serve.py --server.port 8598 --server.headless true"""
import os, sys, runpy
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [R, R + "/tests-audit"]
if not os.environ.get("APP"):
    os.environ["APP"] = H + "/_app__shim.py"
runpy.run_path(R + "/tests-audit/e2e_tu_an_sau_xong_viec/serve.py", run_name="__main__")
