"""Màu bảng nhạt cho MỌI bảng ở mọi tab (05/12, yêu cầu anh Alex: "bảng đừng quá đậm").

CHỈ đổi màu, không đổi kích thước/bố cục/hành vi/dữ liệu. Dùng chung 1 chỗ để các thread sửa bố cục không phải đụng màu.
Gỡ: bỏ dòng `st.html(TABLE_CSS)` trong streamlit_app.py (ngay sau st.html(V4_STYLE)) là về màu cũ.

- st.dataframe / st.data_editor vẽ bằng canvas, màu ô = theme backgroundColor (#0A1626) nên CSS không tô thẳng được.
  Phủ 1 lớp mỏng chế độ "screen" lên trên: nền tối sáng lên ≈ #192234 (đúng màu khung kính thanh trên), chữ trắng giữ nguyên,
  không bắt chuột (pointer-events:none) nên bấm/sửa/cuộn y như cũ. Không đổi theme (config.toml giữ nguyên).
- st.table / bảng markdown: nền + đường kẻ cùng tông kính.
- Lưới Báo giá (crm_speed_grid) đã có file riêng crm_speed_grid_ui/grid-theme.css cùng màu.
"""

TABLE_CSS = r"""
<style id="crm-table-theme-20261205">
/* Bảng canvas (st.dataframe / st.data_editor) */
html body .stApp.stApp :is([data-testid="stDataFrame"],[data-testid="stDataEditor"]) {
  position: relative; isolation: isolate;
  border-color: rgba(130,170,255,.17) !important;               /* = --crm-edge */
}
html body .stApp.stApp :is([data-testid="stDataFrame"],[data-testid="stDataEditor"])::after {
  content: ""; position: absolute; inset: 0; z-index: 2; pointer-events: none; border-radius: inherit;
  background: rgb(16,14,18); mix-blend-mode: screen;             /* #0A1626 -> ~#192234, chữ sáng gần như không đổi */
}
/* st.table + bảng markdown */
html body .stApp.stApp [data-testid="stTable"] table,
html body .stApp.stApp [data-testid="stMarkdownContainer"] table {
  background: #192234; border-color: rgba(130,170,255,.17);
}
html body .stApp.stApp [data-testid="stTable"] :is(th,td),
html body .stApp.stApp [data-testid="stMarkdownContainer"] table :is(th,td) {
  border-color: rgba(130,170,255,.11) !important;
}
html body .stApp.stApp [data-testid="stTable"] th,
html body .stApp.stApp [data-testid="stMarkdownContainer"] table th {
  background: #1F2A40 !important; color: #C3D4E8;
}
</style>
"""

UI_GEOMETRY_STYLE = r"""
<style>
html body .stApp [data-testid="stMain"] {
  --erp-entry-height: 96px;
  --erp-grid-row: 32px;
  --erp-grid-header: 36px;
  --erp-cell-padding-x: 8px;
}
html body .stApp [class*="st-key-crm_hub_"] .crm-tile {
  box-sizing: border-box; height: var(--erp-entry-height); min-height: var(--erp-entry-height);
  padding: 8px 10px; grid-template-columns: 32px minmax(0,1fr);
  grid-template-rows: auto auto auto; row-gap: 3px; pointer-events: none;
}
html body .stApp [class*="st-key-crm_hub_"] .crm-tile :is(b,span) {
  grid-column: 2; white-space: normal; overflow-wrap: anywhere;
  line-height: 1.18; overflow: hidden; text-overflow: clip;
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;
}
html body .stApp [class*="st-key-crm_hub_"] .crm-tile em {
  grid-column: 2; grid-row: 3; flex-wrap: wrap; gap: 4px;
}
html body .stApp [class*="st-key-t2tiles_"] [data-testid="stColumn"] {
  min-width: 0;
}
html body .stApp [class*="st-key-t2tile_"] button {
  box-sizing: border-box;
  min-height: var(--erp-entry-height) !important;
}
@media (max-width: 700px) {
  html body .stApp [class*="st-key-crm_hub_"] [data-testid="stHorizontalBlock"] {
    flex-direction: column; align-items: stretch;
  }
  html body .stApp [class*="st-key-crm_hub_"] [data-testid="stColumn"] {
    width: 100% !important; min-width: 0; flex: auto !important;
  }
  html body .stApp [class*="st-key-crm_hub_"] [data-testid="stColumn"]:empty { display: none; }
}
/* Work center content panels fit their rows. Keep navigation tiles and KPI sizes. */
html body:has(.st-key-v4_command_home) .stApp
:is(.st-key-v4_priority,.st-key-v4_workflow,.st-key-v4_fin_trend,.st-key-v4_tracking,.st-key-v4_customer_share,
    .st-key-v4_recent_orders,.st-key-v4_shortcuts) {
  height: auto !important; min-height: 0 !important;
}
html body:has(.st-key-v4_command_home) .stApp .st-key-v4_priority [data-testid="stHorizontalBlock"]:has([class*="st-key-v4_kanban_"]) {
  align-items: start !important;
}
html body:has(.st-key-v4_command_home) .stApp .st-key-v4_priority
:is([class*="st-key-v4_kanban_"],[data-testid="stColumn"]:has([class*="st-key-v4_kanban_"]) > [data-testid="stVerticalBlock"]) {
  height: auto !important; min-height: 0 !important; flex: 0 1 auto !important;
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stTable"], [data-testid="stMarkdownContainer"]) table :is(th, td) {
  height: var(--erp-grid-row);
  box-sizing: border-box;
  padding-inline: var(--erp-cell-padding-x);
  vertical-align: middle;
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stTable"], [data-testid="stMarkdownContainer"]) table th {
  height: var(--erp-grid-header);
}
</style>
"""

TABLE_WORKSPACE_STYLE = r"""
<style>
html body .stApp.stApp [data-testid="stMain"] {
  --erp-grid-surface: #192234;
  --erp-grid-heading: #1F2A40;
  --erp-grid-heading-text: #C3D4E8;
  --erp-grid-edge: rgba(130, 170, 255, .17);
  --erp-grid-line: rgba(130, 170, 255, .11);
  --erp-grid-accent: #2F9BFF;
}
html body .stApp.stApp [data-testid="stMain"]
:is([class*="st-key-crm_bar_"], [class*="st-key-t2bar_"], [class*="st-key-t4head_"]) {
  box-sizing: border-box;
  min-height: 52px;
  padding: 6px 4px 6px 10px;
  border: 1px solid var(--erp-grid-edge);
  border-radius: 14px;
  background: var(--erp-grid-surface);
  flex-wrap: wrap;
}
html body .stApp.stApp [data-testid="stMain"]
:is([class*="st-key-crm_bar_"], [class*="st-key-t2bar_"], [class*="st-key-t4head_"])
:is([data-testid="stBaseButton-secondary"], [data-testid="stPopoverButton"]) {
  background: #213B4C;
  border-color: #42647B;
  color: #EAF2FB;
}
html body .stApp.stApp [data-testid="stMain"] [data-testid="stSegmentedControl"] button {
  min-height: 30px;
  background: #152C3F;
  color: #EAF2FB;
  border-color: var(--erp-grid-edge);
}
html body .stApp.stApp [data-testid="stMain"] [data-testid="stSegmentedControl"]
button:is([aria-pressed="true"], [data-testid="stBaseButton-segmented_controlActive"]) {
  border-color: var(--erp-grid-accent);
  background: #203D56;
}
html body .stApp.stApp [data-testid="stMain"]
:is([class*="st-key-crm_bar_"], [class*="st-key-t2bar_"], [class*="st-key-t4head_"], [data-testid="stSegmentedControl"])
button:focus-visible {
  outline: 2px solid var(--erp-grid-accent);
  outline-offset: -2px;
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stTable"]) {
  max-width: 100%;
  border-radius: 14px;
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stTable"], [data-testid="stMarkdownContainer"]) table {
  background: var(--erp-grid-surface);
  border-color: var(--erp-grid-edge);
  font-variant-numeric: tabular-nums;
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stTable"], [data-testid="stMarkdownContainer"]) table :is(th, td) {
  border-color: var(--erp-grid-line);
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stTable"], [data-testid="stMarkdownContainer"]) table th {
  background: var(--erp-grid-heading);
  color: var(--erp-grid-heading-text);
}
html body .stApp.stApp [data-testid="stMain"]
:is([data-testid="stDataFrame"], [data-testid="stDataEditor"]) .dvn-scroller::-webkit-scrollbar-thumb {
  background: #354766 !important;
}
</style>
"""

# Approved Offline entry-hub styles; loaded before the existing table styling.
ENTRY_HUB_STYLE = r"""
<style id='apl-offline-entry-parity'>
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec{display:flex !important;flex-flow:row wrap !important;align-items:baseline !important;column-gap:8px !important;row-gap:3px !important;margin:0 !important;min-height:0 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec .crm-eyebrow{order:0 !important;flex:0 0 100% !important;font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace !important;letter-spacing:.8px !important;color:#7FB6EA !important;opacity:1 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec .crm-eyebrow:empty{display:none !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec :is(h2,.crm-page h2){order:1 !important;font-size:16px !important;font-weight:600 !important;line-height:20px !important;margin:0 !important;padding:0 !important;white-space:nowrap !important;letter-spacing:0 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec>div{order:1 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_hubhead_"] .crm-sec .crm-sub{order:2 !important;font:400 12px/20px Inter,system-ui,sans-serif !important;color:rgb(159,180,203) !important;opacity:1 !important;white-space:nowrap}
html body .stApp.stApp [class*="st-key-crm_hubhead_"]{min-height:52px;justify-content:center;padding:8px 12px}
/* Màn lối vào: khung giữa ≤880px · Tạo mới 56px · ô 76px · Gần đây 34px/dòng */
html body .stApp.stApp [class*="st-key-crm_hub_"]{max-width:880px;margin:14px auto 0 !important;width:100%;gap:12px !important}
html body .stApp.stApp [class*="st-key-crm_hubrow_"]{min-height:34px}
html body .stApp.stApp [class*="st-key-hub_"][class*="_new"] button{height:56px !important;min-height:56px !important;border-radius:12px !important;background:linear-gradient(150deg,#3A8DFF,#2F6FE0) !important;border:0 !important;box-shadow:0 8px 24px rgba(47,111,224,.30) !important}
html body .stApp.stApp [class*="st-key-hub_"][class*="_new"] button p{font-size:15px !important;font-weight:600 !important;color:#fff !important}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"]){
    position:relative;display:grid!important;grid-template-columns:minmax(0,1fr);gap:0!important;
}
html body .stApp.stApp [class*="st-key-crm_hubtile_"]{min-height:76px!important}
html body .stApp.stApp [class*="st-key-crm_hubrow_"]{min-height:34px!important}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"])
    > [data-testid="stElementContainer"] {grid-area:1/1;margin:0!important;padding:0!important;transform:none!important}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"])
    :is([data-testid="stMarkdown"],[data-testid="stMarkdownContainer"],.crm-tile,.crm-rrow) {
    margin:0!important;transform:none!important;pointer-events:none
}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"])
    > [data-testid="stElementContainer"]:has(.stButton) {position:relative!important;inset:auto!important;z-index:3;width:100%!important;height:100%!important}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"]) :is(.stButton,.stButton button) {
    position:absolute!important;inset:0!important;width:100%!important;height:100%!important;min-height:0!important;
    max-height:none!important;transform:none!important;pointer-events:auto!important
}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"]) .stButton button{opacity:0!important;cursor:pointer}
html body .stApp.stApp :is([class*="st-key-crm_hubtile_"],[class*="st-key-crm_hubrow_"]):focus-within {
    outline:2px solid #8fc4ff;outline-offset:2px;border-radius:12px
}
html body .stApp .crm-tile{height:76px;padding:12px 14px;border-radius:12px;background:rgba(16,30,48,.78);border:1px solid rgba(187,231,255,.14);display:grid;grid-template-columns:32px 1fr auto;grid-template-rows:auto auto;column-gap:10px;align-items:center;transition:border-color .15s,background .15s}
html body .stApp [class*="st-key-crm_hubtile_"]:hover .crm-tile{border-color:rgba(47,155,255,.55);background:rgba(20,40,64,.88)}
html body .stApp .crm-tile i{grid-row:1/3;width:32px;height:32px;border-radius:8px;background:rgba(47,155,255,.12);display:grid;place-items:center;font-size:16px;font-style:normal}
html body .stApp .crm-tile b{font-size:14px;font-weight:600;color:#EAF2FB;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
html body .stApp .crm-tile span{grid-column:2;font-size:12px;color:#9FB4CB;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
html body .stApp .crm-tile em{grid-row:1/3;grid-column:3;display:flex;align-items:center;gap:8px;color:#9FB4CB;font-style:normal}
html body .stApp .crm-tile code{font:600 12px Inter,system-ui,sans-serif;color:#8FC4FF;background:rgba(56,118,210,.18);padding:3px 9px;border-radius:999px}
html body .stApp .crm-tile code.w{color:#FFD08A;background:rgba(255,181,71,.14)}
html body .stApp.stApp [class*="st-key-crm_hubrecent_"]{position:relative;border-radius:12px;background:rgba(16,30,48,.78);border:1px solid rgba(187,231,255,.14);padding:6px}
html body .stApp .crm-recent-h{margin:6px 8px;font:600 10.5px Inter,system-ui,sans-serif;letter-spacing:.7px;color:#6F8AA8;text-transform:uppercase}
html body .stApp.stApp [class*="st-key-crm_hubrecent_"]>[class*="st-key-hub_"][class*="_all"]{position:absolute !important;top:4px;right:8px;width:auto !important;z-index:3}
html body .stApp.stApp [class*="st-key-crm_hubrecent_"]>[class*="st-key-hub_"][class*="_all"] button{background:transparent !important;border:0 !important;min-height:24px !important;height:24px !important;padding:0 4px !important}
html body .stApp.stApp [class*="st-key-crm_hubrecent_"]>[class*="st-key-hub_"][class*="_all"] button p{color:#8FC4FF !important;font-size:12px !important}
html body .stApp .crm-rrow{display:grid;grid-template-columns:minmax(120px,1.2fr) 2fr 110px 110px 12px;gap:12px;align-items:center;height:34px;padding:0 8px;border-radius:6px;font-size:13px;color:#EAF2FB}
html body .stApp [class*="st-key-crm_hubrow_"]:hover .crm-rrow{background:rgba(47,155,255,.10)}
html body .stApp .crm-rrow i{font-style:normal;color:#9FB4CB;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html body .stApp .crm-rrow b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html body .stApp .crm-rrow em{font-style:normal;text-align:right;font-variant-numeric:tabular-nums}
html body .stApp .crm-rrow span{justify-self:start;font-size:11.5px;padding:2px 8px;border-radius:999px;background:rgba(38,217,145,.12);color:#5EE6AE}
html body .stApp .crm-rrow span:empty{background:none}
html body .stApp .crm-rrow span.w{background:rgba(255,181,71,.13);color:#FFC46B}
</style>
"""
TABLE_CSS = ENTRY_HUB_STYLE + TABLE_CSS

# Match the Offline work-area controls; never scope this to the sidebar or app header.
DETAIL_TOOLBAR_PARITY = r"""
<style id='apl-offline-detail-toolbar-parity'>
html body .stApp.stApp [class*="st-key-crm_bar_"]{min-height:52px;align-items:center !important;column-gap:12px !important;row-gap:8px !important}
html body .stApp.stApp [class*="st-key-crm_barl_"]{flex:0 1 auto !important;align-items:center !important;gap:8px 12px !important}
html body .stApp.stApp [class*="st-key-crm_barr_"]{flex:1 0 auto !important;flex-wrap:nowrap !important;min-width:fit-content !important;justify-content:flex-end !important;gap:8px !important}
@media (max-width:700px){html body .stApp.stApp [class*="st-key-crm_barr_"]{flex-wrap:wrap !important;min-width:0 !important}}
html body .stApp.stApp .block-container [class*="st-key-crm_bar_"] :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button{height:32px !important;min-height:32px !important;border-radius:8px !important;padding:0 12px !important;white-space:nowrap !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button p{font-size:13px !important;font-weight:500 !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-testid=stBaseButton-primary] p{font-weight:600 !important}
html body .stApp.stApp [class*="st-key-crm_barr_"] [data-testid=stPopover] button{min-width:32px !important;padding:0 10px !important}
html body .stApp.stApp [class*="st-key-crm_barr_"] [data-testid=stPopover] button :is(svg,[data-testid=stIconMaterial]){display:none !important}
html body .stApp.stApp [class*="st-key-hub_back_"] button{width:32px !important;min-width:32px !important;padding:0 !important;font-size:15px !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec{display:flex !important;flex-flow:row wrap !important;align-items:baseline !important;column-gap:8px !important;row-gap:3px !important;margin:0 !important;min-height:0 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec .crm-eyebrow{order:0 !important;flex:0 0 100% !important;font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace !important;letter-spacing:.8px !important;color:#7FB6EA !important;opacity:1 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec .crm-eyebrow:empty{display:none !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec :is(h2,.crm-page h2){order:1 !important;font-size:16px !important;font-weight:600 !important;line-height:20px !important;margin:0 !important;padding:0 !important;white-space:nowrap !important;letter-spacing:0 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec>div{order:1 !important}
html body .stApp.stApp [data-testid=stMain] [class*="st-key-crm_ttl_"] .crm-sec .crm-sub{order:2 !important;font:400 12px/20px Inter,system-ui,sans-serif !important;color:rgb(159,180,203) !important;opacity:1 !important;white-space:nowrap}
html body .stApp.stApp [class*="st-key-crm_ttl_"]{padding-right:12px;border-right:1px solid rgba(187,231,255,.14)}
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-baseweb=select]>div{min-height:32px !important;height:32px !important;border-radius:8px !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-baseweb=select]>div>div{padding-top:0 !important;padding-bottom:0 !important}
</style>
"""
UI_GEOMETRY_STYLE += DETAIL_TOOLBAR_PARITY
