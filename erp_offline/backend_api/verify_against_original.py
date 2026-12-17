"""Đối chiếu API (cổng 8000) với hàm GỐC chạy độc lập.

Tham chiếu: bộ nạp kiểm toán có sẵn của dự án (frontend/tests-audit/_load.py – exec toàn bộ streamlit_app.py, DB giả trong RAM),
gọi trực tiếp quote_calculate / estimate_after_tax gốc. Kết quả API phải trùng TỪNG Ô (so sánh tuyệt đối, không dung sai).

Chạy: E:\\LOCAL SERVER\\venv\\Scripts\\python.exe verify_against_original.py
"""
import json
import logging
import math
import sys
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pandas as pd

FRONT = Path(__file__).resolve().parent.parent / "frontend"
sys.path[:0] = [str(FRONT / "tests-audit"), str(FRONT)]
logging.disable(logging.WARNING)
API = f"http://127.0.0.1:{sys.argv[1] if len(sys.argv) > 1 else 8000}"

P = {"end": 5, "buy": 3, "tax": 5, "vat": 10, "pay": 30, "mgmt": 2, "trans": 50000, "rate": 0, "cit": 20, "round_step": 0,
     "hqm": 5, "vatr": 0}
R = lambda **k: {"Item code": "X1", "Item name": "Valve", "Specs": "DN15", **k}
CASES = {
    "hàng mới, đủ phí, RMB × tỷ giá": (
        [R(**{"Q'ty": "7", "Buying price(RMB)": "123,5", "Exchange rate": "3.650", "AP price(VND)": "700.000", "Unit price(VND)": "850000"}),
         R(**{"Item code": "X2", "Q'ty": "3", "Buying price(VND)": "1.234.567", "AP price(VND)": "1500000", "Unit price(VND)": "1,6tr",
              "End user %": "7", "Thuế NK %": "0"})], dict(P), ["GAP", "End user", "Buyer"]),
    "công thức ô + làm tròn + tỷ giá chung": (
        [R(**{"Q'ty": "2", "Buying price(RMB)": "88", "AP price(VND)": "=BUY*1.35", "Unit price(VND)": "=AP/0.9",
              "__formulas": {"AP price(VND)": "=BUY*1.35", "Unit price(VND)": "=AP/0.9"}, "__explicit_unit_formula": True})],
        dict(P, rate=3580, round_step=1000), ["GAP"]),
    "Nego (chiết khấu) bật": (
        [R(**{"Q'ty": "5", "Buying price(VND)": "200000", "AP price(VND)": "300000", "Unit price(VND)": "320000", "Nego price(VND)": "305000"})],
        dict(P, nego=True), ["GAP", "End user", "Buyer", "Quản lý"]),
    "dịch vụ KHÔNG hoá đơn đầu vào (TNDN trên doanh thu)": (
        [R(**{"Q'ty": "2", "Buying price(VND)": "100000", "AP price(VND)": "160000", "Unit price(VND)": "200000", "End user %": "5", "Buyer %": "5"}),
         R(**{"Q'ty": "1", "Buying price(VND)": "400000", "AP price(VND)": "300000", "Unit price(VND)": "300000"})],
        dict(P, cit_on_sales=True, cit_on_profit=False), []),
    "dịch vụ CÓ hoá đơn đầu vào (TNDN trên lãi)": (
        [R(**{"Q'ty": "3", "Buying price(VND)": "1000000", "AP price(VND)": "1500000", "Unit price(VND)": "1800000"}),
         R(**{"Q'ty": "1", "Buying price(VND)": "900000", "AP price(VND)": "800000", "Unit price(VND)": "850000"})],
        dict(P, cit_on_sales=False, cit_on_profit=True), []),
    "cảnh báo: AP > giá bán, lỗ, thiếu AP": (
        [R(**{"Q'ty": "1", "Buying price(VND)": "100000", "AP price(VND)": "200000", "Unit price(VND)": "150000"}),
         R(**{"Q'ty": "1", "Buying price(VND)": "200000", "AP price(VND)": "150000", "Unit price(VND)": "150000"}),
         R(**{"Q'ty": "1", "Buying price(VND)": "100000", "Unit price(VND)": "150000"})], dict(P), ["GAP", "End user", "Buyer"]),
}


def post(path, body):
    req = urllib.request.Request(API + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())


def norm(v):
    if isinstance(v, float) and math.isnan(v): return None
    if hasattr(v, "item"): v = v.item()
    return v


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    import _load, _ramdb
    with patch("supabase.create_client", _ramdb.create_client):
        A = _load.app()          # hàm gốc, nạp độc lập với API
    total_cells, bad = 0, []
    for name, (rows, params, nondeduct) in CASES.items():
        ref_df = A.quote_calculate(pd.DataFrame(rows), dict(params))
        ref_rows = [{k: norm(v) for k, v in r.items()} for r in json.loads(ref_df.to_json(orient="records", force_ascii=False))]
        ref_sum = A.estimate_after_tax(ref_df.to_dict("records"), params["cit"], nondeduct,
                                       params.get("cit_on_sales", False), params.get("cit_on_profit", False))
        api = post("/api/quote/calculate", {"rows": rows, "params": params, "nondeduct": nondeduct})
        for i, (a, b) in enumerate(zip(api["rows"], ref_rows)):
            for k in b:
                total_cells += 1
                if a.get(k) != b[k]: bad.append((name, i + 1, k, a.get(k), b[k]))
        for k, v in ref_sum.items():
            total_cells += 1
            if api["summary"][k] != v: bad.append((name, "TỔNG", k, api["summary"][k], v))
        print(f"✔ {name}: Lãi trước thuế {ref_sum['pre']:,.2f} · TNDN {ref_sum['cit']:,.2f} · Lãi sau thuế {ref_sum['after']:,.2f}"
              f" | API {api['summary']['after']:,.2f}")
    print(f"\nSo sánh {total_cells} ô: {'KHỚP 100%' if not bad else f'{len(bad)} ô LỆCH'}")
    for b in bad[:20]: print("  LỆCH", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
