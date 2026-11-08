"""Xuất Excel báo cáo giao dịch theo kỳ (cần pandas/openpyxl, chạy sau bước cài requirements)."""
from datetime import date
def test_xlsx_export():
    import pandas as pd, io
    from erp_period_report import to_xlsx
    b = to_xlsx({"A": pd.DataFrame([{"Ngày PO": date(2026, 11, 3), "Thành tiền bán": 1234567.0}])})
    x = pd.read_excel(io.BytesIO(b), sheet_name=None)
    assert list(x) == ["A"] and x["A"]["Thành tiền bán"][0] == 1234567
