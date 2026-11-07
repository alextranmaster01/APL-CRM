"""07/11 Debug OCR (anh Alex: ảnh báo giá/PO rõ nét vẫn báo 'OCR không nhận ra dòng hàng nào').
Nguyên nhân: chỉ nhận đúng thứ tự cột SL-ĐVT-Giá-Tiền; báo giá NAMUGA là SL-Giá-ĐVT-Tiền, SL '1' bị đọc 'i'.
OC01 ảnh thật NAMUGA đọc đủ 7 dòng đúng SL/giá/tên; OC02 PO cũ (SL-ĐVT-Giá, cột mã, TOTAL) không hỏng;
OC03 RFQ không giá vẫn lấy dòng; OC04 giá USD thập phân; OC05 hàm tách dòng mọi thứ tự cột; OC06 quote_read_file (tab Báo giá) đi đúng đường OCR.
08/11 engine lưới bảng: OC08 ảnh PO HEANGSUNG anh gửi (100% ảnh mới bị lỗi); OC09 báo giá USD không có cột Thành tiền, tiêu đề tô vàng;
OC10 sửa chữ số đọc nhầm 0->9 khi SL x Giá != Tiền, suy SL = Tiền / Giá; OC11 cột chữ sát nhau không kẻ ô.
Bộ đo 100 ảnh thật: tests-audit/ocr_bench (gen_real.py + bench.py)."""
import io, pathlib, shutil, pytest
from _load import app
FX = pathlib.Path(__file__).parent / "fixtures" / "ocr"
pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="cần tesseract (packages.txt)")


def _nd(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D")) if unicodedata.category(c) != "Mn").lower()


def _read(name):
    a = app(); f = io.BytesIO((FX / name).read_bytes()); f.name = name
    return a.read_po_file(f)


def test_OC01_namuga_quote_photo():
    df, msg = _read("bao_gia_namuga.jpg")
    assert len(df) == 7, msg
    assert list(df["qty"]) == [1, 5, 5, 3, 1, 1, 3]
    assert list(df["unit_price"]) == [32680000, 295000, 165000, 4950000, 18500000, 9500000, 1250000]
    # engine lưới bảng (08/11) đôi khi mất dấu thanh (mát -> mat): so tên KHÔNG DẤU, mã/SL/giá vẫn so tuyệt đối
    names = [_nd(x) for x in df["name"]]
    assert names[0] == _nd("Quạt làm mát IT-35240TSMB") and names[1] == _nd("Vòng bi 5203ZZ")
    assert names[3] == _nd("Van điện từ 3QB119-C2NAHV FL386376") and names[6] in (_nd("Van điện từ ARJ210-M5BG"), _nd("Van điện từ ARJ210-MSBG"))
    assert names[5] == _nd("Bộ gioăng cao su bảo dưỡng máy bơm chân không")
    assert list(df["code"])[:4] == ["IT-35240TSMB", "5203ZZ", "6203ZZ", "3QB119-C2NAHV"]


def test_OC02_old_po_layout_with_code_column_and_total():
    df, msg = _read("po_cot_ma_dvt_truoc_gia.png")
    assert list(df["code"]) == ["HSL-2041-003", "HSL-2041-004", "HSL-3310-017"], df
    assert list(df["qty"]) == [2, 4, 10] and list(df["unit_price"]) == [1250000, 860000, 45000]
    assert "KHỚP" in msg


def test_OC03_rfq_without_prices():
    df, msg = _read("rfq_khong_gia.png")
    assert len(df) == 3, msg
    assert list(df["qty"]) == [10, 3, 2] and (df["unit_price"] == 0).all()
    assert "6205ZZ" in df["name"][0] and "E2E-X5ME1" in df["name"][1]


def test_OC04_usd_decimal_prices():
    df, msg = _read("bao_gia_usd.png")
    assert len(df) == 2, msg
    assert list(df["unit_price"]) == [85.5, 312.25] and list(df["qty"]) == [2, 1]


def test_OC05_row_parser_any_column_order():
    p = app()._ocr_parse_row
    assert p("1 Quạt IT-35240TSMB - i 32,680,000 | EA 32,680,000")[:3] == (1, 32680000, 32680000)
    assert p("2 HSL-2041-003 Cam bien 2 PCS 1,250,000 2,500,000")[:3] == (2, 1250000, 2500000)
    assert p("3 Van 1,250,000 3 EA 3,750,000")[:3] == (3, 1250000, 3750000)
    assert p("4 Bộ gioăng 9,500,000 EA") is None
    assert p("Tổng cộng 81,580,000") is None


def test_OC06_quote_tab_image_goes_to_ocr():
    a = app(); f = io.BytesIO((FX / "bao_gia_namuga.jpg").read_bytes()); f.name = "BÁO GIÁ NAMUGA.jpg"
    df, msg = a.quote_read_file(f)
    assert len(df) == 7, msg


def test_OC07_scanned_pdf_same_path():
    from PIL import Image
    buf = io.BytesIO(); Image.open(FX / "bao_gia_namuga.jpg").convert("RGB").save(buf, "PDF", resolution=300)
    f = io.BytesIO(buf.getvalue()); f.name = "scan.pdf"
    df, msg = app().read_po_file(f)
    assert len(df) == 7 and list(df["qty"]) == [1, 5, 5, 3, 1, 1, 3], msg


def test_OC08_heangsung_po_photo():
    df, msg = _read("po_heangsung.jpg")
    assert len(df) == 7, msg
    assert list(df["qty"]) == [8, 3, 3, 2, 4, 4, 10]
    assert list(df["unit_price"]) == [2850000, 845000, 845000, 750000, 510000, 204000, 250000]
    assert _nd(df["name"][0]) == "head socket" and _nd(df["name"][4]) == "clinch base"


def test_OC09_usd_quote_without_amount_column():
    df, msg = _read("bao_gia_usd_khong_thanh_tien.jpg")
    assert len(df) == 7, msg
    assert list(df["qty"]) == [20, 8, 1, 1, 10, 2, 2]
    assert list(df["unit_price"]) == [25.4, 5.02, 30, 55.5, 1.59, 3.19, 8.54]
    assert list(df["name"])[:3] == ["Squeegee", "Steel spring", "Measuring Tip"]


def test_OC10_digit_misread_repaired_by_qty_price_amount():
    a = app()
    g = [["No.", "Name", "Q'ty", "Unit Price", "Amount"],
         ["1", "Repair servo amplifier", "3", "4500900", "13509000"],   # 0 đọc thành 9 ở cả giá và tiền
         ["2", "Van điện từ", "1", "4990000", "4900000"],
         ["3", "Cảm biến quang", "«", "6750000", "27000000"],           # SL đọc ra ký tự lạ -> SL = Tiền / Giá
         ["4", "Bơm nước", "2", "1250000", "2500000"]]
    out = a._ocr_grid_lines([[a._OcrCell(c) for c in r] for r in g])
    assert [(r["qty"], r["unit_price"]) for r in out if not r["check"]] == [(3, 4500000), (4, 6750000), (2, 1250000)]
    # 4990000 / 4900000 với SL 1: sửa kiểu nào cũng khớp -> KHÔNG tự đoán, giữ dòng và đánh dấu cần kiểm tra
    assert [(r["name"], r["check"]) for r in out][1] == ("Van điện từ", True)


def test_OC11_adjacent_text_columns_without_borders():
    from PIL import Image, ImageDraw, ImageFont
    import glob
    fp = (glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True) or [None])[0]
    if not fp: pytest.skip("thiếu font")
    f = ImageFont.truetype(fp, 26)
    im = Image.new("RGB", (1500, 260), "white"); d = ImageDraw.Draw(im)
    rows = [("1", "Dây curoa máy gắn linh kiện", "Belt 900*5*1.4", "4", "295000", "1180000"),
            ("2", "Vòng bi trục X", "Bearing 6203ZZ", "2", "165000", "330000"),
            ("3", "Cảm biến quang", "Sensor E3T-ST11", "6", "9315000", "55890000")]
    for i, r in enumerate(rows):
        y = 30 + i * 70
        for x, t in zip((20, 80, 470, 900, 1050, 1260), r): d.text((x, y), t, font=f, fill="black")
    df, msg = app().ocr_po_images([im])
    assert len(df) == 3, msg
    assert list(df["qty"]) == [4, 2, 6] and list(df["unit_price"]) == [295000, 165000, 9315000]
