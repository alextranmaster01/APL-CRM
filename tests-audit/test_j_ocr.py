"""07/11 Debug OCR (anh Alex: ảnh báo giá/PO rõ nét vẫn báo 'OCR không nhận ra dòng hàng nào').
Nguyên nhân: chỉ nhận đúng thứ tự cột SL-ĐVT-Giá-Tiền; báo giá NAMUGA là SL-Giá-ĐVT-Tiền, SL '1' bị đọc 'i'.
OC01 ảnh thật NAMUGA đọc đủ 7 dòng đúng SL/giá/tên; OC02 PO cũ (SL-ĐVT-Giá, cột mã, TOTAL) không hỏng;
OC03 RFQ không giá vẫn lấy dòng; OC04 giá USD thập phân; OC05 hàm tách dòng mọi thứ tự cột; OC06 quote_read_file (tab Báo giá) đi đúng đường OCR."""
import io, pathlib, shutil, pytest
from _load import app
FX = pathlib.Path(__file__).parent / "fixtures" / "ocr"
pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="cần tesseract (packages.txt)")


def _read(name):
    a = app(); f = io.BytesIO((FX / name).read_bytes()); f.name = name
    return a.read_po_file(f)


def test_OC01_namuga_quote_photo():
    df, msg = _read("bao_gia_namuga.jpg")
    assert len(df) == 7, msg
    assert list(df["qty"]) == [1, 5, 5, 3, 1, 1, 3]
    assert list(df["unit_price"]) == [32680000, 295000, 165000, 4950000, 18500000, 9500000, 1250000]
    names = list(df["name"])
    assert names[0] == "Quạt làm mát IT-35240TSMB" and names[1] == "Vòng bi 5203ZZ"
    assert names[3] == "Van điện từ 3QB119-C2NAHV FL386376" and names[6] == "Van điện từ ARJ210-M5BG"
    assert names[5] == "Bộ gioăng cao su bảo dưỡng máy bơm chân không"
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
