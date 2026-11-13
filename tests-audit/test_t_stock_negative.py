"""T10: tồn kho âm + kiểm kê (erp_stock) và hook trong streamlit_app."""
import erp_stock as S

PK = lambda p: str(p or "").strip().upper()
KF = lambda code, partner="": "".join(ch for ch in str(code or "").upper() if ch.isalnum())


def bal(sup=(), cust=(), track=(), moves=()):
    return S.stock_balance(cust, sup, track, moves, KF, PK)


SUP = [{"po_number": "N1", "item_code": "ABC-01", "qty": 10, "qty_received": ""}]
TR = [{"order_type": "NCC", "po_no": "N1", "status": "Arrived"}]


def test_mode_default_warn():
    assert [S.stock_mode(v) for v in (None, "", "WARN", "block", " Block ", "xx")] == ["warn", "warn", "warn", "block", "block", "warn"]


def test_xuat_dung_ton_ok():
    b = bal(SUP, track=TR)
    assert b["ABC01"]["qty"] == 10
    assert S.issue_check(b, [{"item_code": "abc 01", "qty": 10}], KF, "block") == ("ok", [])


def test_xuat_vuot_1_warn_va_block():
    b = bal(SUP, track=TR)
    lv, sh = S.issue_check(b, [{"item_code": "ABC01", "qty": 11}], KF, "warn")
    assert lv == "warn" and sh == [{"Mã": "ABC01", "Tồn": 10, "Xuất": 11, "Tồn sau": -1}]
    assert S.issue_check(b, [{"item_code": "ABC01", "qty": 11}], KF, "block")[0] == "block"


def test_chua_ve_khong_tinh_nhap_va_rong():
    assert bal(SUP) == {}
    assert S.issue_check({}, [], KF, "block") == ("ok", [])
    assert S.issue_check({}, [{"item_code": "", "qty": 5}, {"item_code": "X", "qty": 0}], KF, "block") == ("ok", [])
    assert S.issue_check({}, [{"item_code": "X", "qty": 1}], KF, "warn")[0] == "warn"


def test_qty_received_rieng_va_am_bi_bo():
    sup = [{"po_number": "N1", "item_code": "A", "qty": 10, "qty_received": 4}, {"po_number": "N2", "item_code": "A", "qty": -3}]
    assert bal(sup, track=TR)["A"]["in"] == 4


def test_nhieu_kho_ma_chuan_hoa_va_cong_don_dong():
    sup = [{"po_number": "N1", "item_code": "ab-1", "qty": 3, "qty_received": ""}, {"po_number": "N2", "item_code": "AB 1", "qty": 2, "qty_received": 2}]
    cust = [{"po_number": "K1", "item_code": "Ab1", "qty": 4}, {"po_number": "K2", "item_code": "AB-1", "qty": 9}]
    b = bal(sup, cust, TR + [{"order_type": "KH", "po_no": "K1", "status": "Delivered"}])
    assert b["AB1"]["qty"] == 1                       # 5 nhập − 4 đã giao; K2 chưa giao không trừ
    lv, sh = S.issue_check(b, [{"item_code": "ab-1", "qty": 1}, {"item_code": "AB1", "qty": 1}], KF)
    assert lv == "warn" and sh[0]["Xuất"] == 2 and sh[0]["Tồn sau"] == -1


def test_bao_cao_ma_am():
    b = bal(cust=[{"po_number": "K1", "item_code": "Z", "qty": 2}, {"po_number": "K1", "item_code": "Y", "qty": 5}],
            track=[{"order_type": "KH", "po_no": "K1", "status": "Delivered"}])
    assert [r["Mã"] for r in S.negative_report(b)] == ["Y", "Z"]
    assert S.negative_report({}) == []


def test_kiem_ke_thua_thieu_duyet():
    b = bal(SUP, track=TR)
    rows = S.count_lines(b, [{"item_code": "ABC-01", "actual_qty": 7, "reason": "hỏng"}, {"item_code": "NEW", "actual_qty": 2},
                             {"item_code": "", "actual_qty": 1}, {"item_code": "Q", "actual_qty": ""}], KF, "KK1", "u", "2026-11-13")
    assert [(r["item_code"], r["system_qty"], r["diff"]) for r in rows] == [("ABC01", 10, -3), ("NEW", 0, 2)]
    mv = S.approve_moves(rows, "gd", "2026-11-13")
    assert [(m["item_code"], m["qty"], m["ref"]) for m in mv] == [("ABC01", -3, "KK1"), ("NEW", 2, "KK1")]
    after = bal(SUP, track=TR, moves=mv)
    assert after["ABC01"]["qty"] == 7 and after["NEW"]["qty"] == 2


def test_khong_duyet_va_khong_lech_khong_sinh_dong():
    rows = [{"count_id": "K", "item_code": "A", "diff": 5, "status": "rejected"}, {"count_id": "K", "item_code": "B", "diff": 0, "status": "pending"},
            {"count_id": "K", "item_code": "C", "diff": 1, "status": "approved"}]
    assert S.approve_moves(rows, "gd", "d") == []


def test_kiem_ke_trung_ma_giu_dong_sau():
    rows = S.count_lines({}, [{"item_code": "A", "actual_qty": 1}, {"item_code": "a", "actual_qty": 3}], KF, "K", "u", "d")
    assert len(rows) == 1 and rows[0]["actual_qty"] == 3


def test_app_fail_safe_khi_chua_chay_sql(A, monkeypatch):
    def _missing(t): raise RuntimeError("missing")
    monkeypatch.setitem(A._ns, "_table_probe", _missing)
    assert A._ns["stock_setting_mode"]() == "warn"
    assert A._ns["_stock_table_ok"]("crm_stock_moves") is False


def test_app_key_fn_qua_bi_danh(A):
    kf = A.stock_key_fn({A.norm_key("HEV-9"): [("SKU-1", "HEV", "HEV CODE")]})
    assert kf("hev 9", "HEV") == kf("SKU 1") == A.norm_key("SKU-1").upper() and kf("", "") == ""
