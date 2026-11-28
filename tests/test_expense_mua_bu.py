"""28/11 anh Alex: lý do chi phí "Mua bù hàng thiếu/mất" -> bắt buộc chọn PO, Chi bổ sung cộng vào PO đó (chia item, trừ lãi PO)."""
import unittest, datetime as dt
from decimal import Decimal
from erp_expenses import prepare, scope_rule, default_scope, _extra_by, MUA_BU, CATEGORIES, FOR_PO, ADDITIONAL, COMPANY

T = dt.date(2026, 11, 28)
CUS, POS = ['AJAX'], {'ajax': ['VTN00001854']}

class MuaBu(unittest.TestCase):
    def test_category_and_default_scope(self):
        self.assertIn(MUA_BU, CATEGORIES)
        self.assertEqual(default_scope(MUA_BU, 'VTN00001854'), ADDITIONAL)

    def test_requires_po(self):
        scope_rule(MUA_BU, ADDITIONAL, 'VTN00001854', 'AJAX')
        for po, cus in [('', 'AJAX'), ('X', COMPANY), ('X', '')]:
            with self.assertRaises(ValueError): scope_rule(MUA_BU, ADDITIONAL, po, cus)

    def test_excel_row_flows_to_po(self):
        good, err = prepare([{'Tên khách hàng': 'ajax', 'PO khách': 'vtn00001854', 'Phân loại': 'mua bù hàng thiếu/mất', 'Chi tiết': 'bù 2 cảm biến mất', 'Số tiền': 500000},
                             {'Tên khách hàng': 'AJAX', 'Phân loại': MUA_BU, 'Chi tiết': 'thiếu PO', 'Số tiền': 1}], CUS, POS, T)
        self.assertEqual(len(good), 1); self.assertEqual(err[0][0], 2)
        g = good[0]
        self.assertEqual((g['Chi phí cho'], g['PO khách'], g['Phân loại'], g['Hạch toán']), (FOR_PO, 'VTN00001854', MUA_BU, ADDITIONAL))
        po, _, _ = _extra_by([dict(customer='AJAX', customer_po='VTN00001854', amount='500000', scope=ADDITIONAL, expense_date='2026-11-28')], '2026')
        self.assertEqual(po, {('ajax', 'vtn00001854'): Decimal(500000)})

if __name__ == '__main__': unittest.main()
