"""Công thức giá của Tab Báo giá: 🧮 Apply AP · 🧮 Apply Unit · 🎯 Theo % lãi (streamlit_tab_quote.py dòng ~1839–1955).

Ba khối này trong code cũ viết thẳng trong giao diện (không phải hàm) nên được chép lại từng lệnh, thay `st.session_state.quote_df`
bằng bảng gửi lên; mọi hàm con là hàm gốc (eval_cell_formula, quote_formula_values, quote_formula_deps, quote_import_cost, line_param,
quote_sell_price, quote_cit_rate, round_price / params_vat_default / local_parse_money lồng trong tab – nạp nguyên văn).
"""
from legacy_loader import LOCK, legacy

TAB = ("round_price", "params_vat_default", "local_parse_money")
APP = ("eval_cell_formula", "quote_formula_values", "quote_formula_deps", "quote_import_cost", "line_param", "quote_sell_price",
       "quote_cit_rate", "LINE_PARAM_COLS", "TAX_PCT_COL", "safe_str")

_SRC = r'''
def _wg_apply_ap(quote_df, ap_f):
    msgs = []
    if "__formulas" not in quote_df: quote_df["__formulas"] = [{} for _ in range(len(quote_df))]
    if quote_df.empty: return quote_df, ["Chưa có dòng nào trong bảng báo giá."]
    elif not ap_f.strip(): return quote_df, ["Chưa nhập công thức AP."]
    for idx, row in quote_df.iterrows():
        formula = ap_f if ap_f.startswith("=") else "=" + ap_f
        new_ap = eval_cell_formula(formula, quote_formula_values(row, params))
        if new_ap is None:
            msgs.append("Công thức AP không hợp lệ — giữ giá cũ.")
            continue
        quote_df.at[idx, "AP price(VND)"] = new_ap
        forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
        if "AP" not in quote_formula_deps(formula): forms["AP price(VND)"] = formula
        else: forms.pop("AP price(VND)", None)
        quote_df.at[idx, "__formulas"] = forms
    return quote_df, (msgs[:1] or ["Đã áp dụng công thức AP!"])


def _wg_apply_unit(quote_df, unit_f):
    msgs = []
    if "__formulas" not in quote_df: quote_df["__formulas"] = [{} for _ in range(len(quote_df))]
    if quote_df.empty: return quote_df, ["Chưa có dòng nào trong bảng báo giá."]
    elif not unit_f.strip(): return quote_df, ["Chưa nhập công thức Unit."]
    for idx, row in quote_df.iterrows():
        formula = unit_f if unit_f.startswith("=") else "=" + unit_f
        new_unit = eval_cell_formula(formula, quote_formula_values(row, params))
        if new_unit is None:
            msgs.append("Công thức giá bán không hợp lệ — giữ giá cũ.")
            continue
        quote_df.at[idx, "Unit price(VND)"] = round_price(new_unit)
        if "__explicit_unit_formula" not in quote_df: quote_df["__explicit_unit_formula"] = False
        quote_df.at[idx, "__explicit_unit_formula"] = True
        forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
        if "UNIT" not in quote_formula_deps(formula): forms["Unit price(VND)"] = formula
        else: forms.pop("Unit price(VND)", None)
        quote_df.at[idx, "__formulas"] = forms
    return quote_df, (msgs[:1] or ["Đã áp dụng công thức Unit Price!"])


def _wg_target(quote_df, target_pct):
    if quote_df.empty: return quote_df, ["Chưa có dòng nào trong bảng báo giá."]
    if "__formulas" in quote_df:
        quote_df["__formulas"] = [{} for _ in range(len(quote_df))]
    t = target_pct / 100.0
    cit_rate = quote_cit_rate(params)
    pcit = cit_rate if params.get("cit_on_sales") else 0.0
    profit_cit = cit_rate if params.get("cit_on_profit") else 0.0
    pe, pb, pt, pv, pm, pp = (params.get(k, 0) / 100.0 for k in ["end", "buy", "tax", "vat", "mgmt", "pay"])
    trans = float(params.get("trans", 0))
    n_fail = 0
    for idx, row in quote_df.iterrows():
        lp = {k: line_param(row, k, params) for k in LINE_PARAM_COLS}
        pe, pb, pm, pp = (lp[k] / 100.0 for k in ("end", "buy", "mgmt", "pay")); trans = lp["trans"]
        qty = local_parse_money(row.get("Q'ty", 0)) or 1.0
        buy_rmb = local_parse_money(row.get("Buying price(RMB)", 0)); rate = local_parse_money(row.get("Exchange rate", 0))
        if params.get("rate", 0) > 0 and buy_rmb > 0: rate = params["rate"]
        buy_unit = round(buy_rmb * rate, 0) if buy_rmb > 0 and rate > 0 else local_parse_money(row.get("Buying price(VND)", 0))
        lt = row.get(TAX_PCT_COL)
        buy_tot = buy_unit * qty; tax = buy_tot * (pt if lt is None or safe_str(lt) == "" else local_parse_money(lt) / 100.0)
        v_cost = buy_tot * local_parse_money(row.get("VAT %", params_vat_default())) / 100.0
        unit_now = quote_sell_price(row, params)
        if unit_now > 0:
            u_tot = unit_now * qty
            tax, v_cost = quote_import_cost(u_tot, {**row, TAX_PCT_COL: pt * 100 if lt is None or safe_str(lt) == "" else lt,
                                                    "VAT %": row.get("VAT %", params_vat_default())})
            denom = 1 - pe - pp
            income_tax = profit_cit * max(u_tot * (1 - pm) - buy_tot - tax, 0)
            ap_tot = (t * u_tot + buy_tot + tax + trans + v_cost + income_tax + u_tot * (pb + pm + pcit - pp)) / denom if denom > 0 else 0
            if 0 < ap_tot <= u_tot:
                quote_df.at[idx, "AP price(VND)"] = round(ap_tot / qty, 0)
            else: n_fail += 1
        else:
            _r = {**row, TAX_PCT_COL: pt * 100 if lt is None or safe_str(lt) == "" else lt, "VAT %": row.get("VAT %", params_vat_default())}
            duty_rate, vat_cost_rate = quote_import_cost(1.0, _r)
            denom = 1 - pe - pb - pm - t - pcit - duty_rate - vat_cost_rate
            cost = buy_tot + trans
            taxable_share = 1 - pm - duty_rate
            if denom > 0 and cost / denom * taxable_share > buy_tot:
                denom -= profit_cit * taxable_share
                cost -= profit_cit * buy_tot
            if denom > 0 and buy_tot > 0:
                u = round_price(round(cost / denom / qty, 0))
                quote_df.at[idx, "AP price(VND)"] = u
                quote_df.at[idx, "Unit price(VND)"] = u
            else: n_fail += 1
    msgs = [f"🎯 Đã tính giá theo LN {target_pct:.0f}%"]
    if n_fail: msgs.append(f"⚠️ {n_fail} dòng không đạt được % mục tiêu (thiếu giá vốn hoặc Unit price quá thấp).")
    return quote_df, msgs
'''

_ready = False


def ensure():
    global _ready
    with LOCK:
        if _ready: return legacy().ns
        lg = legacy()
        lg.load_app(*APP)
        lg.load_tab("streamlit_tab_quote.py", *TAB)
        exec(compile(_SRC, "legacy_formula.py<webgrid>", "exec"), lg.ns)
        _ready = True
        return lg.ns


def apply(body):
    """body: {action: 'ap'|'unit'|'target', formula, target_pct, rows, params}. Trả bảng mới (chưa tính lại – gọi /api/quote/calculate sau)."""
    import pandas as pd
    ns = ensure()
    with LOCK:
        params = dict(body.get("params") or {})
        ns.update(params=params, round_step=params.get("round_step", 0))
        ns["st"].session_state["_q_costs_active"] = params      # params_vat_default() đọc VAT % đang áp như tab gốc
        df = pd.DataFrame(body.get("rows") or [])
        act = body.get("action")
        if act == "ap": df, msgs = ns["_wg_apply_ap"](df, str(body.get("formula") or ""))
        elif act == "unit": df, msgs = ns["_wg_apply_unit"](df, str(body.get("formula") or ""))
        elif act == "target": df, msgs = ns["_wg_target"](df, float(body.get("target_pct") or 0))
        else: raise ValueError("action phải là ap / unit / target")
        return df, msgs
