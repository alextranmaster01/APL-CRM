"""16/11 anh Alex: import danh sách NCC vào Master data không được, data NCC loạn. Nguyên nhân + sửa:
(1) openpyxl read_only tin kích thước file ('A1:C3' do WPS/MISA xuất sai) -> mất cột/dòng ở MỌI import -> load_workbook dùng chung reset;
(2) bắt buộc cột short_name, tiêu đề chỉ tìm 10 dòng / sheet đầu / thiếu tiếng Trung -> chọn dòng tiêu đề khớp nhiều nhất, mọi sheet, hdr_keys;
(3) dòng 'N/A' thành NCC, ô trống trong file xoá dữ liệu cũ, 'AP-FUJI' ≠ 'ap fuji' -> bỏ dòng rác, ô trống giữ cũ, khớp norm_key;
(4) IMPORT DATA ghép theo THỨ TỰ 10 cột đầu -> ghép theo tên."""
import io, re, zipfile
from openpyxl import Workbook
from _load import app


def _xlsx(rows, dim=None, sheet_first=None):
    wb = Workbook(); ws = wb.active
    if sheet_first:
        ws.title = "Ghi chu"; ws.append(sheet_first); ws = wb.create_sheet("NCC")
    for r in rows: ws.append(r)
    b = io.BytesIO(); wb.save(b)
    if not dim: return b.getvalue()
    zin, out = zipfile.ZipFile(io.BytesIO(b.getvalue())), io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for it in zin.infolist():
            d = zin.read(it.filename)
            if it.filename.startswith("xl/worksheets/sheet"): d = re.sub(rb'<dimension ref="[^"]+"', b'<dimension ref="' + dim.encode() + b'"', d)
            z.writestr(it, d)
    return out.getvalue()


FORM = ["No", "supp_code", "short_name", "eng_name", "vn_name", "Address", "contact_person", "director", "phone", "fax", "tax_code", "payment_term", "misa_code"]


def test_O01_wrong_dimension_reads_all_rows_cols():
    rows = [FORM] + [[i, "", f"NCC{i}", f"Supplier {i} Ltd", "", f"Addr {i}", "", "", f"09{i}", "", f"01{i}", "", ""] for i in range(1, 21)]
    recs, info = app().read_partner_file(_xlsx(rows, dim="A1:C3"), "NCC")
    assert len(recs) == 20 and recs[-1]["eng_name"] == "Supplier 20 Ltd" and recs[-1]["address_1"] == "Addr 20"


def test_O02_vietnamese_headers_title_rows_second_sheet():
    rows = [["DANH SÁCH NHÀ CUNG CẤP"], [], ["STT", "Tên viết tắt", "Tên công ty", "Địa chỉ", "Điện thoại", "Mã số thuế", "Điều khoản thanh toán"],
            [1, "KAMI", "Kami Co., Ltd", "Shenzhen", "0123", "999", ""]]
    recs, info = app().read_partner_file(_xlsx(rows, sheet_first=["ghi chú"]), "NCC")
    assert info["sheet"] == "NCC" and recs[0]["short_name"] == "KAMI" and recs[0]["vn_name"] == "Kami Co., Ltd" and recs[0]["tax_code"] == "999"


def test_O03_name_only_file_misa_and_chinese():
    a = app()
    recs, _ = a.read_partner_file(_xlsx([["Mã nhà cung cấp", "Tên nhà cung cấp", "Địa chỉ", "Mã số thuế"],
                                         ["NCC01", "CÔNG TY TNHH KAMI VIỆT NAM", "HN", "0101"]]), "NCC")
    assert recs[0]["supp_code"] == "NCC01" and recs[0]["short_name"] and recs[0]["_auto_short"]   # 25/11 (2e39f3c): "Mã nhà cung cấp" = mã NCC (supp_code), không còn là mã MISA
    recs, _ = a.read_partner_file(_xlsx([["序号", "供应商", "电话"], [1, "Shenzhen Hero Tech", "138"]]), "NCC")
    assert recs[0]["short_name"] == "Shenzhen Hero Tech" and recs[0]["phone"] == "138"


def test_O04_junk_rows_skipped():
    rows = [FORM, [1, "", "KAMI", "Kami", "", "", "", "", "", "", "", "", ""], [23, "", "N/A", "", "", "", "", "", "", "", "", "", ""],
            [24, "", "", "", "", "", "", "", "", "", "", "", ""], ["", "", "Tổng cộng", "", "", "", "", "", "", "", "", "", ""]]
    recs, info = app().read_partner_file(_xlsx(rows), "NCC")
    assert [r["short_name"] for r in recs] == ["KAMI"] and not info["skipped"]   # dòng chỉ có N/A / trống / Tổng = bỏ, không thành NCC


def _plan(recs, old):
    a = app(); render = a._ns.get("partner_import_plan")
    if render is None:   # hàm lồng trong tab Master data -> lấy nguồn để chạy
        import ast, pathlib
        _f = pathlib.Path(a._ns["__file__"]); src = "\n".join(_p.read_text(encoding="utf-8") for _p in [_f, *sorted(_f.parent.glob("streamlit_tab_*.py"))])
        node = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "partner_import_plan")
        node.decorator_list = []; exec(compile(ast.Module(body=[node], type_ignores=[]), "x", "exec"), a._ns); render = a._ns["partner_import_plan"]
    return render(recs, old, "NCC", "supp_code", {})


def test_O05_blank_keeps_old_and_normkey_match():
    old = [{"id": 7, "short_name": "AP-FUJI", "eng_name": "Fuji Co", "phone": "0909", "supp_code": ""}]
    recs = [{"short_name": "ap fuji", "eng_name": "", "phone": "0911", "_row": 2}, {"short_name": "NEW", "eng_name": "New Co", "_row": 3}]
    adds, ups, errs, _ = _plan(recs, old)
    assert not errs and [r["short_name"] for r in adds] == ["NEW"] and ups == [(7, {"phone": "0911"}, "AP-FUJI")]
    assert all(not k.startswith("_") for r in adds for k in r)


def test_O06_import_data_by_header_not_order():
    rows = [["HSCode", "Name Customer", "Name Supplier", "Name Forwarder", "Qty", "Price", "Tax", "No"], ["8471", "Cus", "Sup", "Fw", "2", "1.5", "5", "1"]]
    data, miss = app().read_import_data(_xlsx(rows))
    assert not miss and data == [{"hscode": "8471", "name_in_customer": "Cus", "name_in_supplier": "Sup", "name_in_forwarder": "Fw",
                                  "qty": "2", "import_price_usd": "1.5", "import_tax_percent": "5", "no": "1"}]
    _, miss = app().read_import_data(_xlsx([["A", "B"], [1, 2]]))
    assert miss


def test_O07_kho_reader_full_width_with_bad_dimension():
    a = app()
    rows = [["No.", "PO date", "Customer", "PO No", "Supplier", "Name", "Specs", "Item Code", "Q'ty"],
            [1, "2026-11-01", "HE", "PO1", "KAMI", "Motor", "x", "C1", 3]]
    recs, info = a.read_kho_file(_xlsx(rows, dim="A1:B2"))
    assert recs and recs[0]["supplier_name"] == "KAMI" and recs[0]["qty"] == 3


def test_O08_file_that_failed_16_11():
    """Cấu trúc file anh Alex 16/11: sheet ẩn 'Sheet3' đứng đầu (bản cũ đọc sheet đầu -> mọi short_name 'N/A' -> 1 NCC 'N/A', No 23);
    sheet thật cột 'Supplier' = tên trên PO/Kho, short_name… toàn 'N/A'."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent / "e2e_import_ncc")); import mk_alex_form
    recs, info = app().read_partner_file(mk_alex_form.build(), "NCC")
    names = [r["short_name"] for r in recs]
    assert info["sheet"] == "Sheet1" and names == mk_alex_form.NAMES
    assert all(v != "N/A" for r in recs for v in r.values())
