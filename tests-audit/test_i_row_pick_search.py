"""07/11 tự test toàn bộ tab (staging thật, Playwright) – lỗi tìm được và khoá lại:
RP01-03 bấm ô bất kỳ của dòng chọn được dòng (trước phải bấm đúng ô vuông nhỏ đầu dòng).
RS01-03 gõ đúng số PO: PO đó lên đầu kết quả (trước: TEST-S-N02 đứng trên TEST-S-PO02 vì N02 thuộc PO02).
TB01 Tracking: PO NCC quá 24h chưa đặt hiện 🔴 thay vì 🟢 'Còn 14 ngày'."""
import ast, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = "\n".join(_p.read_text(encoding="utf-8") for _p in [ROOT / "streamlit_app.py", *sorted((ROOT).glob("streamlit_tab_*.py"))])
sys.path.insert(0, str(ROOT))
import po_search_ui as ui


def _fn(name):
    node = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module([node], []), "x", "exec"), ns)
    return ns[name]


def test_RP01_sel_row_reads_row_or_cell():
    sel_row = _fn("sel_row")
    class S: rows, cells = [], [(3, "PO")]
    class E: selection = S
    assert sel_row(E) == 3
    assert sel_row({"selection": {"rows": [1], "cells": []}}) == 1
    assert sel_row({"selection": {"rows": [], "cells": [[2, "Khách"]]}}) == 2
    assert sel_row({"selection": {"rows": [], "cells": []}}) is None and sel_row({}) is None and sel_row(None) is None


def test_RP02_every_single_row_table_accepts_cell_click():
    assert 'selection_mode="single-row"' not in SRC, "bảng chọn dòng phải dùng ROW_PICK (bấm ô nào cũng chọn được)"
    assert SRC.count("selection_mode=ROW_PICK") >= 7
    assert 'ROW_PICK = ["single-row", "single-cell"]' in SRC


def test_RP03_no_direct_selection_rows_read():
    assert not re.search(r"\.selection\.rows|get\(\"selection\", \{\}\)\.get\(\"rows\"", SRC), "đọc dòng chọn qua sel_row() để nhận cả ô"


def test_RS01_exact_po_first():
    opts = ["TEST-S-N02", "TEST-S-PO02"]
    hits = [v for v in opts if ui.match("TEST-S-PO02", v + " " + ("TEST-S-PO02" if v == "TEST-S-N02" else ""))]
    hits.sort(key=lambda v: ui.rank("TEST-S-PO02", v))
    assert hits[0] == "TEST-S-PO02"


def test_RS02_rank_levels():
    assert ui.rank("po02", "TEST-S-PO02 · KHÁCH A") == 1
    assert ui.rank("test-s-po02", "TEST-S-PO02 · KHÁCH A · chờ HĐ") == 0
    assert ui.rank("TEST-S-PO02", "TEST-S-N02") == 2


def test_RS03_inline_copy_same_rule():
    for f in ("rank(q, str(display(v)))",):
        assert SRC.count(f) == 2, "pick_one và pick_many trong streamlit_app.py cùng xếp hạng"
    assert (ROOT / "po_search_ui.py").read_text(encoding="utf-8").count(f) == 2


def test_TB01_tracking_badge_order_wait():
    assert 'f"🔴 Chưa đặt hàng {int(_h)} giờ" if _h >= ORDER_CONFIRM_HOURS' in SRC


def test_TZ01_process_runs_in_vn_time():
    """Server Streamlit Cloud chạy UTC: 0h-7h sáng VN hạn 'Còn n ngày' lệch 1 ngày, nhật ký lệch 7 giờ -> đặt TZ=ICT-7 ngay đầu file."""
    head = SRC.split("import streamlit as st", 1)[0]
    assert 'environ["TZ"] = "ICT-7"' in head and "tzset()" in head
    import os, time, subprocess
    if not hasattr(time, "tzset"):
        import pytest
        pytest.skip("Runtime TZ assertion requires POSIX tzset; static timezone wiring checked above")
    out = subprocess.run([sys.executable, "-c", 'import os,time;os.environ["TZ"]="ICT-7";time.tzset();'
                          'from datetime import datetime as d;print(round((d.now()-d.utcnow()).total_seconds()/3600))'],
                         env={**os.environ, "TZ": "UTC"}, capture_output=True, text=True)
    assert out.stdout.strip() == "7"


def test_ME01_tracking_eta_counts_from_po_date():
    """PO nhập muộn (Ngày PO lùi): hạn tracking = ngày PO + leadtime, khớp hạn từng dòng / đếm ngược (trước tính từ hôm nay)."""
    assert SRC.count("max_eta(df[\"Leadtime\"].tolist(), now)") == 1 and SRC.count("max_eta(group[\"Leadtime\"].tolist(), now)") == 1
    assert "def max_eta(leadtimes, start=None)" in SRC


def test_SP01_supplier_payment_list_has_search():
    """Trả NCC: danh sách đợt chờ trả có ô tìm (PO NCC / PO khách / NCC / khách) như mọi danh sách.
    15/11 anh Alex: tìm chỉ lọc, còn 1 đợt vẫn KHÔNG tự mở form; tick dòng mới mở."""
    body = SRC.split("def render_supplier_payments", 1)[1].split("\ndef ", 1)[0]
    assert 'search_box("suppay_q"' in body and "if len(todo) == 1" not in body   # 15/11: lọc qua ô 🔍 chung
    assert "selected is None and len(todo) == 1" not in body


def test_QC01_receive_goods_opens_qc_for_that_po():
    """Nhận hàng xong -> bước tiếp QC: khung 🧪 QC tự mở, lọc đúng PO khách vừa nhận (trước: khung gập, phải tự tìm)."""
    assert SRC.count('_qc_open=safe_str(i0.get("customer_po")), _erp_section_tracking_qc=True') == 2
    assert 'st.session_state.get("_qc_open")' in SRC.split("def render_qc", 1)[1].split("\ndef ", 1)[0]


def test_SP02_supplier_terms_split_and_dates():
    """Bộ mẫu chuỗi đầy đủ 07/11: NCC 'T/T 50/50' bị ghi 'Trả 100%' ngay lúc đặt; PO nhiều dòng lấy ETA dòng đầu."""
    import re
    ns = {"re": re, "safe_str": lambda x: "" if x is None else str(x), "to_float": lambda x: float(x or 0)}
    for name in ("pay_term_pcts",):
        node = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module([node], []), "x", "exec"), ns)
    f = ns["pay_term_pcts"]
    assert f("T/T 50/50") == [50, 50] and f("30/70") == [30, 70] and f("30/30/40") == [30, 30, 40]
    assert f("30% deposit, 70% before delivery") == [30, 70] and f("NET 30") == [] and f("10-20 days") == [] and f("PI 12/11/2026") == []
    body = SRC.split("def supplier_pay_create", 1)[1].split("\ndef ", 1)[0]
    assert "ordered_at" in body and "order_date=_ord[po.upper()]" in body
    assert "ETA XA NHẤT" in SRC.split("def supplier_po_totals", 1)[1].split("\ndef ", 1)[0]
    assert "max(due, od)" in SRC.split("def supplier_pay_rows_for", 1)[1].split("\ndef ", 1)[0]   # đợt còn lại không đến hạn trước đợt cọc


def test_KD01_customer_po_due_is_earliest_open_line():
    """Anh Alex 07/11 chốt: hạn PO khách = dòng hàng CHƯA GIAO sớm nhất, mọi tab (Tracking, cảnh báo, Telegram, trang chủ V4)."""
    import datetime as dt, re as _re
    ns = {"safe_str": lambda x: "" if x is None else str(x), "norm_key": lambda x: _re.sub(r"\s+", "", str(x or "")).lower(),
          "po_key": lambda x: str(x or "").strip().upper(), "datetime": dt.datetime,
          "parse_po_date": lambda v: dt.date.fromisoformat(v) if v else None, "po_follow_rows": lambda: ([], "")}
    for name in ("kh_line_due", "trk_line_due"):
        node = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module([node], []), "x", "exec"), ns)
    fol = [{"po_no": "P1", "customer": "KH A", "deadline": "2026-10-13", "status": "pending"},
           {"po_no": "P1", "customer": "KH A", "deadline": "2026-10-31", "status": "pending"},
           {"po_no": "P1", "customer": "KH A", "deadline": "2026-10-01", "status": "delivered", "delivered_date": "2026-10-01"},
           {"po_no": "P1", "customer": "KH B", "deadline": "2026-12-01", "status": "pending"}]
    trk = [{"po_no": "P1", "partner": "KH A", "order_type": "KH", "status": "Waiting", "eta": "31/10/2026"},
           {"po_no": "P1", "partner": "KH B", "order_type": "KH", "status": "Waiting", "eta": "05/12/2026"},
           {"po_no": "N1", "partner": "NCC", "order_type": "NCC", "status": "Ordered", "eta": "20/10/2026"},
           {"po_no": "P2", "partner": "KH A", "order_type": "KH", "status": "Waiting", "eta": "09/11/2026"}]
    out = ns["trk_line_due"](trk, fol)
    assert [r["eta"] for r in out] == ["13/10/2026", "01/12/2026", "20/10/2026", "09/11/2026"]
    for anchor in ('trk = trk_line_due(fetch_all_rows("crm_tracking"))', 'for r in trk_line_due(data.get("tracking", []), data.get("follow", []))',
                   'df_track = pd.DataFrame(trk_line_due(', 'trk_line_due(_r))(_v4_rows("crm_tracking"))'):
        assert anchor in SRC, anchor


