"""08/11 chuẩn bị lên main: (1) tính năng Đối chiếu CRM ↔ MISA (PR #162, chỉ có trên main) có trong staging và chạy đúng;
(2) Import Kho không còn bị khoá ngoài staging (chỉ chặn khi cấu hình lệch)."""
import io, pathlib
import pandas as pd

SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [pathlib.Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((pathlib.Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])


def _xlsx(rows):
    b = io.BytesIO(); pd.DataFrame(rows).to_excel(b, header=False, index=False); return b.getvalue()


def test_RM01_misa_sales_book_matches_crm(A):
    data = _xlsx([["SỔ CHI TIẾT BÁN HÀNG"], ["Từ ngày 01/10/2026 đến ngày 31/10/2026"],
                  ["Ngày hóa đơn", "Số hóa đơn", "Mã khách hàng", "Tên khách hàng", "Doanh số bán", "Tổng thanh toán"],
                  ["05/10/2026", "0000123", "KH01", "ACME", 1000000, 1080000], ["06/10/2026", "124", "KH01", "ACME", 500000, 540000],
                  ["Tổng cộng", "", "", "", 1500000, 1620000]])
    per, df = A.read_misa_book(data)
    assert per == "01/10/2026-31/10/2026" and len(df) == 2
    pays = [{"invoice_no": "123", "invoice_date": "2026-10-05", "partner": "ACME", "po_no": "PO1", "amount": 1080000}]
    r = A.misa_reconcile_sales(df, pays, [{"short_name": "ACME", "misa_code": "KH01"}], per)
    st = dict(zip(r["Số HĐ"].map(lambda v: str(v).lstrip("0")), r["Trạng thái"]))
    assert st == {"123": "✅ Khớp", "124": "Chỉ có trong MISA"}


def test_RM02_misa_ar_diff(A):
    misa = pd.DataFrame([{"makhachhang": "KH01", "tenkhachhang": "ACME", "soducuoikyno": 2000000, "soducuoikyco": 0}])
    pays = [{"invoice_no": "1", "partner": "ACME", "amount": 1500000, "payment_status": ""}]
    r = A.misa_reconcile_ar(misa, pays, [{"short_name": "ACME", "misa_code": "KH01"}])
    assert r.iloc[0]["Chênh"] == 500000


def test_RM03_misa_screen_wired():
    assert "render_misa_reconcile()" in SRC and SRC.count("def render_misa_reconcile") == 1


def test_RM04_kho_import_not_locked_to_staging():
    assert "Import chỉ được phép trong Supabase APL-CRM-STAGING" not in SRC
    assert 'lower() == "staging"' in SRC and "Cấu hình lệch" in SRC
