"""T08 trả lại hàng / giảm giá (erp_returns.py) – lớp cộng thêm, không đổi công thức cũ."""
import sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import erp_returns as R

CO = [{"po_number": "PO-K1", "customer": "HANSOL", "item_code": "A-1", "item_name": "Cảm biến", "qty": 10, "total_price": 1_000_000},
      {"po_number": "PO-K1", "customer": "HANSOL", "item_code": "B-2", "item_name": "Xi lanh", "qty": 3, "total_price": 1_000_001}]
SO = [{"po_number": "PO-N1", "customer_po": "PO-K1", "customer": "HANSOL", "item_code": "A-1", "qty": 10, "qty_received": 6,
       "buying_price_rmb": 15, "total_rmb": 150, "exchange_rate": 3500, "total_vnd": 525_000}]
D = "2026-11-13"

def sale(): return R.po_lines(R.SALE, "po-k1 ", "Hansol", CO)
def buy(): return R.po_lines(R.PURCHASE, "PO-N1", "", sup_orders=SO)

def test_partial_then_full_then_over():
    L = sale(); a = L["A1"]
    r1 = R.make_return(R.SALE, "PO-K1", a, 4, 0, 1, "lỗi", D, "u", [], L)
    assert (r1["amount_vnd"], r1["customer_po"]) == (400_000, "PO-K1")
    r2 = R.make_return(R.SALE, "PO-K1", a, 6, 0, 1, "lỗi", D, "u", [r1], L)          # trả hết
    assert r2["amount_vnd"] == 600_000
    with pytest.raises(ValueError, match="vượt SL"): R.make_return(R.SALE, "PO-K1", a, 1, 0, 1, "x", D, "u", [r1, r2], L)

def test_rounding_odd_unit_price():
    L = sale(); r = R.make_return(R.SALE, "PO-K1", L["B2"], 1, 0, 1, "x", D, "u", [], L)
    assert r["amount_vnd"] == 333_334                                              # 1.000.001 / 3, làm tròn đồng

def test_discount_and_cap_po_value():
    L = sale()
    r = R.make_return(R.SALE, "PO-K1", None, 0, 50_000.4, 1, "giảm giá", D, "u", [], L)
    assert (r["qty"], r["item_code"], r["amount_vnd"]) == (0, "", 50_000)
    with pytest.raises(ValueError, match="vượt giá trị PO"): R.make_return(R.SALE, "PO-K1", None, 0, 2_000_000, 1, "x", D, "u", [r], L)

def test_foreign_currency_purchase():
    L = buy(); a = L["A1"]
    assert a["cap"] == 6                                                              # chỉ trả được SL đã nhận
    r = R.make_return(R.PURCHASE, "PO-N1", a, 2, 0, 0, "hỏng", D, "u", [], L)
    assert (r["currency"], r["amount"], r["rate"], r["amount_vnd"], r["customer_po"]) == ("CNY", 30, 3500, 105_000, "PO-K1")
    with pytest.raises(ValueError, match="đã nhận 6"): R.make_return(R.PURCHASE, "PO-N1", a, 5, 0, 0, "x", D, "u", [r], L)
    g = R.make_return(R.PURCHASE, "PO-N1", None, 0, 10, 3500, "NCC giảm", D, "u", [r], L, currency="CNY")
    assert g["amount_vnd"] == 35_000

def test_not_received_cannot_return_unless_arrived():
    so = [dict(SO[0], qty_received="")]
    assert R.po_lines(R.PURCHASE, "PO-N1", "", sup_orders=so)["A1"]["cap"] == 0
    assert R.po_lines(R.PURCHASE, "PO-N1", "", sup_orders=so, tracking=[{"order_type": "NCC", "po_no": "PO-N1", "status": "Arrived"}])["A1"]["cap"] == 10

@pytest.mark.parametrize("qty,amt,why,d,msg", [(-1, 0, "x", D, "âm"), (0, -5, "x", D, "âm"), (1, 0, "", D, "lý do"),
                                               (1, 0, "x", "13/11/2026", "Ngày"), (0, 0, "x", D, "Giảm giá"), (1, 0, "x", D, "Chọn dòng")])
def test_invalid(qty, amt, why, d, msg):
    with pytest.raises(ValueError, match=msg): R.make_return(R.SALE, "PO-K1", None, qty, amt, 1, why, d, "u", [], sale())

def test_delete_restores_cap_and_profit():
    L = sale(); r = dict(R.make_return(R.SALE, "PO-K1", L["A1"], 10, 0, 1, "x", D, "u", [], L), id=1)
    assert R.returned_qty([r], R.SALE, "PO-K1", "A-1") == 10
    r["deleted"] = True
    assert R.returned_qty([r], R.SALE, "PO-K1", "A-1") == 0 and R.po_adjust([r]) == {}
    R.make_return(R.SALE, "PO-K1", L["A1"], 10, 0, 1, "x", D, "u", [r], L)             # trả lại được sau khi xóa phiếu

def test_profit_and_debt_layer():
    rows = [{"PO": "PO-K1", "Khách": "HANSOL", "Lãi thực": 300_000.0}, {"PO": "PO-K2", "Khách": "X", "Lãi thực": 5.0}]
    assert R.add_profit_cols(rows, []) is rows                                       # không phiếu -> bảng cũ y nguyên
    rets = [{"kind": "sale", "customer_po": "po-k1", "amount_vnd": 400_000}, {"kind": "purchase", "customer_po": "PO-K1", "amount_vnd": 105_000},
            {"kind": "sale", "customer_po": "PO-K1", "amount_vnd": 9e9, "deleted": "true"}]
    out = R.add_profit_cols(rows, rets)
    assert out[0]["Lãi sau trả hàng"] == 300_000 - 400_000 + 105_000 and out[0]["Lãi thực"] == 300_000
    assert out[1]["Lãi sau trả hàng"] == 5.0
    debt = R.add_debt_cols([{"PO": "PO-K1", "Còn phải thu": 1_000_000.0, "Còn phải trả NCC": 525_000.0}], rets)[0]
    assert (debt["Phải thu sau điều chỉnh"], debt["Phải trả NCC sau điều chỉnh"], debt["Còn phải thu"]) == (600_000, 420_000, 1_000_000)

def test_table_missing_is_failsafe():
    class Bad:
        def table(self, *_): raise RuntimeError("relation crm_returns does not exist")
    assert R.read_returns(Bad()) is None

def test_empty_po():
    assert R.po_lines(R.SALE, "KHONG-CO", "", CO) == {} and R.po_lines(R.SALE, "", "", []) == {}
