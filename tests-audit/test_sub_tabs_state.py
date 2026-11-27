"""27/11 Thanh tab phụ kiểu Chrome (erp_sub_tabs): 4 tình huống liên động + luật không trùng tab chính."""
import sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
import erp_sub_tabs as S


@pytest.fixture(autouse=True)
def _giu_st_that():
    real = S.st
    yield
    S.st = real

PAGES = ["Việc hôm nay", "Báo giá", "Quản lý PO", "Master data", "Tracking", "Dự án", "Kho hàng", "Chi phí", "Dashboard"]


def fresh(nav="Báo giá", qp=None):
    S.st = types.SimpleNamespace(session_state={"main_nav": nav}, query_params=dict(qp or {}))
    return S.st.session_state


def test_t1_lan_dau_rong_khong_loi():
    s = fresh()
    assert S.sanitize("Báo giá", PAGES) is None
    assert s["sub_tabs"] == [] and s["active_sub_tab"] is None and s["sub_drawer_expanded"] is False
    assert s["primary_tab"] == "Báo giá"


def test_t2_menu_trai_mo_tab_phu_khong_roi_trang_chinh():
    s = fresh()
    S.nav_click("Master data")
    assert s["main_nav"] == "Báo giá" and s["sub_tabs"] == ["Master data"]
    assert S.sanitize("Báo giá", PAGES) == "Master data"
    S.bar_click("Master data"); assert S.sanitize("Báo giá", PAGES) is None      # bấm lại = thu gọn
    S.bar_click("Master data"); assert S.sanitize("Báo giá", PAGES) == "Master data"
    S.close_sub("Master data")
    assert s["main_nav"] == "Báo giá" and S.sanitize("Báo giá", PAGES) is None


def test_t4_dong_het_tab_phu_ve_none():
    s = fresh()
    for p in ("Master data", "Quản lý PO", "Tracking"): S.nav_click(p)
    S.close_sub("Quản lý PO"); assert s["active_sub_tab"] == "Tracking"
    S.close_sub("Tracking"); assert s["active_sub_tab"] == "Master data"
    S.close_sub("Master data"); S.close_sub("Master data")   # đóng thừa không lỗi
    assert s["sub_tabs"] == [] and s["active_sub_tab"] is None and s["sub_drawer_expanded"] is False
    assert S.sanitize("Báo giá", PAGES) is None


def test_toi_da_4_va_khong_trung_tab_chinh():
    s = fresh()
    for p in ("Master data", "Quản lý PO", "Tracking", "Dự án", "Kho hàng", "Báo giá"): S.nav_click(p)
    assert len(s["sub_tabs"]) == 4 and "Báo giá" not in s["sub_tabs"] and s["active_sub_tab"] == "Kho hàng"
    s["sub_tabs"].append("Báo giá"); s["active_sub_tab"] = "Báo giá"   # cố tình trùng -> sanitize bỏ
    assert S.sanitize("Báo giá", PAGES) is None and "Báo giá" not in s["sub_tabs"]


def test_trang_khong_nhap_lieu_dieu_huong_binh_thuong_va_viec_hom_nay_khong_lam_tab_phu():
    s = fresh("Dashboard")
    S.nav_click("Tracking"); assert s["main_nav"] == "Tracking" and s["sub_tabs"] == []
    s = fresh("Báo giá"); S.nav_click("Việc hôm nay"); assert s["main_nav"] == "Việc hôm nay"


def test_dua_tab_phu_len_trang_chinh_va_chuyen_trang_noi_bo_khong_mat_trang_chinh():
    s = fresh(); S.sanitize("Báo giá", PAGES); S.nav_click("Master data")
    S.promote("Master data")
    assert s["main_nav"] == "Master data" and s["sub_tabs"] == ["Báo giá"] and S.sanitize("Master data", PAGES) is None
    s = fresh(); S.sanitize("Báo giá", PAGES)
    s["main_nav"] = "Quản lý PO"                      # nút "➡ Quản lý PO" bên trong trang Báo giá
    S.sanitize("Quản lý PO", PAGES); assert s["sub_tabs"] == ["Báo giá"]


def test_f5_giu_thanh_tab_qua_url():
    s = fresh(); S.sanitize("Báo giá", PAGES); S.nav_click("Master data"); S.nav_click("Tracking")
    S.sanitize("Báo giá", PAGES); qp = S.st.query_params
    assert qp["sub"] == "Master data~Tracking"
    s = fresh(qp=qp); assert S.sanitize("Báo giá", PAGES) is None and s["sub_tabs"] == ["Master data", "Tracking"]
    s["sub_tabs"].clear(); S.sanitize("Báo giá", PAGES); assert "sub" not in S.st.query_params


def test_page_slot_chi_ve_trang_chinh_hoac_tab_phu():
    import contextlib
    box = contextlib.nullcontext()
    assert len(list(S.page_slot("Báo giá", "Báo giá", "Master data", box))) == 1
    assert len(list(S.page_slot("Master data", "Báo giá", "Master data", box))) == 1
    assert list(S.page_slot("Tracking", "Báo giá", "Master data", box)) == []
    assert list(S.page_slot("Master data", "Báo giá", None, None)) == []


def test_app_moi_khoi_trang_dung_page_slot():
    src = Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(encoding="utf-8")
    for p in ("Chi phí", "Trung tâm công việc", "Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Tracking", "Master data", "Dự án", "Hóa đơn & Chứng từ", "Người dùng"):
        assert f'for _ in _page_slot("{p}"):' in src, p
