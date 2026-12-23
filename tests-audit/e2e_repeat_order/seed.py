"""Dữ liệu giả cho Repeat order: PO-CU-11 của KH1 (3 dòng, 2 NCC, 1 dòng giá RMB, nhãn Original/Copy) và PO-DS chỉ lưu doanh số (thiếu giá mua)."""
import json


def _full(no, code, specs, qty, unit, ap, buy, sup, **kw):
    cfg = {"end": 2, "buy": 1, "mgmt": 3, "pay": 10, "tax": 5, "vat": 0, "round_step": 0}
    return {"✅": False, "No": no, "Cảnh báo": "", "SKU": "", "Item code": code, "Item name": f"Van {code}", "SPECS": specs, "Q'ty": qty,
            "Buying price(RMB)": 0.0, "Exchange rate": 0.0, "Buying price(VND)": buy, "AP price(VND)": ap, "Unit price(VND)": unit,
            "Import tax(%)": 0.0, "End user(%)": 0.0, "Buyer(%)": 0.0, "VAT": 0.0, "VAT %": 0.0, "Import tax %": 5.0, "Management fee(%)": 0.0,
            "Transportation": 20000.0 * qty, "Payback(%)": 0.0, "Supplier": sup, "Leadtime": "2 weeks", "_hidden_cfg": json.dumps(cfg),
            "Logo": "Có logo", "Khai báo": "DHL", "Loại hàng": "Spare part",
            "__formulas": json.dumps({"Unit price(VND)": "=AP*1.5+1000/QTY"}), "_manual": "[]", "_quote_no": "", **kw}


def seed(db):
    db.setdefault("crm_customers", []).append({"id": 701, "short_name": "KH1", "cust_code": "K1", "eng_name": "KH1 CO"})
    db.setdefault("crm_suppliers", []).extend([{"id": 801, "short_name": "SMC", "supp_code": "S01", "eng_name": "SMC"},
                                               {"id": 802, "short_name": "OMRON", "supp_code": "S02", "eng_name": "OMRON"}])
    full = [_full(1, "RP-A", "DN20 [Original]", 2.0, 1500000.0, 1300000.0, 1000000.0, "SMC"),
            _full(2, "RP-B", "DN20 [Copy]", 4.0, 700000.0, 600000.0, 350000.0, "OMRON", **{"Buying price(RMB)": 100.0, "Exchange rate": 3500.0}),
            _full(3, "RP-C", "24V", 1.0, 900000.0, 800000.0, 500000.0, "SMC")]
    for i, r in enumerate(full):
        db.setdefault("db_customer_orders", []).append({"id": 7100 + i, "po_number": "PO-CU-11", "customer": "KH1", "order_date": "01/11/2026",
            "item_code": r["Item code"], "item_name": r["Item name"], "specs": r["SPECS"], "qty": r["Q'ty"], "unit_price": r["Unit price(VND)"],
            "total_price": r["Unit price(VND)"] * r["Q'ty"], "quote_ref": "", "entity": "OLP", "has_logo": "Có logo", "customs_method": "DHL",
            "category": "Spare part", "created_by": "audit_sales"})
        db.setdefault("crm_shared_history", []).append({"id": 7200 + i, "history_id": f"PO_PO-CU-11_1_{i}", "date": "2026-11-01", "quote_no": "PO-CU-11",
            "customer": "KH1", "item_code": r["Item code"], "qty": r["Q'ty"], "unit_price": r["Unit price(VND)"], "total_price_vnd": 0, "profit_vnd": 0,
            "config_data": json.dumps({"full_data": full}) if i == 0 else "{}"})
    db["db_customer_orders"].append({"id": 7110, "po_number": "PO-DS", "customer": "KH1", "order_date": "02/11/2026", "item_code": "RP-D",
        "item_name": "Van RP-D", "specs": "", "qty": 1, "unit_price": 400000, "total_price": 400000, "quote_ref": "", "entity": "", "has_logo": "",
        "customs_method": "", "category": "", "created_by": "audit_gd"})
    db.setdefault("crm_purchases", []).append({"id": 9901, "customer": "KH1", "item_code": "RP-A", "item_name": "Van RP-A", "specs": "DN20 [Original]",
        "buying_price_vnd": 1200000, "buying_price_rmb": 0, "exchange_rate": 0, "supplier_name": "SMC", "po_date": "2026-12-01", "po_no": "X"})
