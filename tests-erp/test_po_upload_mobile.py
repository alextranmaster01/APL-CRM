"""27/11: Upload PO khách trên điện thoại – uploader không được nằm trong st.popover (đóng khi mở trình chọn file)."""
import pathlib, re

SRC = (pathlib.Path(__file__).resolve().parents[1] / "streamlit_tab_po.py").read_text(encoding="utf-8")


def test_upload_po_khong_nam_trong_popover():
    assert re.search(r'c_in3 = st\.expander\("📎 Tải file PO"', SRC)
    assert 'c_in3.file_uploader("Upload PO' in SRC and "c_in3 = po_import" not in SRC


def test_file_khong_duoi_lay_duoi_tu_mime():
    assert "mimetypes.guess_extension(f.type" in SRC
