"""T05 – Duyệt báo giá lãi thấp: tắt -> như cũ; dưới/trên/bằng ngưỡng; sửa sau duyệt; Sales tự duyệt bị chặn."""
import json
import pytest
import quote_approval as QA

ON = [{"key": "quote_approval_enabled", "value": "true"}, {"key": "quote_approval_min_pct", "value": "10"}]


def row(code, total, profit, unit=None):
    return {"Item code": code, "Item name": "N", "Specs": "", "Q'ty": 1, "Unit price(VND)": unit or total,
            "AP price(VND)": 0, "Buying price(VND)": total - profit, "Total price(VND)": total, "Profit(VND)": profit}


def ok(c, q, rows):
    return QA.make_decision(c, q, rows, True, "", "gd", "Giám đốc", "2026-11-13 10:00:00")


def test_tat_mac_dinh_nhu_cu():
    for s in ([], [{"key": "quote_approval_enabled", "value": "false"}, {"key": "quote_approval_min_pct", "value": "10"}],
              [{"key": "quote_approval_enabled", "value": "true"}],                       # thiếu ngưỡng -> tắt
              [{"key": "quote_approval_enabled", "value": "true"}, {"key": "quote_approval_min_pct", "value": "abc"}]):
        cfg = QA.config(s)
        assert not cfg["enabled"]
        rows = [row("A", 100, -50)]
        assert not QA.needs_approval(rows, cfg) and QA.can_send(rows, cfg, [], "K", role="Sales")
        assert QA.pending_quotes([{"customer": "K", "quote_no": "Q1", "total_price_vnd": 100, "profit_vnd": -5}], cfg, []) == []


@pytest.mark.parametrize("profit,need", [(9.99, True), (10, False), (10.01, False), (0, True), (-30, True)])
def test_duoi_tren_bang_nguong(profit, need):
    cfg = QA.config(ON); rows = [row("A", 100, profit)]
    assert QA.needs_approval(rows, cfg) is need
    assert QA.can_send(rows, cfg, [], "K", role="Sales") is (not need)
    assert QA.status(rows, cfg, [], "K", "Q1") == (QA.PENDING if need else QA.NOT_NEEDED)


def test_tong_va_dong_rong_gia_ban_0():
    cfg = QA.config(ON)
    assert QA.total_pct([]) is None and not QA.needs_approval([], cfg)
    assert not QA.needs_approval([row("A", 0, 0)], cfg)                       # chưa có giá bán: không xét
    rows = [row("A", 100, 5), row("B", 100, 20)]                             # tổng 12.5% ≥ 10, dòng A 5%
    assert not QA.needs_approval(rows, cfg)
    assert QA.needs_approval(rows, QA.config(ON + [{"key": "quote_approval_scope", "value": "line"}]))
    assert QA.total_pct([{"total_price_vnd": "1,000", "profit_vnd": "50"}]) == 5.0   # dòng DB, số dạng chữ


def test_duyet_roi_sua_gia_ve_cho_duyet():
    cfg = QA.config(ON); rows = [row("A", 100, 5)]
    appr = [ok("Hansol", "Q1", rows)]
    assert QA.status(rows, cfg, appr, "hansol", "q1") == QA.APPROVED
    assert QA.can_send(rows, cfg, appr, "Hansol", role="Sales")              # bảng tính đang mở khớp bản đã duyệt
    edited = [row("A", 100, 6, unit=101)]                                    # vẫn < 10% nhưng đã sửa giá
    assert QA.status(edited, cfg, appr, "Hansol", "Q1-R1") == QA.PENDING
    assert not QA.can_send(edited, cfg, appr, "Hansol", role="Sales")
    assert not QA.can_send(rows, cfg, appr, "Khach khac", role="Sales")      # duyệt cho khách khác không dùng được


def test_tu_choi_bat_buoc_ly_do_va_quyet_dinh_moi_nhat():
    cfg = QA.config(ON); rows = [row("A", 100, 5)]
    with pytest.raises(ValueError): QA.make_decision("K", "Q1", rows, False, "  ", "gd", "Giám đốc", "t")
    rej = QA.make_decision("K", "Q1", rows, False, "Lãi thấp quá", "gd", "Giám đốc", "2026-11-13 09:00:00")
    assert QA.status(rows, cfg, [rej], "K", "Q1") == QA.REJECTED and not QA.can_send(rows, cfg, [rej], "K", "Q1", "Sales")
    later = ok("K", "Q1", rows)
    assert QA.status(rows, cfg, [rej, later], "K", "Q1") == QA.APPROVED
    rej2 = dict(rej, decided_at="2026-11-13 11:00:00")
    assert not QA.can_send(rows, cfg, [later, rej2], "K", role="Sales")      # từ chối sau cùng thắng


def test_sales_tu_duyet_bi_chan():
    rows = [row("A", 100, 5)]
    for role in ("Sales", "Kế toán", "Admin", ""):
        with pytest.raises(PermissionError): QA.make_decision("K", "Q1", rows, True, "", "s1", role, "t")
    assert QA.can_send(rows, QA.config(ON), [], "K", role="Giám đốc")


def test_danh_sach_cho_duyet_ban_moi_nhat():
    cfg = QA.config(ON)
    def log(q, profit, cust="K", hid="H"):
        fd = [row("A", 100, profit)]
        return {"history_id": hid, "customer": cust, "quote_no": q, "date": "2026-11-13", "created_by": "s1",
                "total_price_vnd": 100, "profit_vnd": profit, "config_data": json.dumps({"full_data": fd})}
    logs = [log("Q1", 5), log("Q1-R1", 6), log("Q2", 50), log("Q3", 1, hid="IMP-1"), log("Q4", 2, cust="L")]
    pend = QA.pending_quotes(logs, cfg, [])
    assert {(p["customer"], p["quote_no"]) for p in pend} == {("L", "Q4"), ("K", "Q1-R1")}   # bỏ Q1 cũ, Q2 đủ lãi, IMP-
    appr = [ok("K", "Q1-R1", [row("A", 100, 6)])]
    assert {p["quote_no"] for p in QA.pending_quotes(logs, cfg, appr)} == {"Q4"}


def test_app_noi_quyen_va_tat_khi_chua_chay_sql(A):
    assert A.PERMS["approve_quote"] == {"Giám đốc"}
    assert A.can("approve_quote", "Giám đốc") and not A.can("approve_quote", "Sales")
    assert A.qa_cfg()["enabled"] is False                                    # chưa có bảng -> tắt, như cũ
