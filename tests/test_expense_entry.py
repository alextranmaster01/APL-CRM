"""14/11 tab Chi phí: nhập tay/Excel theo từng khách + từng khoản; số tiền đọc ra tỉ/triệu/nghìn."""
import unittest, datetime as dt
from decimal import Decimal
from erp_expenses import prepare, parse_money, money_short, money, default_scope, normalize, ADDITIONAL, PENDING, COMPANY

T = dt.date(2026, 11, 14)
CUS, POS = ['AJAX', 'LOTES'], {'ajax': ['VTN00001854'], 'lotes': ['9000264522']}

class Entry(unittest.TestCase):
    def test_parse_money_formats(self):
        for raw, want in [('1.500.000', 1500000), ('1,500,000', 1500000), ('1500000 đ', 1500000), ('1.500.000 VND', 1500000),
                          (1500000.0, 1500000), ('12,5', Decimal('12.5')), ('0.5', Decimal('0.5'))]:
            self.assertEqual(parse_money(raw), Decimal(want), raw)
        self.assertIsNone(parse_money('')); self.assertIsNone(parse_money(float('nan')))
        with self.assertRaises(ValueError): parse_money('abc')

    def test_prepare_matches_customer_po_category_case_insensitive(self):
        good, err = prepare([{'Ngày chi': '13/11/2026', 'Tên khách hàng': 'ajax', 'PO khách': 'vtn00001854', 'Phân loại': 'taxi',
                              'Chi tiết': 'taxi', 'Số tiền': '150.000'}], CUS, POS, T)
        self.assertEqual(err, [])
        r = good[0]
        self.assertEqual((r['Tên khách hàng'], r['PO khách'], r['Phân loại'], r['Ngày chi'], r['Số lượng'], r['Hạch toán']),
                         ('AJAX', 'VTN00001854', 'Taxi', '2026-11-13', Decimal(1), ADDITIONAL))
        self.assertEqual(normalize(good)[0]['amount'], '150000')

    def test_prepare_reports_every_bad_row_and_skips_blank(self):
        rows = [{'Tên khách hàng': 'LOTES', 'Phân loại': 'Ăn uống', 'Chi tiết': 'ok', 'Số tiền': 1000}, {},
                {'Tên khách hàng': 'KHÁCH LẠ', 'Chi tiết': 'x', 'Số tiền': 1},
                {'Tên khách hàng': 'AJAX', 'PO khách': '9000264522', 'Chi tiết': 'x', 'Số tiền': 1},
                {'Tên khách hàng': 'AJAX', 'Chi tiết': 'x'}, {'Tên khách hàng': 'AJAX', 'Phân loại': 'Bay', 'Chi tiết': 'x', 'Số tiền': 1}]
        good, err = prepare(rows, CUS, POS, T)
        self.assertEqual(len(good), 1)
        self.assertEqual([i for i, _ in err], [3, 4, 5, 6])
        self.assertIn('Master data', err[0][1]); self.assertIn('không thuộc khách AJAX', err[1][1]); self.assertIn('Thiếu số tiền', err[2][1])

    def test_blank_customer_is_company_and_shipping_po_waits(self):
        good, _ = prepare([{'Chi tiết': 'điện', 'Số tiền': 1}], CUS, POS, T)
        self.assertEqual(good[0]['Tên khách hàng'], COMPANY); self.assertEqual(good[0]['Ngày chi'], T.isoformat())
        self.assertEqual(default_scope('Vận chuyển', 'PO1'), PENDING); self.assertEqual(default_scope('Vận chuyển', ''), ADDITIONAL)

    def test_money_words(self):
        self.assertEqual(money(1234567890), '1,234,567,890')
        for v, w in [(1250000000, '1 tỉ 250 triệu'), (88731000, '88 triệu 731 nghìn'), (850000, '850 nghìn'), (0, '0 đồng'),
                     (-2500000, 'âm 2 triệu 500 nghìn'), (1e9, '1 tỉ')]:
            self.assertEqual(money_short(v), w)

if __name__ == '__main__': unittest.main()
