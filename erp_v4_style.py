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
  .st-key-crm_header [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(8)) > [data-testid="stColumn"]:nth-child(n+2):nth-child(-n+5) {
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


/* ===============================================================
   V4 APPROVED IMAGE FIDELITY — command center 1600×900 reference.
   Adapt the source theme's 3D palette using CSS color-mix only.
   No decorative mock business numbers; clickable Streamlit widgets.
   =============================================================== */
:root{
  --v4-magenta:color-mix(in srgb,var(--sti-royal) 42%,var(--sti-bad));
  --v4-violet:color-mix(in srgb,var(--sti-electric) 59%,var(--sti-bad));
  --v4-aqua:color-mix(in srgb,var(--sti-cyan) 77%,var(--sti-ok));
  --v4-green:var(--sti-ok);
  --v4-yellow:var(--sti-warn);
  --v4-crimson:var(--sti-bad);
  --v4-panel:linear-gradient(144deg,
    color-mix(in srgb,var(--sti-royal) 19%,var(--sti-midnight)),
    var(--sti-midnight) 72%);
}
/* Approved reference has no empty Streamlit toolbar band. */
body:has(.st-key-v4_command_home) [data-testid="stHeader"],
body:has(.st-key-v4_command_home) [data-testid="stToolbar"]{
  height:0 !important;min-height:0 !important;
  overflow:hidden !important;visibility:hidden !important;
}
body:has(.st-key-v4_command_home) .stMainBlockContainer{
  padding-top:.30rem !important;
  padding-left:15px !important;padding-right:15px !important;
  max-width:none !important;
}
body:has(.st-key-v4_command_home) .stApp{
  background:
    radial-gradient(ellipse at 40% -20%,
      color-mix(in srgb,var(--sti-royal) 19%,transparent),transparent 65%),
    linear-gradient(180deg,var(--sti-midnight),color-mix(in srgb,var(--sti-navy) 74%,var(--sti-midnight))) !important;
}
body:has(.st-key-v4_command_home) [data-testid="stSidebar"]{
  background:linear-gradient(180deg,
    color-mix(in srgb,var(--sti-navy) 48%,var(--sti-midnight)),
    var(--sti-midnight)) !important;
  border-right:1px solid color-mix(in srgb,var(--sti-cyan) 22%,transparent) !important;
  box-shadow:8px 0 28px color-mix(in srgb,var(--sti-midnight) 70%,transparent) !important;
}
body:has(.st-key-v4_command_home) [data-testid="stSidebar"][aria-expanded="true"]{
  min-width:clamp(206px,14vw,238px) !important;
  max-width:clamp(206px,14vw,238px) !important;
}
/* Compact one-line top bar, as in reference */
.st-key-crm_header{
  background:linear-gradient(90deg,
      var(--sti-midnight),
      color-mix(in srgb,var(--sti-royal) 18%,var(--sti-midnight)),
      var(--sti-midnight)) !important;
  box-shadow:0 1px 0 color-mix(in srgb,var(--sti-cyan) 37%,transparent),
    0 6px 22px color-mix(in srgb,var(--sti-midnight) 65%,transparent) !important;
  border:0 !important;border-bottom:1px solid color-mix(in srgb,var(--sti-cyan) 45%,transparent) !important;
  border-radius:0 !important;margin:-5px -15px 10px !important;
  padding:4px 12px !important;min-height:49px !important;
}
.st-key-crm_header [data-testid="stHorizontalBlock"]{gap:7px !important;}
.st-key-crm_header .stButton button,
.st-key-crm_header [data-testid="stPopover"] button{
  border:1px solid color-mix(in srgb,var(--sti-electric) 32%,transparent) !important;
  border-radius:10px !important;
  background:linear-gradient(180deg,
    color-mix(in srgb,var(--sti-royal) 15%,var(--sti-midnight)),
    var(--sti-midnight)) !important;
  height:36px !important;min-height:36px !important;max-height:36px !important;
  box-shadow:inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 12%,transparent) !important;
}
.st-key-crm_header .stButton button[kind="primary"]{
  background:linear-gradient(140deg,
    color-mix(in srgb,var(--sti-cyan) 39%,var(--sti-royal)),
    var(--sti-royal)) !important;
  border-color:var(--sti-cyan) !important;
  box-shadow:0 0 15px color-mix(in srgb,var(--sti-electric) 50%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 60%,transparent) !important;
}
.v4-app-brand{
  display:flex;align-items:center;gap:8px;white-space:nowrap;
  color:var(--sti-ink);height:37px;
}
.v4-brand-icon{
  display:grid;place-items:center;font-size:29px;font-weight:900;
  color:var(--sti-ice);width:29px;height:35px;
  text-shadow:0 0 12px var(--sti-cyan);
}
.v4-app-brand b{font-size:17px;line-height:18px;font-weight:850;letter-spacing:-.5px;}
.v4-app-brand small{
  display:block;font-size:8px;color:var(--sti-sub);font-weight:600;
  letter-spacing:.14px;margin-top:1px;
}
.st-key-v4_sidebar_status{
  margin-top:12px !important;padding:10px 10px !important;
  background:linear-gradient(145deg,
    color-mix(in srgb,var(--sti-ok) 24%,var(--sti-midnight)),
    var(--sti-midnight)) !important;
  border:1px solid color-mix(in srgb,var(--sti-ok) 47%,transparent) !important;
  border-radius:13px !important;
  box-shadow:0 0 17px color-mix(in srgb,var(--sti-ok) 18%,transparent) !important;
}
.st-key-v4_sidebar_status [data-testid="stCaptionContainer"] p{
  color:var(--sti-sub) !important;font-size:11px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-sb_nav_"] button[kind="primary"]{
  background:linear-gradient(115deg,
    color-mix(in srgb,var(--sti-cyan) 50%,var(--sti-royal)),
    color-mix(in srgb,var(--sti-royal) 80%,var(--sti-midnight))) !important;
  border:1px solid var(--sti-cyan) !important;
  box-shadow:0 0 17px color-mix(in srgb,var(--sti-cyan) 45%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 65%,transparent) !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-sb_nav_"] button[kind="secondary"]{
  background:transparent !important;border-color:transparent !important;
  color:var(--sti-ink) !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-sb_nav_"] button{
  min-height:36px !important;padding:5px 9px !important;
  margin:0 !important;border-radius:10px !important;font-weight:600 !important;
}
body:has(.st-key-v4_command_home) .crm-sbgrp{display:none !important;}
body:has(.st-key-v4_command_home) .crm-sbbrand{display:none !important;}
/* Main heading exactly in the approved screenshot: no superfluous eyebrow. */
.st-key-v4_command_home{width:100% !important;}
.v4-welcome{
  margin:0 0 10px !important;min-height:57px !important;
  padding:0 1px !important;align-items:center !important;
}
.v4-welcome h1{
  font-size:clamp(22px,1.8vw,29px) !important;line-height:1.16 !important;
  font-weight:850 !important;
}
.v4-welcome .v4-eyebrow{display:none !important;}
.v4-welcome .v4-muted{font-size:11.5px !important;line-height:1.4 !important;}
/* Floating deep-glass panels with high-contrast borders and specular tops. */
.st-key-v4_priority,.st-key-v4_workflow,
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,
.st-key-v4_status,.st-key-v4_recent,.st-key-v4_risk,.st-key-v4_shortcuts{
  padding:10px 12px !important;margin:0 0 5px !important;
  border-radius:15px !important;overflow:hidden !important;
  background:
    radial-gradient(ellipse at 5% 0%,
      color-mix(in srgb,var(--sti-cyan) 13%,transparent),transparent 70%),
    var(--v4-panel) !important;
  border:1px solid color-mix(in srgb,var(--sti-ice) 40%,transparent) !important;
  box-shadow:0 12px 25px color-mix(in srgb,var(--sti-midnight) 80%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 23%,transparent) !important;
}
.st-key-v4_command_home h3{
  font-size:clamp(13px,1vw,17px) !important;
  letter-spacing:-.2px !important;
  font-weight:800 !important;margin:0 0 7px !important;
}
.st-key-v4_command_home [data-testid="stHorizontalBlock"]{gap:9px !important;}
.st-key-v4_command_home [data-testid="stVerticalBlock"]{gap:.35rem !important;}
/* Seven KPI cards in the exact reference color sequence */
.st-key-v4_kpi_row [data-testid="stHorizontalBlock"]{gap:9px !important;}
[class*="st-key-v4_kpi_card_"] button{
  min-height:103px !important;height:103px !important;
  max-height:none !important;padding:10px 10px 25px !important;
  border-radius:13px !important;text-align:left !important;
  background:
    radial-gradient(ellipse at 20% 0%,
      color-mix(in srgb,var(--v4-accent) 53%,transparent),transparent 90%),
    linear-gradient(170deg,
      color-mix(in srgb,var(--v4-accent) 29%,var(--sti-midnight)),
      color-mix(in srgb,var(--sti-midnight) 92%,var(--v4-accent))) !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 70%,transparent) !important;
  box-shadow:0 0 17px color-mix(in srgb,var(--v4-accent) 27%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 46%,transparent),
    inset 0 -1px 0 var(--v4-accent) !important;
}
[class*="st-key-v4_kpi_card_"] button p{
  font-size:clamp(10px,.78vw,12px) !important;line-height:1.30 !important;
  font-weight:650 !important;
}
[class*="st-key-v4_kpi_card_"] button strong{
  font-size:clamp(18px,1.5vw,29px) !important;
  font-weight:900 !important;line-height:1.18 !important;
  color:var(--sti-ink) !important;letter-spacing:-.5px !important;
}
.st-key-v4_kpi_card_0{--v4-accent:var(--v4-aqua) !important;}
.st-key-v4_kpi_card_1{--v4-accent:var(--v4-magenta) !important;}
.st-key-v4_kpi_card_2{--v4-accent:var(--sti-ok) !important;}
.st-key-v4_kpi_card_3{--v4-accent:var(--sti-electric) !important;}
.st-key-v4_kpi_card_4{--v4-accent:var(--v4-violet) !important;}
.st-key-v4_kpi_card_5{--v4-accent:var(--sti-cyan) !important;}
.st-key-v4_kpi_card_6{--v4-accent:var(--sti-bad) !important;}
.v4-spark{height:19px !important;bottom:2px !important;opacity:1 !important;}
.v4-spark polyline{stroke-width:2.2 !important;}
/* Priority board: red / amber / blue headers and compact task rows. */
.st-key-v4_priority{min-height:235px !important;}
.st-key-v4_workflow{min-height:235px !important;}
.st-key-v4_kanban_red{--v4-accent:var(--sti-bad) !important;}
.st-key-v4_kanban_gold{--v4-accent:var(--sti-warn) !important;}
.st-key-v4_kanban_blue{--v4-accent:var(--sti-cyan) !important;}
[class*="st-key-v4_kanban_"]{
  padding:0 3px 3px !important;
  border-radius:12px !important;min-width:0 !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 65%,transparent) !important;
  background:linear-gradient(180deg,
    color-mix(in srgb,var(--v4-accent) 24%,var(--sti-navy)),var(--sti-midnight)) !important;
}
.v4-kanban-title{
  min-height:32px !important;
  background:linear-gradient(110deg,
    color-mix(in srgb,var(--v4-accent) 57%,var(--sti-midnight)),
    color-mix(in srgb,var(--v4-accent) 23%,var(--sti-midnight))) !important;
  border-radius:9px 9px 0 0 !important;padding:6px !important;
  font-size:11.5px !important;
}
[class*="st-key-v4_kanban_"] button{
  border-left:2px solid var(--v4-accent) !important;
  border-radius:6px !important;margin:1px 0 !important;
  min-height:49px !important;height:auto !important;
  padding:5px 6px !important;
  background:linear-gradient(90deg,
    color-mix(in srgb,var(--v4-accent) 15%,var(--sti-midnight)),
    var(--sti-midnight)) !important;
}
[class*="st-key-v4_kanban_"] button p{
  font-size:10px !important;line-height:1.24 !important;
}
/* Workflow single row, strong neon nodes and actual verified delivery progress */
.st-key-v4_workflow [class*="st-key-v4_flow_step_"]{
  min-width:0 !important;
}
[class*="st-key-v4_flow_step_"] button{
  min-height:84px !important;height:84px !important;
  padding:5px !important;
  border-radius:13px !important;
  background:
    radial-gradient(ellipse at 25% 12%,
      color-mix(in srgb,var(--v4-accent) 55%,transparent),transparent 78%),
    linear-gradient(150deg,
      color-mix(in srgb,var(--v4-accent) 38%,var(--sti-midnight)),
      var(--sti-midnight)) !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 80%,transparent) !important;
  box-shadow:0 0 17px color-mix(in srgb,var(--v4-accent) 40%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 52%,transparent) !important;
}
[class*="st-key-v4_flow_step_"] button p{
  font-size:10px !important;text-align:center !important;
  font-weight:850 !important;line-height:1.36 !important;
}
.st-key-v4_flow_step_0{--v4-accent:var(--sti-cyan) !important;}
.st-key-v4_flow_step_1{--v4-accent:var(--v4-violet) !important;}
.st-key-v4_flow_step_2{--v4-accent:var(--v4-magenta) !important;}
.st-key-v4_flow_step_3{--v4-accent:var(--sti-electric) !important;}
.st-key-v4_flow_step_4{--v4-accent:var(--sti-ok) !important;}
.st-key-v4_flow_step_5{--v4-accent:var(--sti-ok) !important;}
.v4-workflow-progress{
  margin-top:8px;height:10px;border-radius:30px;
  background:color-mix(in srgb,var(--sti-electric) 18%,var(--sti-midnight));
  border:1px solid color-mix(in srgb,var(--sti-cyan) 25%,transparent);
  overflow:hidden;
}
.v4-workflow-progress span{
  display:block;height:100%;border-radius:30px;
  background:linear-gradient(90deg,var(--sti-ok),var(--sti-cyan),var(--sti-electric));
  box-shadow:0 0 12px var(--sti-cyan);
}
/* Middle row same height: real Tracking donut, customer bars, forecast chart. */
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend{
  min-height:206px !important;
}
.v4-donut{
  width:112px !important;height:112px !important;
  box-shadow:0 0 17px color-mix(in srgb,var(--sti-cyan) 40%,transparent) !important;
}
.st-key-v4_tracking button{
  min-height:24px !important;padding:2px 6px !important;
  background:transparent !important;border:0 !important;
  text-align:left !important;font-size:11px !important;
}
.st-key-v4_tracking button:hover{
  background:color-mix(in srgb,var(--sti-cyan) 25%,var(--sti-midnight)) !important;
}
.st-key-v4_customer_share button{
  background:linear-gradient(90deg,
    color-mix(in srgb,var(--sti-electric) 53%,var(--sti-navy)),
    color-mix(in srgb,var(--sti-cyan) 10%,var(--sti-midnight))) !important;
  border:0 !important;border-radius:17px !important;
  min-height:23px !important;padding:3px 8px !important;
  font-size:11px !important;
}
.st-key-v4_customer_share button:nth-of-type(2n){filter:hue-rotate(25deg);}
.st-key-v4_fin_trend [data-testid="stVegaLiteChart"]{
  border-radius:10px !important;overflow:hidden;
}
/* Bottom row: 4 equal panels, status / activity / risks / six vivid actions. */
.st-key-v4_status,.st-key-v4_recent,.st-key-v4_risk,.st-key-v4_shortcuts{
  min-height:175px !important;
}
.st-key-v4_status button,
.st-key-v4_recent button{
  background:linear-gradient(90deg,
    color-mix(in srgb,var(--sti-ok) 16%,var(--sti-midnight)),
    var(--sti-midnight)) !important;
  border:0 !important;border-bottom:1px solid color-mix(in srgb,var(--sti-ice) 14%,transparent) !important;
  box-shadow:none !important;
  min-height:28px !important;padding:3px 6px !important;
}
.st-key-v4_risk button{
  min-height:29px !important;padding:3px 6px !important;
  border-radius:6px !important;
  background:linear-gradient(90deg,
    color-mix(in srgb,var(--sti-bad) 20%,var(--sti-midnight)),var(--sti-midnight)) !important;
  border:0 !important;border-left:3px solid var(--sti-bad) !important;
}
.st-key-v4_shortcuts [class*="st-key-v4_quick_tile_"] button{
  min-height:65px !important;height:65px !important;
  max-height:none !important;padding:6px 2px !important;
  font-size:11px !important;
  border-radius:12px !important;
  box-shadow:0 0 15px color-mix(in srgb,var(--v4-accent) 38%,transparent),
    inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 36%,transparent) !important;
  border:1px solid color-mix(in srgb,var(--v4-accent) 70%,transparent) !important;
  background:linear-gradient(155deg,
    color-mix(in srgb,var(--v4-accent) 61%,var(--sti-navy)),
    var(--sti-midnight)) !important;
}
.st-key-v4_quick_tile_0{--v4-accent:var(--sti-ok);}
.st-key-v4_quick_tile_1{--v4-accent:var(--v4-magenta);}
.st-key-v4_quick_tile_2{--v4-accent:var(--sti-cyan);}
.st-key-v4_quick_tile_3{--v4-accent:var(--sti-warn);}
.st-key-v4_quick_tile_4{--v4-accent:var(--v4-violet);}
.st-key-v4_quick_tile_5{--v4-accent:var(--sti-royal);}
.st-key-v4_shortcuts [class*="st-key-v4_quick_tile_"] button p{
  font-size:10px !important;white-space:normal !important;text-align:center !important;
  font-weight:800 !important;
}
@media(max-width:1280px){
  [class*="st-key-v4_kpi_card_"] button{height:109px !important;min-height:109px !important;padding:6px 5px 23px !important;}
  [class*="st-key-v4_kpi_card_"] button strong{font-size:17px !important;}
  .st-key-crm_header [data-testid="stHorizontalBlock"]{gap:3px !important;}
  .v4-app-brand b{font-size:14px !important;}
}
@media(max-width:900px){
  body:has(.st-key-v4_command_home) [data-testid="stSidebar"][aria-expanded="true"]{
    min-width:0 !important;max-width:85vw !important;
  }
  .st-key-v4_priority,.st-key-v4_workflow,.st-key-v4_tracking,
  .st-key-v4_customer_share,.st-key-v4_fin_trend{min-height:0 !important;}
  .st-key-v4_workflow [class*="st-key-v4_flow_step_"] button{
    min-height:64px !important;height:auto !important;
  }
  [class*="st-key-v4_kpi_card_"] button p{font-size:10px !important;}
}


/* APPROVED 9-COLUMN HEADER RESPONSIVE OVERRIDE: R1 removes hamburger and top search.
   Keep native Streamlit sidebar access; never hide bell or signed-in identity. */
.st-key-crm_header [data-testid="stBaseButton-primary"]{
  background:linear-gradient(145deg,
      color-mix(in srgb,var(--sti-cyan) 50%,var(--sti-royal)),
      var(--sti-royal)) !important;
  border:1px solid var(--sti-cyan) !important;
  box-shadow:0 0 15px color-mix(in srgb,var(--sti-cyan) 46%,transparent) !important;
}
.st-key-crm_header .v4-app-brand small {
  font-size:10px !important;letter-spacing:0 !important;
  color:var(--sti-ice) !important;font-weight:500 !important;
}
@media(max-width:1190px){
  .st-key-crm_header [data-testid="stHorizontalBlock"]{
    gap:4px !important; flex-wrap:nowrap !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{
    min-width:0 !important;order:initial !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(8)) > [data-testid="stColumn"]:nth-child(n+3):nth-child(-n+7){
    display:none !important;flex:0 0 0 !important;width:0 !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1){
    display:flex !important;flex:1 1 130px !important;width:auto !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2){
    display:flex !important;flex:0 0 110px !important;width:110px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+8){
    display:flex !important;flex:0 0 auto !important;width:auto !important;
  }
  .st-key-crm_header button p{font-size:11px !important;}
  /* Override the older 11-column rule with equal selector specificity. */
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2):nth-child(2){
    display:flex !important;flex:0 0 110px !important;width:110px !important;
  }
}
@media(max-width:600px){
  .v4-app-brand{gap:4px;}
  .v4-brand-icon{font-size:21px;width:22px;}
  .v4-app-brand b{font-size:13px !important;}
  .v4-app-brand small{display:none !important;}
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2){
    display:none !important;flex:0 0 0 !important;width:0 !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(9){
    max-width:76px !important;
  }
  body:has(.st-key-v4_command_home) .stMainBlockContainer{
    padding-left:6px !important;padding-right:6px !important;
  }
  .st-key-crm_header{margin-left:-6px !important;margin-right:-6px !important;}
}

/* V4 FIDELITY PASS 2026-11-03 — CSS only; no business/data changes.
   Scope every correction to the command center to protect other ERP tabs. */
@media (min-width:1191px) {
  body:has(.st-key-v4_command_home) .st-key-v4_kpi_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    min-width:0 !important;
  }
  body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button {
    overflow:hidden !important;
  }
  body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p {
    overflow-wrap:anywhere !important;
    white-space:normal !important;
  }
}
/* Keep source details and action labels readable on narrow screens.
   Horizontal scrolling is confined to data grids, never the whole page. */
@media (max-width:1190px) {
  body:has(.st-key-v4_command_home) .st-key-crm_header {
    max-width:100% !important;
  }
  body:has(.st-key-v4_command_home) .st-key-crm_header [data-testid="stHorizontalBlock"] {
    min-width:0 !important;
  }
  body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p,
  body:has(.st-key-v4_command_home) [class*="st-key-v4_quick_tile_"] button p {
    white-space:normal !important;
    overflow-wrap:anywhere !important;
  }
}
@media (max-width:600px) {
  body:has(.st-key-v4_command_home) .v4-welcome {
    flex-wrap:wrap !important;
    align-items:flex-start !important;
  }
  body:has(.st-key-v4_command_home) .v4-welcome h1 {
    line-height:1.15 !important;
  }
  body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button {
    min-width:0 !important;
    height:auto !important;
    min-height:92px !important;
  }
}
/* Keyboard and touch accessibility for clickable drilldowns. */
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button:focus-visible,
body:has(.st-key-v4_command_home) [class*="st-key-v4_flow_step_"] button:focus-visible,
body:has(.st-key-v4_command_home) [class*="st-key-v4_quick_tile_"] button:focus-visible {
  outline:2px solid var(--sti-cyan) !important;
  outline-offset:2px !important;
}


/* CONCEPT V4 HOME-ONLY PALETTE - 20261103.
   Do not set :root or unscoped .stApp/.sidebar colors: other pages must
   inherit the original streamlit_glass_theme.py design untouched. */
body:has(.st-key-v4_command_home) {
 --v4-concept-bg:#031327;--v4-concept-secondary:#041D38;
 --v4-concept-sidebar:#03162C;--v4-concept-header:#04182F;
 --v4-concept-card:#052746;--v4-concept-card-hi:#07365A;
 --v4-concept-overlay:#0B4565;--v4-concept-border:#12618D;
 --v4-concept-cyan:#00D9FF;--v4-concept-blue:#009DFF;
 --v4-concept-deep:#0068DF;--v4-concept-green:#00F598;
 --v4-concept-emerald:#00D77B;--v4-concept-purple:#B65CFF;
 --v4-concept-pink:#FF65D6;--v4-concept-amber:#FFC928;
 --v4-concept-red:#FF496E;--v4-concept-text:#F2F8FF;
 --v4-concept-muted:#A6BED3;
 --v4-magenta:#FF65D6;--v4-violet:#B65CFF;
 --v4-aqua:#00D9FF;--v4-green:#00F598;
 --v4-yellow:#FFC928;--v4-crimson:#FF496E;
 --sti-ink:#F2F8FF;--sti-sub:#A6BED3;
 --sti-cyan:#00D9FF;--sti-electric:#009DFF;
 --sti-royal:#0068DF;--sti-ok:#00F598;
 --sti-warn:#FFC928;--sti-bad:#FF496E;
 --sti-navy:#041D38;--sti-midnight:#031327;
 --sti-glass:linear-gradient(145deg,#07365A,#052746 68%,#041D38);
 --sti-border:1px solid #12618D;
 --sti-shadow:inset 0 1px 0 rgba(155,229,255,.16),0 12px 24px rgba(0,6,22,.34);
}
body:has(.st-key-v4_command_home) .stApp{
 background:#031327 !important;
 background-image:none !important;
 background-attachment:initial !important;
}
body:has(.st-key-v4_command_home) [data-testid="stAppViewContainer"],
body:has(.st-key-v4_command_home) [data-testid="stMain"]{background:transparent !important;}
body:has(.st-key-v4_command_home) [data-testid="stSidebar"]{
 background:#03162C !important;background-image:none !important;
 border-right:1px solid #12618D !important;
 box-shadow:none !important;
}
body:has(.st-key-v4_command_home) [data-testid="stSidebar"][aria-expanded="true"]{
 min-width:216px !important;max-width:216px !important;
}
body:has(.st-key-v4_command_home) .st-key-crm_header{
 min-height:56px !important;
 background:#04182F !important;background-image:none !important;
 border:0 !important;border-bottom:1px solid #12618D !important;
 border-radius:0 !important;
 box-shadow:none !important;
}
body:has(.st-key-v4_command_home) .st-key-crm_header .stButton button[kind="primary"],
body:has(.st-key-v4_command_home) .st-key-crm_header [data-testid="stBaseButton-primary"]{
 background:linear-gradient(145deg,#009DFF,#0068DF) !important;
 border:1px solid #00D9FF !important;
 box-shadow:0 0 12px rgba(0,217,255,.34) !important;
}
body:has(.st-key-v4_command_home) .v4-app-brand b{color:#F2F8FF !important;font-size:20px !important;}
body:has(.st-key-v4_command_home) .v4-brand-icon{color:#00D9FF !important;}
body:has(.st-key-v4_command_home) .v4-welcome h1{font-size:clamp(24px,1.7vw,28px) !important;color:#F2F8FF !important;}
body:has(.st-key-v4_command_home) .v4-muted,body:has(.st-key-v4_command_home) .v4-date{color:#A6BED3 !important;}
/* Concept glass blue, without legacy glass overlays on the home panels. */
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow,
body:has(.st-key-v4_command_home) .st-key-v4_my_today,
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share,
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_recent,
body:has(.st-key-v4_command_home) .st-key-v4_risk,
body:has(.st-key-v4_command_home) .st-key-v4_selected_alert,
body:has(.st-key-v4_command_home) .st-key-v4_dossier,
body:has(.st-key-v4_command_home) .st-key-v4_drilldown,
body:has(.st-key-v4_command_home) .st-key-v4_status,
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts {
 background:linear-gradient(135deg,#07365A 0%,#052746 46%,#041D38 100%) !important;
 border:1px solid #12618D !important;
 border-radius:15px !important;
 box-shadow:inset 0 1px 0 rgba(184,238,255,.16),
 0 12px 24px rgba(0,5,25,.32) !important;
 backdrop-filter:none !important;-webkit-backdrop-filter:none !important;
}
/* Bright concept KPI colors, genuinely colored fills, not gray-blue
   legacy glass. Buttons are real operational drilldowns. */
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_0{--v4-accent:#00D9FF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_1{--v4-accent:#FF65D6 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_2{--v4-accent:#00F598 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_3{--v4-accent:#009DFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_4{--v4-accent:#B65CFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_5{--v4-accent:#00D9FF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_6{--v4-accent:#FF496E !important;}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
 background:linear-gradient(145deg,
 color-mix(in srgb,var(--v4-accent) 50%,#07365A),
 color-mix(in srgb,var(--v4-accent) 16%,#052746) 58%,#041D38) !important;
 border:1px solid var(--v4-accent) !important;
 box-shadow:inset 0 1px rgba(239,253,255,.28),inset 0 -2px var(--v4-accent),
 0 0 18px color-mix(in srgb,var(--v4-accent) 37%,transparent) !important;
 backdrop-filter:none !important;-webkit-backdrop-filter:none !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button:hover{
 transform:translateY(-3px) !important;
 box-shadow:0 0 25px color-mix(in srgb,var(--v4-accent) 60%,transparent),
 0 13px 26px rgba(0,5,25,.48) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_0{--v4-accent:#00D9FF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_1{--v4-accent:#B65CFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_2{--v4-accent:#FF65D6 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_3{--v4-accent:#009DFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_4{--v4-accent:#00F598 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_flow_step_5{--v4-accent:#00D77B !important;}
body:has(.st-key-v4_command_home) [class*="st-key-v4_flow_step_"] button{
 background:linear-gradient(135deg,
 color-mix(in srgb,var(--v4-accent) 57%,#052746),#041D38) !important;
 border:1px solid var(--v4-accent) !important;
 box-shadow:0 0 14px color-mix(in srgb,var(--v4-accent) 40%,transparent) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_0{--v4-accent:#00D77B !important;}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_1{--v4-accent:#B65CFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_2{--v4-accent:#009DFF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_3{--v4-accent:#FFC928 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_4{--v4-accent:#FF65D6 !important;}
body:has(.st-key-v4_command_home) .st-key-v4_quick_tile_5{--v4-accent:#0068DF !important;}
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts [class*="st-key-v4_quick_tile_"] button{
 background:linear-gradient(135deg,
 color-mix(in srgb,var(--v4-accent) 78%,#07365A),
 color-mix(in srgb,var(--v4-accent) 34%,#041D38)) !important;
 border:1px solid var(--v4-accent) !important;
 box-shadow:0 0 18px color-mix(in srgb,var(--v4-accent) 44%,transparent) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_tracking .v4-donut{
 filter:drop-shadow(0 0 8px rgba(0,217,255,.32)) saturate(1.2);
}
body:has(.st-key-v4_command_home) .st-key-v4_risk button{
 background:linear-gradient(90deg,rgba(255,73,110,.23),#052746) !important;
 border-left:3px solid #FF496E !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_customer_share button{
 background:linear-gradient(90deg,#0068DF,#07365A) !important;
}
/* Restore non-home original theme variables: everything above is guarded by
   :has(.st-key-v4_command_home) and no business widgets are reimplemented. */
@media(max-width:900px){
 body:has(.st-key-v4_command_home) [data-testid="stSidebar"][aria-expanded="true"]{
  min-width:min(216px,85vw) !important;max-width:min(216px,85vw) !important;
 }
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button:hover{
  transform:none !important;
 }
}
@media(prefers-reduced-motion:reduce){
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button:hover{
  transform:none !important;
 }
}


/* PREMIUM 3D GLASS HOME 2026-11-03 */
/* The reference is visual direction, never a screenshot background. Only the
   Home page gets the premium glass scene. All other tabs retain 3D Vercel CSS. */
body:has(.st-key-v4_command_home) {
 --premium-glass:linear-gradient(128deg,rgba(183,221,242,.23),rgba(65,117,148,.19) 29%,rgba(14,49,76,.64) 80%);
 --premium-rim:1px solid rgba(194,231,248,.48);
 --premium-shadow:inset 0 1px 0 rgba(247,252,255,.48),
                   inset 0 -1px 0 rgba(29,83,132,.35),
                   0 14px 29px rgba(1,10,26,.35);
 --premium-txt:#F6FAFF;--premium-muted:#BED4E3;
}
body:has(.st-key-v4_command_home) .stApp {
 background:
  radial-gradient(ellipse 600px 560px at 98% 0%,rgba(255,208,141,.34),transparent 72%),
  radial-gradient(ellipse 930px 630px at 65% -16%,rgba(198,213,220,.27),transparent 74%),
  radial-gradient(ellipse 850px 530px at 8% -5%,rgba(74,147,213,.28),transparent 73%),
  linear-gradient(110deg,#0B1B2C 0%,#1B364B 39%,#365163 65%,#726958 100%) !important;
 background-attachment:fixed !important;
}
body:has(.st-key-v4_command_home) .st-key-crm_header {
 background:linear-gradient(105deg,rgba(13,33,52,.85),rgba(36,65,84,.57)) !important;
 border:1px solid rgba(206,236,250,.34) !important;
 border-radius:17px !important;
 min-height:56px !important;
 box-shadow:var(--premium-shadow) !important;
 backdrop-filter:blur(17px) saturate(130%) !important;
 -webkit-backdrop-filter:blur(17px) saturate(130%) !important;
}
body:has(.st-key-v4_command_home) [data-testid="stSidebar"] {
 background:linear-gradient(180deg,rgba(9,25,43,.98),rgba(16,34,52,.98)) !important;
 border-right:1px solid rgba(167,217,255,.25) !important;
 box-shadow:8px 0 20px rgba(0,10,26,.38) !important;
}
body:has(.st-key-v4_command_home) .v4-welcome h1 {
 font-size:clamp(27px,2.1vw,37px) !important;
 font-weight:800 !important;letter-spacing:-.6px !important;
 color:#FFFFFF !important;-webkit-text-fill-color:#FFFFFF !important;
 text-shadow:0 3px 9px rgba(0,12,30,.65) !important;
}
body:has(.st-key-v4_command_home) .v4-eyebrow {
 letter-spacing:2px !important;
 color:#B7E5FF !important;
}
body:has(.st-key-v4_command_home) .v4-muted,body:has(.st-key-v4_command_home) .v4-date {color:#E0EBF2 !important;text-shadow:0 1px 6px rgba(0,12,30,.6);}
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow,
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share,
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_status,
body:has(.st-key-v4_command_home) .st-key-v4_recent,
body:has(.st-key-v4_command_home) .st-key-v4_risk,
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts,
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders,
body:has(.st-key-v4_command_home) .st-key-v4_selected_alert,
body:has(.st-key-v4_command_home) .st-key-v4_dossier,
body:has(.st-key-v4_command_home) .st-key-v4_drilldown {
 background:var(--premium-glass) !important;
 border:var(--premium-rim) !important;
 border-radius:17px !important;
 box-shadow:var(--premium-shadow) !important;
 backdrop-filter:blur(15px) saturate(125%) !important;
 -webkit-backdrop-filter:blur(15px) saturate(125%) !important;
 padding:13px 14px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_command_home h3 {
 color:#F6FAFF !important;
 -webkit-text-fill-color:#F6FAFF !important;
 text-shadow:0 2px 8px rgba(0,14,30,.45) !important;
 font-size:15px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
 background:linear-gradient(146deg,rgba(205,235,250,.27),rgba(70,122,158,.22) 33%,rgba(9,41,70,.66) 88%) !important;
 border:1px solid color-mix(in srgb,var(--v4-accent) 55%,rgba(235,248,255,.65)) !important;
 border-radius:17px !important;
 box-shadow:inset 0 1px 0 rgba(250,253,255,.55),inset 0 -2px color-mix(in srgb,var(--v4-accent) 65%,transparent),
 0 10px 23px rgba(1,12,29,.44),0 0 13px color-mix(in srgb,var(--v4-accent) 29%,transparent) !important;
 backdrop-filter:blur(13px) saturate(145%) !important;
 -webkit-backdrop-filter:blur(13px) saturate(145%) !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button:hover {
 transform:translateY(-3px) !important;
 box-shadow:inset 0 1px 0 rgba(252,255,255,.72),0 17px 33px rgba(1,11,24,.51),
 0 0 24px color-mix(in srgb,var(--v4-accent) 40%,transparent) !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p {
 color:#F6FAFF !important;
 text-shadow:0 1px 4px rgba(0,9,26,.6) !important;
}
/* Three-dimensional data glyphs are decorative: all values remain readable. */
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_0 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_1 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_2 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_3 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_4 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_5 button::after,
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_6 button::after {
 position:absolute;right:9px;bottom:9px;pointer-events:none;
 font-size:26px;line-height:1;
 filter:drop-shadow(0 4px 5px rgba(0,13,40,.5)) drop-shadow(0 0 8px rgba(125,212,255,.4));
 opacity:.9;
}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_0 button::after{content:"📈";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_1 button::after{content:"🪙";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_2 button::after{content:"📊";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_3 button::after{content:"📅";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_4 button::after{content:"📦";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_5 button::after{content:"💵";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_6 button::after{content:"⚠";}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_0 button{--v4-accent:#38BFFF;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_1 button{--v4-accent:#FFCC68;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_2 button{--v4-accent:#36E6A4;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_3 button{--v4-accent:#70C9FF;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_4 button{--v4-accent:#F2B26D;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_5 button{--v4-accent:#9EE68B;}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_6 button{--v4-accent:#FF6F81;}
/* Issue must be immediately visible and more prominent than generic data. */
body:has(.st-key-v4_command_home) .st-key-v4_priority {
 border-color:rgba(255,196,126,.63) !important;
 box-shadow:inset 0 1px rgba(251,253,255,.45),0 0 19px rgba(255,170,85,.12),
 0 15px 27px rgba(2,9,24,.37) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority h3{color:#FFFFFF !important;}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kanban_"] {
 background:rgba(8,30,51,.39) !important;
 border-radius:12px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_workflow [class*="st-key-v4_flow_step_"] button{
 background:linear-gradient(150deg,
 color-mix(in srgb,var(--v4-accent) 37%,rgba(42,84,111,.66)),
 rgba(6,30,52,.75)) !important;
 border:1px solid color-mix(in srgb,var(--v4-accent) 58%,rgba(236,250,255,.34)) !important;
 box-shadow:inset 0 1px rgba(255,255,255,.26),0 8px 17px rgba(0,9,27,.34) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts [class*="st-key-v4_quick_tile_"] button{
 background:linear-gradient(152deg,
 color-mix(in srgb,var(--v4-accent) 47%,rgba(70,132,166,.48)),
 rgba(10,40,64,.8)) !important;
 border:1px solid color-mix(in srgb,var(--v4-accent) 56%,white) !important;
 box-shadow:inset 0 1px rgba(255,255,255,.37),0 8px 16px rgba(0,11,32,.35) !important;
}
/* Recent real orders use compact rows; never obscure details with ornaments. */
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"]{
 background:rgba(5,26,45,.46) !important;
 border-bottom:1px solid rgba(213,234,246,.22) !important;
 border-radius:7px !important;
 padding:3px 9px !important;
 margin-bottom:2px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] p{
 font-size:12px !important;color:#F6FAFF !important;
 overflow-wrap:anywhere !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] button{
 min-height:30px !important;padding:3px 7px !important;
}
@media(max-width:1000px){
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_workflow,
 body:has(.st-key-v4_command_home) .st-key-v4_recent_orders{backdrop-filter:none !important;-webkit-backdrop-filter:none !important;}
}
@media(max-width:600px){
 body:has(.st-key-v4_command_home) .v4-welcome h1{font-size:23px !important;}
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{font-size:18px !important;opacity:.45 !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] p{font-size:11px !important;}
}


/* PREMIUM HOME LAYOUT REBUILD 2026-11-03 */
/* Scope strictly to Home. This is a real layout rebuild, not the old neon V4
   dashboard with a different background. No image of a dashboard is used. */
body:has(.st-key-v4_command_home) .stMainBlockContainer {
 padding-top:12px !important;
 padding-left:18px !important;
 padding-right:18px !important;
}
body:has(.st-key-v4_command_home) .v4-welcome{
 min-height:103px !important;
 padding:19px 23px 14px !important;
 margin-bottom:12px !important;
 border-radius:18px !important;
 background:linear-gradient(94deg,rgba(9,35,57,.34),rgba(221,191,146,.13) 80%,rgba(255,224,174,.08)) !important;
 border:1px solid rgba(231,245,255,.20) !important;
 box-shadow:inset 0 1px rgba(255,255,255,.20),0 15px 35px rgba(0,13,31,.20) !important;
}
body:has(.st-key-v4_command_home) .v4-welcome h1{
 font-size:clamp(27px,2.35vw,40px) !important;
 line-height:1.17 !important;
 margin:5px 0 7px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_row [data-testid="stHorizontalBlock"]{
 gap:11px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
 min-height:162px !important;height:162px !important;
 justify-content:flex-start !important;
 padding:18px 15px 46px !important;
 border-radius:19px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p{
 font-size:clamp(12px,1.05vw,16px) !important;
 line-height:1.7 !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button strong{
 font-size:clamp(22px,1.7vw,32px) !important;
 line-height:1.4 !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{
 font-size:34px !important;
 right:15px !important;
 bottom:14px !important;
}
/* Reference chart first, then order status and customer ranking. */
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend{
 min-height:300px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
 min-height:300px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend [data-testid="stVegaLiteChart"]{
 min-height:155px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow {
 min-height:245px !important;
}
/* Search is real Streamlit input; keep enough contrast on the bright glass. */
body:has(.st-key-v4_command_home) .st-key-v4_command_home [data-testid="stTextInput"] input {
 min-height:42px !important;
 border:1px solid rgba(203,238,255,.52) !important;
 border-radius:16px !important;
 background:rgba(9,27,44,.74) !important;
 color:#FFFFFF !important;
 box-shadow:inset 0 1px rgba(255,255,255,.15),0 5px 16px rgba(0,8,25,.19) !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_search_results{
 background:linear-gradient(145deg,rgba(18,49,73,.96),rgba(12,37,57,.94)) !important;
 border:1px solid rgba(183,227,249,.54) !important;
 border-radius:14px !important;
 padding:10px 14px !important;
}
@media(max-width:1100px){
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
   min-height:133px !important;height:auto !important;padding:10px 10px 37px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_workflow,
 body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
 body:has(.st-key-v4_command_home) .st-key-v4_tracking,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
  min-height:0 !important;
 }
}
@media(max-width:650px){
 body:has(.st-key-v4_command_home) .v4-welcome{
  padding:12px !important;min-height:0 !important;
 }
 body:has(.st-key-v4_command_home) .v4-welcome h1{font-size:22px !important;}
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{
  font-size:18px !important;opacity:.32 !important;
 }
}


/* APPROVED PREMIUM REAL 3D ICON ASSETS 20261103 */
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{position:relative !important;overflow:hidden !important}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{
 content:"" !important;display:block !important;
 position:absolute !important;right:7px !important;bottom:8px !important;
 width:59px !important;height:59px !important;
 background-repeat:no-repeat !important;
 background-position:center center !important;
 background-size:contain !important;pointer-events:none !important;
 filter:drop-shadow(0px 7px 5px rgba(0,12,30,.5)) !important;opacity:.89 !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_0 button::after{background-image:url('/app/static/3d/chart.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_1 button::after{background-image:url('/app/static/3d/coin.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_2 button::after{background-image:url('/app/static/3d/receipt.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_3 button::after{background-image:url('/app/static/3d/card.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_4 button::after{background-image:url('/app/static/3d/package.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_card_5 button::after{background-image:url('/app/static/3d/banknote.png') !important}
body:has(.st-key-v4_command_home) .st-key-v4_priority h3::before{
 content:"";width:27px;height:27px;display:inline-block;vertical-align:middle;
 margin-right:7px;background:url('/app/static/3d/bug.png') center/contain no-repeat;
 filter:drop-shadow(0 2px 6px rgba(255,93,111,.4));
}
body:has(.st-key-v4_command_home) .st-key-v4_workflow h3::before{
 content:"";width:25px;height:25px;display:inline-block;vertical-align:middle;
 margin-right:7px;background:url('/app/static/3d/cart.png') center/contain no-repeat;
}
body:has(.st-key-v4_command_home) .st-key-v4_tracking h3::before{
 content:"";width:25px;height:25px;display:inline-block;vertical-align:middle;
 margin-right:7px;background:url('/app/static/3d/truck.png') center/contain no-repeat;
}
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend h3::before{
 content:"";width:25px;height:25px;display:inline-block;vertical-align:middle;
 margin-right:7px;background:url('/app/static/3d/chart_up.png') center/contain no-repeat;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders h3::before{
 content:"";width:25px;height:25px;display:inline-block;vertical-align:middle;
 margin-right:7px;background:url('/app/static/3d/memo.png') center/contain no-repeat;
}
@media(max-width:700px){
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{
  width:34px !important;height:34px !important;opacity:.38 !important;
 }
}

/* ONE SCREEN DESKTOP DENSITY 20261103 */
/* Compact exactly the homepage, not every ERP tab. No hiding content via overflow. */
@media(min-width:1200px) and (min-height:780px){
 body:has(.st-key-v4_command_home) .stMainBlockContainer{padding-top:5px !important;padding-bottom:8px !important;}
 body:has(.st-key-v4_command_home) .v4-welcome{min-height:60px !important;padding:9px 16px !important;margin-bottom:5px !important;}
 body:has(.st-key-v4_command_home) .v4-welcome h1{font-size:24px !important;margin:0 0 3px !important;}
 body:has(.st-key-v4_command_home) .v4-muted{font-size:11px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_kpi_row [data-testid="stHorizontalBlock"]{gap:7px !important;}
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
   min-height:105px !important;height:105px !important;padding:7px 10px 28px !important;
   border-radius:14px !important;
 }
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p{font-size:11px !important;line-height:1.35 !important;}
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button strong{font-size:19px !important;line-height:1.2 !important;}
 body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{width:32px !important;height:32px !important;right:5px !important;bottom:5px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_workflow{min-height:155px !important;padding:8px 10px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
 body:has(.st-key-v4_command_home) .st-key-v4_tracking,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share{min-height:190px !important;padding:8px 10px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_recent_orders,
 body:has(.st-key-v4_command_home) .st-key-v4_shortcuts{min-height:130px !important;padding:8px 10px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_command_home h3{font-size:13px !important;margin:1px 0 4px !important;}
 body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stButton"] button{
    font-size:10px !important;min-height:31px !important;padding:3px 6px !important;white-space:normal !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_workflow [data-testid="stButton"] button{
    font-size:10px !important;min-height:32px !important;padding:3px 4px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_tracking [data-testid="stButton"] button,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share [data-testid="stButton"] button{
    min-height:28px !important;font-size:11px !important;padding:3px 6px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_shortcuts [data-testid="stButton"] button{
    font-size:10px !important;min-height:34px !important;padding:4px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] button{
    min-height:24px !important;padding:2px 5px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] p{font-size:11px !important;margin:0 !important;}
}
/* Smaller screens scroll naturally; never shrink text below usable sizes. */

/* ================== THEME-R1 / OVERVIEW-ONLY 2026-11-03 ==================
   One-screen desktop overview following approved 3D Glass palette.
   No global widget/theme overrides; every selector is scoped to home. */
body:has(.st-key-v4_command_home) .stMainBlockContainer {
  padding:7px 13px 20px !important;
  max-width:100% !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_command_home [data-testid="stVerticalBlock"]{
  gap:.32rem !important;
}
body:has(.st-key-v4_command_home) .v4-welcome{
  min-height:62px !important; padding:9px 16px !important;
  margin:0 0 4px !important; border-radius:15px !important;
}
body:has(.st-key-v4_command_home) .v4-welcome h1{
  font-size:clamp(20px,1.75vw,29px) !important;
  margin:2px 0 3px !important; line-height:1.15 !important;
}
body:has(.st-key-v4_command_home) .v4-welcome .v4-muted{font-size:11px !important}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar{
  position:relative !important; overflow:visible !important;
  padding:0 !important; margin:0 0 2px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stHorizontalBlock"]{
  align-items:center !important; gap:7px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stPopover"] button{
  min-height:30px !important; max-height:34px !important;
  border:1px solid rgba(189,235,255,.30) !important;
  border-radius:12px !important;
  background:linear-gradient(130deg,rgba(30,68,102,.74),rgba(13,30,50,.88)) !important;
  box-shadow:inset 0 1px rgba(255,255,255,.22),0 4px 12px rgba(0,10,30,.19) !important;
  padding:4px 10px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stPopover"] button p{
  font-size:11px !important;color:var(--sti-ink) !important;
  overflow:hidden !important;text-overflow:ellipsis !important;white-space:nowrap !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_kpi_row [data-testid="stHorizontalBlock"]{
  gap:7px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button{
  min-height:110px !important; height:110px !important;
  padding:9px 10px 30px !important; border-radius:16px !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button p{
  font-size:11px !important;line-height:1.32 !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button strong{
  font-size:clamp(18px,1.40vw,25px) !important;line-height:1.14 !important;
}
body:has(.st-key-v4_command_home) [class*="st-key-v4_kpi_card_"] button::after{
  width:37px !important;height:37px !important;right:7px !important;bottom:6px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow{
  min-height:174px !important;padding:8px 10px !important;margin-bottom:3px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stButton"] button{
  min-height:36px !important;padding:4px 6px !important;font-size:10.5px !important;
  white-space:normal !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_workflow [class*="st-key-v4_flow_step_"] button{
  min-height:48px !important;height:auto !important;
  padding:5px 3px !important;font-size:10px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
  min-height:202px !important;padding:9px 11px !important;margin-bottom:3px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders,
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts{
  min-height:114px !important;padding:9px 11px !important;margin-bottom:3px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_command_home h3{
  font-size:13px !important;line-height:1.15 !important;margin:0 0 4px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders [class*="st-key-v4_recent_po_row_"] button{
  min-height:26px !important;padding:2px 5px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts [class*="st-key-v4_quick_tile_"] button{
  min-height:32px !important;padding:3px 4px !important;
  font-size:10.5px !important;
}
/* Keep the home readable on smaller displays; scrolling is safer than clipping actions. */
@media(max-width:1199px){
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_workflow,
 body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
 body:has(.st-key-v4_command_home) .st-key-v4_tracking,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
  min-height:0 !important;
 }
}
@media(max-width:690px){
 body:has(.st-key-v4_command_home) .stMainBlockContainer{
  padding:6px 7px 35px !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stHorizontalBlock"]{
  flex-wrap:wrap !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stColumn"]{
  min-width:47% !important;flex:1 1 47% !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stPopover"] button{
  min-height:38px !important;max-height:none !important;
 }
}


/* R1 / HARMONIZED OVERVIEW: small section marker, no greeting box in content. */
body:has(.st-key-v4_command_home) .stMainBlockContainer {
  padding-top:1px !important;
  /* Reserve space for the fixed Smart Workspace taskbar; never hide the last PO. */
  padding-bottom:62px !important;
}
body:has(.st-key-v4_command_home) .v4-overview-heading{
  display:flex;align-items:center;justify-content:space-between;
  gap:8px;min-height:22px;margin:0 0 2px;padding:0 3px;
  background:none !important;border:0 !important;box-shadow:none !important;
  color:var(--sti-ink);
}
body:has(.st-key-v4_command_home) .v4-overview-heading strong{
  font-size:11px;font-weight:800;letter-spacing:.7px;
  color:var(--sti-ice);
}
body:has(.st-key-v4_command_home) .v4-overview-heading span{
  font-size:10px;color:var(--sti-sub);white-space:nowrap;
}
body:has(.st-key-v4_command_home) .st-key-v4_command_home [data-testid="stVerticalBlock"]{
  gap:.27rem !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
  min-height:192px !important;margin-bottom:2px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow{
  min-height:178px !important;margin-bottom:2px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_workflow [class*="st-key-v4_flow_step_"] button{
  min-height:38px !important;height:auto !important;max-height:none !important;
  padding:4px 5px !important;line-height:1.1 !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_workflow [data-testid="stHorizontalBlock"]{
  gap:5px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders,
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts{
  min-height:102px !important;margin-bottom:1px !important;
}
/* Dense presentation must never clip a job or turn a record into a picture. */
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_workflow,
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_tracking,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share,
body:has(.st-key-v4_command_home) .st-key-v4_recent_orders,
body:has(.st-key-v4_command_home) .st-key-v4_shortcuts{
  height:auto !important;max-height:none !important;overflow:visible !important;
}
@media(max-width:1199px){
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_workflow,
 body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
 body:has(.st-key-v4_command_home) .st-key-v4_tracking,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share{
  min-height:0 !important;
 }
}


/* R2 ACTION-FIRST HOME: density restricted to overview, no clipping. */
body:has(.st-key-v4_command_home) .st-key-v4_priority,
body:has(.st-key-v4_command_home) .st-key-v4_tracking {
  min-height:188px !important; height:auto !important; padding:8px 10px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share {
  min-height:176px !important; height:auto !important; padding:8px 10px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"] button {
  min-height:37px !important; height:auto !important; white-space:normal !important;
  text-wrap:wrap !important; font-size:10.5px !important;
  line-height:1.14 !important; padding:4px 6px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_tracking .v4-donut {
  width:76px !important; height:76px !important; margin:2px auto 5px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_tracking [data-testid="stButton"] button,
body:has(.st-key-v4_command_home) .st-key-v4_customer_share [data-testid="stButton"] button {
  min-height:27px !important; height:auto !important; padding:3px 8px !important;
  font-size:11px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stHorizontalBlock"] {
  gap:6px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stPopover"] button {
  min-height:29px !important;
}
@media(max-width:1199px){
 body:has(.st-key-v4_command_home) .st-key-v4_priority,
 body:has(.st-key-v4_command_home) .st-key-v4_tracking,
 body:has(.st-key-v4_command_home) .st-key-v4_fin_trend,
 body:has(.st-key-v4_command_home) .st-key-v4_customer_share { min-height:0 !important; }
}
@media(max-width:690px){
 body:has(.st-key-v4_command_home) .st-key-v4_r1_toolbar [data-testid="stColumn"] {
   min-width:46% !important; flex:1 1 46% !important;
 }
}


/* R1 / EQUAL PRIORITY CARDS + CONTENT-SAFE FOLDS 2026-11-03.
   Extend content naturally; only the currently opened section occupies space. */
body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stHorizontalBlock"]:has([class*="st-key-v4_kanban_"]){
  align-items:stretch !important;height:auto !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stColumn"]:has([class*="st-key-v4_kanban_"]){
  min-width:0 !important;display:flex !important;flex-direction:column !important;
  align-self:stretch !important;height:auto !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stColumn"]:has([class*="st-key-v4_kanban_"]) > [data-testid="stVerticalBlock"]{
  flex:1 1 auto !important;height:100% !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"]{
  box-sizing:border-box !important;
  display:flex !important;flex-direction:column !important;
  min-height:192px !important;width:100% !important;
  height:100% !important;max-height:none !important;
  overflow:visible !important;padding:7px 8px !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority .v4-kanban-title{
  min-height:31px !important;flex-shrink:0 !important;
  padding:5px 3px 9px !important;margin:0 0 9px !important;
  line-height:1.35 !important;white-space:normal !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"] [data-testid="stButton"]{
  min-width:0 !important;width:100% !important;height:auto !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"] button{
  width:100% !important;height:auto !important;max-height:none !important;
  min-height:48px !important;overflow:visible !important;
  white-space:normal !important;padding:7px 9px !important;
  align-items:flex-start !important;text-align:left !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"] button p{
  white-space:pre-wrap !important;overflow:visible !important;
  text-overflow:clip !important;overflow-wrap:anywhere !important;
  line-height:1.38 !important;margin:0 !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"] [data-testid="stCaptionContainer"]{
  padding:8px 4px !important;min-height:37px !important;align-self:stretch !important;
}
body:has(.st-key-v4_command_home) .st-key-v4_priority{
  min-height:0 !important;height:auto !important;
  max-height:none !important;overflow:visible !important;
}
[class*="st-key-erp_section_btn_"] button{
  width:100% !important;min-height:39px !important;height:auto !important;
  max-height:none !important;display:flex !important;
  justify-content:flex-start !important;text-align:left !important;
  white-space:normal !important;
  background:color-mix(in srgb,var(--sti-navy) 86%,var(--sti-royal)) !important;
  border:1px solid color-mix(in srgb,var(--sti-cyan) 32%,transparent) !important;
  border-radius:12px !important;
  box-shadow:inset 0 1px 0 color-mix(in srgb,var(--sti-ice) 18%,transparent) !important;
}
[class*="st-key-erp_section_btn_"] button p{
  font-size:12.5px !important;font-weight:650 !important;
  white-space:pre-wrap !important;overflow-wrap:anywhere !important;
}
.stMainBlockContainer{scroll-padding-bottom:112px !important;}
@media(max-width:700px){
 body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stHorizontalBlock"]:has([class*="st-key-v4_kanban_"]){
  flex-wrap:wrap !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_priority [data-testid="stColumn"]:has([class*="st-key-v4_kanban_"]){
  flex:1 1 100% !important;min-width:100% !important;
 }
 body:has(.st-key-v4_command_home) .st-key-v4_priority [class*="st-key-v4_kanban_"]{
  min-height:0 !important;height:auto !important;
 }
}
@media(max-width:1190px){
 .st-key-crm_header [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(8)) > [data-testid="stColumn"]:nth-child(n+3):nth-child(-n+7){
  display:none !important;
 }
 .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+8){
  display:flex !important;
 }
}

/* Header 4 cột (thương hiệu · tìm · chuông · tài khoản, 14/11): màn hẹp/zoom 100% vẫn hiện chuông + tài khoản, ô tìm co giãn. */
@media(max-width:1190px){
 .st-key-crm_header [data-testid="stHorizontalBlock"]:not(:has(> [data-testid="stColumn"]:nth-child(8))) > [data-testid="stColumn"]:nth-child(2):nth-child(2){
  flex:1 1 160px !important;width:auto !important;min-width:0 !important;
 }
 .st-key-crm_header [data-testid="stHorizontalBlock"]:not(:has(> [data-testid="stColumn"]:nth-child(8))) > [data-testid="stColumn"]:nth-child(n+3){
  display:flex !important;flex:0 0 auto !important;width:auto !important;
 }
 .st-key-crm_header [data-testid="stHorizontalBlock"]:not(:has(> [data-testid="stColumn"]:nth-child(8))) > [data-testid="stColumn"]:nth-child(1){
  flex:0 1 auto !important;
 }
}
/* 14/11 Trung tâm công việc: 1 danh sách việc gấp, mỗi việc 1 dòng, trái->phải */
.st-key-v4_urgent_list button{min-height:38px !important;height:auto !important;justify-content:flex-start !important;text-align:left !important;
  border-left:3px solid var(--sti-cyan) !important;padding:6px 10px !important;}
.st-key-v4_urgent_list button div,.st-key-v4_urgent_list button span{justify-content:flex-start !important;text-align:left !important;width:100%;}
.st-key-v4_urgent_list button p{font-size:13px !important;line-height:1.35 !important;white-space:normal !important;text-align:left !important;overflow-wrap:anywhere !important;}
</style>
""".strip()


# Reference glass material override. Colors only; original layout and typography stay unchanged.
V4_STYLE += r"""
<style id="apl-reference-glass-20261117">
/* Color/material override only. All geometry, typography and widgets belong to the backup CSS. */
:root:root {
 --sti-glass:linear-gradient(128deg,rgba(48,110,154,.60),rgba(8,31,52,.84) 48%,rgba(31,81,117,.60));
 --sti-border:1px solid rgba(218,240,255,.48);
 --sti-shadow:inset 0 1px 1px rgba(255,255,255,.45),0 9px 22px rgba(0,10,22,.25);
 --crm-glass:rgba(20,61,94,.78);--crm-glass2:rgba(24,76,116,.76);
 --crm-edge:rgba(187,231,255,.52);--crm-hi:rgba(255,255,255,.40);
}
html body .stApp.stApp {
 background:linear-gradient(90deg,rgba(12,32,48,.14),rgba(12,32,48,.06) 55%,rgba(55,38,14,.02)),url('./app/static/ui/office-sunlit-v2.png') right center/cover no-repeat fixed !important;
}
html body .stApp.stApp [data-testid="stSidebar"] {
 background:linear-gradient(145deg,rgba(30,125,199,.82),rgba(13,67,119,.90) 55%,rgba(32,134,186,.80)) !important;
 border-color:rgba(159,228,255,.76) !important;
 box-shadow:inset -1px 0 0 rgba(225,249,255,.35),8px 0 26px rgba(9,58,108,.22) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"] {
 background:linear-gradient(120deg,rgba(66,167,239,.50),rgba(13,80,145,.80)) !important;
 border-color:rgba(139,219,255,.54) !important;
 box-shadow:inset 0 1px 0 rgba(217,247,255,.40),0 3px 8px rgba(5,46,91,.20) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button p {
 color:#F2FAFF !important;text-shadow:none !important;
}
html body .stApp.stApp [data-testid="stSidebar"] .crm-sbgrp {color:#D6F2FF !important;}
html body .stApp.stApp button:is([data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]) {
 background:linear-gradient(110deg,#1256C8,#167CF2 48%,#43B4FF) !important;
 border-color:#8CDEFF !important;
 box-shadow:inset 0 1px 1px rgba(255,255,255,.5),0 3px 12px rgba(13,101,255,.32) !important;
}
html body .stApp.stApp :is(.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
 .st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,.st-key-v4_recent,
 .st-key-v4_status,.st-key-v4_shortcuts,.st-key-v4_risk,.st-key-v4_selected_alert,
 .st-key-v4_dossier,.st-key-v4_drilldown,[class*="st-key-card_"],[data-testid="stForm"],
 [data-testid="stVerticalBlockBorderWrapper"],.crm-kpi,[data-testid="stMetric"],.v4-kpi) {
 background:var(--sti-glass) !important;border-color:rgba(218,240,255,.48) !important;
 box-shadow:var(--sti-shadow) !important;
}
html body .stApp.stApp [data-testid="stExpander"] details {
 background:linear-gradient(120deg,rgba(41,99,141,.78),rgba(12,40,63,.88)) !important;
 border-color:rgba(213,239,255,.45) !important;
}
html body .stApp.stApp [data-baseweb="tab-list"] {background:rgba(12,45,72,.78) !important;}
html body .stApp.stApp button[data-baseweb="tab"] {
 background:linear-gradient(180deg,rgba(66,150,211,.40),rgba(13,56,94,.82)) !important;
 color:#EDF8FF !important;border-color:rgba(178,228,255,.45) !important;
}
html body .stApp.stApp button[data-baseweb="tab"][aria-selected="true"] {
 background:linear-gradient(180deg,#39A8FF,#0968DC) !important;color:#FFFFFF !important;
}
html body .stApp.stApp :is(h1,h2,h3,.sti-panel-h,.crm-kpi .val) {text-shadow:0 1px 0 rgba(0,8,18,.65) !important;}
html body .stApp.stApp [data-testid="stMarkdownContainer"] p {text-shadow:none !important;}
/* Native controls keep their original position, size, visibility and click handling. */
html body .stApp.stApp :is([data-testid="stSidebarCollapseButton"],[data-testid="stSidebarCollapsedControl"]),
html body .stApp.stApp :is([data-testid="stSidebarCollapseButton"],[data-testid="stSidebarCollapsedControl"]) button {
 color:#FFFFFF !important;background-color:#1269B8 !important;border-color:#A9E7FF !important;
 box-shadow:0 1px 5px rgba(0,25,55,.40) !important;
}
/* Restore Streamlit's native reopen control when the legacy header is hidden.
   This fixes only the toggle; it does not move or resize any ERP content. */
html body .stApp.stApp [data-testid="stExpandSidebarButton"] {
 visibility:visible !important;position:fixed !important;
 top:12px !important;left:12px !important;z-index:100000 !important;
 color:#FFFFFF !important;background-color:#1269B8 !important;
}
html body .stApp.stApp [data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] {
 visibility:visible !important;
}

</style>
"""


# Approved paint-only palette. No geometry, typography or control changes.
V4_STYLE += r"""
<style id="apl-approved-palette-20261117">
/* Approved simulation palette, +5% midpoint. Paint only: no layout or typography declarations. */
:root:root {
 --sti-glass:linear-gradient(135deg,rgba(39,76,94,.88),rgba(15,46,62,.93));
 --crm-glass:rgba(29,65,83,.91);
 --crm-glass2:rgba(27,65,84,.88);
 --crm-edge:rgba(123,174,195,.42);
 --crm-hi:rgba(197,225,237,.22);
}
html body .stApp.stApp {
 background:linear-gradient(90deg,rgba(15,33,46,.27),rgba(20,35,45,.17) 55%,rgba(39,33,25,.12)),url('./app/static/ui/office-approved-ambient.png') right center/cover no-repeat fixed !important;
}
html body .stApp.stApp [data-testid="stSidebar"] {
 background:linear-gradient(150deg,rgba(29,66,85,.96),rgba(15,48,67,.94)) !important;
 border-color:rgba(103,161,186,.44) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"] {
 background:linear-gradient(135deg,rgba(41,82,103,.72),rgba(20,55,75,.86)) !important;
 border-color:rgba(110,166,189,.36) !important;
}
html body .stApp.stApp button:is([data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]),
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-primary"] {
 background:linear-gradient(130deg,#1267BE,#147ED6) !important;
 border-color:rgba(111,192,234,.62) !important;
 color:#F2F7FA !important;
}
html body .stApp.stApp :is(.st-key-crm_header,.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
 .st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,.st-key-v4_recent,
 .st-key-v4_status,.st-key-v4_shortcuts,.st-key-v4_risk,.st-key-v4_selected_alert,
 .st-key-v4_dossier,.st-key-v4_drilldown,[class*="st-key-card_"],[data-testid="stForm"],
 [data-testid="stVerticalBlockBorderWrapper"],.crm-kpi,[data-testid="stMetric"],.v4-kpi) {
 background:linear-gradient(135deg,rgba(39,76,94,.88),rgba(15,46,62,.93)) !important;
 border-color:rgba(123,174,195,.44) !important;
}
html body .stApp.stApp [class*="st-key-v4_kpi_card_"] button {
 background:linear-gradient(135deg,rgba(39,76,94,.88),rgba(15,46,62,.93)) !important;
 border-color:rgba(123,174,195,.44) !important;
}
html body .stApp.stApp .st-key-v4_kpi_card_0 {--v4-accent:#48A9B4 !important;}
html body .stApp.stApp .st-key-v4_kpi_card_1 {--v4-accent:#AD6B9D !important;}
html body .stApp.stApp .st-key-v4_kpi_card_2 {--v4-accent:#5EAAA2 !important;}
html body .stApp.stApp .st-key-v4_kpi_card_3 {--v4-accent:#638EA4 !important;}
html body .stApp.stApp [data-testid="stExpander"] details {
 background:linear-gradient(135deg,rgba(43,80,99,.86),rgba(23,57,76,.92)) !important;
 border-color:rgba(123,174,195,.36) !important;
}
html body .stApp.stApp [data-baseweb="tab-list"] {background:rgba(17,49,68,.85) !important;}
html body .stApp.stApp button[data-baseweb="tab"] {
 background:linear-gradient(135deg,rgba(42,82,103,.82),rgba(23,57,76,.94)) !important;
 border-color:rgba(123,174,195,.36) !important;color:#EDF4F8 !important;
}
html body .stApp.stApp button[data-baseweb="tab"][aria-selected="true"] {
 background:linear-gradient(130deg,#1267BE,#147ED6) !important;
 border-color:rgba(111,192,234,.62) !important;
}
html body .stApp.stApp [data-baseweb="input"],
html body .stApp.stApp [data-baseweb="textarea"],
html body .stApp.stApp [data-baseweb="select"]>div {
 background-color:rgba(18,46,64,.96) !important;border-color:rgba(113,160,182,.38) !important;
}
html body .stApp.stApp :is([data-testid="stDataFrame"],[data-testid="stDataEditor"]) {
 background-color:rgba(15,40,57,.96) !important;border-color:rgba(113,160,182,.38) !important;
}
html body .stApp.stApp .st-key-v4_customer_share button {
 background:linear-gradient(130deg,rgba(31,99,151,.80),rgba(27,65,84,.92)) !important;
 border-color:rgba(113,160,182,.38) !important;
}

</style>
"""


# Home panel backgrounds only. No geometry, typography, controls or data changes.
V4_STYLE += r"""
<style id="apl-home-panels-lighten-20261117">
/* Local background-color correction only; no global theme, layout, text or chart-data changes. */
html body .stApp.stApp :is(.st-key-v4_priority,.st-key-v4_tracking,.st-key-v4_fin_trend,.st-key-v4_customer_share) {
 background:linear-gradient(135deg,rgba(46,86,105,.88),rgba(23,57,74,.93)) !important;
 border-color:rgba(135,182,201,.46) !important;
}
html body .stApp.stApp :is(.st-key-v4_priority,.st-key-v4_tracking) [data-testid="stExpander"] details {
 background:linear-gradient(135deg,rgba(49,88,107,.88),rgba(30,65,83,.93)) !important;
 border-color:rgba(135,182,201,.40) !important;
}
html body .stApp.stApp .st-key-v4_fin_trend svg.marks {
 background-color:#25495D !important;
}
html body .stApp.stApp .st-key-v4_customer_share button {
 background:linear-gradient(130deg,rgba(42,91,120,.88),rgba(32,68,87,.94)) !important;
 border-color:rgba(128,175,196,.42) !important;
}

</style>
"""


# Label and inactive-tab contrast only. Preserve geometry, fonts and behavior.
V4_STYLE += r"""
<style id="apl-label-tab-contrast-20261117">
/* Global label/tab contrast. Paint only; preserve all dimensions and typography. */
html body .stApp.stApp :is(.crm-eyebrow,.v4-eyebrow,.sti-eyebrow) {
 color:#E1F4FF !important;background-color:rgba(12,36,54,.94) !important;
}
html body .stApp.stApp .crm-eyebrow::before {
 background-color:#9ADFFF !important;
}
html body .stApp.stApp :is(.crm-sub,.v4-muted) {
 color:#E0EAF1 !important;background-color:rgba(12,36,54,.88) !important;
}
html body .stApp.stApp button[data-baseweb="tab"]:not(:disabled) p,
html body .stApp.stApp [data-testid="stButtonGroup"] button:not(:disabled) p {
 color:#F0F7FC !important;
}
html body .stApp.stApp button[data-testid="stBaseButton-segmented_control"]:not(:disabled) {
 background:rgba(14,44,64,.94) !important;color:#F0F7FC !important;
}
html body .stApp.stApp button[data-testid="stBaseButton-segmented_controlActive"]:not(:disabled) p {
 color:#FFFFFF !important;
}
html body .stApp.stApp :is(.st-key-main_nav,.st-key-quote_mode,[class*="st-key-subtab_"]) [role="radiogroup"] {
 background-color:rgba(14,44,64,.94) !important;
}
html body .stApp.stApp :is(.st-key-main_nav,.st-key-quote_mode,[class*="st-key-subtab_"]) [role="radiogroup"]>label p {
 color:#F0F7FC !important;
}

</style>
"""


# Shared tab/filter/caption contrast. Colors only.
V4_STYLE += r"""
<style id="apl-all-tabs-contrast-20261117">
/* All-tab follow-up from the 13-screen mobile audit. Colors/backgrounds only. */
html body .stApp.stApp button:is([data-testid="stBaseButton-segmented_control"],[data-testid="stBaseButton-segmented_controlActive"]):not(:disabled) p {
 color:#F0F7FC !important;
}
html body .stApp.stApp [data-testid="stRadio"] [role="radiogroup"] {
 background-color:rgba(14,44,64,.92) !important;
}
html body .stApp.stApp [data-testid="stRadio"] label:not(:has(input:disabled)) p {
 color:#F0F7FC !important;
}
@media(max-width:768px) {
 html body .stApp.stApp [data-testid="stWidgetLabel"] p,
 html body .stApp.stApp [data-testid="stCaptionContainer"] p {
  color:#EAF4FA !important;background-color:rgba(12,36,54,.90) !important;
 }
}

</style>
"""


# 17/11 anh Alex: mỗi tab vừa mở phải vừa 1 màn ở zoom 100% (màn anh 1920x1080, Windows 150% = 1280x577 CSS).
# Chỉ bố cục/khoảng cách, không đổi màu. Đo: tests-audit/e2e_vua_1_man/do_cao.py. Handoff: handoff/HANDOFF_20261117_vua-1-man-zoom-100.md
V4_STYLE += r"""
<style id="apl-vua-1-man-20261117">
@media (min-width:769px) {

html body .stApp .block-container{padding:0 1.1vw 10px !important}
html body .stApp [data-testid=stHeader]{height:0 !important;min-height:0 !important}
html body .stApp .block-container [data-testid=stVerticalBlock]{gap:6px !important}
/* thanh dau sat mep tren, chua cho Share/☆/✏ cua Streamlit Cloud ben phai */
html body .stApp .st-key-crm_header{margin:2px 0 2px 0 !important;width:100% !important;box-sizing:border-box !important;padding:2px 158px 2px 10px !important;min-height:42px !important;border-radius:10px !important;overflow:visible !important}
html body .stApp .st-key-crm_header button{min-height:28px !important;max-height:30px !important;padding:2px 8px !important}
html body .stApp .st-key-crm_header [data-baseweb=select]>div{min-height:28px !important}
/* tieu de: nhan nho + ten tab cung 1 hang */
html body .stApp .crm-sec{flex-direction:row !important;align-items:center !important;gap:10px !important;margin:0 !important}
html body .stApp .crm-sec h2{font-size:18px !important;line-height:1.2 !important}
html body .stApp .crm-eyebrow{font-size:10.5px !important;order:2;opacity:.85}
/* o nhap / chon / nut thap hon */
html body .stApp .block-container :is([data-baseweb=select]>div,[data-baseweb=input],[data-baseweb=base-input],[data-testid=stDateInput] [data-baseweb=input]){min-height:32px !important}
html body .stApp .block-container :is([data-baseweb=input] input,[data-baseweb=base-input] input){padding-top:4px !important;padding-bottom:4px !important}
html body .stApp .block-container [data-baseweb=select]>div>div{padding-top:2px !important;padding-bottom:2px !important}
html body .stApp .block-container :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button{min-height:32px !important;padding-top:2px !important;padding-bottom:2px !important}
html body .stApp .block-container [data-testid=stWidgetLabel]{min-height:0 !important;margin-bottom:1px !important}
html body .stApp .block-container [data-testid=stWidgetLabel] p{font-size:13px !important;line-height:1.25 !important}
/* tab con / segmented */
html body .stApp .block-container :is([data-testid=stButtonGroup],[data-testid=stSegmentedControl]) button{min-height:30px !important;padding-top:2px !important;padding-bottom:2px !important}
html body .stApp .block-container [data-baseweb=tab-list]{margin-bottom:0 !important}
html body .stApp .block-container [data-baseweb=tab]{height:32px !important;min-height:0 !important;padding-top:2px !important;padding-bottom:2px !important}
html body .stApp .block-container [data-baseweb=tab-panel]{padding-top:6px !important}
/* expander gon */
html body .stApp .block-container [data-testid=stExpander] summary{padding-top:5px !important;padding-bottom:5px !important}
html body .stApp .block-container [data-testid=stExpanderDetails]{padding-top:4px !important;padding-bottom:8px !important}
/* dong chu nho / caption sat nhau */
html body .stApp .block-container [data-testid=stCaptionContainer]{margin:0 !important;padding:0 !important;line-height:1.3 !important}
html body .stApp .block-container [data-testid=stMarkdownContainer] p{margin-bottom:0 !important}
html body .stApp .block-container [data-testid=stRadio] [role=radiogroup]{min-height:0 !important;gap:4px 18px !important}
html body .stApp .block-container [data-testid=stRadio] label{padding:0 !important;min-height:0 !important}
/* khung (container border) bot dem */
html body .stApp .block-container [data-testid=stVerticalBlockBorderWrapper]>div,html body .stApp .block-container [data-testid=stLayoutWrapper]>[data-testid=stVerticalBlock][class*=border]{padding:8px 10px !important}
/* the KPI thap hon */
html body .stApp [data-testid=stMetric],html body .stApp .crm-kpi{min-height:0 !important;padding-top:8px !important;padding-bottom:8px !important}
html body .stApp [class*="st-key-qa_"] button{min-height:56px !important}
html body .stApp .crm-greet h1{font-size:24px !important;margin:0 !important}
html body .stApp .crm-sec{min-height:28px}
html body .stApp .crm-sec h2{line-height:28px !important}
/* Bao gia: the CHI PHI 1 hang (nhan + 8 khoan + Tai chinh) */
html body .stApp [class*=st-key-cost_card_]{padding:4px 10px !important}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stVerticalBlock],html body .stApp [class*=st-key-cost_card_][data-testid=stVerticalBlock]{flex-direction:row !important;flex-wrap:wrap;align-items:center}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock]){flex:0 0 340px;order:2}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has([data-testid=stExpander]){flex:1 1 300px;order:1}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has(details[open]){flex:0 1 auto;width:fit-content;max-width:100%;order:1}
html body .stApp [class*=st-key-cost_card_]:has(details[open]){width:fit-content;max-width:100%;flex-direction:column !important;align-items:stretch !important}
html body .stApp [class*=st-key-cost_card_]:has(details[open]) > [data-testid=stLayoutWrapper]{flex:none !important;width:auto}
html body .stApp [class*=st-key-cost_card_] details[open] [data-testid=stHtml]{width:fit-content}
html body .stApp [class*=st-key-cost_card_] [data-testid=stExpander]:has(details[open]){width:fit-content}
html body .stApp [data-testid=stLayoutWrapper]:has(> [class*=st-key-cost_card_] details[open]){width:fit-content;max-width:100%}
html body .stApp [class*=st-key-cost_card_] [data-testid=stHorizontalBlock]{flex-wrap:nowrap !important;align-items:center}
html body .stApp [class*=st-key-cost_card_] [data-testid=stExpander]{flex:1 1 50%}
html body .stApp [class*=st-key-cost_card_] [data-testid=stExpander]:has(details[open]){flex-basis:100%}
html body .stApp .crm-selhint{font-size:12px;line-height:1.2}
html body .stApp [class*=st-key-selslot_]{min-height:0 !important;gap:2px !important}
html body .stApp .block-container [data-testid=stCheckbox] label,html body .stApp .block-container [data-testid=stToggle]{min-height:0 !important}
/* select: chu can giua, chip khong cat */
html body .stApp .block-container [data-baseweb=select]>div{align-items:center !important}
html body .stApp .block-container [data-baseweb=tag]{max-width:none !important}
html body .stApp .block-container [data-baseweb=tag] span{max-width:none !important;overflow:visible !important}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock]){flex:0 0 auto !important}
html body .stApp [class*=st-key-cost_card_] [data-testid=stColumn]{width:auto !important;flex:0 0 auto !important;min-width:0 !important}
html body .stApp [class*=st-key-cost_card_] [data-testid=stPopover] button{white-space:nowrap !important;min-width:110px}
html body .stApp .block-container [data-testid=stHorizontalBlock]:has([data-testid=stToggle]){align-items:center !important}
html body .stApp .block-container [data-testid=stToggle] label{padding:0 !important}
html body .stApp .st-key-crm_header button{min-height:26px !important;max-height:28px !important}
html body .stApp .crm-sec{margin-bottom:2px !important}
html body .stApp .crm-sec{margin-bottom:12px !important}
html body .stApp .st-key-crm_header [data-testid=stHorizontalBlock]{min-height:0 !important}
html body .stApp .st-key-crm_header .v4-head-location,html body .stApp .st-key-crm_header p{line-height:1.15 !important;margin:0 !important}
html body .stApp .block-container .st-key-crm_header :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button{min-height:28px !important;height:28px !important}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has([data-testid=stExpander]){min-width:0;flex:1 1 auto !important}
html body .stApp [class*=st-key-cost_card_] > *{flex:0 0 100%;order:5}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has([data-testid=stExpander]){flex:1 1 0 !important;order:1}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has(details[open]){flex:0 0 100% !important;order:3}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock]){width:auto !important;flex:0 0 auto !important;order:2 !important}
html body .stApp [class*=st-key-cost_card_] > [data-testid=stLayoutWrapper] > [data-testid=stHorizontalBlock]{width:auto !important}
/* Trung tam: the KPI thap, khoi gon */
html body .stApp .v4-kpi{min-height:0 !important;padding:7px 12px !important;gap:2px !important;margin:0 !important}
html body .stApp .v4-overview-heading{margin:0 !important;padding:0 !important}
html body .stApp :is(.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,.st-key-v4_recent,.st-key-v4_status,.st-key-v4_shortcuts){padding:6px 10px !important;min-height:0 !important}
html body .stApp .st-key-v4_command_home [data-testid=stVerticalBlock]{gap:6px !important}
/* Dashboard: loi chao nho, the KPI thap */
html body .stApp .crm-hero h1{font-size:20px !important;line-height:1.2 !important;margin:0 !important;padding:0 !important}
html body .stApp .crm-kpi{min-height:0 !important;padding:8px 12px !important}
html body .stApp .crm-kpi .ico{width:34px !important;height:34px !important}
html body .stApp .crm-kpi .val{font-size:20px !important}
html body .stApp .sti-date-pill{padding:4px 10px !important}
html body .stApp [data-testid=stForm]{padding:8px 10px !important}
html body .stApp .block-container div.crm-kpi.crm-kpi{min-height:84px !important;height:auto !important;padding:8px 12px 10px !important}
html body .stApp .block-container div.crm-kpi.crm-kpi .ico{top:8px !important;right:8px !important;bottom:auto !important;width:30px !important;height:30px !important;opacity:.8}
html body .stApp .block-container div.crm-kpi.crm-kpi::after,html body .stApp .block-container div.crm-kpi.crm-kpi::before{display:none !important}
html body .stApp [data-testid=stHorizontalBlock]:has(.crm-hero){align-items:center !important}
/* Dashboard: loi chao + ngay + Quan tri 1 hang; dong giai thich chi phi -> vao ⓘ; nhan "Nam" vao trong o */
html body .stApp .crm-hero{margin-bottom:8px !important}
html body .stApp [data-testid=stHorizontalBlock]:has(.crm-hero) > [data-testid=stColumn]:last-child > [data-testid=stVerticalBlock]{flex-direction:row !important;align-items:center;justify-content:flex-end}
html body .stApp .sti-date-pill{white-space:nowrap !important}
/* === DOT 2 === */
/* Menu trai: logo + tab sat tren, nut 1 dong */
html body .stApp [data-testid=stSidebarHeader]{height:0 !important;min-height:0 !important;padding:0 !important;overflow:visible}
html body .stApp [data-testid=stSidebarCollapseButton]{position:absolute !important;top:10px;right:8px;z-index:5}
html body .stApp [data-testid=stSidebarUserContent]{padding-top:6px !important}
html body .stApp .crm-sbbrand{padding:0 4px 4px !important}
html body .stApp .crm-sbgrp{padding:8px 10px 3px !important}
html body .stApp [data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:4px !important}
html body .stApp [data-testid=stSidebar] [class*="st-key-sb_nav_"] button{min-height:34px !important;padding:2px 10px !important}
html body .stApp [data-testid=stSidebar] div[class*="st-key-sb_nav_"] div.stButton > button p{white-space:nowrap !important;font-size:13.5px !important}
/* Dashboard: luoi deu */
html body .stApp [data-testid=stHorizontalBlock]:has(.crm-kpi){align-items:stretch !important}
html body .stApp [data-testid=stHorizontalBlock]:has(.crm-kpi) > [data-testid=stColumn] :is([data-testid=stVerticalBlock],[data-testid=stElementContainer],[data-testid=stMarkdown],[data-testid=stMarkdown]>div,[data-testid=stMarkdownContainer]){height:100% !important}
html body .stApp .block-container div.crm-kpi.crm-kpi{height:100% !important;min-height:96px !important;box-sizing:border-box;display:flex;flex-direction:column}
html body .stApp .block-container div.crm-kpi.crm-kpi .lbl{min-height:2.5em;line-height:1.25}
html body .stApp [data-testid=stHorizontalBlock]:has([class*=st-key-card_dash_]){align-items:stretch !important}
html body .stApp [data-testid=stColumn]:has(>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]>[class*=st-key-card_dash_]) > [data-testid=stVerticalBlock]{height:100% !important}
html body .stApp [data-testid=stLayoutWrapper]:has(>[class*=st-key-card_dash_]){flex:1 1 auto !important;height:100% !important}
html body .stApp [class*=st-key-card_dash_]{height:100% !important;box-sizing:border-box;padding:12px 14px !important}
html body .stApp [class*=st-key-card_dash_] :is(h2,h3,.crm-sec h2){font-size:15px !important;line-height:1.3 !important}
html body .stApp [class*=st-key-card_dash_] .crm-eyebrow{display:none !important}
html body .stApp [class*=st-key-card_dash_] .crm-sec{margin-bottom:4px !important;min-height:0}
html body .stApp [class*=st-key-card_dash_] [data-testid=stCaptionContainer] p{line-height:1.35 !important}
html body .stApp [data-testid=stSidebar] [class*="st-key-sb_nav_"] button{padding-left:6px !important;padding-right:6px !important}
html body .stApp [data-testid=stSidebar] div[class*="st-key-sb_nav_"] div.stButton > button p{font-size:12.5px !important}
html body .stApp [data-testid=stSidebar] [class*="st-key-sb_nav_"] button::before{width:20px !important;height:20px !important;margin-right:6px !important}
html body .stApp .crm-sbbrand{padding-right:34px !important}
html body .stApp [data-testid=stSidebarCollapseButton]{top:14px !important;right:4px !important}
html body .stApp .crm-sbgrp{line-height:1.2;margin-top:2px}
html body .stApp [class*=st-key-card_dash_]{overflow:hidden}
html body .stApp [class*=st-key-card_dash_] [data-baseweb=tab]{padding:0 8px !important;font-size:12.5px !important}
html body .stApp [class*=st-key-card_dash_] [data-baseweb=tab] p{font-size:12.5px !important}
html body .stApp [class*=st-key-card_dash_] [data-testid=stMarkdownContainer]{margin-bottom:0 !important}
html body .stApp [class*=st-key-card_dash_] .crm-sec{padding-top:2px}
html body .stApp .crm-sbbrand{font-size:19px !important;white-space:nowrap !important;padding-right:28px !important}
html body .stApp .crm-sbbrand .crm-logo{width:34px !important;height:34px !important}
html body .stApp .crm-sbgrp{padding:10px 10px 7px !important}
html body .stApp [data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock] .crm-kpi){margin-bottom:0 !important}
html body .stApp [class*=st-key-card_dash_] [data-baseweb=tab-list]{flex-wrap:wrap !important}
html body .stApp .sti-date-pill{width:auto !important;min-width:max-content !important}
html body .stApp .block-container div.crm-kpi.crm-kpi{min-height:88px !important;padding-top:6px !important;padding-bottom:6px !important}
html body .stApp [class*=st-key-card_dash_] [data-baseweb=tab-list]{overflow:visible !important;width:100% !important}
html body .stApp [class*=st-key-card_dash_] [data-baseweb=tab-list] > *{flex-shrink:1}
html body .stApp .st-key-subtab_dash_chart [role=radiogroup] > label{padding:3px 6px !important}
html body .stApp .st-key-subtab_dash_chart [role=radiogroup] > label p{font-size:12px !important}
html body .stApp [class*=st-key-card_dash_]{padding:8px 12px !important}
html body .stApp [class*=st-key-card_dash_] [data-testid=stVerticalBlock]{gap:4px !important}
html body .stApp .block-container div.crm-kpi.crm-kpi{min-height:82px !important}
/* Dot 3: nhan nhom menu trai sat nhom cua no, cach nhom tren */
html body .stApp [data-testid=stSidebar] [data-testid=stMarkdownContainer]{margin-bottom:0 !important}
html body .stApp [data-testid=stSidebar] [data-testid=stElementContainer]:has(.crm-sbgrp){margin:0 !important}
html body .stApp .crm-sbgrp{padding:12px 10px 1px !important;margin:0 !important;line-height:14px !important}
html body .stApp .crm-sbgrp:first-of-type{}
/* Dot 3: dong chu mo ta sat khoi no mo ta (bang/danh sach ben duoi), cach khoi tren */
html body .stApp .block-container [data-testid=stCaptionContainer] p{margin:0 !important;padding:0 !important;line-height:1.35 !important}
html body .stApp .block-container [data-testid=stElementContainer]:has(>[data-testid=stCaptionContainer]){margin-top:3px !important;margin-bottom:-4px !important}
html body .stApp .block-container [data-testid=stCaptionContainer]{min-height:0 !important}
html body .stApp .v4-overview-heading{margin-bottom:8px !important;display:block}
html body .stApp .crm-sbbrand{padding-bottom:0 !important;margin-bottom:-6px !important}
html body .stApp .block-container [data-testid=stForm]{margin-top:4px !important}
/* Phần tử ẩn (stEmpty, iframe 0px, markdown chỉ chứa thẻ style/link) không chiếm khoảng cách đầu trang */
html body .stApp .block-container > div > [data-testid=stVerticalBlock] > [data-testid=stElementContainer]:is(:has(> [data-testid=stEmpty]),:has(> [data-testid=stIFrame]),:has(> [data-testid=stMarkdown]):not(:has([data-testid=stMarkdownContainer] > :not(style,link)))){margin-bottom:-6px !important}
html body .stApp .block-container > [data-testid=stVerticalBlock] > [data-testid=stElementContainer]:is(:has(> [data-testid=stEmpty]),:has(> [data-testid=stIFrame]),:has(> [data-testid=stMarkdown]):not(:has([data-testid=stMarkdownContainer] > :not(style,link)))){margin-bottom:-6px !important}
html body .stApp .block-container [data-testid=stVerticalBlock] > [data-testid=stLayoutWrapper]:has(> [data-testid=stVerticalBlock]:empty){margin-bottom:-6px !important}
html body .stApp .st-key-q_src_row{gap:8px 18px !important}
html body .stApp .st-key-q_src_row [data-testid=stCaptionContainer]{margin:0 !important}

/* 17/11 thanh đầu: dài bằng nội dung, đủ viền 4 góc, chứa hết "APL-CRM / Xin chào, …" (chừa 158px phải cho Share/☆ của Cloud) */
html body .stApp .st-key-crm_header [data-testid=stHorizontalBlock]{align-items:center !important}
html body .stApp .st-key-crm_header [data-testid=stColumn]:first-child [data-testid=stMarkdownContainer]{margin-bottom:0 !important}
html body .stApp .block-container [data-testid=stHorizontalBlock]:has(.crm-hero) :is([data-testid=stPopover],.stButton) button{min-height:28px !important;height:28px !important;padding-top:0 !important;padding-bottom:0 !important}
html body .stApp .block-container [data-testid=stHorizontalBlock]:has(.crm-hero) .sti-date-pill{padding:3px 10px !important;margin:0 !important}
html body .stApp .block-container [data-testid=stHorizontalBlock]:has(.crm-hero) [data-testid=stMarkdownContainer]{margin-bottom:0 !important}
html body .stApp [data-testid=stLayoutWrapper]:has(>.st-key-crm_header){margin-bottom:-4px !important}
}
</style>
"""

# 17/11 anh Alex: thanh Streamlit (người chạy Running/Stop, Share) phải luôn thấy, kể cả khi cuộn bảng dài.
# Thanh APL-CRM dính trên cùng khi cuộn (sticky), nút Streamlit nằm trong phần chừa 400px bên phải thanh -> không đè ô/cột, không tốn chiều cao.
V4_STYLE += r"""
<style id="apl-thanh-streamlit-20261117">
@media (min-width:769px){
html body .stApp [data-testid=stHeader],
html body:has(.st-key-v4_command_home) .stApp [data-testid=stHeader]{position:fixed !important;top:0 !important;height:46px !important;min-height:46px !important;background:transparent !important;box-shadow:none !important;visibility:visible !important;overflow:visible !important;pointer-events:none !important;z-index:999990 !important}
html body .stApp [data-testid=stHeader] *{pointer-events:none}
html body .stApp [data-testid=stHeader] :is(button,a,[role=button],[data-testid=stStatusWidget],[data-testid=stStatusWidget] *){pointer-events:auto !important}
html body .stApp [data-testid=stToolbar],
html body:has(.st-key-v4_command_home) .stApp [data-testid=stToolbar]{height:46px !important;min-height:0 !important;top:0 !important;right:14px !important;visibility:visible !important;overflow:visible !important;display:flex !important;align-items:center !important}
html body .stApp [data-testid=stLayoutWrapper]:has(>.st-key-crm_header),
html body .stApp [data-testid=stElementContainer]:has(>.st-key-crm_header),
html body .stApp .block-container [data-testid=stVerticalBlock]>.st-key-crm_header{position:sticky !important;top:0 !important;z-index:999 !important}
html body .stApp .st-key-crm_header{padding-right:400px !important;background-color:var(--sti-midnight,rgb(10,22,38)) !important}
}
</style>
"""

# 17/11 anh Alex (điện thoại): huy hiệu Running cam hiện ở MỌI cỡ màn; khối Cấu hình chi phí & Công thức giá Báo giá xuống dòng vừa màn.
V4_STYLE += r"""
<style id="apl-dien-thoai-20261117">
html body .stApp [data-testid=stStatusWidget]:has([data-testid=stStatusWidgetRunningIcon]){visibility:visible !important;opacity:1 !important;display:flex !important;align-items:center !important;gap:4px !important;background:rgb(255,176,32) !important;border-radius:8px !important;padding:0 8px 0 4px !important;height:26px !important;box-shadow:0 0 0 2px rgba(255,255,255,.5),0 0 14px rgba(255,176,32,.75) !important}
html body .stApp [data-testid=stStatusWidget]:has([data-testid=stStatusWidgetRunningIcon])::after{content:"Đang chạy…";color:rgb(27,19,0);font:700 12.5px/1 Inter,sans-serif;white-space:nowrap}
html body .stApp [data-testid=stStatusWidget] button{order:3 !important}
html body .stApp [data-testid=stStatusWidget]::after{order:2}
html body .stApp [data-testid=stStatusWidget] svg{color:rgb(27,19,0) !important;opacity:1 !important}
html body .stApp [data-testid=stStatusWidget] :is(label,span,p,button){color:rgb(27,19,0) !important;font-weight:700 !important}
@media (max-width:900px){
html body .stApp .st-key-q_cfg_box [data-testid=stHorizontalBlock]{flex-wrap:wrap !important;row-gap:4px !important}
html body .stApp .st-key-q_cfg_box [data-testid=stHorizontalBlock] > [data-testid=stColumn]{flex:1 1 calc(50% - 6px) !important;width:calc(50% - 6px) !important;min-width:calc(50% - 6px) !important}
html body .stApp .st-key-q_cfg_box [data-testid=stHorizontalBlock] > [data-testid=stColumn]:has(:is(.q-zone-h,.st-key-q_cfg_invoice)){flex:1 1 100% !important;width:100% !important;min-width:100% !important}
html body .stApp .st-key-q_cfg_box [data-testid=stColumn]:has(.q-zone-2){margin-block-start:8px}
html body .stApp .st-key-q_cfg_box [class*=st-key-q_z2_]{border-left:0 !important;padding-left:0 !important}
html body .stApp .st-key-q_cfg_box [data-testid=stWidgetLabel] p{white-space:normal !important}
}
</style>
"""

# 22/11 anh Alex: bố cục kiểu Notion cho mọi tab (spec chung với PR 395). CHỈ bố cục/viền/cỡ chữ – màu Ambient, key, công thức giữ nguyên.
# Tiêu đề trang 30px đậm + chữ xám; tab chữ gạch chân; 1 cột tối đa 1100px; expander = toggle phẳng, đường kẻ mảnh; thẻ số phẳng.
V4_STYLE += r"""
<style id="apl-notion-20261122">
html body .stApp [data-testid=stMain] .block-container{max-width:1100px !important;margin-left:auto !important;margin-right:auto !important}
/* tiêu đề trang */
html body .stApp.stApp [data-testid=stMain] .crm-sec.crm-page{flex-direction:row !important;align-items:baseline !important;gap:12px !important;margin:8px 0 10px !important;min-height:0 !important}
html body .stApp.stApp [data-testid=stMain] .crm-sec.crm-page h2{font-size:30px !important;font-weight:700 !important;line-height:1.2 !important;color:rgb(246,250,255) !important;order:1 !important;letter-spacing:-.2px}
html body .stApp.stApp [data-testid=stMain] .st-key-erp_center [data-testid=stHeading] h1{font-size:30px !important;font-weight:700 !important;line-height:1.2 !important;color:rgb(246,250,255) !important;padding:8px 0 2px !important}
html body .stApp.stApp [data-testid=stMain] .crm-sec.crm-page :is(.crm-eyebrow,.crm-sub){order:2 !important;font:400 13px/1.2 Inter,system-ui,sans-serif !important;letter-spacing:.2px !important;color:rgb(170,188,206) !important;opacity:1 !important}
/* nhãn nhỏ trên tiêu đề mục: chữ xám, bỏ viên thuốc + vạch màu */
html body .stApp.stApp [data-testid=stMain] :is(.crm-eyebrow,.crm-sub){background:none !important;background-color:transparent !important;text-shadow:none !important;padding:0 !important;border:0 !important;box-shadow:none !important}
html body .stApp.stApp [data-testid=stMain] .crm-eyebrow{color:rgb(170,188,206) !important}
html body .stApp.stApp [data-testid=stMain] .crm-eyebrow::before{display:none !important}
/* tab: chữ + gạch chân trắng 2px, đường nền mảnh */
html body .stApp.stApp [data-testid=stMain] [data-baseweb=tab-list],
html body .stApp.stApp [data-testid=stMain] :is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]{background:transparent !important;background-color:transparent !important;border:0 !important;border-bottom:1px solid rgba(187,231,255,.14) !important;border-radius:0 !important;box-shadow:none !important;backdrop-filter:none !important;padding:0 !important;gap:20px !important}
html body .stApp.stApp [data-testid=stMain] button[data-baseweb=tab],
html body .stApp.stApp [data-testid=stMain] :is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label{background:transparent !important;border:0 !important;border-bottom:2px solid transparent !important;border-radius:0 !important;box-shadow:none !important;transform:none !important;padding:6px 1px !important;margin:0 0 -1px 0 !important;height:auto !important;min-height:0 !important}
html body .stApp.stApp [data-testid=stMain] :is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label>div:first-child{display:none !important}
html body .stApp.stApp [data-testid=stMain] :is(button[data-baseweb=tab],:is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label) p{color:rgb(170,188,206) !important;font-weight:500 !important;font-size:14px !important;text-shadow:none !important}
html body .stApp.stApp [data-testid=stMain] :is(button[data-baseweb=tab],:is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label):hover p{color:rgb(220,232,242) !important}
html body .stApp.stApp [data-testid=stMain] :is(button[data-baseweb=tab][aria-selected=true],:is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label:has(input:checked)){border-bottom-color:rgb(255,255,255) !important;background:transparent !important}
html body .stApp.stApp [data-testid=stMain] :is(button[data-baseweb=tab][aria-selected=true],:is([class*=st-key-subtab_],.st-key-quote_mode) [role=radiogroup]>label:has(input:checked)) p{color:rgb(246,250,255) !important;font-weight:700 !important}
html body .stApp.stApp [data-testid=stMain] :is([data-baseweb=tab-highlight],[data-baseweb=tab-border]){display:none !important}
/* expander = toggle Notion: không khung, kẻ mảnh dưới, nội dung thụt lề */
html body .stApp.stApp [data-testid=stMain] [data-testid=stExpander] details{border:0 !important;border-bottom:1px solid rgba(187,231,255,.08) !important;border-radius:0 !important;background:transparent !important;background-color:transparent !important;box-shadow:none !important;backdrop-filter:none !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stExpander] summary{background:transparent !important;border-radius:6px !important;padding-left:4px !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stExpander] summary:hover{background:rgba(187,231,255,.05) !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stExpander] summary p{font-weight:500 !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stExpanderDetails]{padding-left:24px !important;border:0 !important;background:transparent !important}
/* trang đã có tiêu đề lớn: bỏ nhãn nhỏ lặp lại ở tiêu đề mục; nhãn rỗng thì ẩn */
html body .stApp.stApp [data-testid=stMain]:has(.crm-page) .crm-sec:not(.crm-page) .crm-eyebrow,
html body .stApp.stApp [data-testid=stMain] .crm-eyebrow:empty{display:none !important}
/* thẻ số: phẳng, kẻ trái mảnh */
html body .stApp.stApp [data-testid=stMain] [data-testid=stMetric]{background:transparent !important;background-color:transparent !important;border:0 !important;border-left:1px solid rgba(187,231,255,.12) !important;border-radius:0 !important;box-shadow:none !important;backdrop-filter:none !important;padding:4px 14px !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stMetric]::before,html body .stApp.stApp [data-testid=stMain] [data-testid=stMetric]::after{display:none !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stMetricLabel] p{color:rgb(170,188,206) !important;font-size:13px !important}
</style>
"""

# 23/11 anh Alex: "nền chữ nhiều chỗ bị mờ" – chỉ tăng tương phản chữ/nền cục bộ (≥ 4.5:1, đo bằng ảnh chụp). Theme Ambient giữ nguyên.
V4_STYLE += r"""
<style id="apl-text-contrast-20261123">
html body .stApp.stApp .crm-selhint{color:rgb(170,184,200) !important}
/* nút ⓘ giải thích (erp_hint.hint / note): 1 vòng tròn nhỏ, bấm mở hộp nổi, không đẩy bố cục */
html body .stApp.stApp details.crm-hint{position:relative;display:inline-block;margin:0 !important;font-size:13px !important;line-height:1.5 !important;color:rgb(220,232,242) !important}
html body .stApp.stApp details.crm-hint>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;border:1px solid rgba(187,231,255,.35);color:rgb(170,188,206) !important;font-size:12px !important;opacity:1 !important;background:transparent !important}
html body .stApp.stApp details.crm-hint>summary::-webkit-details-marker{display:none}
html body .stApp.stApp details.crm-hint>summary:hover,html body .stApp.stApp details.crm-hint[open]>summary{color:rgb(255,255,255) !important;border-color:rgba(187,231,255,.8);background:rgba(187,231,255,.10) !important}
html body .stApp.stApp details.crm-hint>div{position:absolute;z-index:60;top:26px;left:0;width:max-content;max-width:min(460px,86vw);margin:0 !important;padding:10px 12px !important;border:1px solid rgba(187,231,255,.25) !important;border-left:1px solid rgba(187,231,255,.25) !important;border-radius:8px !important;background:rgb(14,30,48) !important;box-shadow:0 8px 24px rgba(0,0,0,.5);white-space:normal}
html body .stApp.stApp [data-testid=stElementContainer]:has(>[data-testid=stMarkdown] details.crm-hint){overflow:visible !important;z-index:5}
html body .stApp.stApp [data-testid=stMain] [data-testid=stCode] pre{background:rgb(8,18,32) !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stCaptionContainer]{opacity:1 !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stCaptionContainer] p{color:rgb(190,204,218) !important}
html body .stApp.stApp [data-testid=stSidebarCollapseButton] :is(svg,span){color:rgb(255,255,255) !important;fill:rgb(255,255,255) !important}
html body .stApp.stApp [data-testid=stMain] [data-testid=stRadio] label:has(input:not(:checked)) p{opacity:1 !important}
/* Opaque Dashboard surface. */
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) {
  background:#0C1521 !important;
  border-radius:12px;
}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) :is(div.crm-kpi.crm-kpi, [data-testid="stMetric"], [class*="st-key-card_dash_"], [class*="st-key-dashbox_"]),
html body .stApp.stApp [role="tabpanel"]:has(.st-key-subtab_today_queue) [data-testid="stExpander"] details,
html body .stApp.stApp .block-container:has(.st-key-subtab_today_queue):not(:has([role="tabpanel"] .st-key-subtab_today_queue)) [data-testid="stExpander"] details {
  background:#111F2F !important;
}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) :is(div.crm-kpi .val, [data-testid="stMetricValue"], .sti-alert-count, .dash-rank-row b) {
  color:#F6FAFF !important;
  font-weight:700 !important;
}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) :is(.crm-kpi .lbl, .crm-kpi .note, .sti-panel-meta),
html body .stApp.stApp :is(.st-key-subtab_dash_tab, .st-key-subtab_today_queue) [role="radiogroup"] > label p {
  color:#DBE8F5 !important;
  opacity:1 !important;
}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) .crm-kpi .note.good {color:#80F3C5 !important;}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) .crm-kpi .note.warn {color:#FFDB8C !important;}
html body .stApp.stApp .block-container:has(.st-key-subtab_dash_tab) .crm-kpi .note.bad {color:#FFABB6 !important;}
html body .stApp.stApp [role="tabpanel"]:has(.st-key-subtab_today_queue) [data-testid="stExpander"] summary p,
html body .stApp.stApp .block-container:has(.st-key-subtab_today_queue):not(:has([role="tabpanel"] .st-key-subtab_today_queue)) [data-testid="stExpander"] summary p {
  color:#F6FAFF !important;
  font-weight:700 !important;
  opacity:1 !important;
}
</style>
"""

# ---- T0 05/12 (anh Alex duyệt demo/tab-khung-chung.html + tab-loi-vao.html): KHUNG CHUNG mọi tab ----
# Thanh đầu app 40px · tiêu đề tab nằm đầu thanh hành động · nút thanh 32px · ⋯ gọn · nhóm nút phải không xuống hàng · màn lối vào.
# Tab riêng muốn khác: scope .st-key-<tab>_* trong file tab, đừng sửa ở đây (chỉ thread T0 sửa khối này).
V4_STYLE += r"""
<style>
/* Thanh đầu app: 49 → 40px, nút 28px */
html body .stApp.stApp .st-key-crm_header{min-height:40px !important;padding:2px 12px !important}
html body .stApp.stApp .block-container .st-key-crm_header :is(.stButton,[data-testid=stPopover]) button{height:28px !important;min-height:28px !important;max-height:28px !important;border-radius:8px !important;padding:0 9px !important}
html body .stApp.stApp .st-key-crm_header :is(button p,.v4-app-brand small){font-size:13px !important}
html body .stApp.stApp .st-key-crm_header .v4-app-brand small{font-size:11px !important}
/* Thanh hành động = 1 thanh mỏng: [←] tiêu đề · tab con/lọc (trái) … nút (phải) */
html body .stApp.stApp [class*="st-key-crm_bar_"]{min-height:52px;align-items:center !important;column-gap:12px !important;row-gap:8px !important}
html body .stApp.stApp [class*="st-key-crm_barl_"]{flex:0 1 auto !important;align-items:center !important;gap:8px 12px !important}
html body .stApp.stApp [class*="st-key-crm_barr_"]{flex:1 0 auto !important;flex-wrap:nowrap !important;min-width:fit-content !important;justify-content:flex-end !important;gap:8px !important}
@media (max-width:700px){html body .stApp.stApp [class*="st-key-crm_barr_"]{flex-wrap:wrap !important;min-width:0 !important}}
html body .stApp.stApp .block-container [class*="st-key-crm_bar_"] :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button{height:32px !important;min-height:32px !important;border-radius:8px !important;padding:0 12px !important;white-space:nowrap !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] :is(.stButton,.stDownloadButton,[data-testid=stPopover]) button p{font-size:13px !important;font-weight:500 !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-testid=stBaseButton-primary] p{font-weight:600 !important}
/* ⋯ ở nhóm phải: ô vuông 32px, không mũi tên */
html body .stApp.stApp [class*="st-key-crm_barr_"] [data-testid=stPopover] button{min-width:32px !important;padding:0 10px !important}
html body .stApp.stApp [class*="st-key-crm_barr_"] [data-testid=stPopover] button :is(svg,[data-testid=stIconMaterial]){display:none !important}
html body .stApp.stApp [class*="st-key-hub_back_"] button{width:32px !important;min-width:32px !important;padding:0 !important;font-size:15px !important}
/* Menu ⋯ (khung nổi): dòng 30px, chữ 13px */
html body [data-testid=stPopoverBody] :is(.stButton,.stDownloadButton) button{min-height:30px !important;padding:4px 10px !important;border-radius:6px !important}
html body [data-testid=stPopoverBody] :is(.stButton,.stDownloadButton) button p{font-size:13px !important}
/* Tiêu đề tab trong thanh: nhãn 10.5px mono trên, tên 16px dưới (đè kiểu .crm-page 30px) */
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec{display:flex !important;flex-flow:row wrap !important;align-items:baseline !important;column-gap:8px !important;row-gap:3px !important;margin:0 !important;min-height:0 !important}
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec .crm-eyebrow{order:0 !important;flex:0 0 100% !important;font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace !important;letter-spacing:.8px !important;color:#7FB6EA !important;opacity:1 !important}
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec .crm-eyebrow:empty{display:none !important}
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec :is(h2,.crm-page h2){order:1 !important;font-size:16px !important;font-weight:600 !important;line-height:20px !important;margin:0 !important;padding:0 !important;white-space:nowrap !important;letter-spacing:0 !important}
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec>div{order:1 !important}
html body .stApp.stApp [data-testid=stMain] :is([class*="st-key-crm_ttl_"],[class*="st-key-crm_hubhead_"]) .crm-sec .crm-sub{order:2 !important;font:400 12px/20px Inter,system-ui,sans-serif !important;color:rgb(159,180,203) !important;opacity:1 !important;white-space:nowrap}
html body .stApp.stApp [class*="st-key-crm_ttl_"]{padding-right:12px;border-right:1px solid rgba(187,231,255,.14)}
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
V4_STYLE += r"""
<style>
/* T0: ô chọn trong thanh hành động cao 32px cho thẳng hàng nút */
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-baseweb=select]>div{min-height:32px !important;height:32px !important;border-radius:8px !important}
html body .stApp.stApp [class*="st-key-crm_bar_"] [data-baseweb=select]>div>div{padding-top:0 !important;padding-bottom:0 !important}
</style>
"""
