# Thay thế phần Streamlit / Supabase cho code Matching tự sinh (_qm.py): session_state là dict; bảng đọc thẳng Supabase REST (cùng biến môi trường web) hoặc DATA khi test.
import json, os, urllib.request
import numpy as np, pandas as pd
class _St:
    session_state = {}
st = _St()
DATA = {}
def fetch_all_rows(table, page_size=1000):
    if table not in DATA:
        url, key = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_SECRET_KEY") or ""
        rows = []
        if url and key:
            for start in range(0, 200000, page_size):
                rq = urllib.request.Request(f"{url}/rest/v1/{table}?select=*", headers={"apikey": key, "Authorization": f"Bearer {key}", "Range": f"{start}-{start + page_size - 1}"})
                try: part = json.loads(urllib.request.urlopen(rq, timeout=30).read())
                except Exception: break
                rows += part
                if len(part) < page_size: break
        DATA[table] = rows
    return list(DATA[table])
def load_data(table, *a, **k): return pd.DataFrame(fetch_all_rows(table))
__all__ = ["np", "pd", "st", "DATA", "fetch_all_rows", "load_data"]
def reset():   # mỗi lần gọi đọc dữ liệu mới (QM_TEST=1: giữ DATA do test nạp sẵn)
    st.session_state.clear()
    if not os.environ.get("QM_TEST"): DATA.clear()
__all__.append("reset")
