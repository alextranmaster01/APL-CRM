"""27/11 Dải tab viên thuốc (erp_sub_tabs): 1 trang/lần, open_tabs ≤5, đóng tab lùi về tab trước, không lỗi khi rỗng."""
import sys, types
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import erp_sub_tabs as S

PAGES = ["Việc hôm nay", "Báo giá", "Quản lý PO", "Master data", "Tracking", "Dự án", "Kho hàng", "Chi phí", "Dashboard"]


@pytest.fixture(autouse=True)
def _giu_st_that():
    real = S.st
    yield
    S.st = real


def fresh(nav="Báo giá", qp=None):
    S.st = types.SimpleNamespace(session_state={"main_nav": nav}, query_params=dict(qp or {}))
    return S.st.session_state


def run(s): return S.sanitize(s["main_nav"], PAGES, "Việc hôm nay")


def test_mo_lan_dau_chi_1_tab():
    s = fresh(); assert run(s) == ["Báo giá"] and s["active_tab"] == "Báo giá"


def test_menu_trai_them_tab_va_chuyen_qua_lai():
    s = fresh(); run(s)
    S.nav_click("Master data"); run(s); S.nav_click("Quản lý PO"); run(s)
    assert s["open_tabs"] == ["Báo giá", "Master data", "Quản lý PO"] and s["active_tab"] == "Quản lý PO"
    S.go("Báo giá"); run(s)
    assert s["active_tab"] == "Báo giá" and s["open_tabs"] == ["Báo giá", "Master data", "Quản lý PO"]


def test_dong_tab_lui_ve_tab_truoc_va_con_1_tab_khong_loi():
    s = fresh(); run(s)
    for p in ("Master data", "Quản lý PO"): S.nav_click(p); run(s)
    S.close("Quản lý PO"); run(s); assert s["active_tab"] == "Master data"
    S.close("Master data"); run(s); assert s["active_tab"] == "Báo giá" and s["open_tabs"] == ["Báo giá"]
    S.close("Báo giá"); run(s); assert s["active_tab"] == "Việc hôm nay" and s["open_tabs"] == ["Việc hôm nay"]
    S.close("Không có"); run(s)


def test_dong_tab_khong_active_giu_trang_dang_xem():
    s = fresh(); run(s); S.nav_click("Tracking"); run(s)
    S.close("Báo giá"); run(s); assert s["active_tab"] == "Tracking" and s["open_tabs"] == ["Tracking"]


def test_toi_da_5_tab_khong_trung():
    s = fresh(); run(s)
    for p in ("Master data", "Quản lý PO", "Tracking", "Dự án", "Kho hàng", "Master data"): S.nav_click(p); run(s)
    assert len(s["open_tabs"]) == 5 and len(set(s["open_tabs"])) == 5 and s["active_tab"] == "Master data"


def test_f5_giu_dai_tab_qua_url():
    s = fresh(); run(s); S.nav_click("Master data"); run(s)
    qp = S.st.query_params; assert qp["tabs"] == "Báo giá~Master data"
    s = fresh("Master data", qp); assert run(s) == ["Báo giá", "Master data"]


def test_chi_ve_trang_dang_xem():
    assert len(list(S.page_slot("Báo giá", "Báo giá"))) == 1
    assert list(S.page_slot("Master data", "Báo giá")) == []


def test_app_moi_khoi_trang_dung_page_slot():
    src = Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8")
    for p in ("Chi phí", "Trung tâm công việc", "Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Tracking", "Master data", "Dự án", "Hóa đơn & Chứng từ", "Người dùng"):
        assert f'for _ in _page_slot("{p}"):' in src, p
    assert "apl_sub_drawer" not in Path(S.__file__).read_text(encoding="utf-8")   # không còn khung phụ / 2 trang cùng lúc
