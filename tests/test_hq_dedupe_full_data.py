"""16/11 Biên lợi nhuận Dashboard −90%: PO NEXGA-AJAX lưu 8 dòng crm_shared_history, mỗi dòng mang CẢ bảng full_data 8 item
→ chênh giá khai HQ bị cộng 8 lần. Bảng item lặp giữa các dòng cùng PO phải chỉ tính 1 lần ở mọi hàm gốc."""
import json
from decimal import Decimal
import erp_customs_profit as H
import erp_expenses as E
import erp_cost_match as M

IT = lambda code, s, b, t, p: {"Item code": code, "Total price(VND)": s, "Total buying price(VND)": b, "Import tax(%)": t, "Profit(VND)": p}
NEX = [IT("N1", 14000000, 5280000, 528000, 4969600), IT("N2", 7600000, 4480000, 448000, 793600)]
ROWS = [{"customer": "NEXGA-AJAX", "quote_no": "VTN00001451", "date": "2026-11-01", "profit_vnd": x["Profit(VND)"],
         "total_price_vnd": x["Total price(VND)"], "config_data": json.dumps({"full_data": NEX})} for x in NEX]
ONE_ROW = [dict(ROWS[0])] + [dict(ROWS[1], config_data=json.dumps({"full_data": None}))]   # cách lưu chuẩn: chỉ dòng đầu có bảng


def total(rows): return sum(r["profit_vnd"] for r in H.with_hq(rows))


def test_with_hq_gap_once_when_full_data_repeated():
    gap = sum(H.gap(i) for i in NEX)
    assert round(total(ROWS)) == round(float(sum(Decimal(x["Profit(VND)"]) for x in NEX) + gap))
    assert round(total(ROWS)) == round(total(ONE_ROW))   # lưu lặp hay lưu 1 lần -> cùng 1 số


def test_po_items_and_cost_report_items_dedupe():
    assert len(H.po_items(ROWS)) == 2 and len(E._items(ROWS)) == 2 and len(M.full_of(ROWS)) == 2


def test_distinct_full_data_per_row_still_summed():
    rows = [dict(ROWS[0], config_data=json.dumps({"full_data": [NEX[0]]})), dict(ROWS[1], config_data=json.dumps({"full_data": [NEX[1]]}))]
    assert len(H.po_items(rows)) == 2 and round(total(rows)) == round(total(ONE_ROW))


def test_po_view_not_multiplied():
    rows, tot = H.po_view(ROWS, "NEXGA-AJAX", "VTN00001451")
    assert len(rows) == 2 and tot["Trị giá bán"] == 21600000


def test_net_profit_cong_thuc_17_11_tru_du_chi_phi():
    """17/11 anh Alex: Net = P − (C + Duty + VAT_Cost + chi phí khách + E); D = P(1−M)/(1+T) – thay lãi sổ sách 16/11."""
    it = {"Item code": "X", "Total price(VND)": 100000000, "Total buying price(VND)": 50000000, "Import tax(%)": 5000000,
          "End user(%)": 20000000, "Profit(VND)": 25000000}
    dv, dt = H.declared(it)                               # 100tr × 95% / 1,1; thuế 10%
    assert (round(dv), round(dt)) == (86363636, 8636364) and dv + dt == Decimal(95000000)
    assert round(H.hq_item(it)["Profit(VND)"]) == 100000000 - 50000000 - 20000000 - 8636364
