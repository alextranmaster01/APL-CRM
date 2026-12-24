"""23/12 anh Alex: Repeat order – dựng dòng PO mới từ PO cũ."""
import json

import erp_po_repeat as RPT

COLS = dict(logo_col="Logo", decl_col="Khai báo", cat_col="Loại hàng")


def order(code, qty, unit, specs="", **kw):
    return {"item_code": code, "item_name": "Van", "specs": specs, "qty": qty, "unit_price": unit, "has_logo": "Có logo", "customs_method": "DHL", **kw}


def saved(code, qty, buy, specs="", **kw):
    return {"Item code": code, "Item name": "Van", "SPECS": specs, "Q'ty": qty, "Buying price(VND)": buy, "Unit price(VND)": 1, "Supplier": "SMC", **kw}


def test_gia_ban_theo_PO_khach_gia_mua_theo_bang_luu():
    r, = RPT.source_lines([order("A", 2, 150)], [saved("A", 2, 100)], [], **COLS)
    assert (r["Unit price(VND)"], r["Buying price(VND)"], r["Supplier"], r["Logo"], r["Khai báo"]) == (150, 100, "SMC", "Có logo", "DHL")


def test_original_va_copy_cung_ma_khong_lan_gia():
    orders = [order("A", 1, 900, "DN20 [Copy]"), order("A", 1, 1500, "DN20 [Original]")]
    a, b = RPT.source_lines(orders, [saved("A", 1, 1000, "DN20 [Original]"), saved("A", 1, 300, "DN20 [Copy]")], [], **COLS)
    assert (a["Buying price(VND)"], b["Buying price(VND)"]) == (300, 1000)


def test_hai_dong_trung_hang_khac_so_luong():
    a, b = RPT.source_lines([order("A", 5, 90), order("A", 1, 100)], [saved("A", 1, 70), saved("A", 5, 60)], [], **COLS)
    assert (a["Buying price(VND)"], b["Buying price(VND)"]) == (60, 70)


def test_khong_co_bang_luu_thi_lay_tu_PO_NCC():
    sup = {"item_code": "A", "item_name": "Van", "specs": "", "qty": 2, "supplier": "OMRON", "buying_price_rmb": 10, "exchange_rate": 3500, "leadtime": "3 weeks"}
    r, = RPT.source_lines([order("A", 2, 150)], [], [sup], **COLS)
    assert (r["Buying price(RMB)"], r["Buying price(VND)"], r["Supplier"], r["Leadtime"]) == (10, 35000, "OMRON", "3 weeks")


def test_doi_so_luong_giu_don_gia_tien_ca_dong_theo_ty_le():
    old = saved("A", 2, 100, Transportation=50, **{"_manual": '["End user(%)"]', "End user(%)": 30, "_bg_qty": 2,
                                                   "__formulas": json.dumps({"Unit price(VND)": "=AP*2/QTY", "Khác": "=1"})})
    n = RPT.new_line(old, 1, "PO-1", 6, 100)
    assert (n["Q'ty"], n["Buying price(VND)"], n["Transportation"], n["End user(%)"], n["_bg_qty"]) == (6, 100, 150, 90, 0)
    assert json.loads(n["__formulas"]) == {"Khác": "=1"} and "PO-1" in n["Cảnh báo"]
    assert old["Q'ty"] == 2 and old["Transportation"] == 50


def test_go_gia_mua_moi_bo_gia_RMB_cu():
    old = saved("A", 1, 35000, **{"Buying price(RMB)": 10, "Exchange rate": 3500})
    assert RPT.new_line(old, 1, "P", 1, 35000)["Buying price(RMB)"] == 10
    n = RPT.new_line(old, 1, "P", 1, 40000)
    assert (n["Buying price(VND)"], n["Buying price(RMB)"], n["Exchange rate"]) == (40000, 0, 0)


def test_thieu_gi_hoi_nay():
    bad = {"No": 1, "Item code": "A", "Q'ty": 0, "Supplier": "UNKNOWN"}
    out = " ".join(RPT.problems([bad], logo_opts=["Có logo"], decl_opts=["DHL"], logo_col="Logo", decl_col="Khai báo"))
    assert all(t in out for t in ("SL", "giá mua", "nhà cung cấp", "Logo", "Khai báo"))
    ok = saved("A", 1, 5, Logo="Có logo", **{"Khai báo": "DHL"})
    assert RPT.problems([ok], logo_opts=["Có logo"], decl_opts=["DHL"], logo_col="Logo", decl_col="Khai báo") == []


def test_so_tam_chi_nguoi_tao_duoc_thay():
    assert RPT.own_temp("TAM-20261223-AB", ["lan", "Lan"], "lan")
    assert not RPT.own_temp("TAM-20261223-AB", ["lan", "minh"], "lan")
    assert not RPT.own_temp("TAM-20261223-AB", [], "lan") and not RPT.own_temp("PO-1", ["lan"], "lan") and not RPT.own_temp("TAM-1", [""], "")
