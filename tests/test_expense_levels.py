"""15/11 anh Alex: chi phí cho Đơn hàng / Khách hàng / Chung công ty; chia PO xuống item; tổng 3 cấp = Chi bổ sung (Net Profit, Dashboard không đổi)."""
import unittest, datetime as dt
from decimal import Decimal
from erp_expenses import (prepare, normalize, cost_level, split_additional, allocate_extra, check_level, _extra_by,
                          FOR_PO, FOR_CUS, FOR_CO, COMPANY, ADDITIONAL, PENDING)

T = dt.date(2026, 11, 14)
CUS, POS = ['AJAX', 'LOTES'], {'ajax': ['VTN00001854'], 'lotes': ['9000264522']}
def row(cus, po, amt, scope=ADDITIONAL, day='2026-11-12'):
    return dict(customer=cus, customer_po=po, amount=str(amt), scope=scope, expense_date=day)

class Levels(unittest.TestCase):
    def test_level_from_saved_row(self):
        self.assertEqual(cost_level(row('AJAX', 'VTN1', 1)), FOR_PO)
        self.assertEqual(cost_level(row('AJAX', '', 1)), FOR_CUS)
        self.assertEqual(cost_level(row(COMPANY, '', 1)), FOR_CO)
        self.assertEqual(cost_level(row('', '', 1)), FOR_CO)

    def test_split_sums_to_additional_only(self):
        rows = [row('AJAX', 'VTN1', 100), row('AJAX', '', 200), row(COMPANY, '', 300), row('AJAX', '', 999, PENDING), row('AJAX', '', 5, day='2025-01-01')]
        sp = split_additional(rows, '2026')
        self.assertEqual(sp, {FOR_PO: Decimal(100), FOR_CUS: Decimal(200), FOR_CO: Decimal(300)})
        po, cus, co = _extra_by(rows, '2026')
        self.assertEqual((po, cus, len(co)), ({('ajax', 'vtn1'): Decimal(100)}, {'ajax': Decimal(200)}, 1))

    def test_allocate_by_value_exact_total(self):
        items = [{'Total price(VND)': 1000}, {'Total price(VND)': 2000}, {'Total price(VND)': 0}, {'Total price(VND)': 3000}]
        s = allocate_extra(items, 1001)
        self.assertEqual(sum(s), Decimal(1001)); self.assertEqual(s[2], 0); self.assertEqual(s[:2], [Decimal(167), Decimal(334)])
        self.assertEqual(allocate_extra([{'Total price(VND)': 0}, {}], 10), [Decimal(5), Decimal(5)])
        self.assertEqual(allocate_extra(items, 0), [0, 0, 0, 0])

    def test_check_level_rules(self):
        check_level(FOR_PO, 'AJAX', 'X'); check_level(FOR_CUS, 'AJAX', ''); check_level(FOR_CO, COMPANY, ''); check_level('', 'AJAX', 'X')
        for lv, c, p in [(FOR_PO, 'AJAX', ''), (FOR_PO, COMPANY, 'X'), (FOR_CUS, 'AJAX', 'X'), (FOR_CUS, COMPANY, ''), (FOR_CO, 'AJAX', ''), ('Sai', 'AJAX', '')]:
            with self.assertRaises(ValueError, msg=(lv, c, p)): check_level(lv, c, p)

    def test_excel_level_column(self):
        rows = [{'Chi phí cho': 'đơn hàng', 'Tên khách hàng': 'AJAX', 'PO khách': 'VTN-MOI-01', 'Chi tiết': 'taxi', 'Số tiền': 100000},   # PO mới: ghi rõ Đơn hàng
                {'Tên khách hàng': 'AJAX', 'PO khách': 'VTN-MOI-02', 'Chi tiết': 'taxi', 'Số tiền': 1},                                  # PO lạ không ghi loại -> lỗi
                {'Chi phí cho': 'Khách hàng', 'Tên khách hàng': 'LOTES', 'Chi tiết': 'ăn trưa', 'Số tiền': 200000},
                {'Chi phí cho': 'Chung công ty', 'Chi tiết': 'thuê văn phòng', 'Số tiền': 5000000},
                {'Chi phí cho': 'Khách hàng', 'Chi tiết': 'thiếu khách', 'Số tiền': 1},
                {'Tên khách hàng': 'LOTES', 'Chi tiết': 'tự suy', 'Số tiền': 1}]
        good, err = prepare(rows, CUS, POS, T)
        self.assertEqual([g['Chi phí cho'] for g in good], [FOR_PO, FOR_CUS, FOR_CO, FOR_CUS])
        self.assertEqual(good[0]['PO khách'], 'VTN-MOI-01'); self.assertEqual(good[2]['Tên khách hàng'], COMPANY)
        self.assertEqual([i for i, _ in err], [2, 5])
        self.assertEqual([cost_level(r) for r in normalize(good)], [FOR_PO, FOR_CUS, FOR_CO, FOR_CUS])
        with self.assertRaises(ValueError): normalize([{**good[1], 'Chi phí cho': FOR_PO}])

if __name__ == '__main__': unittest.main()
