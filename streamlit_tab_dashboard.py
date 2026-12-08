from erp_hint import hint, hint_html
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


def _vnd_compact(value):
    """Display-only short money label (mockup style): 12,48 tỷ · 4,2 triệu. Exact value stays in tooltips."""
    value = float(value or 0)
    sign = "−" if value < 0 else ""
    value = abs(value)
    if value >= 1e9:
        text = f"{value / 1e9:,.2f} tỷ"
    elif value >= 1e6:
        text = f"{value / 1e6:,.1f} triệu"
    elif value >= 1e3:
        text = f"{value / 1e3:,.0f} nghìn"
    else:
        text = f"{value:,.0f}"
    return sign + text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _dash_month_totals(frame):
    """Monthly sums of an existing KPI table; undated rows cannot sit on a month axis."""
    if frame.empty:
        return {}
    dated = frame[frame["Month"] != "Chưa rõ"]
    return dated.groupby("Month")["Amount"].sum().to_dict()


def _dash_delta(totals):
    """Latest month vs the month before it, from the same monthly sums shown on the chart."""
    if len(totals) < 2:
        return None
    months = sorted(totals)
    last, prev = totals[months[-1]], totals[months[-2]]
    return last - prev, ((last - prev) / prev if prev > 0 else None), months[-1], months[-2]


def _dash_delta_html(_esc, delta, invert=False):
    if not delta:
        return ""
    diff, rate, month, _ = delta
    good = (diff >= 0) != invert
    arrow = "↗" if diff >= 0 else "↘"
    rate_text = f" ({rate:+.1%})".replace(".", ",") if rate is not None else ""
    return (f'<span class="dash-chip {"up" if good else "down"}">{arrow} {"+" if diff >= 0 else "−"}'
            f'{_esc(_vnd_compact(abs(diff)))}{rate_text} vs tháng</span>')


def _dash_monthly_chart(st, alt, pd, _esc, available):
    """Mockup chart: last 6 months, revenue/cost bars with values, profit line with labels."""
    colors = {"Doanh thu": "#2F9BFF", "Chi phí": "#5E8E9C", "Lợi nhuận": "#F4C46A"}
    totals = {label: _dash_month_totals(frame) for label, frame in available}
    months = sorted({m for series in totals.values() for m in series})[-6:]
    legend = "".join(
        f'<span><i style="background:{colors[label]}{";height:3px;border-radius:2px" if label == "Lợi nhuận" else ""}"></i>{label}</span>'
        for label in totals)
    st.markdown(f'<div class="dash-card-h"><b>Doanh số, chi phí &amp; cơ cấu</b><span class="dash-legend">{legend}</span></div>',
                unsafe_allow_html=True)
    if not months:
        st.caption("Chưa có dữ liệu theo tháng.")
        return
    if len(months) >= 2:
        cur, prev = months[-1], months[-2]
        parts = []
        for label, series in totals.items():
            a, b = series.get(cur, 0), series.get(prev, 0)
            diff = a - b
            rate = f" ({diff / b:+.1%})".replace(".", ",") if b > 0 else ""
            parts.append(f'{label} <b class="{"up" if diff >= 0 else "down"}">{"+" if diff >= 0 else "−"}'
                         f'{_esc(_vnd_compact(abs(diff)))}{rate}</b>')
        st.markdown(f'<div class="dash-compare">T{cur[5:]} vs T{prev[5:]}: ' + " | ".join(parts) + "</div>",
                    unsafe_allow_html=True)
    rows = [{"Tháng": f"T{m[5:]}", "Month": m, "Chỉ số": label, "Amount": float(series.get(m, 0)),
             "Nhãn": _vnd_compact(series.get(m, 0))}
            for label, series in totals.items() for m in months]
    data = pd.DataFrame(rows)
    axis = [f"T{m[5:]}" for m in months]
    base = alt.Chart(data).encode(
        x=alt.X("Tháng:N", title=None, sort=axis, axis=alt.Axis(labelAngle=0, labelColor="#C3D2E2", domain=False, ticks=False)),
        tooltip=["Month", "Chỉ số", alt.Tooltip("Amount:Q", format=",.0f", title="VND")],
    )
    bar_data = base.transform_filter(alt.datum["Chỉ số"] != "Lợi nhuận")
    bars = bar_data.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, size=22).encode(
        xOffset=alt.XOffset("Chỉ số:N", sort=["Doanh thu", "Chi phí"]),
        y=alt.Y("Amount:Q", title=None, axis=alt.Axis(labelExpr="datum.value >= 1e9 ? format(datum.value / 1e9, ',.1f') + ' tỷ' : format(datum.value / 1e6, ',.0f') + ' tr'",
                                     labelColor="#C3D2E2", gridColor="rgba(195,210,226,.12)", domain=False, ticks=False, tickCount=4)),
        color=alt.Color("Chỉ số:N", legend=None, scale=alt.Scale(domain=list(colors), range=list(colors.values()))),
    )
    bar_text = bar_data.mark_text(dy=-7, fontSize=9.5, color="#C3D2E2").encode(
        xOffset=alt.XOffset("Chỉ số:N", sort=["Doanh thu", "Chi phí"]), y="Amount:Q", text="Nhãn:N")
    profit = base.transform_filter(alt.datum["Chỉ số"] == "Lợi nhuận").encode(y="Amount:Q")
    line = profit.mark_line(color=colors["Lợi nhuận"], strokeWidth=2.5, point=alt.OverlayMarkDef(color=colors["Lợi nhuận"], size=36))
    line_text = profit.transform_calculate(Ln="'+' + datum['Nhãn']").mark_text(
        dy=-14, fontSize=11.5, fontWeight="bold", color=colors["Lợi nhuận"]).encode(text="Ln:N")
    st.altair_chart((bars + bar_text + line + line_text).properties(height=200, background="transparent")
                    .configure_view(stroke=None),
                    key="dash_month_chart", width="stretch")


def _dash_list_bars(_esc, rows, total, color="#F4C46A"):
    """Ranked list with a value label and a thin bar, as in the mockup."""
    if not rows:
        return '<div class="dash-empty">Chưa có dữ liệu.</div>'
    top = max(value for _, value in rows) or 1
    html = []
    for name, value in rows:
        share = f" ({value / total:.0%})" if total and total > 0 else ""
        html.append(f'<div class="dash-rank"><div class="dash-rank-row"><span>{_esc(name)}</span>'
                    f'<b title="{value:,.0f} VND">{_esc(_vnd_compact(value))}{share}</b></div>'
                    f'<div class="dash-rank-bar"><i style="width:{max(value / top, 0) * 100:.1f}%;background:{color}"></i></div></div>')
    return "".join(html)


DASH_CSS = """
<style id="apl-dashboard-overview-mockup">
.st-key-dash_overview .crm-kpi.k-rev{background:linear-gradient(135deg,rgba(38,217,145,.16),rgba(15,46,62,.88)) !important;}
.st-key-dash_overview .crm-kpi.k-cost{background:linear-gradient(135deg,rgba(244,140,70,.20),rgba(15,46,62,.88)) !important;}
.st-key-dash_overview .crm-kpi.k-profit{background:linear-gradient(135deg,rgba(38,217,145,.12),rgba(15,46,62,.88)) !important;}
.st-key-dash_overview .crm-kpi.k-ar{background:linear-gradient(135deg,rgba(244,196,106,.30),rgba(15,46,62,.88)) !important;border-color:rgba(244,196,106,.55) !important;}
.st-key-dash_overview .crm-kpi.k-rev .val,.st-key-dash_overview .crm-kpi.k-profit .val{color:#7FE3B8 !important;}
.st-key-dash_overview .crm-kpi.k-cost .val{color:#E9B27A !important;}
.st-key-dash_overview .crm-kpi.k-ar .val{color:#F4C46A !important;}
.dash-chip{display:inline-block;margin-top:4px;padding:1px 7px;border-radius:6px;font-size:11px;white-space:nowrap;background:rgba(255,255,255,.08);}
.dash-chip.up{color:#26D991;}.dash-chip.down{color:#F45D67;}
.dash-card-h{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:17px;margin-bottom:2px;}
[class*="st-key-dashbox_"]{padding:12px 14px !important;box-sizing:border-box;}
[class*="st-key-dashbox_"] .dash-card-h{margin-bottom:8px;}
.dash-legend{display:flex;gap:12px;font-size:12px;color:#C3D2E2;}
.dash-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle;}
.dash-compare{display:inline-block;padding:4px 10px;border-radius:8px;border:1px solid rgba(187,231,255,.35);background:rgba(8,31,52,.75);font-size:12.5px;color:#EAF2FB;}
.dash-compare b.up{color:#26D991;font-weight:600}.dash-compare b.down{color:#F45D67;font-weight:600}
.dash-ring-legend{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px;font-size:13px;color:#EAF2FB;}
.dash-ring-legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;}
.dash-rank{margin:6px 0 9px;}.dash-rank-row{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;color:#EAF2FB;}
.dash-rank-row b{color:#F4C46A;font-weight:600;white-space:nowrap;}
.dash-rank-bar{height:6px;border-radius:4px;background:rgba(255,255,255,.08);margin-top:4px;}
.dash-rank-bar i{display:block;height:100%;border-radius:4px;}
.dash-table{display:table !important;width:100% !important;border-collapse:separate;border-spacing:0;
    font-size:13px;color:#EAF2FB;border:1px solid rgba(130,170,255,.17)!important;border-radius:10px;overflow:hidden;}
.dash-table :is(th,td){padding:4px 8px;border-bottom:1px solid rgba(130,170,255,.11);border-right:1px solid rgba(130,170,255,.11);}
.dash-table :is(th,td):last-child{border-right:0;}
.dash-table th{font-weight:600;text-align:left;}
.dash-table tbody tr:hover td{background:rgba(47,155,255,.07);}
.dash-table .r{text-align:right;}
.dash-pill{display:inline-block;padding:1px 10px;border-radius:999px;font-size:12.5px;border:1px solid;}
.dash-pill.p-Quá-hạn{color:#F45D67;border-color:rgba(244,93,103,.6);background:rgba(244,93,103,.14);}
.dash-pill.p-Sắp-hạn{color:#F4C46A;border-color:rgba(244,196,106,.6);background:rgba(244,196,106,.14);}
.dash-pill.p-Sẵn-sàng-giao{color:#26D991;border-color:rgba(38,217,145,.6);background:rgba(38,217,145,.12);}
.dash-pill.p-Chờ-NCC{color:#8FD0FF;border-color:rgba(47,155,255,.6);background:rgba(47,155,255,.14);}
.dash-empty{color:#C3D2E2;font-size:13px;padding:6px 0;}
/* Notion-style (Alex 22/11): borderless sections, hairline dividers, color only on numbers. */
html body .stApp .st-key-dash_overview :is([class*="st-key-card_dash_"],[class*="st-key-dashbox_"]){border:0 !important;border-top:1px solid rgba(187,231,255,.12) !important;border-radius:0 !important;background:transparent !important;box-shadow:none !important;backdrop-filter:none !important;padding:12px 4px 4px !important;}
html body .stApp .st-key-dash_overview .block-container div.crm-kpi.crm-kpi, html body .stApp .st-key-dash_overview div.crm-kpi.crm-kpi{background:transparent !important;border:0 !important;border-left:1px solid rgba(187,231,255,.12) !important;border-radius:0 !important;box-shadow:none !important;padding:4px 14px 6px !important;min-height:0 !important;}
html body .stApp .st-key-dash_overview [data-testid=stColumn]:first-child div.crm-kpi.crm-kpi{border-left:0 !important;padding-left:4px !important;}
html body .stApp .st-key-dash_overview :is(div.crm-kpi.crm-kpi,[data-testid=stColumn]:has(.crm-kpi),[data-testid=stElementContainer]:has(.crm-kpi),[data-testid=stMarkdownContainer]:has(.crm-kpi),[class*="st-key-card_dash_"]){overflow:visible !important;}
html body .stApp .st-key-dash_overview [data-testid=stHorizontalBlock]:has(.crm-kpi){position:relative;z-index:6;}
html body .stApp .st-key-dash_overview [data-testid=stColumn]:has(details.crm-hint[open]){position:relative;z-index:50 !important;}
html body .stApp .st-key-dash_overview div.crm-kpi .ico, html body .stApp .st-key-dash_overview div.crm-kpi.crm-kpi::before, html body .stApp .st-key-dash_overview div.crm-kpi.crm-kpi::after{display:none !important;}
html body .stApp .st-key-dash_overview div.crm-kpi .lbl{color:#8EA3B8 !important;font-size:13px !important;font-weight:400 !important;min-height:0 !important;}
html body .stApp .st-key-dash_overview div.crm-kpi .val{font-size:26px !important;font-weight:600 !important;text-shadow:none !important;}
html body .stApp .st-key-dash_overview div.crm-kpi.k-profit .val, html body .stApp .st-key-dash_overview div.crm-kpi:not([class*=" k-"]) .val{color:#F6FAFF !important;}
.st-key-dash_overview .dash-card-h{font-size:15px;font-weight:600;color:#EAF2FB;}
.st-key-dash_overview .dash-chip{background:none;padding:0;}
.st-key-dash_overview .dash-compare{border:0;background:none;padding:0;color:#8EA3B8;}
.st-key-dash_overview .dash-pill{border:0 !important;background:none !important;padding:0;}
</style>
"""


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


# ===== T5 (05/12, anh Alex duyệt demo/tab-dashboard.html): lối vào 4 ô + màn chi tiết kín tới thanh dưới. Chỉ vẽ. =====
# --dash-off = phần trên + dưới vùng thân (thanh đầu app, thanh hành động, thanh dưới, lề); đo trên app ở 1600×900.
T5_CSS = """<style id="apl-dash-t5">
:root{--dash-off:179px}
/* Thanh hành động: tiêu đề nhỏ đầu thanh (quy cách T0), nút 32px, ⋯ vuông */
.st-key-crm_bar_dash{background:rgba(16,30,48,.82);border:1px solid rgba(187,231,255,.12);border-radius:12px;padding:8px 12px !important;min-height:52px;flex-wrap:nowrap !important}
.st-key-dash_bar_r{flex-wrap:nowrap !important}
.dash-ttl{display:flex;flex-direction:column;white-space:nowrap;line-height:1}
.dash-ttl i{font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace;letter-spacing:.8px;color:#7FB6EA;font-style:normal}
.dash-ttl b{font-size:16px;font-weight:600;line-height:20px;margin-top:3px;color:#EAF2FB}
.st-key-crm_bar_dash button{min-height:32px !important;height:32px !important;border-radius:8px !important;font-size:13px !important;padding:0 11px !important}
.st-key-dash_back button,.st-key-crm_bar_dash [data-testid=stPopover]:has(> div > button p:only-child) button{min-width:32px !important;padding:0 !important}
.st-key-crm_bar_dash [data-testid=stSegmentedControl] button{height:32px !important}
.st-key-crm_bar_dash iframe{display:none}
/* Hàng giãn theo nội dung và dùng phần chiều cao còn trống của màn hình. */
.st-key-dash_home{flex:none !important;display:flex !important;flex-direction:column;gap:14px !important}
.st-key-dash_home > :is([data-testid=stLayoutWrapper],[data-testid=stHorizontalBlock]),
.st-key-dash_home [data-testid=stHorizontalBlock],
.st-key-dash_home [data-testid=stColumn] > div,
.st-key-dash_home [data-testid=stLayoutWrapper]:has(> [class*="st-key-dash_tile_"]),
.st-key-dash_home [class*="st-key-dash_tile_"]{flex-grow:1 !important}
.st-key-dash_home [data-testid=stHorizontalBlock]{align-items:stretch !important;gap:14px !important}
.st-key-dash_home [data-testid=stColumn]{min-width:0}
[class*="st-key-dash_tile_"]{
    --dash-accent:#8cc8ff;
    position:relative;container-type:inline-size;background:#111e30;border:1px solid #30425a;
    border-radius:12px;padding:16px !important;transition:border-color .16s,background .16s
}
.st-key-dash_tile_tong{background:linear-gradient(145deg,#193454,#111e30 72%)}
.st-key-dash_tile_dieuhanh{--dash-accent:#ffad92}
.st-key-dash_tile_baocao{--dash-accent:#79e2c6}
.st-key-dash_tile_giaodich{--dash-accent:#ffd48b}
[class*="st-key-dash_tile_"]:hover{border-color:var(--dash-accent);background-color:#192a40}
[class*="st-key-dash_tile_"]:has(button:focus-visible){outline:2px solid #8CC8FF;outline-offset:-2px}
@media(prefers-reduced-motion:reduce){[class*="st-key-dash_tile_"]{transition:none}}
[class*="st-key-dash_tile_"] [data-testid=stElementContainer]:has(.stButton){position:absolute !important;inset:0;width:100% !important;z-index:3;margin:0 !important}
[class*="st-key-dash_tile_"] .stButton,[class*="st-key-dash_tile_"] .stButton button{width:100% !important;height:100% !important;opacity:0;cursor:pointer}
[class*="st-key-dash_tile_"] :is([data-testid=stElementContainer],.stMarkdown,.stMarkdown > div,[data-testid=stMarkdownContainer]):has(.dash-tile){
    flex:1 0 auto !important;display:flex;flex-direction:column;margin:0 !important
}
.st-key-crm_bar_dash [data-testid=stPopover] button:has(p:only-child) [data-testid=stIconMaterial]{display:none}
.dash-tile{flex:1 0 auto;display:flex;flex-direction:column;gap:12px;color:#edf4ff;overflow-wrap:anywhere}
.dash-tile .hd{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:start;gap:10px}
.dash-tile .ic,.dash-tile .go{
    display:grid;place-items:center;width:32px;height:32px;border-radius:8px;
    background:#22354c;color:var(--dash-accent);font-size:17px
}
.dash-tile .hd b{font-size:16px;font-weight:700;display:block}
.dash-tile .hd span:not(.go){color:#b1c2d7;font-size:12px}
.dash-tile .nums{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.dash-tile .nums div{background:#0d1929;border-radius:8px;padding:8px 10px}
.dash-tile .nums small{color:#b1c2d7;font-size:12px;display:block}
.dash-tile .nums b{font-size:clamp(16px,4.8cqi,27px);font-weight:700;line-height:1.15;display:block;margin-top:4px;font-variant-numeric:tabular-nums}
.dash-tile .lst{display:grid;gap:4px;font-size:12px;color:#b1c2d7;margin-top:auto}
.dash-tile .lst div{display:flex;justify-content:space-between;gap:12px;border-top:1px solid #2b3d54;padding-top:5px}
.dash-tile .lst b{color:#edf4ff;font-weight:600;text-align:end}
.dash-tile figure{margin:0;min-width:0}
.dash-tile .viz{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.dash-tile .viz svg{display:block;width:100%;height:54px;background:#0d1929;border-radius:6px}
.st-key-dash_tile_tong .viz svg{height:76px}
.st-key-dash_tile_dieuhanh .viz svg{height:24px}
.dash-tile .viz em{font-style:normal;font-size:12px;color:#c6d6e8;background:#23344a;border-radius:5px;padding:3px 7px}
.dash-tile .cap{color:#b1c2d7;font-size:12px;margin-top:4px}
@container(max-width:275px){.dash-tile .nums{grid-template-columns:repeat(auto-fit,minmax(min(100%,100px),1fr))}}
.dash-tile .bad{color:#ff9d9f !important}.dash-tile .ok{color:#79e2c6 !important}.dash-tile .warn{color:#ffd48b !important}
/* Detail panels stop at their own content. Dashboard charts and KPI sizes are unchanged. */
:is(.st-key-dash_rp_tabs,.st-key-dash_pt_tabs){background:rgba(17,32,51,.88) !important;border-radius:12px !important}
html body .stApp .st-key-dash_overview.st-key-dash_overview :is([class*="st-key-card_dash_"],[class*="st-key-dashbox_"]){border:1px solid rgba(187,231,255,.12) !important;border-radius:12px !important;background:rgba(17,32,51,.88) !important;padding:10px 12px !important}
:is(.st-key-dash_ex_nav,.st-key-dash_ex_main){background:rgba(17,32,51,.88);border:1px solid rgba(187,231,255,.12);border-radius:12px;padding:10px 12px !important}
.st-key-crm_bar_dash [data-testid=stElementContainer]:has(iframe){position:absolute !important;width:0 !important;height:0 !important;overflow:hidden}
html body .stApp .st-key-dash_overview.st-key-dash_overview div.crm-kpi.crm-kpi{border:1px solid rgba(187,231,255,.12) !important;border-radius:12px !important;background:rgba(17,32,51,.88) !important;padding:10px 12px !important;min-height:78px !important}
html body .stApp .st-key-dash_overview.st-key-dash_overview [data-testid=stColumn]:first-child div.crm-kpi.crm-kpi{border-left:1px solid rgba(187,231,255,.12) !important;padding-left:12px !important}
.st-key-dash_ex_nav [role=radiogroup] label{height:36px;padding:0 10px !important;border-radius:8px;margin:0 !important;width:100%;color:#9FB4CB}
.st-key-dash_ex_nav [role=radiogroup] label > div:first-child{display:none}
.st-key-dash_ex_nav [role=radiogroup] label:has(input:checked){background:rgba(47,155,255,.14);color:#fff;box-shadow:inset 2px 0 0 #2F9BFF}
.st-key-dash_ex_nav [role=radiogroup] label:hover{background:rgba(47,155,255,.08)}
</style>"""


def _dash_esc_hook(st):
    """Esc = bấm nút ← về lối vào Dashboard (bỏ qua khi đang gõ hoặc đang mở menu/hộp chọn). Gắn 1 lần vào trang."""
    import streamlit.components.v1 as components
    components.html("""<script>const w = window.parent; if (!w.__dashEsc) { w.__dashEsc = 1; const s = w.document.createElement('script');
      s.textContent = "document.addEventListener('keydown', e => { if (e.key !== 'Escape') return; " +
        "if (document.querySelector('[data-testid=stPopoverBody],[role=dialog],[data-baseweb=popover]')) return; " +
        "const t = document.activeElement; if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return; " +
        "const b = document.querySelector('.st-key-dash_back button'); if (b) b.click(); });";
      w.document.head.appendChild(s); }</script>""", height=0)


def _dash_tile_html(_esc, icon, name, sub, lines, viz, cap, nums):
    """1 ô lối vào: tên · 3 dòng nổi bật · hình nhỏ có chú thích · 3 số chính. lines/nums = [(nhãn, giá trị, lớp màu)]."""
    lst = "".join(f'<div>{_esc(a)}<b class="{c}">{_esc(b)}</b></div>' for a, b, c in lines)
    num = "".join(f'<div><small>{_esc(a)}</small><b class="{c}">{_esc(b)}</b></div>' for a, b, c in nums)
    chart = f'<div class="viz">{viz}</div>' if viz else ""
    return (f'<div class="dash-tile"><div class="hd"><div class="ic" aria-hidden="true">{icon}</div><div><b>{_esc(name)}</b>'
            f'<span>{_esc(sub)}</span></div><span class="go" aria-hidden="true">↗</span></div><div class="nums">{num}</div>'
            f'<figure>{chart}<figcaption class="cap">{_esc(cap)}</figcaption></figure><div class="lst">{lst}</div></div>')


def _dash_bars_svg(values, colors):
    """Cột nhỏ (không chữ) cho ô lối vào: values = [[giá trị cột trong nhóm]] theo nhóm."""
    top = max([v for g in values for v in g] + [1])
    n, out, w = len(values), [], 600
    gw = w / max(n, 1)
    for i, group in enumerate(values):
        bw = gw * .6 / max(len(group), 1)
        for j, v in enumerate(group):
            h = max(v, 0) / top * 104
            out.append(f'<rect x="{i * gw + gw * .2 + j * bw:.1f}" y="{116 - h:.1f}" width="{bw * .9:.1f}" height="{h:.1f}" rx="3" fill="{colors[j % len(colors)]}"/>')
    return f'<svg viewBox="0 0 600 120" preserveAspectRatio="none">{"".join(out)}</svg>'


def _dash_split_svg(parts):
    """Thanh chia phần: parts = [(giá trị, màu)]."""
    total = sum(max(v, 0) for v, _ in parts) or 1
    x, out = 0.0, []
    for v, color in parts:
        w = max(v, 0) / total * 600
        out.append(f'<rect x="{x:.1f}" y="40" width="{w:.1f}" height="40" fill="{color}" opacity=".85"/>')
        x += w
    if not any(v > 0 for v, _ in parts):
        out.append('<rect x="0" y="40" width="600" height="40" fill="rgba(187,231,255,.08)"/>')
    return f'<svg viewBox="0 0 600 120" preserveAspectRatio="none">{"".join(out)}</svg>'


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
    # --- 1. LỐI VÀO + THANH (T5, anh Alex duyệt 05/12: "như Báo giá" – mở tab chỉ thấy 4 ô, bấm ô mới mở màn chi tiết;
    #     ← / Esc về lối vào). Chỉ đổi cách vẽ: dữ liệu, công thức, quyền giữ nguyên. Trạng thái: st.session_state["hub_dash"].
    _CAN_PT = can("see_price") or can("see_cost") or can("pay_supplier")
    _VIEWS = {"tong": ("Tổng quan", True), "dieuhanh": ("Điều hành", True),
              "baocao": ("Báo cáo quản trị", "Báo cáo quản trị" in _role_pages), "giaodich": ("Giao dịch theo kỳ", _CAN_PT)}
    _hub = st.session_state.get("hub_dash")
    if _hub not in _VIEWS or not _VIEWS[_hub][1]:
        _hub = None
        st.session_state.pop("hub_dash", None)
    _dt = {"tong": DASH_TABS[0], "dieuhanh": DASH_TABS[1]}.get(_hub)
    st.html(T5_CSS)
    with st.container(key="crm_bar_dash", horizontal=True, vertical_alignment="center", gap="small"):
        _bl = st.container(key="dash_bar_l", horizontal=True, vertical_alignment="center", gap="small", width="content")
        _br = st.container(key="dash_bar_r", horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
    with _bl:
        if _hub:
            st.button("←", key="dash_back", help="Về Dashboard (Esc)", on_click=st.session_state.pop, args=("hub_dash", None))
            _dash_esc_hook(st)
        st.markdown(f'<div class="dash-ttl"><i>{"DASHBOARD" if _hub else "APL ERP"}</i><b>{_esc(_VIEWS[_hub][0]) if _hub else "Dashboard"}</b></div>',
                    unsafe_allow_html=True)
    with _br:
        _view_slot = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content")   # chọn kỳ / lọc của màn đang mở
        _filter_slot = st.container(width="content")
        with st.popover("⋯", help="Việc ít dùng"):
            if "Quản lý PO" in NAV_PAGES:
                note("Kiểm tra PO và dòng nghi trùng tại Quản lý PO.")
                if st.button("➡️ Mở Quản lý PO", key="dash_to_po"):
                    st.session_state["_pending_nav"] = "Quản lý PO"
                    st.rerun()
            note("Đã vô hiệu hóa chức năng xóa sạch lịch sử giao dịch. Xóa PO phải đi qua lưu trữ/khôi phục riêng ở Quản lý PO.")
            if "Người dùng" in NAV_PAGES and st.button("📦 Đến sao lưu / nhật ký", key="dash_manage_backup"):
                _go_page("Người dùng")
                st.rerun()
        _main_slot = st.container(width="content")   # nút chính (⬇ Excel) luôn ở cuối nhóm phải
    if _hub == "giaodich":   # Giao dịch theo kỳ: 1 báo cáo riêng, không cần nạp dữ liệu Dashboard bên dưới
        with st.container(key="dash_view_pt"): render_period_trade(bar=_view_slot, main=_main_slot)
        return
    if _hub == "baocao":
        with st.container(key="dash_view_rp"): render_report(bar=_view_slot)
        return
    if True:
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
        years = sorted((y for y in _expense_years | set(rev["Year"]) | set(cost["Year"]) | set(prof["Year"]) if y.isdigit() and len(y) == 4), reverse=True)
        year_options = ["Tất cả"] + years
        year_index = 0
        selected_year = st.session_state.get("dash_year", year_options[year_index])
        year_label = "Mọi năm" if selected_year == "Tất cả" else f"Năm {selected_year}"
        with _filter_slot:
            with st.popover(f"Bộ lọc · {year_label} · {'Gồm Kho' if USE_KHO else 'Không gồm Kho'}"):
                sel_year = st.selectbox("Năm", year_options, key="dash_year", index=year_index,
                                        format_func=lambda y: "Mọi năm" if y == "Tất cả" else f"Năm {y}")
                st.checkbox("Tính cả doanh số từ Kho hàng", value=True, key="dash_kho",
                            help="Cộng doanh số Kho chưa lưu trong PO. Dòng đã lưu PO được loại trùng."
                                 + (f" Đang cộng {len(kho_rev)} dòng từ Kho." if kho_rev else "")
                                 + (f" Bỏ {kho_sales_orders.dups} dòng Kho trùng." if USE_KHO and getattr(kho_sales_orders, "dups", 0) else ""))
        if sel_year != "Tất cả":
            rev, cost, prof, prof_th, profit_base = (df[df["Year"] == sel_year] for df in (rev, cost, prof, prof_th, profit_base))

        year = None if sel_year == "Tất cả" else sel_year
        today = vn_now().date()

        def in_year(value):
            # Same year scope as the KPI tables: undated rows count only under "Mọi năm".
            day = parse_date(value)
            return not year or bool(day and str(day.year) == year)

        profit_history = db_hist.to_dict("records")
        profit_expenses = _company_expense_rows

        _unknown_dates = {name: int((df["Year"] == "Chưa rõ").sum()) for name, df in
                          (("PO khách", rev_all), ("PO NCC", _prep(db_supp_po, "order_date", "total_vnd", "supplier")))}
        if sel_year == "Tất cả" and any(_unknown_dates.values()):
            st.caption("⚠️ PO thiếu/ngày không hợp lệ: " + " · ".join(f"{name} {n} dòng" for name, n in _unknown_dates.items() if n)
                       + ". Tính vào tổng Tất cả, không gán vào tháng hiện tại.")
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
                if _expense_totals[PENDING]: st.warning("Còn chi phí chờ đối soát; lợi nhuận sau phí chưa chốt.")
            except Exception:
                profit_total = None
                st.warning("Chưa đọc được hoặc chưa đối chiếu được chi phí với PO: tạm ẩn lợi nhuận sau phí để tránh báo lãi sai.")

        margin_base = profit_base["Amount"].sum()
        margin_pct = (profit_total / margin_base * 100) if profit_total is not None and margin_base > 0 else None
        # 16/11: lãi theo bảng chi phí PO (giá mua thật) cùng phạm vi dòng + cùng chi bổ sung, để so với lãi theo giá khai HQ
        profit_th = (prof_th["Amount"].sum() + (profit_total - prof["Amount"].sum())) if profit_total is not None else None
        margin_th = (profit_th / margin_base * 100) if profit_th is not None and margin_base > 0 else None

        # --- 2b. MÀN LỐI VÀO (T5): 4 ô, số lấy từ đúng các hàm/biến đang dùng ở màn chi tiết, không tính lại theo cách khác ---
        if _hub is None:
            _ctx = globals()
            _SP, _SC = can("see_price"), can("see_cost")
            _scoped = _ctx.get("MY_CUSTOMERS", ()) if CURRENT_USER.get("role") == "Sales" else ()
            _vis = lambda c: not _scoped or any(_ctx["customer_match"](s, c) for s in _scoped)
            _al = _dash_order_alerts((cached_alerts() or {}) if "Tracking" in NAV_PAGES else {}, _vis, clean_key)
            _n_late = sum(r["Trạng thái"] == "Quá hạn" for r in _al)
            _n_soon = sum(r["Trạng thái"] == "Sắp hạn" for r in _al)
            _lock = "🔒"
            tiles = []
            # Tổng quan
            _named = rev[rev["Who"].astype(str).str.strip() != ""] if _SP and not rev.empty else rev.iloc[0:0]
            _top = _named.groupby("Who")["Amount"].sum().sort_values(ascending=False) if not _named.empty else None
            _mr, _mc = _dash_month_totals(rev), _dash_month_totals(cost)
            _months = sorted(set(_mr) | set(_mc))[-3:]
            tiles.append(("tong", _dash_tile_html(
                _esc, "▥", "Tổng quan", "Doanh thu, chi phí, lợi nhuận, cảnh báo đơn, phải thu",
                [("Cảnh báo đơn cần xử lý", f"{len(_al)} PO" if "Tracking" in NAV_PAGES else _lock, "bad" if _al else ""),
                 ("Quá hạn / sắp hạn", f"{_n_late} / {_n_soon}" if "Tracking" in NAV_PAGES else _lock, ""),
                 ("Khách lớn nhất", (f"{_top.index[0]} · {_top.iloc[0] / revenue_total:.0%}" if revenue_total else _top.index[0]) if _top is not None and len(_top) else "—", "")],
                _dash_bars_svg([[float(_mr.get(m, 0)) if _SP else 0, float(_mc.get(m, 0)) if _SC else 0] for m in _months], ["#2F9BFF", "#2EC4B6"]) if _months else "",
                (" · ".join(f"T{m[5:]}" for m in _months) + ": doanh thu (xanh), chi phí (ngọc)") if _months else "Chưa có dữ liệu theo tháng",
                [(f"Doanh thu · {year_label}", _vnd_compact(revenue_total) if _SP else _lock, ""),
                 ("Lợi nhuận sau phí", (_vnd_compact(profit_th) if profit_th is not None else "—") if _SP and _SC else _lock, ""),
                 ("Biên lợi nhuận", (f"{margin_th:.1f}%".replace(".", ",") if margin_th is not None else "—") if _SP and _SC else _lock, "")])))
            # Điều hành
            _x = None
            if _SP:
                try: _x = _ctx["exec_summary"]()
                except Exception: _x = None
            _pay = can("pay_supplier")
            tiles.append(("dieuhanh", _dash_tile_html(
                _esc, "◎", "Điều hành", "Rủi ro tuần, hàng về, mục tiêu, khu vực, tỷ lệ trúng, Sales",
                [("Biên lợi nhuận PO tháng (dự toán)", f"{_x['m_pct']:.1f}%" if _x else "—", ""),
                 ("Tiền kẹt công nợ quá hạn", fmt_short(_x["ar_late"]) if _x else "—", "bad" if _x and _x["ar_late"] else ""),
                 ("Hàng về quá hạn / sắp hạn", f"{_n_late} / {_n_soon}" if "Tracking" in NAV_PAGES else _lock, "")],
                _dash_split_svg([(_n_late, "#F2666F"), (_n_soon, "#F4C46A")]),
                f"Đơn cần xử lý: quá hạn {_n_late} (đỏ) · sắp hạn {_n_soon} (vàng)",
                [("Rủi ro tuần này", f"{len(_x['risks'])}" if _x else "—", "bad" if _x and _x["risks"] else ""),
                 ("Đơn trễ", f"{_x['late_n']}" if _x else "—", "bad" if _x and _x["late_n"] else ""),
                 ("Phải trả NCC quá hạn", (fmt_short(_x["ap_late"]) if _pay else _lock) if _x else "—", "bad" if _x and _pay and _x["ap_late"] else "")])))
            # Báo cáo quản trị + Giao dịch theo kỳ: cùng hàm report_data của Báo cáo quản trị
            _rd = _rd_m = None
            _rk = st.session_state.get("rep_kind") or "Tháng"
            if _VIEWS["baocao"][1] or _CAN_PT:
                try:
                    _a, _b = _ctx["period_range"](_rk, today)
                    _rd = _ctx["report_data"](_a, _b, today) if _VIEWS["baocao"][1] else None
                    _am, _bm = _ctx["period_range"]("Tháng", today)
                    _rd_m = _rd if _rk == "Tháng" and _rd is not None else _ctx["report_data"](_am, _bm, today)
                except Exception:
                    _rd = _rd_m = None
            m_ = lambda v: _vnd_compact(v)
            if _VIEWS["baocao"][1]:
                _has_profit_bars = _rd and any(_rd[k] > 0 for k in ("profit_exp", "profit_real"))
                tiles.append(("baocao", _dash_tile_html(
                    _esc, "≋", "Báo cáo quản trị", "Tuần / tháng / quý / năm · lãi dự kiến so với thực tế",
                    [("Kỳ đang xem", {"Năm": "Năm nay"}.get(_rk, f"{_rk} này"), ""),
                     ("Báo giá trong kỳ", f"{_rd['n_quote']} BG · {_rd['n_quote_cust']} khách" if _rd else "—", ""),
                     ("Chênh lãi thực − dự kiến", m_(_rd["profit_real"] - _rd["profit_exp"]) if _rd else "—", "")],
                    _dash_bars_svg([[float(_rd["profit_exp"])], [float(_rd["profit_real"])]], ["#2F9BFF"]) if _has_profit_bars else "",
                    ("Lãi dự kiến (trái) · Lãi thực (phải)" if _has_profit_bars else
                     "Lãi dự kiến và lãi thực đều bằng 0" if _rd and not (_rd["profit_exp"] or _rd["profit_real"]) else
                     "So sánh lãi dự kiến và lãi thực theo kỳ"),
                    [("Doanh số PO", m_(_rd["revenue"]) if _rd else "—", ""),
                     ("Lãi dự kiến", m_(_rd["profit_exp"]) if _rd else "—", ""),
                     ("Lãi thực", m_(_rd["profit_real"]) if _rd else "—", "ok" if _rd and _rd["profit_real"] > 0 else "")])))
            if _CAN_PT:
                tiles.append(("giaodich", _dash_tile_html(
                    _esc, "▤", "Giao dịch theo kỳ", "Đơn khách, chi tiết mặt hàng, mua và trả NCC",
                    [("Kỳ mặc định", "Tháng này", ""),
                     ("Đơn khách tháng này", f"{_rd_m['n_po']} PO · {_rd_m['n_po_cust']} khách" if _rd_m else "—", ""),
                     ("Đã thu tháng này", (m_(_rd_m["received"]) if _SP else _lock) if _rd_m else "—", "")],
                    "".join(f"<em>{s}</em>" for s in ("Đơn hàng khách", "Chi tiết mặt hàng", "PO NCC đặt trong kỳ", "Trả NCC", "Theo NCC")),
                    "Xuất Excel từ màn chi tiết",
                    [("Doanh số tháng", (m_(_rd_m["revenue"]) if _SP else _lock) if _rd_m else "—", ""),
                     ("Đã trả NCC", (m_(_rd_m["paid_sup"]) if _pay else _lock) if _rd_m else "—", ""),
                     ("Số PO khách", f"{_rd_m['n_po']}" if _rd_m else "—", "")])))
            with st.container(key="dash_home"):
                for i in range(0, len(tiles), 2):
                    row = tiles[i:i + 2]
                    widths = [3, 2] if i == 0 else [1] * len(row)
                    for col, (vid, html) in zip(st.columns(widths, gap="small"), row):
                        with col.container(key=f"dash_tile_{vid}"):
                            st.markdown(html, unsafe_allow_html=True)
                            st.button(f"Mở {_VIEWS[vid][0]}", key=f"dash_open_{vid}", on_click=st.session_state.update, kwargs={"hub_dash": vid})
            return

        # --- 3. KPI CARDS ---
        def kpi(col, label, value, note, tone="", tip="", cls="", extra=""):
            ico = next((i for k, i in (("Doanh thu", "chart_up"), ("Chi phí", "package"), ("Lợi nhuận", "moneybag"), ("Biên", "target"), ("Phải thu", "calendar"), ("Đơn đang", "truck")) if label.startswith(k)), "coin")
            tip = " " + hint_html(tip) if tip else ""   # 23/11 anh Alex: giải thích vào nút ⓘ (bấm mới mở)
            col.markdown(f'<div class="crm-kpi {cls}"><span class="ico" style="background-image:{ico3d(ico)}"></span><span class="lbl">{label}{tip}</span><span class="val">{value}</span>'
                         f'<span class="note {tone}">{note}</span>{extra}</div>', unsafe_allow_html=True)
        SEE_COST, SEE_PRICE = can("see_cost"), can("see_price")      # Kế toán: không giá vốn/lãi · Admin: không giá bán/lãi
        LOCK = "🔒"
        # ZIP page.tsx has six display-only KPIs; keep current formulas and role gates.
        if _dt == DASH_TABS[0]:
            from erp_expenses import cost_report
            from math import isclose

            app_context = globals()

            period_sales = [r for r in sales_rows if in_year(r.get("order_date"))]
            period_revenue = revenue_total if SEE_PRICE else None
            if app_context.get("_RUN_CACHE", {}).get("_err_db_customer_orders"):
                period_revenue = None
            can_show_expense_detail = SEE_PRICE and SEE_COST and "Chi phí" in NAV_PAGES
            ledger = profit_expenses
            costs, report, full_cost = {}, None, False
            if SEE_COST and SEE_PRICE and not _company_expense_error:
                try:
                    history = raw_hist.to_dict("records")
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
            scope_label = f"Năm {year}" if year else "Mọi năm"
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
                detail_sources["Doanh thu (PO khách)"] = rev[["date", "Who", "Amount"]]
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
                    # Single-task: hide sub-tabs, filter and menu while a detail is open (CSS only, widget state kept).
                    st.html("<style>html body .stApp:has(.st-key-dash_overview_back) [data-testid=stHorizontalBlock]:has(.st-key-subtab_dash_tab){display:none !important;}"
                            "html body .stApp:has(.st-key-dash_overview_back) .block-container h3{margin:10px 0 6px !important;padding:0 !important;line-height:1.3 !important;}</style>")
                    if kind == "expense":
                        rows = costs[selection]
                        amount = float(sum(r["Số tiền (VND)"] for r in rows))
                        st.subheader(selection)
                        st.caption(f"{scope_label} · {fmt_num(amount)} VND"
                                   + (f" · {amount / expense_total:.1%} {title_total.lower()}" if expense_total and expense_total > 0 else ""))
                        frame = pd.DataFrame(rows)
                        frame["Số tiền (VND)"] = frame["Số tiền (VND)"].map(float)
                    elif alert:
                        st.subheader(f"Tracking · {alert['PO']}")
                        frame = pd.DataFrame([alert])
                        st.button("Mở Tracking →", key="dash_alert_tracking", on_click=_go_page, args=("Tracking",))
                    else:
                        st.subheader(kind)
                        if kind in ("Lợi nhuận sau phí", "Biên lợi nhuận"):
                            hint(st, "Các dòng PO đủ dữ liệu dùng để tính chỉ số.")
                        frame = detail_sources[kind]
                    if frame.empty:
                        st.caption("Chưa có dữ liệu.")
                    else:
                        st.dataframe(frame, hide_index=True, width="stretch")
                    return
                st.session_state.pop("_dash_overview_detail", None)

            st.html(DASH_CSS)
            overview = st.container(key="dash_overview")
            with overview:
                c1, c2, c3, c4, c5, c6 = st.columns(6)
                rev_delta = _dash_delta(_dash_month_totals(rev)) if SEE_PRICE else None
                cost_delta = _dash_delta(_dash_month_totals(cost)) if SEE_COST else None
                cost_lines = sorted(((name, float(sum(r["Số tiền (VND)"] for r in rows))) for name, rows in costs.items()),
                                    key=lambda row: -row[1])
                biggest = next(((n, v) for n, v in cost_lines if v > 0), None)
                biggest_html = (f'<span class="dash-chip">Lớn nhất: <b style="color:#F4C46A">{_esc(biggest[0])}</b>'
                                + (f" ({biggest[1] / expense_total:.0%})" if expense_total and expense_total > 0 else "") + "</span>"
                                if biggest and can_show_expense_detail else "")
                scope_tip = scope_label + (f" · {title_total}: {fmt_num(expense_total)} VND" if SEE_COST and expense_total is not None else "")
                kpi(c1, "Doanh thu (PO khách)", _vnd_compact(revenue_total) if SEE_PRICE else LOCK,
                    "" if SEE_PRICE else "Không có quyền xem giá bán",
                    tip=f"{fmt_num(revenue_total)} VND · {len(rev)} dòng hàng · {scope_tip}" if SEE_PRICE else "", cls="k-rev",
                    extra=_dash_delta_html(_esc, rev_delta))
                kpi(c2, "Chi phí mua hàng (PO NCC)", _vnd_compact(cost_total) if SEE_COST else LOCK,
                    "" if SEE_COST else "Không có quyền xem giá vốn",
                    tip=f"{fmt_num(cost_total)} VND · {len(cost)} dòng hàng · {scope_tip}" if SEE_COST else "", cls="k-cost",
                    extra=_dash_delta_html(_esc, cost_delta, invert=True) + biggest_html)
                if SEE_COST and SEE_PRICE:
                    # 16/11 anh Alex chọn: số chính = theo giá mua thật (bảng chi phí PO); theo giá khai HQ ở dòng phụ
                    kpi(c3, "Lợi nhuận sau phí", _vnd_compact(profit_th) if profit_th is not None else "—",
                        "" if profit_th is not None else "Chưa đủ dữ liệu chi phí",
                        "good" if profit_th is not None and profit_th > 0 else "bad" if profit_th is not None and profit_th < 0 else "",
                        tip=(f"{fmt_num(profit_th)} VND · theo báo giá (lãi thật) · sổ sách theo giá khai HQ {fmt_short(profit_total)} · " if profit_th is not None else "") + _dash_cost_tip,
                        cls="k-profit")
                    kpi(c4, "Biên lợi nhuận", f"{margin_th:.1f}%".replace(".", ",") if margin_th is not None else "—",
                        "" if margin_th is not None else "Chưa có doanh số và lợi nhuận cùng nguồn",
                        "good" if margin_th is not None and margin_th >= 15 else "warn" if margin_th is not None and margin_th >= 10 else "bad" if margin_th is not None else "",
                        tip=(f"Theo báo giá (lãi thật) · sổ sách theo giá khai HQ {margin_pct:.1f}% · trên {fmt_short(margin_base)}"
                             + (" · Biên lợi nhuận là ước tính trên các dòng có doanh số và lợi nhuận trong bảng chi phí, KHÔNG phải biên của toàn bộ doanh số Kho hoặc tất cả PO."
                                if kho_rev else "")) if margin_th is not None else "", cls="k-margin")
                else:
                    kpi(c3, "Lợi nhuận sau phí", LOCK, "Không có quyền xem"); kpi(c4, "Biên lợi nhuận", LOCK, "Không có quyền xem")

                if SEE_PRICE:
                    try:
                        _ar_total = sum(to_float(r.get("amount")) for r in unpaid)
                        kpi(c5, "Phải thu (chưa TT)", _vnd_compact(_ar_total), "⚠ Cần lưu ý" if unpaid else "", "warn",
                            tip=f"{fmt_num(_ar_total)} VND · {len(unpaid)} khoản", cls="k-ar")
                    except Exception:
                        kpi(c5, "Phải thu (chưa TT)", "—", "Không đọc được dữ liệu", cls="k-ar")
                else:
                    kpi(c5, "Phải thu (chưa TT)", LOCK, "Không có quyền xem", cls="k-ar")

                if "Tracking" in NAV_PAGES:
                    try:
                        kpi(c6, "Đơn đang theo dõi", f"{len(tracked):,}", "", tip="Số dòng Tracking khách hàng đang theo dõi")
                    except Exception:
                        kpi(c6, "Đơn đang theo dõi", "—", "Không đọc được Tracking")
                else:
                    kpi(c6, "Đơn đang theo dõi", LOCK, "Không có quyền xem Tracking")

                trend, order_panel, ranking = st.columns([1.55, .9, 1.05], gap="small")
                with trend.container(border=True, key="card_dash_sales_chart"):
                    available = []
                    if SEE_PRICE:
                        available.append(("Doanh thu", rev))
                    if SEE_COST:
                        available.append(("Chi phí", cost))
                    if SEE_PRICE and SEE_COST:
                        available.append(("Lợi nhuận", prof))
                    _dash_monthly_chart(st, alt, pd, _esc, available)

                with order_panel.container(border=True, key="card_dash_order_status"):
                    st.markdown('<div class="dash-card-h"><b>Trạng thái xử lý PO</b>'
                                + (hint_html("Đếm lượt cảnh báo theo nhóm · 1 PO có thể nằm ở nhiều nhóm.") if "Tracking" in NAV_PAGES else "")
                                + '</div>', unsafe_allow_html=True)
                    if "Tracking" in NAV_PAGES:
                        # Same counts as staging: alerts per group, a PO may appear in several groups.
                        ring_colors = {"Chờ NCC": "#2F9BFF", "Sắp hạn": "#F4C46A", "Sẵn sàng giao": "#26D991", "Quá hạn": "#F45D67"}
                        status_counts = {"Chờ NCC": len(order_alerts.get("not_ordered", [])),
                                         "Sắp hạn": len(order_alerts.get("due_soon", [])),
                                         "Sẵn sàng giao": len(order_alerts.get("ready", [])),
                                         "Quá hạn": len(order_alerts.get("overdue", []))}
                        status_total = sum(status_counts.values())
                        status_data = pd.DataFrame([{"Trạng thái": k, "Số PO": v} for k, v in status_counts.items() if v]
                                                   or [{"Trạng thái": "Không có", "Số PO": 1}])
                        ring = alt.Chart(status_data).mark_arc(innerRadius=48, outerRadius=68, padAngle=.02).encode(
                            theta=alt.Theta("Số PO:Q"),
                            color=alt.Color("Trạng thái:N", legend=None,
                                            scale=alt.Scale(domain=[*ring_colors, "Không có"], range=[*ring_colors.values(), "#2A4058"])),
                            tooltip=["Trạng thái", "Số PO"])
                        label = alt.Chart(pd.DataFrame({"Tổng": [f"{status_total:,}"]})).mark_text(
                            color="#F6FAFF", fontSize=26, fontWeight="bold").encode(text="Tổng:N")
                        st.altair_chart((ring + label).properties(height=150, background="transparent").configure_view(stroke=None),
                                        key="dash_status_ring", width="stretch")
                        st.markdown('<div class="dash-ring-legend">' + "".join(
                            f'<span><i style="background:{ring_colors[k]}"></i>{k} ({status_counts[k]})</span>'
                            for k in ("Chờ NCC", "Sắp hạn", "Sẵn sàng giao", "Quá hạn")) + "</div>", unsafe_allow_html=True)
                    else:
                        st.caption("Vai trò này không được xem Tracking.")

                def top_groups(rows, group_of, value_of):
                    totals_by_group = collections.defaultdict(float)
                    for row in rows:
                        totals_by_group[group_of(row)] += value_of(row)
                    ordered = sorted(totals_by_group.items(), key=lambda row: -row[1])
                    return [(group, value) for group, value in ordered if value > 0][:5], sum(totals_by_group.values())

                show_customers = SEE_PRICE and not rev.empty
                if show_customers or (can_show_expense_detail and costs):
                    with ranking.container(border=True, key="card_dash_top_customers"):
                        modes = (["Top khách hàng"] if show_customers else []) + (["Cơ cấu chi phí"] if can_show_expense_detail and costs else [])
                        if st.session_state.get("dash_ranking_mode") not in modes:
                            st.session_state["dash_ranking_mode"] = modes[0]
                        mode = st.session_state["dash_ranking_mode"]
                        other = next((m for m in modes if m != mode), None)
                        head, switch = st.columns([1.6, 1], vertical_alignment="center") if other else (st.container(), None)
                        head.markdown(f'<div class="dash-card-h"><b>{"Top khách hàng · doanh số" if mode == "Top khách hàng" else "Cơ cấu chi phí"}</b></div>',
                                      unsafe_allow_html=True)
                        if other:
                            switch.button(other, key="dash_ranking_switch", width="stretch",
                                          on_click=st.session_state.update, kwargs={"dash_ranking_mode": other})
                        if mode == "Top khách hàng":
                            named = rev[rev["Who"].astype(str).str.strip() != ""]
                            top = named.groupby("Who", as_index=False)["Amount"].sum().nlargest(5, "Amount")
                            st.markdown(_dash_list_bars(_esc, list(zip(top["Who"], top["Amount"])), revenue_total), unsafe_allow_html=True)
                        else:
                            st.markdown(_dash_list_bars(_esc, [(n, v) for n, v in cost_lines if v > 0][:5], expense_total),
                                        unsafe_allow_html=True)
                            if any(value < 0 for _, value in cost_lines):
                                hint(st, "Tổng chi đã trừ các khoản điều chỉnh giảm.")
                            picked = st.selectbox("Xem hồ sơ", [n for n, _ in cost_lines], index=None, key="dash_expense_pick",
                                                  placeholder="Xem hồ sơ theo khoản chi…", label_visibility="collapsed")
                            if picked:
                                st.session_state.pop("dash_expense_pick", None)
                                show_detail("expense", picked)

                alerts_box, receivables_box = st.columns([1.55, 1.95], gap="small")   # T5: thẳng cột với hàng trên
                with alerts_box.container(border=True, key="dashbox_alerts"):
                    st.markdown('<div class="dash-card-h"><b>Cảnh báo đơn hàng cần xử lý</b></div>', unsafe_allow_html=True)
                    if alert_rows:
                        widths = [1, 1.1, 1.3, .7]
                        for cell, label in zip(st.columns(widths), ("Trạng thái", "Mã PO", "Khách hàng", "Thao tác")):
                            cell.caption(label)
                        for index, row in enumerate(alert_rows[:7]):
                            status, po, partner, action = st.columns(widths, vertical_alignment="center")
                            status.markdown(f'<span class="dash-pill p-{row["Trạng thái"].replace(" ", "-")}">{_esc(row["Trạng thái"])}</span>',
                                            unsafe_allow_html=True)
                            po.text(row["PO"])
                            partner.text(row["Đối tác"] or "—")
                            if action.button("Xem →", key=f"dash_alert_open_{index}", type="tertiary"):
                                show_detail("order", (row["PO"], row["Đối tác"]))
                        if len(alert_rows) > 7:
                            st.button(f"Xem tất cả {len(alert_rows)} PO ở Tracking →", key="dash_status_tracking", type="tertiary",
                                      on_click=_go_page, args=("Tracking",))
                    elif "Tracking" in NAV_PAGES:
                        st.markdown('<div class="dash-empty">Không có PO cần chú ý.</div>', unsafe_allow_html=True)
                        st.button("Xem Tracking →", key="dash_status_tracking", type="tertiary", on_click=_go_page, args=("Tracking",))
                    else:
                        st.markdown('<div class="dash-empty">Vai trò này không được xem Tracking.</div>', unsafe_allow_html=True)

                with receivables_box.container(border=True, key="dashbox_receivables"):
                    st.markdown('<div class="dash-card-h"><b>Khoản phải thu sắp đến hạn</b></div>', unsafe_allow_html=True)
                    if upcoming:
                        body = "".join(
                            f'<tr><td>{_esc(row.get("invoice_no") or "—")}</td><td>{_esc(safe_str(row.get("partner")))}</td>'
                            f'<td class="r" title="{to_float(row.get("amount")):,.0f} VND">{_esc(_vnd_compact(to_float(row.get("amount"))))}</td>'
                            f'<td class="r">{due:%d/%m/%Y}</td></tr>'
                            for due, row in upcoming[:5])
                        st.markdown('<table class="dash-table"><tr><th>Hoá đơn</th><th>Khách hàng</th><th class="r">Số tiền</th>'
                                    f'<th class="r">Hạn thanh toán</th></tr>{body}</table>', unsafe_allow_html=True)
                    elif SEE_PRICE and "Hóa đơn & Chứng từ" in NAV_PAGES:
                        st.markdown('<div class="dash-empty">Không có khoản phải thu đến hạn trong '
                                    f'{app_context["WARN_DAYS"]} ngày tới.</div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="dash-empty">Vai trò này không được xem phải thu.</div>', unsafe_allow_html=True)

        if _dt == DASH_TABS[1]:
            # T5 (05/12): 5 chỉ số trên + danh mục trái / khung chi tiết phải (thay các thanh gập 01/03/05/06). Mỗi lần vẽ 1 mục.
            from contextlib import ExitStack
            _kr = [o for o in kho_rev if sel_year == "Tất cả" or (parse_date(o["order_date"]) and str(parse_date(o["order_date"]).year) == sel_year)]
            _S_RISK, _S_SHIP, _S_KPI, _S_TG, _S_MG, _S_TER, _S_WR, _S_SALES, _S_MORE, _S_KHO = (
                "⚠️ Top rủi ro tuần", "🚚 Hàng về / Tracking", "📊 KPI lợi nhuận · dòng tiền", "🎯 Mục tiêu doanh số", "📈 Margin tháng / khách",
                "🗺️ Khu vực & loại hàng", "🏆 Tỷ lệ trúng báo giá", "👤 Doanh số theo Sales", "🧩 Danh mục · biểu đồ", "🏢 Doanh số từ Kho")
            _SECS = ([_S_RISK] if SEE_PRICE else []) + ([_S_SHIP] if "Tracking" in NAV_PAGES else []) \
                + ([_S_KPI] if SEE_PRICE or SEE_COST or can("pay_supplier") else []) \
                + ([_S_TG, _S_MG, _S_TER, _S_WR, _S_SALES] if SEE_PRICE else []) + [_S_MORE] + ([_S_KHO] if _kr and SEE_PRICE else [])
            if st.session_state.get("dash_ex_sec") not in _SECS: st.session_state.pop("dash_ex_sec", None)
            _ex = ExitStack()
            _ex.enter_context(st.container(key="dash_view_ex"))
            if SEE_PRICE: render_exec_panel(part="cards")
            _nav_c, _main_c = st.container(key="dash_ex_body").columns([1, 4.4], gap="small")
            with _nav_c.container(key="dash_ex_nav"):
                _sec = st.radio("Mục", _SECS, key="dash_ex_sec", label_visibility="collapsed")
                if _dash_cost_tip: hint(st, _dash_cost_tip)   # cũ: ⓘ chi phí nằm đầu tab, giờ ở cuối danh mục để khung chi tiết kín màn
            _ex.enter_context(_main_c.container(key="dash_ex_main"))
            if _sec == _S_RISK: render_exec_panel(part="risks")
            if _sec == _S_MG: render_exec_panel(part="margin")
            if _sec == _S_KPI:
                with st.container(key="kpi_box"):
                    try: render_kpi_cards()
                    except NameError as e:   # lỗi có sẵn (không do giao diện): receivable_aging khai báo SAU khối Dashboard trong streamlit_app.py
                        st.caption(f"Chưa tính được KPI ở bản này ({e}). Báo cáo T5 đã ghi lại để sửa riêng.")
            # 16/11 gọn 1 màn hình: bỏ hàng nút tắt (trùng thanh trái), bảng PO gần đây (trùng tab Giao dịch theo kỳ), hoạt động (trùng 🔔).
            if "Tracking" in NAV_PAGES and _sec == _S_SHIP:
                _dash_ship = cached_alerts() or {}
                with st.container(key="dash_ship_row", horizontal=True, gap="medium", vertical_alignment="center"):   # 1 hàng gọn
                    st.markdown("**🚚 Hàng về / Tracking:** " + " · ".join(f"{_lbl} **{len(_dash_ship.get(_k, []))}**" for _lbl, _k in
                                (("Sẵn sàng giao", "ready"), ("Sắp đến hạn", "due_soon"), ("Quá hạn", "overdue"))))
                    st.button("Mở Tracking →", key="dash_tracking_open", on_click=_go_page, args=("Tracking",))

            if _kr and SEE_PRICE and _sec == _S_KHO:
                with st.container():
                    st.markdown(f"**🏢 Doanh số từ Kho theo pháp nhân & khách** ({len(_kr)} dòng)")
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
                    hint(st, "Cột teal = đã đạt (PO khách) · vạch vàng = mục tiêu tháng")

            if SEE_PRICE:
                if _sec == _S_TG:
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
                if _sec == _S_TER:
                    with st.container(key="card_territory"): render_territory()
                # --- TỶ LỆ TRÚNG BÁO GIÁ: mỗi item của bản mới nhất mỗi báo giá = 1 lượt; trúng = có PO khách, trượt = đánh dấu kèm lý do ---
                if _sec == _S_WR:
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
                        try: _wr = win_rate_table(_logs_all, _oc_all, {"Khách hàng": "customer", "Loại hàng": "category", "Người báo giá": "created_by"}[_wr_by])
                        except NameError as e:   # lỗi có sẵn (không do giao diện): local_parse_money khai báo SAU khối Dashboard trong streamlit_app.py
                            _wr = None
                            st.caption(f"Chưa tính được tỷ lệ trúng ở bản này ({e}). Báo cáo T5 đã ghi lại để sửa riêng.")
                        if _wr is None: pass
                        elif not _wr: st.caption("Chưa có báo giá nào. Bắt đầu bằng: tab Báo giá › nhập item › 📤 XUẤT BÁO GIÁ.")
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
                if _sec == _S_SALES:
                    with st.container(key="card_sales"):
                        render_sales_dashboard(sales_rows, None if sel_year == "Tất cả" else sel_year)
            if _sec == _S_MORE:   # cũ: "Phân tích thêm" ở Tổng quan (chuyển nguyên khối, cùng công thức)
                app_context = globals()
                period_sales = [r for r in sales_rows if in_year(r.get("order_date"))]
                period_revenue = revenue_total if SEE_PRICE else None
                if app_context.get("_RUN_CACHE", {}).get("_err_db_customer_orders"):
                    period_revenue = None

                def top_groups(rows, group_of, value_of):
                    totals_by_group = collections.defaultdict(float)
                    for row in rows:
                        totals_by_group[group_of(row)] += value_of(row)
                    ordered = sorted(totals_by_group.items(), key=lambda row: -row[1])
                    return [(group, value) for group, value in ordered if value > 0][:5], sum(totals_by_group.values())
                more_box = st.container()
                if SEE_PRICE and not rev.empty:
                    with more_box:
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
                                    hint(st, f"% trên tổng số lượng có đơn vị {unit}")
                                else:
                                    groups, total = [], 0
                            else:
                                groups, total = top_groups(period_sales, category, lambda r: to_float(r.get("total_price")))
                                hint(st, "% trên doanh số trong kỳ")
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

                with more_box:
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
            _ex.close()
