from crm_tab_fragment import crm_tab_fragment, rerun_local

@crm_tab_fragment
def render(
    _hq_rates,
    can,
    clear_data_cache,
    cost_match_ctx,
    supplier_settle_ctx,
    db_insert,
    fetch_all_rows,
    pd,
    safe_str,
    st,
    supabase,
    url_restore,
    vn_now,
):
    from erp_expenses import render as render_company_expenses
    _exp_profit = can("see_cost") and can("see_price")   # Kế toán: chỉ sổ chi phí, không giá vốn/lãi
    url_restore("expense_mode", ["Nhập tay", "Nhập Excel"])
    render_company_expenses(st, pd, supabase, db_insert, clear_data_cache,
        safe_str((st.session_state.get("auth_user") or {}).get("username")), vn_now().date(),
        hist=fetch_all_rows("crm_shared_history") if _exp_profit else None, can_profit=_exp_profit, hq_rates=_hq_rates() if _exp_profit else None,
        customers=[safe_str(c.get("short_name")) for c in fetch_all_rows("crm_customers")],
        pos=[(r.get("customer"), r.get("po_number")) for r in fetch_all_rows("db_customer_orders")],
        match=cost_match_ctx() if _exp_profit else None,
        settle=supplier_settle_ctx() if _exp_profit and can("pay_supplier") else None)   # 21/11: trả NCC ngay ở Chi phí
