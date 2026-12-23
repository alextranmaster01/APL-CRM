"""d49 (06/11): Báo giá > Lịch sử > chuyển sang Quản lý PO: giá Kho mới nhất khác giá mua trong báo giá
-> người dùng chọn giá. Giá bán / AP giữ như báo giá để 'Đối chiếu BG' vẫn khớp."""
import json
import pandas as pd

P0 = {"end": 0, "buy": 0, "tax": 0, "vat": 0, "pay": 0, "mgmt": 0, "trans": 0, "rate": 0, "round_step": 0}
QH = {"buying_price_rmb": 100, "exchange_rate": 3500, "buying_price_vnd": 350000, "date": "2026-05-01", "leadtime": "4 tuần"}
KHO = {"buying_price_rmb": 120, "exchange_rate": 3600, "buying_price_vnd": 0, "supplier_name": "NCC B", "po_date": "2026-10-20"}


def po_row(forms=None):
    return {"No": 1, "Cảnh báo": "✓ Khớp báo giá BG-1 | ⚖️ Giá Kho mới nhất khác báo giá – chọn giá mua", "Q'ty": 2,
            "Buying price(RMB)": 100.0, "Exchange rate": 3500.0, "Buying price(VND)": 350000.0,
            "AP price(VND)": 420000.0, "Unit price(VND)": 500000.0, "Supplier": "NCC A",
            "__formulas": json.dumps(forms or {"AP price(VND)": "=BUY*1.2", "Buying price(VND)": "=RMB*RATE"})}


def test_PB01_quote_option_shape(A):
    q = A.quote_buy_option(QH, "NCC A")
    assert A.kho_buy_vnd(q) == 350000 and q["supplier_name"] == "NCC A"
    assert str(A.kho_row_date(q)) == "2026-05-01"


def test_PB02_needs_choice_on_price_or_supplier(A):
    q = A.quote_buy_option(QH, "NCC A")
    assert A.po_buy_needs_choice(q, KHO)                                         # giá khác
    assert A.po_buy_needs_choice(q, dict(q, supplier_name="NCC B"))              # cùng giá, khác NCC
    assert not A.po_buy_needs_choice(q, dict(q, supplier_name=" ncc a "))        # trùng giá + NCC
    assert not A.po_buy_needs_choice(q, dict(q, supplier_name=""))               # kho không có NCC: không hỏi
    assert not A.po_buy_needs_choice(q, None)
    assert not A.po_buy_needs_choice(A.quote_buy_option({}, "NCC A"), KHO)       # báo giá chưa có giá mua: dùng luồng điền thiếu cũ


def test_PB03_cells_same_frame_as_quote_card(A):
    import datetime as dt
    c = A.buy_option_cells(KHO, dt.date(2026, 11, 6))
    assert c == {"Giá mua (RMB)": 120.0, "Tỷ giá": 3600.0, "Giá mua (VND)": "432,000", "NCC": "NCC B",
                 "Ngày giá": "20/10/2026", "Cách đây": "17 ngày"}


def test_PB04_apply_kho_keeps_selling_and_ap(A):
    df = pd.DataFrame([po_row()])
    assert A.po_apply_buy_choice(df, "1", KHO) == 1
    r = df.iloc[0]
    assert (r["Buying price(RMB)"], r["Exchange rate"], r["Buying price(VND)"], r["Supplier"]) == (120, 3600, 432000, "NCC B")
    f = json.loads(r["__formulas"])
    assert "Buying price(VND)" not in f and f["AP price(VND)"] == "=420000.0" and f["Unit price(VND)"] == "=500000.0"
    assert "⚖️" not in r["Cảnh báo"] and "✔️ Chọn giá Kho 432,000 – NCC B 20/10/2026" in r["Cảnh báo"]
    # tính lại theo đúng công thức báo giá: AP / Unit không đổi dù giá mua tăng
    q = {"Q'ty": 2, "Buying price(RMB)": 120, "Exchange rate": 3600, "Buying price(VND)": 432000, "AP price(VND)": 420000,
         "Unit price(VND)": 500000, "__formulas": f, "__explicit_unit_formula": True}
    out = A.quote_calculate(pd.DataFrame([q]), P0).iloc[0]
    assert out["AP price(VND)"] == 420000 and out["Unit price(VND)"] == 500000 and out["Total buying price(VND)"] == 864000


def test_PB05_keep_quote_changes_no_number(A):
    df = pd.DataFrame([po_row()]); before = df.copy()
    A.po_apply_buy_choice(df, 1, A.quote_buy_option(QH, "NCC A"), keep=True)
    for c in ("Buying price(RMB)", "Exchange rate", "Buying price(VND)", "AP price(VND)", "Unit price(VND)", "Supplier", "__formulas"):
        assert df.at[0, c] == before.at[0, c]
    assert "⚖️" not in df.at[0, "Cảnh báo"] and "✔️ Chọn giá báo giá 350,000 – NCC A" in df.at[0, "Cảnh báo"]


def test_PB06_unknown_row_no_change(A):
    df = pd.DataFrame([po_row()])
    assert A.po_apply_buy_choice(df, 9, KHO) == 0 and df.at[0, "Buying price(VND)"] == 350000


def test_PB07_ui_wired_to_existing_frame():
    from pathlib import Path
    src = "\n".join(_p.read_text(encoding="utf-8") for _p in [Path(__file__).resolve().parents[1] / "streamlit_app.py", *sorted((Path(__file__).resolve().parents[1]).glob("streamlit_tab_*.py"))])
    assert "**buy_option_cells(o, today)" in src and "**buy_option_cells(o, _today)" in src   # 1 khung chung Báo giá / PO
    assert 'key="btn_po_buyopt_yes"' in src and '"_po_load_buy_choices"' in src


def test_PB08_reference_price_clears_only_missing_cost_notes(A):
    r = dict(po_row(), **{"Cảnh báo": "💬 Đã báo 500,000 – BG-1 | 💡 Giá mua tham khảo 432,000 – NCC B (chưa áp dụng)"
                          " | ⚠️ Có nhiều giá vốn, xác nhận và nhập giá thủ công: 1 VND – Kho | 2 VND – Kho · Profit tạm tính | ⚠️ Chưa xác định NCC – chọn Supplier trước khi đặt hàng"})
    df = pd.DataFrame([r])
    A.po_apply_buy_choice(df, 1, KHO, source="PO NCC X")
    assert df.at[0, "Cảnh báo"] == "💬 Đã báo 500,000 – BG-1 | ✔️ Chọn giá PO NCC X 432,000 – NCC B 20/10/2026"
    df = pd.DataFrame([r])
    A.po_apply_buy_choice(df, 1, dict(KHO, supplier_name=""))
    assert "Chưa xác định NCC" in df.at[0, "Cảnh báo"]
