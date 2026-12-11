import io
import zipfile
from datetime import date
from xml.sax.saxutils import escape

import pytest
from openpyxl import Workbook
from PIL import Image

from tracking_bill_import import extract_pair, unique_supplier_record
from expense_document_import import read_document
from erp_expenses import prepare, normalize, _save_batch, read_rows


def word_table(rows):
    xml = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:tbl>'
    for row in rows:
        xml += '<w:tr>' + ''.join('<w:tc><w:p><w:r><w:t>' + escape(str(cell)) + '</w:t></w:r></w:p></w:tc>' for cell in row) + '</w:tr>'
    xml += '</w:tbl></w:body></w:document>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as archive:
        archive.writestr('word/document.xml', xml)
    return out.getvalue()


def excel(rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def po(raw):
    return raw if raw.startswith('P26-') else None


@pytest.mark.parametrize('name,data', [
    ('bill.xlsx', excel([['PO NCC', 'AWB', 'Invoice'], ['P26-K7M3X-Q', '0012345678', '9999999999']])),
    ('bill.docx', word_table([['PO NCC', 'AWB'], ['P26-K7M3X-Q', '0012345678']])),
])
def test_tracking_same_row_preserves_leading_zero(name, data):
    assert extract_pair(data, name, po) == ('P26-K7M3X-Q', '0012345678')


@pytest.mark.parametrize('rows', [
    [['PO NCC', 'AWB'], ['P26-K7M3X-Q', '0012345678'], ['P26-OTHER', '0099999999']],
    [['PO NCC', 'AWB'], ['P26-K7M3X-Q', '0012345678'], ['P26-K7M3X-Q', '0099999999']],
    [['PO NCC', 'AWB'], ['P26-K7M3X-Q', ''], ['', '0012345678']],
    [['PO NCC', 'Invoice'], ['P26-K7M3X-Q', '0012345678']],
])
def test_tracking_rejects_ambiguous_or_unlabelled(rows):
    with pytest.raises(ValueError):
        extract_pair(excel(rows), 'bill.xlsx', po)


def test_tracking_requires_unique_ncc_id():
    good = [{'id': 7, 'order_type': 'NCC', 'po_no': 'P26-K7M3X-Q'}]
    assert unique_supplier_record(good, 'P26-K7M3X-Q')['id'] == 7
    with pytest.raises(ValueError):
        unique_supplier_record(good + [{'id': 8, 'order_type': 'NCC', 'po_no': 'P26-K7M3X-Q'}], 'P26-K7M3X-Q')
    with pytest.raises(ValueError):
        unique_supplier_record([{'id': 7, 'order_type': 'KH', 'po_no': 'P26-K7M3X-Q'}], 'P26-K7M3X-Q')


def test_expense_word_to_normalized_amount_and_reopen():
    data = word_table([['Tên khách hàng', 'Phân loại', 'Chi tiết', 'Số lượng', 'Số tiền'],
                       ['AJAX', 'Taxi', 'Đi lại mẫu', '2', '125']])
    draft, ocr = read_document(data, 'expense.docx')
    assert not ocr
    good, errors = prepare(draft, ['AJAX'], {}, date(2026, 12, 11))
    assert not errors
    class Database:
        def __init__(self):
            self.saved = []

        def rpc(self, name, args):
            assert name == 'crm_company_expense_snapshot'
            return self

        def execute(self):
            return type('Response', (), {'data': list(self.saved)})()

    database = Database()
    messages = type('Messages', (), {'error': lambda self, message: pytest.fail(message)})()
    def insert(table, rows):
        assert table == 'crm_company_expenses'
        for row in rows:
            database.saved.append({**row, 'amount': str(int(row['quantity']) * int(row['unit_amount']))})
    assert _save_batch(messages, database,
                       insert, lambda: None,
                       'test-user', normalize(good))
    saved = read_rows(database)
    assert len(saved) == 1
    assert saved[0]['amount'] == '250'
    assert saved[0]['quantity'] == '2'
    assert saved[0]['unit_amount'] == '125'


def test_expense_negative_or_uncertain_amount_rejected():
    data = word_table([['Phân loại', 'Chi tiết', 'Số tiền'], ['Taxi', 'Mẫu', '-125']])
    draft, _ = read_document(data, 'expense.docx')
    _, errors = prepare(draft, [], {}, date(2026, 12, 11))
    assert errors
    data = word_table([['Phân loại', 'Chi tiết', 'Số tiền'], ['Taxi', 'Mẫu', '12O']])
    draft, _ = read_document(data, 'expense.docx')
    _, errors = prepare(draft, [], {}, date(2026, 12, 11))
    assert errors


def test_same_filename_replacement_yields_new_tracking_pair():
    first = excel([['PO NCC', 'AWB'], ['P26-K7M3X-Q', '0012345678']])
    second = excel([['PO NCC', 'AWB'], ['P26-K7M3X-Q', '0099999999']])
    assert extract_pair(first, 'bill.xlsx', po) != extract_pair(second, 'bill.xlsx', po)


def test_expense_pdf_table(monkeypatch):
    import pdfplumber
    class Page:
        def extract_tables(self):
            return [[['Phân loại', 'Chi tiết', 'Số lượng', 'Số tiền'],
                     ['Taxi', 'Chi mẫu', '2', '125']]]
        def extract_text(self):
            return 'Chi mẫu'
    class Document:
        pages = [Page()]
        def __enter__(self): return self
        def __exit__(self, *args): pass
    monkeypatch.setattr(pdfplumber, 'open', lambda *_: Document())
    draft, ocr = read_document(b'%PDF-sample', 'sample.pdf')
    good, errors = prepare(draft, [], {}, date(2026, 12, 11))
    assert not ocr and not errors and normalize(good)[0]['amount'] == '250'


def test_expense_image_requires_ocr_review(monkeypatch):
    import pytesseract
    monkeypatch.setattr(pytesseract, 'image_to_string',
                        lambda *_args, **_kwargs: 'Phân loại: Taxi\nChi tiết: Chi mẫu\nSố lượng: 2\nSố tiền: 125')
    image = io.BytesIO()
    Image.new('RGB', (100, 100), 'white').save(image, format='PNG')
    draft, ocr = read_document(image.getvalue(), 'sample.png')
    good, errors = prepare(draft, [], {}, date(2026, 12, 11))
    assert ocr and not errors and normalize(good)[0]['amount'] == '250'


def test_expense_document_rejects_duplicate_mapped_amount_columns():
    data = word_table([['Phân loại', 'Chi tiết', 'Số tiền', 'Đơn giá'],
                       ['Taxi', 'Mẫu', '125', '900']])
    with pytest.raises(ValueError, match='cột khoản chi trùng'):
        read_document(data, 'expense.docx')


def test_expense_word_missing_document_member_is_readable_error():
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        archive.writestr('unrelated.xml', '<other/>')
    with pytest.raises(ValueError, match='Không đọc'):
        read_document(data.getvalue(), 'expense.docx')
