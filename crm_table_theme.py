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
