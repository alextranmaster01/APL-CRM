"""AppTest for issuing supplier references through the Streamlit PO editor."""
import io
import os
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import supabase
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

import _ramdb as fake

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datetime import datetime, timedelta
# Ngày trong số PO NCC = ngày XUẤT file PO NCC (giờ VN), không phải ngày PO khách (anh Alex 28/11)
EXPORT_DAY = f"{datetime.utcnow() + timedelta(hours=7):%d/%m/%y}"
NEW_REF = f"HS-2026110120-03KAMI-1/2-{EXPORT_DAY}"
SERVICE_REF = f"HS-2026110120-10LNC-2/2-{EXPORT_DAY}"


def lines():
    return pd.DataFrame([
        {"No": index, "Item code": f"TEST-{index}", "Item name": f"Item {index}", "SPECS": "Test",
         "Q'ty": 1, "Supplier": supplier, "Loại hàng": category, "Logo": "Không logo", "Khai báo": "DHL",
         "Buying price(VND)": 100000, "Unit price(VND)": 2000000, "Leadtime": "7 days"}
        for index, supplier, category in [(1, "LNC", "Service"), (2, "KAMI", "Spare part"), (3, "kami", "Machine")]
    ])


def run():
    os.environ["CRM_DEMO"] = "1"
    os.chdir(ROOT)
    supabase.create_client = fake.create_client
    db = fake.create_client().db
    db["crm_customers"] = [{"id": 1, "short_name": "HANSOL", "cust_code": "HS"}]
    db["crm_suppliers"] = [
        {"id": 1, "short_name": "KAMI", "supp_code": "03KAMI", "misa_code": "MISA-1"},
        {"id": 2, "short_name": "LNC", "supp_code": "10LNC", "misa_code": "MISA-2"},
        {"id": 3, "short_name": "OTHER", "supp_code": "OTHER"},
    ]
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    app.secrets["supabase"] = {"url": "https://fake.invalid", "key": "fake-test-key"}
    app.secrets["google_oauth"] = {"root_folder_id": "fake-test-folder"}
    app.secrets["auto_image"] = False
    app.query_params["s"] = "tok-audit_gd"
    for key, value in {
        "main_nav": "Quản lý PO", "_pending_po_no": "PO 2026110120/MRO/HEV", "_pending_po_cust": "HANSOL",
        "po_date_val": date(2026, 11, 25), "po_main_df": lines(),
    }.items():
        app.session_state[key] = value

    def execute(button):
        app.button(key=button).click().run()
        assert not app.exception, [e.message for e in app.exception]

    app.run()
    assert not app.exception, [e.message for e in app.exception]

    app.session_state["po_main_df"] = lines()
    db["crm_suppliers"][0]["supp_code"] = ""
    app.run()
    execute("btn_confirm_po")
    assert any("Thiếu mã kín NCC KAMI" in str(e.value) for e in app.error), [e.value for e in app.error]
    assert not db.get("db_customer_orders") and not db.get("db_supplier_orders")

    db["crm_suppliers"][0]["supp_code"] = "03KAMI"
    execute("btn_confirm_po")
    assert not any(str(e.value).startswith(("Lỗi lưu PO", "Lỗi đặt NCC")) for e in app.error), [
        e.value for e in app.error
    ]
    outputs = app.session_state["_ncc_out"]
    assert [item["po"] for item in outputs] == [NEW_REF, SERVICE_REF]
    for item, intro in zip(outputs, ("Please help me order", "please help me repair")):
        assert item["text"].splitlines()[:2] == [intro, f"PO: {item['po']}"]
        assert "|" not in item["text"] and all(len(line) <= 60 for line in item["text"].splitlines())
        assert "/" not in item["fname"] and "\\" not in item["fname"]
        workbook = load_workbook(io.BytesIO(item["data"]))
        values = [str(cell.value) for sheet in workbook for row in sheet for cell in row]
        assert any(item["po"] in value for value in values)
        assert not any(intro.casefold() in value.casefold() for value in values)

    assert {row["po_number"] for row in db["db_supplier_orders"]} == {NEW_REF, SERVICE_REF}
    assert {row["po_no"] for row in db["crm_tracking"] if row["order_type"] == "NCC"} == {NEW_REF, SERVICE_REF}
    assert db["db_customer_orders"]
    app.session_state["po_main_df"] = lines().iloc[::-1].reset_index(drop=True)
    db["crm_suppliers"][0]["supp_code"] = "CHANGED"
    app.date_input(key="po_date_val").set_value(date(2026, 11, 26)).run()
    execute("btn_po_ncc_only")
    assert not any(str(e.value).startswith(("Lỗi lưu PO", "Lỗi đặt NCC")) for e in app.error), [
        e.value for e in app.error
    ]
    assert [item["po"] for item in app.session_state["_ncc_out"]] == [NEW_REF, SERVICE_REF]

    changed = lines()
    changed.loc[0, "Supplier"] = "OTHER"   # bỏ LNC, thêm OTHER: KAMI giữ số, OTHER lấy số tiếp theo
    app.session_state["po_main_df"] = changed
    app.run()
    execute("btn_po_ncc_only")
    assert not any(str(e.value).startswith(("Lỗi lưu PO", "Lỗi đặt NCC")) for e in app.error), [e.value for e in app.error]
    assert {item["po"] for item in app.session_state["_ncc_out"]} == {NEW_REF, f"HS-2026110120-OTHER-2/2-{EXPORT_DAY}"}
    print("PASS: issue, TXT + XLSX, Tracking, stable re-export, add supplier keeps old numbers")


if __name__ == "__main__":
    run()
