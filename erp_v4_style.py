"""APL CRM V4: layout-only CSS.
All colors/materials are referenced directly from the existing STAGING_GLASS_CSS
palette in streamlit_glass_theme.py. Do not introduce an independent palette.
"""
V4_STYLE = r"""
<style id="apl-v4-command-center">
/* The original ZIP/Vercel 3D Glass theme owns every color and shadow token.
   V4 changes arrangement and density only, never the app background. */
.st-key-crm_header {
  margin:0 0 8px !important; padding:5px 9px !important;
  min-height:0 !important; height:auto !important; max-height:none !important;
  border-radius:14px !important;
  background:var(--sti-glass) !important;
  border:var(--sti-border) !important;
  box-shadow:var(--sti-shadow) !important;
}
.st-key-crm_header [data-testid="stVerticalBlock"] {
  gap:0 !important; min-height:0 !important;
}
.st-key-crm_header [data-testid="stHorizontalBlock"] {
  display:flex !important; align-items:center !important;
  flex-wrap:nowrap !important; min-height:0 !important; gap:6px !important;
}
.st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  min-width:0 !important; width:auto !important;
  order:initial !important; align-self:center !important;
  display:flex !important; flex-direction:column !important;
}
.st-key-crm_header button {
  min-height:34px !important; max-height:38px !important;
  padding:4px 9px !important; white-space:nowrap !important;
}
.st-key-crm_header button p {
  font-size:12px !important; white-space:nowrap !important;
}
.st-key-crm_header [data-testid="stPopover"] button {
  white-space:nowrap !important;
}
.v4-head-location {
  font-size:12px; color:var(--sti-ink);
  overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; line-height:34px; font-weight:600;
}
.st-key-v4_menu_panel {
  max-width:400px !important; max-height:64vh !important;
  overflow-y:auto !important; overscroll-behavior:contain;
  background:var(--sti-glass) !important;
  border:var(--sti-border) !important;
  box-shadow:var(--sti-shadow) !important;
  border-radius:16px !important;
  padding:10px 12px !important; margin:0 0 10px !important;
}
.st-key-v4_menu_panel button {
  min-height:31px !important; padding:4px 10px !important;
}
.st-key-v4_menu_panel [data-testid="stVerticalBlock"] {
  gap:3px !important;
}
/* Original 3D Glass identity, but smaller tiles for operational density. */
.st-key-v4_command_home {
  padding:0 !important;
}
.st-key-v4_command_home [data-testid="stVerticalBlock"] {
  gap:.55rem !important;
}
.v4-welcome {
  display:flex; align-items:center; justify-content:space-between;
  gap:12px; margin:0 0 8px;
}
.v4-welcome h1 {
  margin:2px 0 0 !important;
  font-size:clamp(21px,2vw,31px) !important;
  color:var(--sti-ink) !important;
  -webkit-text-fill-color:var(--sti-ink) !important;
}
.v4-eyebrow {
  font-size:10px; color:var(--sti-cyan);
  letter-spacing:1.1px; font-weight:700;
}
.v4-muted,.v4-date {
  font-size:12px; color:var(--sti-sub);
}
.v4-date {white-space:nowrap;}
.st-key-v4_kpi_row [data-testid="stHorizontalBlock"] {
  gap:9px !important;
}
.v4-kpi {
  min-width:0; min-height:106px;
  padding:14px 16px; margin:0 0 8px;
  display:flex; flex-direction:column; gap:5px;
  background:var(--sti-glass) !important;
  border:var(--sti-border) !important;
  border-radius:15px;
  box-shadow:var(--sti-shadow) !important;
}
.v4-kpi small {
  font-size:12px; color:var(--sti-ink); line-height:1.15;
}
.v4-kpi strong {
  font-size:clamp(18px,1.45vw,27px); font-weight:750;
  color:var(--sti-ink); letter-spacing:-.4px;
}
.v4-kpi span {
  font-size:10.5px; color:var(--sti-sub); line-height:1.3;
}
.v4-kpi.v4-teal {border-bottom:2px solid var(--sti-cyan) !important;}
.v4-kpi.v4-violet {border-bottom:2px solid var(--sti-electric) !important;}
.v4-kpi.v4-green {border-bottom:2px solid var(--sti-ok) !important;}
.v4-kpi.v4-blue {border-bottom:2px solid var(--sti-royal) !important;}
.v4-kpi.v4-purple {border-bottom:2px solid var(--sti-electric) !important;}
.v4-kpi.v4-red {border-bottom:2px solid var(--sti-bad) !important;}
.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,
.st-key-v4_recent,.st-key-v4_status,.st-key-v4_shortcuts {
  padding:12px 14px !important; margin:0 0 9px !important;
  border-radius:17px !important;
  background:var(--sti-glass) !important;
  border:var(--sti-border) !important;
  box-shadow:var(--sti-shadow) !important;
}
.st-key-v4_command_home h3 {
  font-size:15px !important; font-weight:700 !important;
  margin:0 0 4px !important;
}
.st-key-v4_command_home .stButton button {
  font-size:12px !important;
  min-height:34px !important;
  padding:4px 9px !important;
}
.st-key-v4_priority .stButton button p {
  font-size:11.5px !important;
}
.v4-task {
  display:flex; flex-direction:column; gap:4px; padding:6px 1px;
}
.v4-task b {
  font-size:12.5px; color:var(--sti-ink); font-weight:600;
}
.v4-task small {
  font-size:10.5px; color:var(--sti-sub); line-height:1.35;
}
[class*="st-key-v4_alert_line_"] {
  border-bottom:var(--sti-border); padding:2px 0 !important;
}
.v4-notice {
  font-size:12px; padding:7px 1px;
  border-bottom:var(--sti-border); color:var(--sti-sub);
}
.st-key-v4_command_home [data-testid="stCaptionContainer"] p {
  font-size:11.5px !important; line-height:1.35 !important;
}
.stApp:has(.v4-welcome) .v4-kpi {
  max-height:160px !important;
}
@media (max-width:1000px) {
  .st-key-crm_header [data-testid="stHorizontalBlock"] {
    flex-wrap:nowrap !important; gap:4px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex:0 0 auto !important; width:auto !important; min-width:0 !important;
    order:initial !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+2):nth-child(-n+5) {
    display:none !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(6) {
    flex:1 1 0 !important;
  }
  .st-key-crm_header button {padding:4px 6px !important;}
  .v4-kpi {min-height:91px;padding:10px !important;}
  .v4-welcome h1 {font-size:21px !important;}
}
@media (max-width:600px) {
  .st-key-crm_header {
    padding:4px 5px !important; margin-bottom:5px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] {
    flex-wrap:nowrap !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {
    flex:0 0 112px !important; width:112px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(6) {
    flex:1 1 0 !important; min-width:0 !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(7),
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(8) {
    flex:0 0 auto !important;
  }
  .v4-head-location {font-size:11px;}
  .v4-date {display:none;}
  .v4-welcome h1 {font-size:19px !important;}
  .v4-kpi strong {font-size:19px;}
  .st-key-v4_command_home [data-testid="stVerticalBlock"] {
    gap:.42rem !important;
  }
}
@media (prefers-reduced-motion:reduce) {
  .st-key-v4_command_home * {
    animation:none !important;transition:none !important;
  }
}

/* ================ V4 VISUAL STRONG HIERARCHY ================
   100% based on the canonical ZIP theme tokens, no standalone palette.
   Each colored tile is a real Streamlit button, not an inert HTML picture. */
.st-key-v4_command_home [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  min-width:0 !important;
}
.st-key-v4_command_home [data-testid="stVerticalBlock"] {
  gap:.48rem !important;
}
.st-key-v4_command_home h3 {
  letter-spacing:-.35px !important;
  color:var(--sti-ink) !important;
  -webkit-text-fill-color:var(--sti-ink) !important;
}
.st-key-v4_command_home [data-testid="stPopover"] button,
.st-key-v4_command_home [data-testid="stBaseButton-secondary"] {
  border:var(--sti-border) !important;
}
/* All cards: bright glass upper highlight and blue rim, no gray blocks. */
.st-key-v4_priority,.st-key-v4_workflow,.st-key-v4_my_today,
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,
.st-key-v4_recent,.st-key-v4_risk,.st-key-v4_selected_alert,
.st-key-v4_dossier,.st-key-v4_drilldown,.st-key-v4_status,
.st-key-v4_shortcuts{
  position:relative !important;overflow:hidden;
  padding:13px 14px !important;border-radius:17px !important;
  background:
    linear-gradient(155deg,
      color-mix(in srgb,var(--sti-electric) 15%,transparent),
      color-mix(in srgb,var(--sti-midnight) 85%,transparent) 60%),
    var(--sti-glass) !important;
  border:var(--sti-border) !important;
  box-shadow:var(--sti-shadow),0 0 14px color-mix(in srgb,var(--sti-electric) 12%,transparent) !important;
}
.st-key-v4_priority::before,.st-key-v4_workflow::before,
.st-key-v4_tracking::before,.st-key-v4_fin_trend::before,
.st-key-v4_shortcuts::before{
  content:"";position:absolute;top:0;left:10%;right:10%;height:2px;
  background:linear-gradient(90deg,transparent,var(--sti-cyan),transparent);
  pointer-events:none;filter:drop-shadow(0 0 6px var(--sti-electric));
}
.st-key-v4_command_home .stButton button:hover {
  border-color:var(--sti-cyan) !important;
  box-shadow:0 0 16px color-mix(in srgb,var(--sti-cyan) 38%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ink) 35%,transparent) !important;
  transform:translateY(-1px);
}
/* V4 KPI: each full clickable card has its own source-theme color and glow. */
[class*="st-key-v4_kpi_card_"] {position:relative !important;min-width:0;}
[class*="st-key-v4_kpi_card_"] button {
  display:flex !important;align-items:flex-start !important;
  justify-content:center !important;
  min-width:0 !important;min-height:122px !important;height:122px !important;
  max-height:none !important;width:100% !important;
  padding:10px 11px 30px !important;
  text-align:left !important;border-radius:16px !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 75%,var(--sti-ink)) !important;
  background:
    radial-gradient(ellipse at 2% 0%,
      color-mix(in srgb,var(--v4-accent) 49%,transparent),transparent 68%),
    linear-gradient(145deg,
      color-mix(in srgb,var(--v4-accent) 24%,var(--sti-navy)),
      var(--sti-midnight)) !important;
  box-shadow:0 12px 22px color-mix(in srgb,var(--v4-accent) 19%,transparent),
    0 0 14px color-mix(in srgb,var(--v4-accent) 18%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ink) 32%,transparent) !important;
}
[class*="st-key-v4_kpi_card_"] button p{
  width:100%;text-align:left !important;white-space:pre-line !important;
  overflow-wrap:break-word !important;color:var(--sti-ink) !important;
  font-size:clamp(12px,.9vw,15px) !important;
  line-height:1.4 !important;font-weight:650 !important;
}
[class*="st-key-v4_kpi_card_"] button strong{
  display:block !important;
  margin:3px 0 !important;
  font-size:clamp(20px,1.65vw,30px) !important;
  line-height:1.11 !important;
  font-weight:850 !important;
  letter-spacing:-.65px !important;
  color:var(--sti-ink) !important;
  text-shadow:0 0 12px color-mix(in srgb,var(--v4-accent) 50%,transparent) !important;
}
[class*="st-key-v4_kpi_card_"] button:hover{
  border-color:var(--v4-accent) !important;
  box-shadow:0 0 25px color-mix(in srgb,var(--v4-accent) 48%,transparent),
  0 15px 26px color-mix(in srgb,var(--sti-midnight) 68%,transparent) !important;
}
.st-key-v4_kpi_card_0 {--v4-accent:var(--sti-cyan);}
.st-key-v4_kpi_card_1 {--v4-accent:var(--sti-electric);}
.st-key-v4_kpi_card_2 {--v4-accent:var(--sti-ok);}
.st-key-v4_kpi_card_3 {--v4-accent:var(--sti-royal);}
.st-key-v4_kpi_card_4 {--v4-accent:var(--sti-champagne);}
.st-key-v4_kpi_card_5 {--v4-accent:var(--sti-bad);}
.v4-spark{
  width:86%;height:24px;position:absolute;bottom:5px;left:7%;
  pointer-events:none;overflow:visible;opacity:.9;
}
.v4-spark polyline{
  fill:none;stroke:var(--v4-accent,var(--sti-cyan));
  stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;
  vector-effect:non-scaling-stroke;
  filter:drop-shadow(0 0 4px var(--v4-accent,var(--sti-cyan)));
}
/* Richly differentiated Kanban columns; task cards are one-click real actions. */
[class*="st-key-v4_kanban_"]{
  min-width:0;padding:7px !important;border-radius:13px !important;
  background:linear-gradient(180deg,
    color-mix(in srgb,var(--v4-accent) 18%,var(--sti-midnight)),
    color-mix(in srgb,var(--sti-navy) 92%,transparent)) !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 48%,transparent) !important;
}
.st-key-v4_kanban_red{--v4-accent:var(--sti-bad);}
.st-key-v4_kanban_gold{--v4-accent:var(--sti-warn);}
.st-key-v4_kanban_blue{--v4-accent:var(--sti-cyan);}
.v4-kanban-title{
  display:flex;justify-content:space-between;align-items:center;
  gap:5px;font-size:12px;font-weight:750;color:var(--sti-ink);
  padding:6px 8px 9px;border-bottom:1px solid var(--v4-accent);
}
.v4-kanban-title b{
  border-radius:20px;padding:2px 8px;background:var(--v4-accent);
  color:var(--sti-midnight);font-weight:800;
}
[class*="st-key-v4_kanban_"] button{
  width:100% !important;min-height:72px !important;
  max-height:none !important;height:auto !important;
  margin:3px 0 !important;padding:7px 8px !important;
  text-align:left !important;justify-content:flex-start !important;
  border-color:color-mix(in srgb,var(--v4-accent) 30%,transparent) !important;
  border-left:3px solid var(--v4-accent) !important;
  background:color-mix(in srgb,var(--sti-navy) 86%,var(--v4-accent)) !important;
}
[class*="st-key-v4_kanban_"] button p{
  font-size:11.5px !important;line-height:1.36 !important;
  white-space:pre-line !important;text-align:left !important;
  overflow-wrap:anywhere !important;color:var(--sti-ink) !important;
}
/* True workflow buttons—not fake stages—colored by canonical theme tokens. */
[class*="st-key-v4_flow_step_"]{--v4-accent:var(--sti-electric);}
.st-key-v4_flow_step_0{--v4-accent:var(--sti-cyan);}
.st-key-v4_flow_step_1{--v4-accent:var(--sti-champagne);}
.st-key-v4_flow_step_2{--v4-accent:var(--sti-royal);}
.st-key-v4_flow_step_3{--v4-accent:var(--sti-warn);}
.st-key-v4_flow_step_4{--v4-accent:var(--sti-ok);}
.st-key-v4_flow_step_5{--v4-accent:var(--sti-electric);}
[class*="st-key-v4_flow_step_"] button{
  min-height:64px !important;height:64px !important;
  max-height:none !important;white-space:pre-line !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 60%,transparent) !important;
  background:linear-gradient(145deg,
    color-mix(in srgb,var(--v4-accent) 35%,var(--sti-navy)),
    var(--sti-midnight)) !important;
  box-shadow:inset 0 1px 0 color-mix(in srgb,var(--sti-ink) 29%,transparent),
  0 0 15px color-mix(in srgb,var(--v4-accent) 28%,transparent) !important;
}
[class*="st-key-v4_flow_step_"] button p{white-space:pre-line !important;font-weight:700 !important;}
/* Donut is derived from crm_tracking KH rows; colored legend buttons perform drilldown. */
.v4-donut{
  display:grid;place-items:center;margin:0 auto 7px;
  border-radius:50%;width:116px;height:116px;max-width:100%;
  background:conic-gradient(
    var(--sti-ok) 0% var(--p1),
    var(--sti-cyan) var(--p1) var(--p2),
    var(--sti-warn) var(--p2) var(--p3),
    var(--sti-bad) var(--p3) 100%);
  box-shadow:0 0 22px color-mix(in srgb,var(--sti-electric) 26%,transparent);
}
.v4-donut>div{
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  width:83px;height:83px;border-radius:50%;
  background:var(--sti-midnight);
  box-shadow:inset 0 0 10px color-mix(in srgb,var(--sti-electric) 30%,transparent);
}
.v4-donut strong{font-size:30px;line-height:1.1;color:var(--sti-ink);}
.v4-donut span{font-size:11px;color:var(--sti-sub);}
[class*="st-key-v4_tracking"] button,
.st-key-v4_risk button,
.st-key-v4_customer_share button,
.st-key-v4_my_today button,
.st-key-v4_recent button{
  text-align:left !important;justify-content:flex-start !important;
  background:color-mix(in srgb,var(--sti-royal) 17%,var(--sti-navy)) !important;
  border-color:color-mix(in srgb,var(--sti-cyan) 39%,transparent) !important;
}
.st-key-v4_risk button{
  border-left:3px solid var(--sti-warn) !important;
}
.st-key-v4_risk button:last-child{border-left-color:var(--sti-bad) !important;}
.st-key-v4_customer_share button{
  border-left:3px solid var(--sti-cyan) !important;
  background:linear-gradient(90deg,
    color-mix(in srgb,var(--sti-electric) 32%,var(--sti-navy)),
    color-mix(in srgb,var(--sti-electric) 8%,var(--sti-midnight))) !important;
}
.st-key-v4_shortcuts button{
  --v4-accent:var(--sti-electric);
  border:1px solid color-mix(in srgb,var(--v4-accent) 57%,transparent) !important;
  background:linear-gradient(115deg,
    color-mix(in srgb,var(--v4-accent) 30%,var(--sti-navy)),
    var(--sti-midnight)) !important;
  min-height:38px !important;
  box-shadow:0 0 11px color-mix(in srgb,var(--v4-accent) 25%,transparent) !important;
}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+1) button{--v4-accent:var(--sti-ok);}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+2) button{--v4-accent:var(--sti-champagne);}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+3) button{--v4-accent:var(--sti-cyan);}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+4) button{--v4-accent:var(--sti-warn);}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+5) button{--v4-accent:var(--sti-electric);}
.st-key-v4_shortcuts [data-testid="stButton"]:nth-child(6n+6) button{--v4-accent:var(--sti-royal);}
.st-key-v4_dossier{border-top:2px solid var(--sti-ok) !important;}
.st-key-v4_drilldown{border-top:2px solid var(--sti-cyan) !important;}
.st-key-v4_selected_alert{border-top:2px solid var(--sti-warn) !important;}
@media(max-width:1200px){
  [class*="st-key-v4_kpi_card_"] button{
    height:115px !important;min-height:115px !important;padding:9px 7px 24px !important;
  }
  [class*="st-key-v4_kpi_card_"] button p{font-size:12px !important;}
  .v4-donut{width:96px;height:96px;}
  .v4-donut>div{width:67px;height:67px;}
}
@media(max-width:768px){
  [class*="st-key-v4_kpi_card_"] button{height:105px !important;min-height:105px !important;}
  .st-key-v4_priority,.st-key-v4_workflow,.st-key-v4_my_today,
  .st-key-v4_tracking,.st-key-v4_fin_trend,.st-key-v4_shortcuts{
    padding:9px !important;
  }
}

</style>
""".strip()
