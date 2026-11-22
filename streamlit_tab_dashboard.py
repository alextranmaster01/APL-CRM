from crm_tab_fragment import crm_tab_fragment, rerun_local


def _dash_expense_breakdown(report, ledger, year):
    """Present the same cost components and adjustments as the expense report."""
    from erp_expenses import ACTUAL_SHIP, ADDITIONAL, PO_PARTS, number

    groups = {}

    def add(group, amount, day="", customer="", reference="", detail=""):
        if amount:
            groups.setdefault(group, []).append({
                "Ngày": day, "Khách hàng": customer, "Hồ sơ": reference,
                "Khoản chi": detail, "Số tiền (VND)": amount,
            })

    for row in report["po_rows"]:
        if row["Tình trạng"] != "Đủ":
            continue
        day, customer, po = row["Ngày"], row["Khách hàng"], row["PO khách"]
        for name, _ in PO_PARTS:
            group = {"End user": "Hoa hồng", "Buyer": "Hoa hồng",
                     "Vận chuyển tạm tính": "Vận chuyển"}.get(name, name)
            add(group, row[name], day, customer, po, name)
        add("Điều chỉnh giảm", -row["Hoàn lại (payback)"], day, customer, po, "Hoàn lại (payback)")
    freight_actual = 0
    for row in ledger:
        day = str(row["expense_date"])[:10]
        if year and day[:4] != year:
            continue
        if row["scope"] not in (ADDITIONAL, ACTUAL_SHIP):
            continue
        freight = row["scope"] == ACTUAL_SHIP
        group = "Vận chuyển" if freight else (
            "Hoa hồng" if row.get("category") == "Comm" else
            str(row.get("category") or row.get("cost_group") or "Chi bổ sung"))
        amount = number(row["amount"])
        if freight:
            freight_actual += amount
        add(group, amount, day, row.get("customer", ""), row.get("customer_po") or row.get("reference", ""),
            row.get("detail", ""))
    comm_back = report.get("comm_back", 0)
    add("Hoa hồng", -comm_back, detail="Thay hoa hồng dự kiến bằng thực tế")
    add("Vận chuyển", -report["ship_delta"] + comm_back - freight_actual,
        detail="Điều chỉnh vận chuyển theo sổ chi phí")
    return groups


def _dash_share_chart(st, alt, pd, rows, denominator=None, *, key, selectable=False):
    """Show ranked values and each row's own share of the selected total."""
    if not rows:
        st.caption("Chưa có dữ liệu.")
        return
    chart_data = pd.DataFrame(rows, columns=["Nhóm", "Giá trị"])
    total = sum(chart_data["Giá trị"]) if denominator is None else denominator
    chart_data["Tỷ trọng"] = chart_data["Giá trị"] / total if total > 0 else None
    chart_data["Nhãn"] = [f"{name} · {value / total:.1%}" if total > 0 else name for name, value in rows]
    chart = alt.Chart(chart_data).mark_bar(color="#2F9BFF", cornerRadiusEnd=4).encode(
        y=alt.Y("Nhãn:N", sort="-x", title=None, axis=alt.Axis(labelLimit=160)),
        x=alt.X("Giá trị:Q", title=None, axis=alt.Axis(format="~s")),
        tooltip=["Nhóm", alt.Tooltip("Giá trị:Q", format=",.0f"),
                 alt.Tooltip("Tỷ trọng:Q", format=".1%")],
    ).properties(height=132)
    if selectable:
        pick = alt.selection_point(name="expense", fields=["Nhóm"], toggle=False)
        event = st.altair_chart(chart.add_params(pick),
                                key=key, on_select="rerun", width="stretch")
        selected = event.selection.get("expense", [])
        return selected[0].get("Nhóm") if selected else None
    st.altair_chart(chart, key=key, width="stretch")


def _dash_monthly_chart(st, alt, pd, available, fmt_short):
    colors = {"Doanh thu": "#2F9BFF", "Chi phí mua": "#58D5FF", "Lợi nhuận theo PO": "#F4C46A"}
    labels = [label for label, _ in available]
    with st.popover("Chỉ số biểu đồ"):
        shown = st.multiselect("Chỉ số", labels, default=labels, key="dash_trend_series")
    pieces = [frame.groupby("Month", as_index=False)["Amount"].sum().assign(Chi_so=label)
              for label, frame in available if label in shown and not frame.empty]
    if not pieces:
        st.caption("Chưa có dữ liệu cho các chỉ số đang chọn.")
        return
    data = pd.concat(pieces, ignore_index=True)
    months = sorted(data["Month"].unique())
    prior_window = months[-12:]
    month = st.selectbox("Tháng so sánh", list(reversed(prior_window)), key="dash_month_compare",
                         format_func=lambda value: f"Tháng {value[5:]}/{value[:4]}")
    current = pd.Period(month, freq="M")
    first = pd.Period(prior_window[0], freq="M")
    final = pd.Period(prior_window[-1], freq="M")
    month_axis = [str(value) for value in pd.period_range(max(first, final - 11), final, freq="M")]
    prev = str(current - 1)
    summaries = []
    for label, frame in available:
        if label not in shown:
            continue
        value = frame.loc[frame["Month"].eq(month), "Amount"]
        previous = frame.loc[frame["Month"].eq(prev), "Amount"]
        if value.empty:
            continue
        total = value.sum()
        comparison = ""
        if not previous.empty:
            previous_total = previous.sum()
            delta = total - previous_total
            sign = "+" if delta >= 0 else "−"
            rate = f", {delta / previous_total:+.1%}" if previous_total > 0 else ""
            comparison = f" ({sign}{fmt_short(abs(delta))} VND{rate} so tháng trước)"
        summaries.append(f"{label}: {fmt_short(total)} VND{comparison}")
    if summaries:
        st.caption(" · ".join(summaries))
    chart_data = data[data["Month"].isin(month_axis)].copy()
    chart_data["Nhãn"] = chart_data["Amount"].map(lambda value: fmt_short(value) + " VND")
    base = alt.Chart(chart_data).encode(
        x=alt.X("Month:N", title=None, axis=alt.Axis(labelAngle=-35), scale=alt.Scale(domain=month_axis)),
        y=alt.Y("Amount:Q", title="VND", axis=alt.Axis(format="~s")),
        tooltip=["Month", "Chi_so", alt.Tooltip("Amount:Q", format=",.0f")],
    )
    bars = base.transform_filter(alt.datum.Chi_so != "Lợi nhuận theo PO").mark_bar().encode(
        xOffset="Chi_so:N",
        color=alt.Color("Chi_so:N", title=None, scale=alt.Scale(domain=shown, range=[colors[label] for label in shown])),
        opacity=alt.condition(alt.datum.Month == month, alt.value(1), alt.value(.72)),
    )
    profit = base.transform_filter(alt.datum.Chi_so == "Lợi nhuận theo PO")
    line = profit.mark_line(color=colors["Lợi nhuận theo PO"], point=True)
    text = profit.mark_text(dy=-11, color=colors["Lợi nhuận theo PO"], fontWeight="bold").encode(text="Nhãn:N")
    st.altair_chart((bars + line + text).properties(height=160), key="dash_month_chart", width="stretch")
    if "Lợi nhuận theo PO" in shown:
        st.caption("Lợi nhuận theo PO trước điều chỉnh từ sổ chi phí.")


def _dash_order_alerts(alerts, visible_customer, clean_key):
    """Count each visible PO once across the existing status groups."""
    seen, rows = set(), []
    for groups, status in ((("overdue", "late_ncc"), "Quá hạn"), (("due_soon",), "Sắp hạn"),
                           (("ready",), "Sẵn sàng giao"), (("not_ordered", "order_soon"), "Chờ NCC")):
        for group in groups:
            for row in alerts.get(group, ()):
                partner = row.get("Đối tác") or row.get("Khách hàng")
                po = row.get("PO")
                key = (clean_key(po), clean_key(partner), row.get("Loại") or "KH")
                if po and key not in seen and visible_customer(partner):
                    seen.add(key)
                    rows.append({"Trạng thái": status, "PO": po, "Đối tác": partner})
    return rows


@crm_tab_fragment
def render(
    CURRENT_USER,
    DASH_TABS,
    NAV_PAGES,
    PRODUCT_CATS,
    PROVINCES,
    QUOTE_PENDING_DAYS,
    UI,
    _dashboard_fold,
    _esc,
    _go_page,
    _hq_hist,
    _role_pages,
    alt,
    area_breakdown,
    cached_alerts,
    cached_query,
    can,
    clean_key,
    collections,
    company_expenses,
    dash_kho_rows,
    datetime,
    db_insert,
    fetch_all_rows,
    fmt_num,
    fmt_short,
    globals,
    ico3d,
    kho_sales_orders,
    load_data,
    local_fmt_vnd,
    month_targets,
    note,
    outcome_state,
    parse_date,
    pd,
    re,
    region_of,
    render_exec_panel,
    render_kpi_cards,
    render_period_trade,
    render_report,
    render_sales_dashboard,
    render_winrate_cleanup,
    safe_str,
    sec,
    st,
    subtabs,
    supabase,
    target_progress,
    to_float,
    vn_now,
    win_rate_table,
):
    # --- 1. HEADER & ADMIN RESET ---
    c_h1, c_h2 = st.columns([3, 1.2], vertical_alignment="bottom")
    _name = _esc(safe_str(CURRENT_USER.get("full_name") or CURRENT_USER.get("username")))
    _hour = vn_now().hour
    _hello = "Good Morning" if _hour < 11 else "Good Afternoon" if _hour < 18 else "Good Evening"
    c_h1.markdown(f'<div class="crm-hero">'
                  f'<h1>{_hello}, {_name} ☀️</h1>'
                  '</div>',
                  unsafe_allow_html=True)
    c_h2.markdown(f'<div class="sti-date-pill">📅 <b>{vn_now():%d/%m/%Y}</b> · {vn_now():%H:%M}</div>', unsafe_allow_html=True)
    with c_h2.container(horizontal=True, horizontal_alignment="right", gap="small"):
        with st.popover("⋯ Quản trị", help="Quản trị và sao lưu an toàn"):
            note("Đã vô hiệu hóa chức năng xóa sạch lịch sử giao dịch. Xóa PO phải đi qua lưu trữ/khôi phục riêng ở Quản lý PO.")
            if "Người dùng" in NAV_PAGES and st.button("📦 Đến sao lưu / nhật ký", key="dash_manage_backup"):
                _go_page("Người dùng")
                st.rerun()

    _dt = subtabs("Dashboard", DASH_TABS, "dash_tab")   # 16/11 anh Alex: 3 tab con, mỗi tab vừa 1 màn hình
    if _dt == DASH_TABS[2]:   # Giao dịch theo kỳ: 1 báo cáo riêng, không cần nạp dữ liệu Dashboard bên dưới
        if can("see_price") or can("see_cost") or can("pay_supplier"):
            with st.container(border=True, key="pt_box"): render_period_trade()
        else: st.caption("Vai trò hiện tại không có quyền xem giao dịch theo kỳ.")
    if _dt == DASH_TABS[1]:
        if "Báo cáo quản trị" in _role_pages:
            with st.expander("📈 Báo cáo quản trị – tuần / tháng / quý / năm, lãi dự kiến vs thực tế", expanded=False): render_report()
        if can("see_price"): render_exec_panel()   # 5 chỉ số điều hành + Top rủi ro (06/11)
        if can("see_price") or can("see_cost") or can("pay_supplier"):
            if st.toggle("📊 KPI lợi nhuận · dòng tiền · công nợ · tồn kho", key="kpi_t12_on", value=False):
                with st.container(border=True, key="kpi_box"): render_kpi_cards()
    if _dt != DASH_TABS[2]:
        # --- 2. LOAD DATA ---
        # Doanh thu = PO khách hàng (tự cập nhật ngay khi lưu PO), Chi phí mua = PO nhà cung cấp,
        # Lợi nhuận = bảng chi phí PO (crm_shared_history, có đủ các loại phí)
        db_cust_po = load_data("db_customer_orders")
        db_supp_po = load_data("db_supplier_orders")
        db_hist = load_data("crm_shared_history")
        raw_hist = db_hist
        if not db_hist.empty: db_hist = pd.DataFrame(_hq_hist(db_hist.to_dict("records")))   # Net Profit theo giá khai HQ
        db_items = load_data("crm_purchases")
        USE_KHO = st.session_state.get("dash_kho", True)   # + doanh số từ Kho hàng (PO KH chưa lưu trong app)
        _cust_rows = db_cust_po.to_dict("records") if not db_cust_po.empty else []
        kho_rev = dash_kho_rows() if USE_KHO and not db_items.empty else []
        sales_rows = _cust_rows + kho_rev
        # Dashboard chỉ hiển thị số liệu; bảng kiểm tra/xóa PO trùng đã chuyển về nơi quản lý PO.
        if kho_rev: db_cust_po = pd.DataFrame(sales_rows)

        def _prep(df, date_col, amount_col, who_col):
            if df.empty: return pd.DataFrame(columns=["date", "Year", "Month", "Amount", "Who", "item_code"])
            out = pd.DataFrame({
                "date": df[date_col].apply(parse_date) if date_col in df.columns else None,
                "Amount": df[amount_col].apply(to_float) if amount_col in df.columns else 0.0,
                "Who": df[who_col].apply(safe_str) if who_col in df.columns else "",
                "item_code": df["item_code"].apply(safe_str) if "item_code" in df.columns else "",
            })
            # Do not silently allocate an undated PO to today's/month's revenue.
            out["Year"] = out["date"].apply(lambda d: str(d.year) if d else "Chưa rõ")
            out["Month"] = out["date"].apply(lambda d: d.strftime("%Y-%m") if d else "Chưa rõ")
            return out

        rev = _prep(db_cust_po, "order_date", "total_price", "customer")
        cost = _prep(db_supp_po, "order_date", "total_vnd", "supplier")
        # The profit numerator and margin denominator must have identical row scope.
        # Stock-only PO revenue does not imply a verified after-fee cost/profit.
        _valid_hist = db_hist.iloc[0:0]
        if not db_hist.empty and {"date", "profit_vnd", "total_price_vnd"}.issubset(db_hist.columns):
            _valid_hist = db_hist[
                db_hist["date"].apply(parse_date).notna()
                & db_hist["profit_vnd"].notna()
                & db_hist["total_price_vnd"].notna()
                & db_hist["total_price_vnd"].apply(to_float).gt(0)
            ].copy()
        prof = _prep(_valid_hist, "date", "profit_vnd", "customer")
        prof_th = _prep(_valid_hist, "date", "profit_theory_vnd" if "profit_theory_vnd" in _valid_hist.columns else "profit_vnd", "customer")   # lãi bảng chi phí PO (chưa theo giá khai HQ)
        profit_base = _prep(_valid_hist, "date", "total_price_vnd", "customer")

        rev_all = rev.copy()      # doanh số theo PO mọi năm (cho phần mục tiêu doanh số)
        from erp_expenses import read_rows as read_company_expenses
        _company_expense_rows, _company_expense_error = [], False
        if can("see_cost") and can("see_price"):
            try: _company_expense_rows = company_expenses()
            except Exception: _company_expense_error = True
        _expense_years = {str(r["expense_date"])[:4] for r in _company_expense_rows}
        _expense_years.add(str(vn_now().year))
        years = sorted((y for y in _expense_years | set(rev["Year"]) | set(cost["Year"]) | set(prof["Year"]) if y.isdigit() and len(y) == 4), reverse=True)
        year_options = ["Tất cả"] + years
        year_index = year_options.index(str(vn_now().year)) if _dt == DASH_TABS[0] else 0
        selected_year = st.session_state.get("dash_year", year_options[year_index])
        year_label = "Mọi năm" if selected_year == "Tất cả" else f"Năm {selected_year}"
        with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
            with st.popover(f"Bộ lọc · {year_label} · {'Gồm Kho' if USE_KHO else 'Không gồm Kho'}"):
                sel_year = st.selectbox("Năm", year_options, key="dash_year", index=year_index,
                                        format_func=lambda y: "Mọi năm" if y == "Tất cả" else f"Năm {y}")
                st.checkbox("Tính cả doanh số từ Kho hàng", value=True, key="dash_kho",
                            help="Cộng doanh số Kho chưa lưu trong PO. Dòng đã lưu PO được loại trùng."
                                 + (f" Đang cộng {len(kho_rev)} dòng từ Kho." if kho_rev else "")
                                 + (f" Bỏ {kho_sales_orders.dups} dòng Kho trùng." if USE_KHO and getattr(kho_sales_orders, "dups", 0) else ""))
            if "Quản lý PO" in NAV_PAGES:
                with st.popover("Thao tác khác"):
                    note("Kiểm tra PO và dòng nghi trùng tại Quản lý PO.")
                    if st.button("➡️ Mở Quản lý PO", key="dash_to_po"):
                        st.session_state["_pending_nav"] = "Quản lý PO"
                        st.rerun()
        if sel_year != "Tất cả":
            rev, cost, prof, prof_th, profit_base = (df[df["Year"] == sel_year] for df in (rev, cost, prof, prof_th, profit_base))

        year = None if sel_year == "Tất cả" else sel_year
        today = vn_now().date()
        cutoff = min(today, datetime(int(year), 12, 31).date()) if year else today

        def before_cutoff(value):
            day = parse_date(value)
            return bool(day and day <= cutoff)

        profit_history = db_hist.to_dict("records")
        profit_expenses = _company_expense_rows
        if _dt == DASH_TABS[0]:
            rev, cost, prof, prof_th, profit_base = (
                frame.loc[frame["date"].map(before_cutoff).astype(bool)]
                for frame in (rev, cost, prof, prof_th, profit_base)
            )
            profit_history = [r for r in profit_history if before_cutoff(r.get("date"))]
            profit_expenses = [r for r in profit_expenses if before_cutoff(r.get("expense_date"))]

        _unknown_dates = {name: int((df["Year"] == "Chưa rõ").sum()) for name, df in
                          (("PO khách", rev_all), ("PO NCC", _prep(db_supp_po, "order_date", "total_vnd", "supplier")))}
        if sel_year == "Tất cả" and any(_unknown_dates.values()):
            st.caption("⚠️ PO thiếu/ngày không hợp lệ: " + " · ".join(f"{name} {n} dòng" for name, n in _unknown_dates.items() if n)
                       + (". Bỏ khỏi Tổng quan theo ngày." if _dt == DASH_TABS[0]
                          else ". Tính vào tổng Tất cả, không gán vào tháng hiện tại."))
        revenue_total = rev["Amount"].sum()
        cost_total = cost["Amount"].sum()
        profit_total = prof["Amount"].sum() if not prof.empty else None
        # Profit already includes PO fees: only approved additional expenses reduce it.
        from erp_expenses import read_rows as read_company_expenses, summarize as summarize_expenses, profit_adjustment, ADDITIONAL, PENDING
        _expense_totals = None
        _dash_cost_tip = ""   # 17/11: chữ giải thích chi phí → ⓘ trên thẻ "Lợi nhuận sau phí" (tab Tổng quan), để vừa 1 màn
        if can("see_cost") and can("see_price"):
            try:
                if _company_expense_error: raise RuntimeError("Expense ledger unavailable")
                _expense_totals, _ = summarize_expenses(profit_expenses, year)
                if profit_total is not None:
                    _company_po_cost = profit_base["Amount"].sum() - profit_total
                    _expense_delta = float(profit_adjustment(profit_expenses, profit_history, year))
                    profit_total += _expense_delta
                _dash_cost_tip = re.sub(r"\*\*", "", (f"Tổng chi phí trên các dòng đã có giá vốn + chi bổ sung: **{fmt_num(_company_po_cost - _expense_delta)} VND** · " if profit_total is not None else "") + f"Chi bổ sung đã trừ: {float(_expense_totals[ADDITIONAL]):,.0f} VND · Chờ đối soát: {float(_expense_totals[PENDING]):,.0f} VND. Vận chuyển thực tế đã chốt PO thay khoản tạm tính; khoản đã trong giá vốn không trừ lần hai.")
                if _dt != DASH_TABS[0]: st.caption(_dash_cost_tip)
                if _expense_totals[PENDING]: st.warning("Còn chi phí chờ đối soát; lợi nhuận sau phí chưa chốt.")
            except Exception:
                profit_total = None
                st.warning("Chưa đọc được hoặc chưa đối chiếu được chi phí với PO: tạm ẩn lợi nhuận sau phí để tránh báo lãi sai.")

        margin_base = profit_base["Amount"].sum()
        margin_pct = (profit_total / margin_base * 100) if profit_total is not None and margin_base > 0 else None
        # 16/11: lãi theo bảng chi phí PO (giá mua thật) cùng phạm vi dòng + cùng chi bổ sung, để so với lãi theo giá khai HQ
        profit_th = (prof_th["Amount"].sum() + (profit_total - prof["Amount"].sum())) if profit_total is not None else None
        margin_th = (profit_th / margin_base * 100) if profit_th is not None and margin_base > 0 else None

        # --- 3. KPI CARDS ---
        def kpi(col, label, value, note, tone="", tip=""):
            ico = next((i for k, i in (("Doanh thu", "chart_up"), ("Chi phí", "package"), ("Lợi nhuận", "moneybag"), ("Biên", "target"), ("Phải thu", "calendar"), ("Đơn đang", "truck")) if label.startswith(k)), "coin")
            tip = f' <span class="crm-help" title="{_esc(tip)}">ⓘ</span>' if tip else ""
            col.markdown(f'<div class="crm-kpi"><span class="ico" style="background-image:{ico3d(ico)}"></span><span class="lbl">{label}{tip}</span><span class="val">{value}</span>'
                         f'<span class="note {tone}">{note}</span></div>', unsafe_allow_html=True)
        SEE_COST, SEE_PRICE = can("see_cost"), can("see_price")      # Kế toán: không giá vốn/lãi · Admin: không giá bán/lãi
        LOCK = "🔒"
        # ZIP page.tsx has six display-only KPIs; keep current formulas and role gates.
        if _dt == DASH_TABS[0]:
            from erp_expenses import cost_report
            from math import isclose

            app_context = globals()

            period_sales = [r for r in sales_rows if before_cutoff(r.get("order_date"))
                            and (not year or str(parse_date(r["order_date"]).year) == year)]
            period_revenue = revenue_total if SEE_PRICE else None
            if app_context.get("_RUN_CACHE", {}).get("_err_db_customer_orders"):
                period_revenue = None
            can_show_expense_detail = SEE_PRICE and SEE_COST and "Chi phí" in NAV_PAGES
            ledger = profit_expenses
            costs, report, full_cost = {}, None, False
            if SEE_COST and SEE_PRICE and not _company_expense_error:
                try:
                    history = [r for r in raw_hist.to_dict("records") if before_cutoff(r.get("date"))]
                    report = cost_report(history, ledger, year=year, hq_rates=app_context["_hq_rates"]())
                    if not report["ship_error"]:
                        costs = _dash_expense_breakdown(report, ledger, year)
                        expected = {(clean_key(r.get("customer")), clean_key(r.get("po_number"))) for r in period_sales}
                        covered = {(clean_key(r["Khách hàng"]), clean_key(r["PO khách"]))
                                   for r in report["po_rows"] if r["Tình trạng"] == "Đủ"}
                        full_cost = (report["final"] and bool(expected) and expected == covered
                                     and period_revenue is not None
                                     and isclose(float(report["total"]["Doanh thu"]), period_revenue, rel_tol=0, abs_tol=2))
                except (KeyError, ValueError, ArithmeticError, TypeError):
                    report, costs = None, {}
            expense_total = (float(report["cost"]) if report and not report["ship_error"]
                             and (report["po_rows"] or costs) else None)
            scope_label = f"Năm {year} đến {cutoff:%d/%m/%Y}" if year else f"Mọi năm đến {cutoff:%d/%m/%Y}"
            title_total = "Tổng chi phí" if full_cost else "Chi phí đã đối chiếu"
            detail = st.session_state.get("_dash_overview_detail")

            def show_detail(kind, selection=None):
                st.session_state["_dash_overview_detail"] = (kind, selection)
                rerun_local(st)

            unpaid = tracked = None
            scoped_customers = app_context.get("MY_CUSTOMERS", ()) if CURRENT_USER.get("role") == "Sales" else ()

            def visible_customer(customer):
                return not scoped_customers or any(app_context["customer_match"](c, customer) for c in scoped_customers)

            if SEE_PRICE:
                try:
                    unpaid = [r for r in fetch_all_rows("crm_payments") if safe_str(r.get("payment_status")) != "Đã nhận thanh toán"]
                except Exception:
                    pass
            if "Tracking" in NAV_PAGES:
                try:
                    tracked = [r for r in fetch_all_rows("crm_tracking") if safe_str(r.get("order_type")) != "NCC"]
                except Exception:
                    pass
            order_alerts = (cached_alerts() or {}) if "Tracking" in NAV_PAGES else {}
            alert_rows = _dash_order_alerts(order_alerts, visible_customer, clean_key)
            upcoming = []
            if SEE_PRICE and "Hóa đơn & Chứng từ" in NAV_PAGES and unpaid:
                for row in unpaid:
                    due = parse_date(row.get("eta_payment"))
                    if (due and 0 <= (due - today).days <= app_context["WARN_DAYS"]
                            and not app_context["is_paid_row"](row) and visible_customer(row.get("partner"))):
                        upcoming.append((due, row))
                upcoming.sort(key=lambda item: item[0])
            detail_sources = {}
            if SEE_PRICE:
                detail_sources["Doanh thu (PO khách)"] = pd.DataFrame(
                    [r for r in period_sales if visible_customer(r.get("customer"))]).reindex(
                    columns=["order_date", "customer", "po_number", "item_name", "total_price"])
                if unpaid is not None:
                    detail_sources["Phải thu (chưa TT)"] = pd.DataFrame(
                        [r for r in unpaid if visible_customer(r.get("partner"))]).reindex(
                        columns=["partner", "po_no", "eta_payment", "amount", "payment_status"])
            if SEE_COST:
                visible_cost = cost
                if scoped_customers:
                    mask = db_supp_po.get("customer", pd.Series("", index=db_supp_po.index)).map(visible_customer).astype(bool)
                    visible_cost = cost.loc[cost.index.intersection(db_supp_po.index[mask])]
                detail_sources["Chi phí mua hàng (PO NCC)"] = visible_cost[["date", "Who", "Amount"]]
            if SEE_PRICE and SEE_COST:
                detail_sources["Lợi nhuận sau phí"] = prof.loc[
                    prof["Who"].map(visible_customer).astype(bool), ["date", "Who", "Amount"]]
                detail_sources["Biên lợi nhuận"] = profit_base.loc[
                    profit_base["Who"].map(visible_customer).astype(bool), ["date", "Who", "Amount"]]
            if tracked is not None:
                detail_sources["Đơn đang theo dõi"] = pd.DataFrame(
                    [r for r in tracked if visible_customer(r.get("partner"))]).reindex(
                    columns=["partner", "po_no", "eta", "status"])

            if detail:
                kind, selection = detail
                alert = next((row for row in alert_rows if (row["PO"], row["Đối tác"]) == selection), None) if kind == "order" else None
                if kind in detail_sources or alert or (kind == "expense" and can_show_expense_detail and selection in costs):
                    st.button("← Về tổng quan", key="dash_overview_back", on_click=st.session_state.pop,
                              args=("_dash_overview_detail", None))
                    if kind == "expense":
                        rows = costs[selection]
                        amount = float(sum(r["Số tiền (VND)"] for r in rows))
                        st.subheader(selection)
                        st.caption(f"{scope_label} · {fmt_num(amount)} VND"
                                   + (f" · {amount / expense_total:.1%} {title_total.lower()}" if expense_total and expense_total > 0 else "")
                                   + (f" · {amount / period_revenue:.1%} doanh số" if full_cost and period_revenue > 0 else ""))
                        frame = pd.DataFrame(rows)
                        frame["Số tiền (VND)"] = frame["Số tiền (VND)"].map(float)
                    elif alert:
                        st.subheader(f"Tracking · {alert['PO']}")
                        frame = pd.DataFrame([alert])
                        st.button("Mở Tracking →", key="dash_alert_tracking", on_click=_go_page, args=("Tracking",))
                    else:
                        st.subheader(kind)
                        if kind in ("Lợi nhuận sau phí", "Biên lợi nhuận"):
                            st.caption("Các dòng PO đủ dữ liệu dùng để tính chỉ số.")
                        frame = detail_sources[kind]
                    if frame.empty:
                        st.caption("Chưa có dữ liệu.")
                    else:
                        st.dataframe(frame, hide_index=True, width="stretch")
                    return
                st.session_state.pop("_dash_overview_detail", None)

            if SEE_PRICE:
                coverage = [scope_label]
                if SEE_COST:
                    coverage.append(f"{title_total}: {fmt_short(expense_total)} VND" if expense_total is not None
                                    else "Chưa đủ dữ liệu chi phí")
                    if full_cost and period_revenue > 0 and expense_total is not None:
                        coverage.append(f"Chi phí / doanh số: {expense_total / period_revenue:.1%}")
                st.caption(" · ".join(coverage))

            c1, c2, c3, c4, c5, c6 = st.columns(6)
            kpi(c1, "Doanh thu (PO khách)", fmt_short(revenue_total) if SEE_PRICE else LOCK, f"VND · {len(rev)} dòng hàng" if SEE_PRICE else "Không có quyền xem giá bán")
            kpi(c2, "Chi phí mua hàng (PO NCC)", fmt_short(cost_total) if SEE_COST else LOCK, f"VND · {len(cost)} dòng hàng" if SEE_COST else "Không có quyền xem giá vốn")
            if SEE_COST and SEE_PRICE:
                # 16/11 anh Alex chọn: số chính = theo giá mua thật (bảng chi phí PO); theo giá khai HQ ở dòng phụ
                kpi(c3, "Lợi nhuận sau phí", fmt_short(profit_th) if profit_th is not None else "—",
                    f"Theo báo giá (lãi thật) · sổ sách theo giá khai HQ {fmt_short(profit_total)}" if profit_th is not None else "Chưa đủ dữ liệu chi phí",
                    "good" if profit_th is not None and profit_th > 0 else "bad" if profit_th is not None and profit_th < 0 else "", tip=_dash_cost_tip)
                kpi(c4, "Biên lợi nhuận", f"{margin_th:.1f}%" if margin_th is not None else "—",
                    f"Theo báo giá (lãi thật) · sổ sách theo giá khai HQ {margin_pct:.1f}% · trên {fmt_short(margin_base)}" if margin_th is not None else "Chưa có doanh số và lợi nhuận cùng nguồn",
                    "good" if margin_th is not None and margin_th >= 15 else "warn" if margin_th is not None and margin_th >= 10 else "bad" if margin_th is not None else "")
                if kho_rev:
                    note("ⓘ Biên lợi nhuận là ước tính trên các dòng có doanh số và lợi nhuận trong bảng chi phí, "
                               "KHÔNG phải biên của toàn bộ doanh số Kho hoặc tất cả PO. PO chưa có chi phí không được suy đoán lãi.")
            else:
                kpi(c3, "Lợi nhuận sau phí", LOCK, "Không có quyền xem"); kpi(c4, "Biên lợi nhuận", LOCK, "Không có quyền xem")

            # Additional ZIP KPI displays are read-only and fail closed if a source is missing.
            # AR matches the ZIP's unpaid-payment definition, without changing payment workflows.
            if SEE_PRICE:
                try:
                    _ar_total = sum(to_float(r.get("amount")) for r in unpaid)
                    kpi(c5, "Phải thu (chưa TT)", fmt_short(_ar_total), f"VND · {len(unpaid)} khoản", "warn")
                except Exception:
                    kpi(c5, "Phải thu (chưa TT)", "—", "Không đọc được dữ liệu")
            else:
                kpi(c5, "Phải thu (chưa TT)", LOCK, "Không có quyền xem")

            if "Tracking" in NAV_PAGES:
                try:
                    kpi(c6, "Đơn đang theo dõi", f"{len(tracked):,}", "Dòng Tracking khách hàng")
                except Exception:
                    kpi(c6, "Đơn đang theo dõi", "—", "Không đọc được Tracking")
            else:
                kpi(c6, "Đơn đang theo dõi", LOCK, "Không có quyền xem Tracking")

            for i, (col, label) in enumerate(zip((c1, c2, c3, c4, c5, c6),
                    ("Doanh thu (PO khách)", "Chi phí mua hàng (PO NCC)", "Lợi nhuận sau phí",
                     "Biên lợi nhuận", "Phải thu (chưa TT)", "Đơn đang theo dõi"))):
                if label in detail_sources and col.button("Xem chi tiết", key=f"dash_kpi_detail_{i}", width="stretch"):
                    show_detail(label)

            trend, order_panel, ranking = st.columns([1.55, .85, 1], gap="small")
            with trend.container(border=True):
                st.markdown("#### Doanh số, chi phí & lợi nhuận")
                available = []
                if SEE_PRICE:
                    available.append(("Doanh thu", rev))
                if SEE_COST:
                    available.append(("Chi phí mua", cost))
                if SEE_PRICE and SEE_COST:
                    available.append(("Lợi nhuận theo PO", prof))
                _dash_monthly_chart(st, alt, pd, available, fmt_short)

            with order_panel.container(border=True, key="card_dash_order_status"):
                st.markdown("#### Trạng thái xử lý PO")
                if alert_rows:
                    status_counts = collections.Counter(row["Trạng thái"] for row in alert_rows)
                    status_data = pd.DataFrame(list(status_counts.items()), columns=["Trạng thái", "Số PO"])
                    ring = alt.Chart(status_data).mark_arc(innerRadius=36, outerRadius=58).encode(
                        theta=alt.Theta("Số PO:Q"),
                        color=alt.Color("Trạng thái:N", title=None, legend=alt.Legend(orient="bottom", columns=2),
                                        scale=alt.Scale(domain=["Chờ NCC", "Sẵn sàng giao", "Sắp hạn", "Quá hạn"],
                                                        range=["#2F9BFF", "#26D991", "#F4C46A", "#F45D67"])),
                        tooltip=["Trạng thái", "Số PO"],
                    )
                    label = alt.Chart(pd.DataFrame({"Tổng": [len(alert_rows)]})).mark_text(
                        color="#F6FAFF", fontSize=22, fontWeight="bold").encode(text="Tổng:Q")
                    st.altair_chart((ring + label).properties(height=126), key="dash_status_ring", width="stretch")
                    st.caption(f"{len(alert_rows)} PO trong các nhóm theo dõi")
                elif "Tracking" in NAV_PAGES:
                    st.caption("Không có PO cần chú ý trong các nhóm.")
                else:
                    st.caption("Vai trò này không được xem Tracking.")

            def top_groups(rows, group_of, value_of):
                totals_by_group = collections.defaultdict(float)
                for row in rows:
                    totals_by_group[group_of(row)] += value_of(row)
                ordered = sorted(totals_by_group.items(), key=lambda row: -row[1])
                return [(group, value) for group, value in ordered if value > 0][:5], sum(totals_by_group.values())

            if SEE_PRICE and not rev.empty:
                with ranking.container(border=True, key="card_dash_top_customers"):
                    ranking_options = ["Top khách hàng"] + (["Cơ cấu chi phí"] if can_show_expense_detail else [])
                    ranking_view = st.radio("Xếp hạng", ranking_options, key="dash_ranking_mode",
                                            horizontal=True, label_visibility="collapsed")
                    if ranking_view == "Top khách hàng":
                        groups, total = top_groups(period_sales, lambda r: safe_str(r.get("customer")) or "Chưa rõ khách",
                                                   lambda r: to_float(r.get("total_price")))
                        st.caption("% trên doanh số trong kỳ")
                        _dash_share_chart(st, alt, pd, groups, total, key="dash_customer_share")
                    else:
                        if expense_total is not None:
                            st.caption(f"% trên {title_total.lower()} trong kỳ. Bấm một cột để xem hồ sơ.")
                        expense_rows = sorted(
                            ((name, float(sum(r["Số tiền (VND)"] for r in rows))) for name, rows in costs.items()),
                            key=lambda row: -row[1],
                        )
                        if any(value < 0 for _, value in expense_rows):
                            st.caption("Tổng chi đã trừ các khoản điều chỉnh giảm.")
                        chosen_expense = _dash_share_chart(st, alt, pd,
                            [(name, value) for name, value in expense_rows if value > 0][:5], expense_total,
                            key="dash_expense_chart", selectable=True)
                        if chosen_expense in costs:
                            show_detail("expense", chosen_expense)
                with st.expander("Danh mục và Sales", expanded=False):
                    categories, sales = st.columns(2, gap="small")
                    with categories:
                        st.markdown("#### Top 5 danh mục")
                        metric = st.radio("Xếp theo", ["Doanh thu", "Số lượng bán"], horizontal=True, key="dash_category_metric")
                        category = lambda r: safe_str(r.get("category")) or "Chưa phân loại"
                        if metric == "Số lượng bán":
                            units = sorted({safe_str(r.get("unit")).strip().casefold() for r in period_sales} - {""})
                            if units:
                                unit = st.selectbox("Đơn vị tính", units, key="dash_category_unit")
                                scoped = [r for r in period_sales if safe_str(r.get("unit")).strip().casefold() == unit]
                                groups, total = top_groups(scoped, category, lambda r: to_float(r.get("qty")))
                                st.caption(f"% trên tổng số lượng có đơn vị {unit}")
                            else:
                                groups, total = [], 0
                        else:
                            groups, total = top_groups(period_sales, category, lambda r: to_float(r.get("total_price")))
                            st.caption("% trên doanh số trong kỳ")
                        _dash_share_chart(st, alt, pd, groups, total, key="dash_category_share")
                    with sales:
                        st.markdown("#### Top Sales")
                        assigns, error = app_context["load_sales_assignments"]()
                        if error:
                            st.caption("Chưa đọc được phân công Sales.")
                        else:
                            rankings = app_context["sales_report"](
                                period_sales, app_context["sales_periods"](assigns), year, app_context["sales_user_names"]())
                            assigned = [(r["Sales"], r["Doanh số"]) for r in rankings if r["user"]][:3]
                            _dash_share_chart(st, alt, pd, assigned, period_revenue, key="dash_sales_share")
                            unknown = sum(r["Doanh số"] for r in rankings if not r["user"])
                            if unknown:
                                st.caption(f"Chưa gán Sales · {fmt_short(unknown)} VND")
            elif can_show_expense_detail and costs:
                with ranking.container(border=True, key="card_dash_top_customers"):
                    st.markdown("#### Cơ cấu chi phí")
                    expense_rows = sorted(
                        ((name, float(sum(r["Số tiền (VND)"] for r in rows))) for name, rows in costs.items()),
                        key=lambda row: -row[1],
                    )
                    chosen_expense = _dash_share_chart(st, alt, pd,
                        [(name, value) for name, value in expense_rows if value > 0][:5], expense_total,
                        key="dash_expense_chart", selectable=True)
                    if chosen_expense in costs:
                        show_detail("expense", chosen_expense)

            alerts_box, receivables_box = st.columns(2, gap="small")
            if alert_rows:
                with alerts_box.container(border=True):
                    st.markdown("#### Cảnh báo đơn hàng cần xử lý")
                    headings = st.columns([1, 1, 1.2, .65])
                    for cell, label in zip(headings, ("Trạng thái", "Mã PO", "Đối tác")):
                        cell.caption(label)
                    for index, row in enumerate(alert_rows[:5]):
                        status, po, partner, action = st.columns([1, 1, 1.2, .65], vertical_alignment="center")
                        status.text(row["Trạng thái"])
                        po.text(row["PO"])
                        partner.text(row["Đối tác"] or "—")
                        if action.button("Xem →", key=f"dash_alert_open_{index}"):
                            show_detail("order", (row["PO"], row["Đối tác"]))
                    st.button("Xem Tracking →", key="dash_status_tracking", on_click=_go_page, args=("Tracking",))
            elif "Tracking" in NAV_PAGES:
                with alerts_box:
                    st.button("Xem Tracking →", key="dash_status_tracking", on_click=_go_page, args=("Tracking",))

            if upcoming:
                with receivables_box.container(border=True):
                    st.markdown("#### Khoản phải thu sắp đến hạn")
                    st.dataframe(pd.DataFrame([
                        {"Hóa đơn": row.get("invoice_no") or "—", "Khách hàng": row.get("partner"),
                         "Số tiền (VND)": fmt_num(to_float(row.get("amount"))), "Hạn thanh toán": f"{due:%d/%m/%Y}"}
                        for due, row in upcoming[:5]
                    ]), hide_index=True, width="stretch")

            with st.expander("Biểu đồ khác", expanded=False):
                with st.container(key="card_dash_sales_trend"):
                    # --- 5. CHARTS ---
                    sec("04 · BIỂU ĐỒ", "Doanh số, chi phí & cơ cấu")
                    if not SEE_PRICE: rev = rev.iloc[0:0]          # ẩn theo quyền: không vẽ phần không được xem
                    if not SEE_COST: cost = cost.iloc[0:0]
                    if not (SEE_COST and SEE_PRICE): prof = prof.iloc[0:0]
                    if rev.empty and cost.empty:
                        st.caption("Chưa có dữ liệu PO để vẽ biểu đồ. Hãy lưu PO Khách hàng / PO Nhà cung cấp ở tab QUẢN LÝ PO.")
                    else:
                        # Chỉ vẽ biểu đồ đang chọn (st.tabs vẽ cả 4 mỗi lần bấm -> chậm ~1-2s)
                        _CH = ["Theo tháng", "Theo năm", "Chi phí theo NCC", "Cơ cấu"]   # 17/11: nhãn ngắn để đủ 4 tab trong khối (trước "Cơ cấu" bị khuất)
                        _ch = subtabs("Biểu đồ", _CH, "dash_chart")
                        if _ch == _CH[0]:
                            if not rev.empty:
                                chart_data = rev.groupby(["Month", "Who"])["Amount"].sum().reset_index()
                                line_data = rev.groupby("Month")["Amount"].sum().reset_index()
                                bar = alt.Chart(chart_data).mark_bar().encode(
                                    x=alt.X("Month:N", title="Tháng"), y=alt.Y("Amount:Q", title="Doanh thu (VND)"),
                                    color=alt.Color("Who:N", title="Khách hàng"),
                                    tooltip=["Month", alt.Tooltip("Who", title="Khách hàng"), alt.Tooltip("Amount", format=",.0f")])
                                line = alt.Chart(line_data).mark_line(color=UI["warn"], point=True).encode(x="Month:N", y="Amount:Q")
                                txt = alt.Chart(line_data).mark_text(dy=-10, color=UI["warn"], font="IBM Plex Mono").encode(x="Month:N", y="Amount:Q", text=alt.Text("Amount:Q", format=",.0f"))
                                st.altair_chart((bar + line + txt).properties(height=200), width="stretch")
                            else: st.caption("Chưa có doanh thu. Bắt đầu bằng: Quản lý PO › ☰ Nhập PO mới.")
                        if _ch == _CH[1]:
                            yr = pd.concat([
                                rev.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Doanh thu"),
                                cost.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Chi phí mua"),
                                prof.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Lợi nhuận")], ignore_index=True)
                            if not yr.empty:
                                st.altair_chart(alt.Chart(yr).mark_bar().encode(
                                    x=alt.X("Year:N", title="Năm"), xOffset="Loại:N", y=alt.Y("Amount:Q", title="VND"),
                                    color=alt.Color("Loại:N", scale=alt.Scale(domain=["Doanh thu", "Chi phí mua", "Lợi nhuận"], range=[UI["accent"], UI["bad"], UI["warn"]])),
                                    tooltip=["Year", "Loại", alt.Tooltip("Amount", format=",.0f")]).properties(height=200), width="stretch")
                                pv = yr.pivot_table(index="Year", columns="Loại", values="Amount", aggfunc="sum").fillna(0)
                                st.dataframe(pv.map(fmt_num), width="stretch")
                        if _ch == _CH[2]:
                            if not cost.empty:
                                cd = cost.groupby(["Month", "Who"])["Amount"].sum().reset_index()
                                st.altair_chart(alt.Chart(cd).mark_bar().encode(
                                    x=alt.X("Month:N", title="Tháng"), y=alt.Y("Amount:Q", title="Chi phí mua (VND)"),
                                    color=alt.Color("Who:N", title="Nhà cung cấp"),
                                    tooltip=["Month", alt.Tooltip("Who", title="NCC"), alt.Tooltip("Amount", format=",.0f")]).properties(height=200), width="stretch")
                                tb = cost.groupby(["Year", "Who"])["Amount"].sum().reset_index().rename(columns={"Who": "Nhà cung cấp", "Amount": "Chi phí (VND)"})
                                tb["Chi phí (VND)"] = tb["Chi phí (VND)"].apply(fmt_num)
                                st.dataframe(tb, width="stretch", hide_index=True)
                            else: st.caption("Chưa có PO nhà cung cấp. Bắt đầu bằng: Quản lý PO › chọn PO khách › 🏭 Đặt hàng NCC.")
                        if _ch == _CH[3]:
                            def pie(df_src, title):
                                agg = df_src.groupby("Who")["Amount"].sum().reset_index()
                                agg = agg[agg["Amount"] > 0]
                                if agg.empty: st.caption(f"{title}: chưa có dữ liệu"); return
                                agg["Percent"] = (agg["Amount"] / agg["Amount"].sum() * 100).round(1)
                                base = alt.Chart(agg).encode(theta=alt.Theta("Amount:Q", stack=True))
                                st.write(f"**{title}**")
                                st.altair_chart(base.mark_arc(outerRadius=110).encode(
                                    color=alt.Color("Who:N", title=""), tooltip=["Who", alt.Tooltip("Amount", format=",.0f"), "Percent"]), width="stretch")
                            type_map = {clean_key(r.get("item_code")): safe_str(r.get("type")) or "Other" for r in db_items.to_dict("records")} if not db_items.empty else {}
                            p1, p2, p3 = st.columns(3)
                            with p1: pie(rev, "Doanh thu theo Khách hàng")
                            with p2: pie(rev.assign(Who=rev["item_code"].apply(lambda x: type_map.get(clean_key(x), "Other"))), "Doanh thu theo Loại SP")
                            with p3: pie(cost, "Chi phí theo NCC")

        if _dt == DASH_TABS[1]:
            # 16/11 gọn 1 màn hình: bỏ hàng nút tắt (trùng thanh trái), bảng PO gần đây (trùng tab Giao dịch theo kỳ), hoạt động (trùng 🔔).
            if "Tracking" in NAV_PAGES:
                _dash_ship = cached_alerts() or {}
                with st.container(key="dash_ship_row", horizontal=True, gap="medium", vertical_alignment="center"):   # 1 hàng gọn
                    st.markdown("**🚚 Hàng về / Tracking:** " + " · ".join(f"{_lbl} **{len(_dash_ship.get(_k, []))}**" for _lbl, _k in
                                (("Sẵn sàng giao", "ready"), ("Sắp đến hạn", "due_soon"), ("Quá hạn", "overdue"))))
                    st.button("Mở Tracking →", key="dash_tracking_open", on_click=_go_page, args=("Tracking",))

            _kr = [o for o in kho_rev if sel_year == "Tất cả" or (parse_date(o["order_date"]) and str(parse_date(o["order_date"]).year) == sel_year)]
            if _kr and SEE_PRICE:
                with st.expander(f"🏢 Doanh số từ Kho theo pháp nhân & khách ({len(_kr)} dòng)", expanded=False):
                    note("Luật (PO không qua quy trình báo giá): mã HEV không IMV CODE → HANSOL · HEV + IMV CODE → IMARKET · DRT chia đều các công ty "
                               "Dreamtech trong Master data · 'OLP-DRT', 'CSG-DRT', 'NEXGA-AJAX' = pháp nhân + khách; khách nhiều xưởng → chia đều."
                               + (f" · Đã bỏ {kho_sales_orders.dups} dòng Kho trùng (trùng y hệt, hoặc cùng hàng + SL + thành tiền trong 7 ngày ghi 2 lần qua iMarket)." if getattr(kho_sales_orders, "dups", 0) else ""))
                    _kd = pd.DataFrame(_kr).groupby(["entity", "customer"], as_index=False)["total_price"].sum().sort_values(["entity", "total_price"], ascending=[True, False])
                    _ke = _kd.groupby("entity", as_index=False)["total_price"].sum()
                    st.dataframe(_ke.rename(columns={"entity": "Pháp nhân", "total_price": "Doanh số"}).style.format({"Doanh số": "{:,.0f}"}), hide_index=True, width="stretch")
                    st.dataframe(_kd.rename(columns={"entity": "Pháp nhân", "customer": "Khách hàng", "total_price": "Doanh số"}).style.format({"Doanh số": "{:,.0f}"}),
                                 hide_index=True, width="stretch")

            # --- 3b. MỤC TIÊU DOANH SỐ (theo PO khách): năm / tháng – đạt bao nhiêu %, còn thiếu bao nhiêu ---
            def load_targets(year):
                """{tháng: mục tiêu} (0 = cả năm). None nếu chưa có bảng crm_sales_targets (chưa chạy SQL)."""
                try: rows = cached_query(f"targets:{int(year)}", ("crm_sales_targets",),
                                         lambda: supabase.table("crm_sales_targets").select("*").eq("year", int(year)).execute().data or [])
                except Exception as e:
                    st.session_state["_tg_err"] = str(e); return None
                return {int(to_float(r.get("month"))): to_float(r.get("target_vnd")) for r in rows if safe_str(r.get("month")) != ""}

            def render_sales_targets():
                today = datetime.now().date()
                year = int(sel_year) if sel_year != "Tất cả" else today.year
                targets = load_targets(year)
                h1, h2 = st.columns([5, 1], vertical_alignment="center")
                with h1: sec(f"01 · MỤC TIÊU DOANH SỐ {year}", "Đạt bao nhiêu % tháng & năm", "Tính theo PO khách (ngày đặt hàng)")
                if targets is None:
                    err = st.session_state.pop("_tg_err", "")
                    if re.search(r"PGRST205|does not exist|Could not find the table|schema cache", err, re.I):
                        st.caption("Chưa bật mục tiêu doanh số: chạy lại file **SUPABASE_MIGRATION.sql** trong Supabase (tạo bảng `crm_sales_targets`), rồi bấm ↻ Làm mới dữ liệu (Dashboard).")
                    else: st.warning(f"🔌 Không đọc được mục tiêu doanh số (mất mạng?) – bấm ↻ Làm mới dữ liệu (Dashboard) để thử lại. {err[:150]}")
                    return
                with h2.popover("🎯 Đặt mục tiêu", width="stretch"):
                    ty = int(st.number_input("Năm", min_value=2020, max_value=2100, value=year, step=1, key="tg_year"))
                    cur_t = targets if ty == year else (load_targets(ty) or {})
                    ann = st.text_input("Mục tiêu CẢ NĂM (VND)", value=fmt_num(cur_t[0]) if cur_t.get(0) else "", key=f"tg_ann_{ty}",
                                        placeholder="vd 12 tỷ / 12000000000", help="Gõ được '12 tỷ', '850tr', '1.200.000.000'")
                    ann_v = to_float(ann)
                    df_m = pd.DataFrame([{"Tháng": m, "Đặt riêng (VND)": fmt_num(cur_t[m]) if cur_t.get(m) else ""} for m in range(1, 13)])
                    ed_m = st.data_editor(df_m, hide_index=True, disabled=["Tháng"], key=f"tg_ed_{ty}", width="stretch", height=38 + 35 * 12,
                                          column_config={"Đặt riêng (VND)": st.column_config.TextColumn(help="Để trống = tự chia đều phần còn lại của năm")})
                    fixed = {int(r["Tháng"]): to_float(r["Đặt riêng (VND)"]) for r in ed_m.to_dict("records") if safe_str(r["Đặt riêng (VND)"])}
                    plan = month_targets({0: ann_v, **fixed})
                    st.caption(f"Áp dụng: {' · '.join(f'T{m} {fmt_num(v)}' for m, v in plan.items())}")
                    if fixed and ann_v and sum(fixed.values()) > ann_v: st.warning("Tổng các tháng đặt riêng đang LỚN HƠN mục tiêu năm.")
                    if st.button("💾 Lưu mục tiêu", key="tg_save", type="primary"):
                        if ann_v <= 0 and not fixed: st.error("Chưa nhập mục tiêu.")
                        else:
                            # ghi mới trước, xoá bản cũ sau: lỗi mạng giữa chừng không làm mất mục tiêu đang có
                            old_ids = [r["id"] for r in (supabase.table("crm_sales_targets").select("id").eq("year", ty).execute().data or [])]
                            now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            db_insert("crm_sales_targets", [{"year": ty, "month": 0, "target_vnd": ann_v or sum(plan.values()), "updated_at": now_s}] +
                                      [{"year": ty, "month": m, "target_vnd": v, "updated_at": now_s} for m, v in fixed.items()])
                            if old_ids: supabase.table("crm_sales_targets").delete().in_("id", old_ids).execute()
                            st.session_state["_msg_tg"] = f"✅ Đã lưu mục tiêu doanh số {ty}: {fmt_num(ann_v or sum(plan.values()))} VND."
                            st.rerun()
                if st.session_state.get("_msg_tg"): st.success(st.session_state.pop("_msg_tg"))
                if not targets:
                    st.caption(f"Chưa đặt mục tiêu doanh số năm {year} – bấm **🎯 Đặt mục tiêu** (chỉ cần nhập số cả năm, app tự chia 12 tháng).")
                    return
                p = target_progress(targets, list(zip(rev_all["date"], rev_all["Amount"])), year, today)
                vnd = lambda x: fmt_num(round(to_float(x)))      # tiền VND: không lẻ (4,166,666,666.667 -> 4,166,666,667)
                m = p["month"]
                k1, k2, k3, k4 = st.columns(4)
                k1.metric(f"Tháng {m}/{year} – đã đạt", vnd(p["month_actual"]), f"{p['pct_month']:.1f}% của {vnd(p['month_target'])}",
                          delta_color="off", delta_arrow="off")
                k2.metric(f"Tháng {m} – còn thiếu", vnd(p["remain_month"]), "✅ Đã đạt mục tiêu tháng" if p["remain_month"] <= 0 else
                          f"đúng tiến độ đến hôm nay: {vnd(p['month_pace'])}", delta_color="off", delta_arrow="off")
                k3.metric(f"Năm {year} – đã đạt", vnd(p["ytd"]), f"{p['pct_year']:.1f}% của {vnd(p['annual'])}", delta_color="off", delta_arrow="off")
                k4.metric(f"Năm {year} – còn thiếu", vnd(p["remain_year"]), "✅ Đã đạt mục tiêu năm" if p["remain_year"] <= 0 else
                          f"cần ~{vnd(p['need_per_month'])}/tháng × {p['months_left']} tháng", delta_color="off", delta_arrow="off")
                b1, b2 = st.columns(2)
                b1.progress(min(p["pct_month"] / 100, 1.0), text=f"Tháng {m}: {p['pct_month']:.1f}%")
                b2.progress(min(p["pct_year"] / 100, 1.0), text=f"Năm {year}: {p['pct_year']:.1f}%")
                if p["remain_year"] > 0 and p["months_left"]:
                    st.caption((f"📈 Đang **NHANH** hơn tiến độ {vnd(p['pace_diff'])}" if p["pace_diff"] >= 0 else
                                f"📉 Đang **CHẬM** hơn tiến độ {vnd(-p['pace_diff'])}") + f" (đúng tiến độ thì đến hôm nay phải đạt {vnd(p['pace'])}).")
                with st.expander("📊 Doanh số từng tháng so với mục tiêu"):
                    df_t = pd.DataFrame(p["rows"])
                    df_t["Tháng"] = df_t["month"].apply(lambda x: f"T{x:02d}")
                    bars = alt.Chart(df_t).mark_bar(color=UI["accent"], cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(x=alt.X("Tháng:N", title=None), y=alt.Y("actual:Q", title="VND"),
                                                                          tooltip=[alt.Tooltip("actual:Q", title="Đã đạt", format=",.0f"),
                                                                                   alt.Tooltip("target:Q", title="Mục tiêu", format=",.0f"),
                                                                                   alt.Tooltip("pct:Q", title="%", format=".1f")])
                    tick = alt.Chart(df_t).mark_tick(color=UI["warn"], thickness=3, size=28).encode(x="Tháng:N", y="target:Q")
                    st.altair_chart((bars + tick).properties(height=230), width="stretch")
                    st.caption("Cột teal = đã đạt (PO khách) · vạch vàng = mục tiêu tháng")

            if SEE_PRICE:
                if _dashboard_fold("01 · MỤC TIÊU DOANH SỐ", "target"):
                    with st.container(key="card_target"): render_sales_targets()

            # --- 4b. KHU VỰC & LOẠI HÀNG: bản đồ tỉnh (vòng tròn theo doanh số, khoảng cách từ văn phòng), doanh số theo loại hàng ---
            def render_territory():
                in_year = lambda d: sel_year == "Tất cả" or (parse_date(d) and str(parse_date(d).year) == sel_year)
                h1, h2 = st.columns([2.2, 3], vertical_alignment="bottom")
                with h1: sec("03 · KHU VỰC & LOẠI HÀNG", "Doanh số theo tỉnh & loại hàng", "Machine · Spare part · Service · Solution…")
                f1, f2, f3 = h2.columns([1.5, 1, 1])
                basis = f1.radio("Đo theo", ["Doanh số PO", "Giá trị báo giá"], horizontal=True, key="terr_basis")
                provs = list(PROVINCES)
                off_default = safe_str(st.secrets.get("office_province", "")) if hasattr(st, "secrets") else ""
                office = f2.selectbox("Văn phòng", provs, index=provs.index(off_default) if off_default in provs else provs.index("Hà Nội"), key="terr_office")
                region = f3.selectbox("Vùng bản đồ", ["Miền Bắc", "Miền Trung", "Miền Nam", "Toàn quốc"], index=["Miền Bắc", "Miền Trung", "Miền Nam"].index(region_of(office))
                                      if region_of(office) in ("Miền Bắc", "Miền Trung", "Miền Nam") else 3, key="terr_region")
                if basis == "Doanh số PO":
                    rows = [{"customer": r.get("customer"), "amount": r.get("total_price"), "category": r.get("category")}
                            for r in sales_rows if in_year(r.get("order_date"))]
                else:   # báo giá đã gửi (không tính giá cũ nhập từ Sheet)
                    rows = [{"customer": r.get("customer"), "amount": r.get("total_price_vnd"), "category": r.get("category")}
                            for r in fetch_all_rows("crm_quotations_log") if not safe_str(r.get("history_id")).startswith("IMP-") and in_year(r.get("date"))]
                prov, cats, pc = area_breakdown(rows, fetch_all_rows("crm_customers"), office)
                if not prov:
                    st.caption(f"Chưa có {'PO khách' if basis == 'Doanh số PO' else 'báo giá'} nào{'' if sel_year == 'Tất cả' else ' năm ' + sel_year} để phân tích theo tỉnh / loại hàng.")
                    return
                total = sum(p["amount"] for p in prov)
                m_col, c_col = st.columns([3, 2], gap="medium")
                # Bản đồ: kinh độ/vĩ độ tỉnh lỵ; vòng tròn = doanh số, đường đứt = khoảng cách từ văn phòng
                on_map = [p for p in prov if p["lat"] is not None and (region == "Toàn quốc" or p["region"] == region)]
                o_lat, o_lon = PROVINCES[office][:2]
                pts = pd.DataFrame([dict(p, label=p["province"], sub=f"{fmt_short(p['amount'])} · {p['customers']} KH" + (f" · {p['km']:.0f} km" if p["km"] else ""),
                                         o_lat=o_lat, o_lon=o_lon) for p in on_map])
                with m_col:
                    if pts.empty: st.caption(f"Không có doanh số ở {region}.")
                    else:
                        lats, lons = list(pts["lat"]) + [o_lat], list(pts["lon"]) + [o_lon]
                        pad_y, pad_x = max(0.25, (max(lats) - min(lats)) * 0.15), max(0.35, (max(lons) - min(lons)) * 0.25)
                        X = alt.X("lon:Q", scale=alt.Scale(domain=[min(lons) - pad_x, max(lons) + pad_x * 1.8]), axis=None)
                        Y = alt.Y("lat:Q", scale=alt.Scale(domain=[min(lats) - pad_y, max(lats) + pad_y]), axis=None)
                        base = alt.Chart(pts)
                        links = base.mark_rule(color="#2A3A49", strokeDash=[3, 5], strokeWidth=1.2).encode(x=X, y=Y, x2="o_lon:Q", y2="o_lat:Q")
                        size = alt.Size("amount:Q", scale=alt.Scale(range=[250, 3200]), legend=None)
                        halo = base.mark_circle(color=UI["accent"], opacity=0.18, stroke=UI["accent"], strokeWidth=1.5).encode(x=X, y=Y, size=size,
                            tooltip=[alt.Tooltip("province:N", title="Tỉnh"), alt.Tooltip("amount:Q", title="Giá trị", format=",.0f"),
                                     alt.Tooltip("customers:Q", title="Số khách"), alt.Tooltip("km:Q", title="Km (ước tính)"), alt.Tooltip("top_cat:N", title="Loại chính")])
                        dot = base.mark_circle(color=UI["accent"], size=40, opacity=1).encode(x=X, y=Y)
                        name = base.mark_text(align="left", dx=16, dy=-7, fontSize=12.5, fontWeight=600, color=UI["text"], font="Inter").encode(x=X, y=Y, text="label:N")
                        sub = base.mark_text(align="left", dx=16, dy=8, fontSize=11, color=UI["muted"], font="IBM Plex Mono").encode(x=X, y=Y, text="sub:N")
                        hq = alt.Chart(pd.DataFrame([{"lat": o_lat, "lon": o_lon, "t": f"{office} · VP"}]))
                        hq_dot = hq.mark_circle(color=UI["text"], size=160, opacity=1).encode(x=X, y=Y)
                        hq_txt = hq.mark_text(dy=20, fontSize=12, fontWeight=600, color=UI["text"], font="Inter").encode(x=X, y=Y, text="t:N")
                        st.altair_chart((links + halo + dot + name + sub + hq_dot + hq_txt).properties(height=430)
                                        .configure(background="transparent").configure_view(strokeWidth=0), width="stretch")
                        st.caption(f"{basis} · {region} · {fmt_short(sum(p['amount'] for p in on_map))} / tổng {fmt_short(total)} · khoảng cách = đường bộ ước tính từ {office}")
                with c_col:
                    st.markdown(f'<span class="crm-eyebrow">THEO LOẠI HÀNG</span>', unsafe_allow_html=True)
                    dfc = pd.DataFrame(cats)
                    dfc["txt"] = dfc.apply(lambda r: f"{fmt_short(r['amount'])} · {r['share']:.0f}%", axis=1)
                    cat_scale = alt.Scale(domain=PRODUCT_CATS + ["Chưa phân loại"], range=[UI["accent"], "#5B8CFF", UI["warn"], "#B58CFF", "#7FE3D6", UI["muted"], "#3A4756"])
                    bars = alt.Chart(dfc).mark_bar(cornerRadiusEnd=4, size=18).encode(
                        y=alt.Y("category:N", sort="-x", title=None, axis=alt.Axis(labelColor=UI["text"], labelFont="IBM Plex Sans", labelFontSize=12, ticks=False, domain=False)),
                        x=alt.X("amount:Q", title=None, axis=None), color=alt.Color("category:N", scale=cat_scale, legend=None),
                        tooltip=[alt.Tooltip("category:N", title="Loại"), alt.Tooltip("amount:Q", title="Giá trị", format=",.0f"), alt.Tooltip("share:Q", title="%", format=".1f")])
                    labels = alt.Chart(dfc).mark_text(align="left", dx=6, color=UI["muted"], font="IBM Plex Mono", fontSize=11).encode(
                        y=alt.Y("category:N", sort="-x"), x="amount:Q", text="txt:N")
                    st.altair_chart((bars + labels).properties(height=max(120, 34 * len(dfc))).configure(background="transparent").configure_view(strokeWidth=0), width="stretch")
                    if any(c["category"] == "Chưa phân loại" for c in cats):
                        note("“Chưa phân loại” = PO/báo giá cũ chưa có loại hàng – từ giờ chọn loại ở cột 'Loại hàng' khi làm báo giá / PO.")
                    st.markdown(f'<span class="crm-eyebrow">TỈNH × LOẠI HÀNG (TOP 8)</span>', unsafe_allow_html=True)
                    top = [p["province"] for p in prov[:8]]
                    dpc = pd.DataFrame([x for x in pc if x["province"] in top])
                    st.altair_chart(alt.Chart(dpc).mark_bar(size=14).encode(
                        y=alt.Y("province:N", sort=top, title=None, axis=alt.Axis(labelColor=UI["text"], labelFontSize=12, ticks=False, domain=False)),
                        x=alt.X("amount:Q", stack="normalize", title=None, axis=alt.Axis(format="%", labelColor=UI["dim"], grid=False)),
                        color=alt.Color("category:N", scale=cat_scale, legend=alt.Legend(orient="bottom", title=None, labelColor=UI["muted"], columns=3)),
                        tooltip=["province", "category", alt.Tooltip("amount:Q", format=",.0f")]).properties(height=max(120, 26 * len(top)))
                        .configure(background="transparent").configure_view(strokeWidth=0), width="stretch")
                with st.expander(f"📋 Bảng doanh số theo tỉnh ({len(prov)} tỉnh)"):
                    st.dataframe(pd.DataFrame([{"Tỉnh": p["province"], "Vùng": p["region"], "Số khách": p["customers"], "Số dòng": p["lines"],
                                                "Giá trị (VND)": fmt_num(p["amount"]), "%": f"{p['share']:.1f}%",
                                                "Km từ VP": "" if p["km"] is None else f"{p['km']:.0f}",
                                                "~Thời gian": "" if p["minutes"] is None else f"{p['minutes'] // 60}h{p['minutes'] % 60:02d}",
                                                "Loại chính": p["top_cat"]} for p in prov]), hide_index=True, width="stretch")

            if SEE_PRICE:
                if _dashboard_fold("03 · KHU VỰC & LOẠI HÀNG", "territory"):
                    with st.container(key="card_territory"): render_territory()
                # --- TỶ LỆ TRÚNG BÁO GIÁ: mỗi item của bản mới nhất mỗi báo giá = 1 lượt; trúng = có PO khách, trượt = đánh dấu kèm lý do ---
                if _dashboard_fold("05 · TỶ LỆ TRÚNG BÁO GIÁ", "winrate"):
                    with st.container(key="card_winrate"):
                        sec("05 · TỶ LỆ TRÚNG BÁO GIÁ", "Báo giá → PO",
                            help="Mỗi item trong bản MỚI NHẤT của mỗi báo giá = 1 lượt. Trúng = item đã vào PO khách (lưu PO từ báo giá / khớp báo giá). "
                                 f"Trượt = đánh dấu ở Báo giá › Lịch sử (kèm lý do), hoặc chờ quá {QUOTE_PENDING_DAYS} ngày kể từ ngày báo giá mà khách chưa đặt. "
                                 "Tỷ lệ trúng = trúng / (trúng + trượt), chưa tính item đang chờ PO.")
                        try: _oc_all = fetch_all_rows("crm_quote_outcomes")
                        except Exception: _oc_all = []
                        _logs_all = fetch_all_rows("crm_quotations_log")
                        render_winrate_cleanup(_logs_all, _oc_all)
                        _wr_by = subtabs("Theo", ["Khách hàng", "Loại hàng", "Người báo giá"], "wr_by")
                        _wr = win_rate_table(_logs_all, _oc_all, {"Khách hàng": "customer", "Loại hàng": "category", "Người báo giá": "created_by"}[_wr_by])
                        if not _wr: st.caption("Chưa có báo giá nào. Bắt đầu bằng: tab Báo giá › nhập item › 📤 XUẤT BÁO GIÁ.")
                        else:
                            _tot = {k: sum(r[k] for r in _wr) for k in ("Báo", "Trúng", "Trượt", "Chờ PO")}
                            _done = _tot["Trúng"] + _tot["Trượt"]
                            kc = st.columns(4)
                            for col, (lbl, val) in zip(kc, [("Item đã báo", f"{_tot['Báo']:,}"), ("Trúng", f"{_tot['Trúng']:,}"), ("Trượt", f"{_tot['Trượt']:,}"),
                                                            ("Tỷ lệ trúng", f"{_tot['Trúng'] / _done * 100:.1f}%" if _done else "–")]):
                                col.markdown(f'<div class="crm-kpi"><div class="lbl">{lbl}</div><div class="val">{val}</div></div>', unsafe_allow_html=True)
                            _dfw = pd.DataFrame(_wr).rename(columns={"customer": "Khách hàng", "category": "Loại hàng", "created_by": "Người báo giá"})
                            _dfw["Giá trị trúng"] = _dfw["Giá trị trúng"].apply(local_fmt_vnd if "local_fmt_vnd" in globals() else fmt_num)
                            st.dataframe(_dfw, hide_index=True, width="stretch", height=min(420, 38 + 35 * (len(_dfw) + 1)),
                                         column_config={"Tỷ lệ trúng": st.column_config.ProgressColumn("Tỷ lệ trúng", min_value=0, max_value=100, format="%.1f%%")})
                            _lost = collections.Counter(safe_str(o.get("reason")) or "(không ghi)" for o in _oc_all if outcome_state(o) == "lost")
                            if sum(r["Trượt do hết hạn"] for r in _wr): _lost[f"Hết hạn {QUOTE_PENDING_DAYS} ngày"] = sum(r["Trượt do hết hạn"] for r in _wr)
                            if _lost:
                                st.caption("Lý do trượt: " + " · ".join(f"{k} **{v}**" for k, v in _lost.most_common()))
                # --- DOANH SỐ THEO SALES (người phụ trách khách VÀO NGÀY PO) ---
                if _dashboard_fold("06 · DOANH SỐ THEO SALES", "sales"):
                    with st.container(key="card_sales"):
                        render_sales_dashboard(sales_rows, None if sel_year == "Tất cả" else sel_year)
