from crm_tab_fragment import crm_tab_fragment, rerun_local


def cache_errors(cache):
    # Khoá cache có thể là tuple (đọc theo cột/lọc) → chỉ xét khoá chữ "_err_<bảng>".
    return tuple(k.removeprefix("_err_") for k in cache if isinstance(k, str) and k.startswith("_err_"))

@crm_tab_fragment
def render(
    entry_hub,
    CURRENT_USER,
    MY_CUSTOMERS,
    NAV_PAGES,
    _RUN_CACHE,
    _drive_err,
    _hq_hist,
    _notices,
    _role_pages,
    _table_probe,
    cached_alerts,
    cached_po_follow,
    cached_query,
    can,
    fetch_all_rows,
    search_box,
    st,
    supabase,
    supplier_pay_rows,
    trk_line_due,
    vn_now,
    po_steps=None,
):
    from erp_control_center import render_control_center
    from erp_workflow import follow_delivery_alerts
    from erp_guardrails import (merge_alerts, missing_delivery_dates, document_exceptions,
                                customer_payment_exceptions, supplier_payment_exceptions,
                                customs_exceptions)

    def _erp_optional_rows(table):
        # Schema có thể chưa được cài trong staging: KHÔNG suy đoán bảng rỗng = đã đủ hồ sơ.
        try:
            _table_probe(table)
            return fetch_all_rows(table)
        except Exception:
            _RUN_CACHE[f"_err_{table}"] = True
            return None

    _erp_alerts = dict(cached_alerts()) if "Tracking" in NAV_PAGES else {}
    _today_erp = vn_now().date()
    if "Tracking" in NAV_PAGES:
        try:
            _follow_rows, _follow_error = cached_po_follow()
            if _follow_error:
                _RUN_CACHE["_err_crm_po_follow"] = True
            else:
                _erp_alerts = merge_alerts(_erp_alerts,
                                          follow_delivery_alerts(_follow_rows, _today_erp),
                                          missing_delivery_dates(_follow_rows))
        except Exception:
            _RUN_CACHE["_err_crm_po_follow"] = True
    if "Hóa đơn & Chứng từ" in NAV_PAGES:
        _erp_payments = fetch_all_rows("crm_payments")
        _erp_alerts = merge_alerts(_erp_alerts, customer_payment_exceptions(_erp_payments))
        _erp_docs = _erp_optional_rows("crm_documents")
        if _erp_docs is not None:
            _erp_alerts = merge_alerts(_erp_alerts, document_exceptions(_erp_payments, _erp_docs))
        if can("pay_supplier"):
            _erp_sup_pays = supplier_pay_rows()
            if _erp_sup_pays is None:
                _RUN_CACHE["_err_crm_supplier_payments"] = True
            else:
                _erp_alerts = merge_alerts(_erp_alerts,
                    supplier_payment_exceptions(_erp_sup_pays,
                        fetch_all_rows("db_supplier_orders"),
                        fetch_all_rows("crm_tracking"), _today_erp))
    if "Tracking" in NAV_PAGES and "Invoice(HQ)" in _role_pages:
        _erp_shipments = _erp_optional_rows("crm_shipments")
        _erp_declarations = _erp_optional_rows("crm_customs_decl")
        if _erp_shipments is not None and _erp_declarations is not None:
            _erp_alerts = merge_alerts(_erp_alerts,
                                       customs_exceptions(_erp_shipments, _erp_declarations))
    from erp_v4_home import render_v4_home
    # Finance values use precisely the same underlying columns as the existing Dashboard.
    # Optional sources fail closed and never turn an unreadable table into a fake zero.
    def _v4_rows(table):
        rows = fetch_all_rows(table)
        return None if _RUN_CACHE.get("_err_" + table) else rows

    _v4_customer_orders = _v4_rows("db_customer_orders") if (
        can("see_price") or "Quản lý PO" in NAV_PAGES) else None
    _v4_history = _hq_hist(_v4_rows("crm_shared_history")) if can("see_cost") and can("see_price") else None
    _v4_payments = _v4_rows("crm_payments") if can("see_price") else None
    _v4_supplier_pay = supplier_pay_rows() if can("pay_supplier") else None
    _v4_targets = None
    if can("see_price"):
        try:
            _ty = int(vn_now().year)
            _v4_targets = [{k: r.get(k) for k in ("year", "month", "target_vnd")} for r in cached_query(f"targets:{_ty}", ("crm_sales_targets",),
                lambda: supabase.table("crm_sales_targets").select("*").eq("year", _ty).execute().data or [])]
        except Exception:
            pass   # Forecast is unknown; it must never be invented from Target.
    _v4_tracking = (lambda _r: None if _r is None else trk_line_due(_r))(_v4_rows("crm_tracking")) if "Tracking" in NAV_PAGES else None
    # Lazy, read-only role-checked source for the unified PO dossier. The entire
    # PO is scoped to (customer, number); missing sources are never treated as empty.
    def _v4_fetch_related(table):
        allowed = {
            "crm_purchases": "Kho hàng" in NAV_PAGES,
            "db_customer_orders": "Quản lý PO" in NAV_PAGES or can("see_price"),
            "db_supplier_orders": "Quản lý PO" in NAV_PAGES,
            "crm_po_follow": "Tracking" in NAV_PAGES,
            "crm_documents": "Hóa đơn & Chứng từ" in NAV_PAGES,
            "crm_po_files": "Quản lý PO" in NAV_PAGES,
            "crm_supplier_payments": can("pay_supplier"),
            "crm_quote_outcomes": "Báo giá" in NAV_PAGES,
            "crm_quotations_log": "Báo giá" in NAV_PAGES,
            "crm_payments": "Hóa đơn & Chứng từ" in NAV_PAGES and can("see_price"),
            "crm_tracking": "Tracking" in NAV_PAGES,
        }
        if not allowed.get(table, False):
            return None
        return _v4_rows(table)

    _v4_errors = cache_errors(_RUN_CACHE)
    # Alert bell must still open the exact old control-center group and selected PO.
    if st.session_state.get("_erp_alert_open_group"):
        st.session_state["_v4_full_alerts"] = True
    # 22/11 Master-Detail + Single-Task (anh Alex): mở "Tất cả" / chuông -> chỉ còn danh sách chi tiết, ẩn tổng quan
    if st.session_state.get("_erp_alert_open_group"): st.session_state["_v4_open_all"] = True   # giữ màn chi tiết tới khi bấm ← Quay lại
    _v4_full = bool(st.session_state.get("_v4_open_all"))
    if _v4_full: st.session_state["_v4_full_alerts"] = True
    else: render_v4_home(
        st=st, user=CURRENT_USER, pages=NAV_PAGES, alerts=_erp_alerts,
        customer_orders=_v4_customer_orders, history=_v4_history,
        payments=_v4_payments, supplier_payments=_v4_supplier_pay,
        targets=_v4_targets, notices=_notices,
        drive_error=_drive_err, data_errors=_v4_errors,
        my_customers=MY_CUSTOMERS, see_price=can("see_price"),
        see_cost=can("see_cost"), can_pay_supplier=can("pay_supplier"),
        today=vn_now().date(), tracking_rows=_v4_tracking,
        fetch_related=_v4_fetch_related, entry_hub=entry_hub,
    )
    # Preserve the proven warning→row→owner flow, without making the home screen
    # another giant form. Never nest expanders (unsupported by Streamlit).
    if st.session_state.get("_v4_full_alerts") or st.session_state.get("_v4_open_all"):
        if st.button("← Quay lại tổng quan (Esc)", key="v4_close_full_alerts"):
            st.session_state["_v4_full_alerts"] = False; st.session_state.pop("_v4_open_all", None)
            st.rerun()
        from erp_expenses import _esc_hook
        _esc_hook(st)
        render_control_center(
            st=st, user=CURRENT_USER, pages=NAV_PAGES, alerts=_erp_alerts,
            customer_po_rows=_v4_customer_orders or [],
            data_errors=_v4_errors, drive_error=_drive_err,
            my_customers=MY_CUSTOMERS, search=search_box, po_steps=po_steps,
        )
