import io, zipfile
from types import SimpleNamespace

from quote_lookup_import import read_lookup_file, MAX_UPLOAD

def fixture(name, contents=b""):
    return SimpleNamespace(name=name,getvalue=lambda:contents,size=len(contents))

def canonical(raw):
    return [{"code": str(row[0]), "name": str(row[1]) if len(row)>1 else "",
             "codes": {}, "excel_row": i+2} for i,row in enumerate(raw[1:])], {}

def dependencies(generic=lambda f: ([], "")):
    return dict(read_excel=lambda obj: [{"code":"QA-EXCEL","sheet":"Sheet1","excel_row":2}],
                parse_table=canonical, read_ocr=generic, pdf_words=lambda page: [])

def test_excel_reuses_original_path_and_does_not_rename_provenance():
    rows, note = read_lookup_file(fixture("test.xlsx", b"fake"), **dependencies())
    assert rows==[{"code":"QA-EXCEL","sheet":"Sheet1","excel_row":2}] and not note

def test_word_tables_without_qty_use_same_quote_parser():
    doc=io.BytesIO()
    with zipfile.ZipFile(doc,"w") as z:
        z.writestr("word/document.xml", """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:body><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Item code</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Item name</w:t></w:r></w:p></w:tc></w:tr>
          <w:tr><w:tc><w:p><w:r><w:t>QA-DOCX</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Demo sensor</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>""")
    rows,note=read_lookup_file(fixture("comparison.DOCX",doc.getvalue()),**dependencies())
    assert rows==[{"code":"QA-DOCX","name":"Demo sensor","codes":{},"excel_row":2,"sheet":"Bảng 1"}] and not note

def test_image_uses_local_ocr_and_keeps_warning():
    from PIL import Image
    out=io.BytesIO(); Image.new("RGB",(40,20),"white").save(out,format="PNG")
    blob=out.getvalue()
    def ocr(f):
        assert f.name=="fake.png" and f.getvalue()==blob
        return [{"code":"QA-IMAGE","name":"Fixture","codes":{}}],"OCR check"
    rows, note=read_lookup_file(fixture("fake.png", blob), **dependencies(ocr))
    assert rows[0]["code"]=="QA-IMAGE" and rows[0]["excel_row"]==1 and note=="OCR check"

def test_rejects_wrong_extensions_oversize_and_unparseable_word():
    import pytest
    for file in (fixture("x.exe", b"exe"), fixture("spoof.docx", b"not a docx"),
                 SimpleNamespace(name="x.xlsx",size=MAX_UPLOAD+1,getvalue=lambda: b" ")):
        with pytest.raises(ValueError):
            read_lookup_file(file, **dependencies())

def test_legacy_word_explicit_code_and_quantity_without_table(monkeypatch):
    import pdfplumber
    from contextlib import nullcontext
    page=SimpleNamespace(extract_tables=lambda:[],extract_text=lambda:"Item code: QA-SCOPE-XYZ\\nQuantity: 4".replace("\\n","\n"))
    monkeypatch.setattr(pdfplumber,"open",lambda *args: nullcontext(SimpleNamespace(pages=[page])))
    deps=dependencies()
    seen=[]
    def parse(raw):
        seen.append(raw)
        return [{"code":raw[1][0],"qty":int(raw[1][1])}],{}
    deps.update(parse_table=parse, convert_word=lambda data,ext:b"%PDF-test")
    rows,note=read_lookup_file(fixture("fixture.doc",b"synthetic"),**deps)
    assert len(seen)==1 and seen[0][1]==["QA-SCOPE-XYZ","4"]
    assert rows[0]["code"]=="QA-SCOPE-XYZ" and rows[0]["qty"]==4 and not note
    page.extract_text=lambda:"Item code: QA-SCOPE-XYZ\nItem code: QA-OTHER\nQuantity: 4"
    rows,note=read_lookup_file(fixture("ambiguous.doc",b"synthetic"),**deps)
    assert not rows and len(seen)==1 and note
    page.extract_text=lambda:"Context about QA-SCOPE-XYZ and Quantity: 4"
    rows,note=read_lookup_file(fixture("prose.doc",b"synthetic"),**deps)
    assert not rows and len(seen)==1 and note
