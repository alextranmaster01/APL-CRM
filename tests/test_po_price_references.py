"""23/12: tải PO phải thấy giá đã mua / đã báo / đã bán của từng dòng; giá mua chỉ ghi vào PO khi người dùng bấm áp."""
from datetime import date

import erp_price_history as PH

NUM = lambda v: float(v or 0)
DAY = lambda v: date.fromisoformat(v) if v else None


def buy(vnd, day, supplier="", src="Kho"):
    return {"src": src, "ref": "", "date": DAY(day), "texts": ["", "Nozzle 2.0/4.5", ""], "buy_rmb": 0, "rate": 0, "buy_vnd": vnd, "supplier": supplier, "sell": 0}


def test_buy_options_newest_first_without_duplicate_prices():
    hits = PH.history("000200118", "Nozzle 2.0/4.5", "", [buy(100, "2026-01-01", "NCC A"), buy(120, "2026-10-01"), buy(120, "2026-09-01", "NCC B"), buy(0, "2026-12-01")])
    assert [(o["buy_vnd"], o["supplier"]) for o in PH.buy_options(hits)] == [(120, "NCC B"), (100, "NCC A")]


def orders():
    row = lambda i, po, cust, price, day, name="Nozzle 2.0/4.5": {"id": i, "po_number": po, "customer": cust, "unit_price": price, "order_date": day, "item_code": "", "item_name": name, "specs": ""}
    return [row(1, "PO-1", "NEXGA", 300, "2026-01-01"), row(2, "PO-2", "KHÁC", 500, "2026-11-01"),
            row(3, "PO-3", "NEXGA", 900, "2026-12-01"), row(4, "PO-4", "NEXGA", 700, "2026-12-02", "Nozzle 2.4/5.0")]


def test_last_sold_prefers_same_customer_and_skips_current_po():
    rows = PH.sold_rows(orders(), parse_date=DAY, num=NUM, exclude_po="po-3", customer="nexga")
    assert PH.last_sold("X", "Nozzle 2.0/4.5", "", rows, "NEXGA")["ref"] == "PO-1"
    assert PH.last_sold("X", "Nozzle 2.0/4.5", "", rows, "MỚI")["ref"] == "PO-2"
    assert PH.last_sold("X", "Nozzle 9.9/9.9", "", rows, "NEXGA") is None


def test_precomputed_tokens_give_same_result():
    rows = [buy(100, "2026-01-01"), dict(buy(5, "2026-01-02"), texts=["", "Nozzle 2.4/5.0", ""])]
    q = ("", "Nozzle 2.0/4.5", "")
    assert PH.history(*q, rows, PH.row_tokens(rows)) == PH.history(*q, rows) == rows[:1]
