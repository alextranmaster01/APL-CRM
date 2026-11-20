import io, sys, unittest
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'web' / 'api'))
from _qf import fill_entity_quote
from _xl2html import sheet_html, _evaluator

NAME = 'Thiết bị giám sát và hiển thị nhiệt độ và độ ẩm qua cổng mạng:\n' + '\n'.join(['- Hiển thị nhiệt độ dải -40°C đến +125°C, sai số +- 1°C', '- Hiển thị độ ẩm 0% đến 100% RH, sai số 4%', '- Giá trị nhiệt độ, độ ẩm được truyền qua cổng LAN phục vụ việc giám sát', '- Có nút nhấn cài đặt ngưỡng cảnh báo', '- Phụ kiện đi kèm: Bộ nguồn 12VDC, Đèn cảnh báo, Còi cảnh báo'])

def render(code='', specs='', name=NAME, merged=False):
    wb = Workbook(); ws = wb.active
    ws.append(['#', 'Item name', 'Item code', 'Specs', "Q\'ty", 'Unit price', 'Amount', 'Note'])
    ws.append([1, 'Sample', None, None, 1, 1, '=E2*F2'])
    ws.append([None, 'Subtotal', None, None, None, None, '=SUM(G2:G2)'])
    if merged:
        ws.merge_cells('B2:D2')
    for col, width in zip('ABCDEFGH', [4, 22, 26, 15, 6, 18, 18, 10]): ws.column_dimensions[col].width = width
    for cell in ws[2]: cell.alignment = Alignment(vertical='center', wrap_text=True)
    b = io.BytesIO(); wb.save(b)
    return load_workbook(io.BytesIO(fill_entity_quote(b.getvalue(), 'APL', {'quote_no': 'TEST-1'}, [{'name': name, 'code': code, 'specs': specs, 'qty': 1, 'price': 4500000}]))).active

class QuoteLayoutTest(unittest.TestCase):
    def test_formula_amount_top_aligned(self):
        ws = render()
        self.assertEqual(ws['G2'].alignment.vertical, 'top')
        self.assertEqual(ws['G2'].value, '=E2*F2')
    def test_long_name_uses_empty_description_columns(self):
        ws = render()
        self.assertIn('B2:D2', {str(m) for m in ws.merged_cells.ranges})
        self.assertLess(ws.row_dimensions[2].height, 300)
        self.assertEqual(ws['B2'].value, NAME)
    def test_print_html_and_total(self):
        ws = render()
        self.assertEqual(_evaluator(ws)('G2'), 4500000)
        self.assertEqual(_evaluator(ws)('G3'), 4500000)
        b = io.BytesIO(); ws.parent.save(b)
        html = sheet_html(b.getvalue())
        self.assertIn('colspan="3"', html)
        self.assertRegex(html, r'<td[^>]*vertical-align:top[^>]*>4,500,000</td>')
    def test_code_blocks_expansion_into_specs(self):
        ws = render('CODE-1')
        self.assertEqual(ws['C2'].value, 'CODE-1')
        self.assertNotIn('B2:D2', {str(m) for m in ws.merged_cells.ranges})
    def test_populated_columns_preserved(self):
        ws = render('CODE-1', 'Specs here', merged=True)
        self.assertEqual(ws['B2'].value, NAME)
        self.assertEqual(ws['C2'].value, 'CODE-1')
        self.assertEqual(ws['D2'].value, 'Specs here')
        self.assertNotIn('B2:D2', {str(m) for m in ws.merged_cells.ranges})
    def test_repair_description_prints_once(self):
        description = 'Dịch vụ sửa chữa bộ đo nồng độ Oxy-Tran E4000'
        for fields in (
            {'code': description, 'name': ''},
            {'code': description.upper(), 'specs': description, 'name': description},
            {'name': f'{description} · {description}'},
        ):
            with self.subTest(fields=fields):
                ws = render(**fields)
                self.assertEqual(ws['B2'].value, description)
                self.assertIsNone(ws['C2'].value)
                self.assertIsNone(ws['D2'].value)
                buf = io.BytesIO()
                ws.parent.save(buf)
                self.assertEqual(sheet_html(buf.getvalue()).count(description), 1)

if __name__ == '__main__': unittest.main()

