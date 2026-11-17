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


# Reference glass material override. CSS only; preserve every original widget and layout route.
V4_STYLE += r"""
<style id="apl-reference-glass-20261117">
:root:root {
 --sti-glass:linear-gradient(128deg,rgba(48,110,154,.60),rgba(8,31,52,.84) 48%,rgba(31,81,117,.60));
 --sti-border:1px solid rgba(218,240,255,.48);
 --sti-shadow:inset 0 1px 1px rgba(255,255,255,.62),inset 1px 0 0 rgba(202,232,255,.20),inset 0 -1px 1px rgba(175,218,245,.30),0 9px 22px rgba(0,10,22,.30);
 --apl-pearl-shadow:0 1px 0 rgba(0,8,18,.65);
 --apl-glass-solid:rgba(17,34,49,.97);
 --crm-glass:rgba(20,40,57,.64);--crm-glass2:rgba(30,53,73,.65);
 --crm-edge:rgba(217,240,255,.40);--crm-hi:rgba(255,255,255,.48);
}
html body .stApp.stApp {
 background:linear-gradient(90deg,rgba(12,32,48,.14),rgba(12,32,48,.06) 55%,rgba(55,38,14,.02)),url('./app/static/ui/office-sunlit-v2.png') right center/cover no-repeat fixed !important;
 color:var(--sti-ink) !important;
 font-family:'Inter','Segoe UI',sans-serif !important;
}
[data-testid="stAppViewContainer"],[data-testid="stMain"],
[data-testid="stHeader"] {background:transparent !important;}
.stApp [data-testid="stMarkdownContainer"] {font-family:'Inter','Segoe UI',sans-serif;}
/* Pearl face with short lower extrusion. Never applied to table body or inputs. */
.stApp h1,.stApp h2,.stApp h3,.crm-hero h1,.crm-greet h1,
.v4-welcome h1,.v4-app-brand b,.crm-sbbrand,.sti-panel-h,.crm-sec-title {
 color:#F5F9FC !important;-webkit-text-fill-color:#F5F9FC !important;
 background:none !important;font-family:'Inter','Segoe UI',sans-serif !important;
 font-weight:700 !important;letter-spacing:-.65px !important;
 text-shadow:var(--apl-pearl-shadow) !important;
}
.crm-hero h1 {font-size:clamp(27px,2.5vw,56px) !important;line-height:1.23 !important;}
.crm-greet h1 {font-size:34px !important;}
.crm-hero,.crm-greet,.crm-sec {
 background:rgba(10,36,57,.74);padding:10px 12px;border-radius:12px;
 border:1px solid rgba(213,239,255,.35);
}
.stApp h3,.sti-panel-h {text-shadow:var(--apl-pearl-shadow) !important;}
.crm-kpi .val,[data-testid="stMetricValue"],.v4-kpi strong {
 color:#F5FAFF !important;font-family:'Inter','Segoe UI',sans-serif !important;
 text-shadow:var(--apl-pearl-shadow) !important;
 font-variant-numeric:tabular-nums;letter-spacing:-.6px;
}
/* Smoked sidebar, slim ice edge and blue selected navigation. */
[data-testid="stSidebar"] {
 background:linear-gradient(140deg,rgba(14,34,49,.97),rgba(9,24,37,.93) 65%,rgba(35,37,38,.91)) !important;
 border-right:1px solid rgba(222,242,255,.48) !important;
 box-shadow:7px 0 25px rgba(0,8,18,.25),inset -1px 0 0 rgba(255,255,255,.13) !important;
}
.crm-sbbrand {padding:10px 6px 19px !important;}
.crm-brand-txt b {text-shadow:0 2px 3px rgba(0,7,19,.6) !important;}
.crm-sbgrp {color:#B8C9D5 !important;letter-spacing:1px !important;}
[class*="st-key-sb_nav_"] button {border-radius:10px !important;min-height:43px !important;margin:1px 0 !important;padding:7px 12px !important;}
[class*="st-key-sb_nav_"] button::before {
 width:27px !important;height:27px !important;
 filter:drop-shadow(0 2px 1px rgba(214,240,255,.18)) drop-shadow(0 5px 4px rgba(0,0,0,.65)) !important;
}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-secondary"] p {color:#E7F1F8 !important;font-weight:500 !important;}
/* Common glass surfaces. Do not blur ancestor containers: editor overlays stay usable. */
.st-key-crm_header,.crm-kpi,[data-testid="stMetric"],.v4-kpi,
[class*="st-key-card_"],.st-key-pt_box,.st-key-kpi_box,
.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,
.st-key-v4_recent,.st-key-v4_status,.st-key-v4_shortcuts,
.st-key-v4_risk,.st-key-v4_selected_alert,.st-key-v4_dossier,
.st-key-v4_drilldown,[data-testid="stForm"],.crm-total>div {
 background:var(--sti-glass) !important;border:var(--sti-border) !important;
 box-shadow:var(--sti-shadow) !important;border-radius:13px !important;
 transform:none !important;
}
.st-key-crm_header {
 background:linear-gradient(110deg,rgba(16,36,52,.83),rgba(25,45,61,.58),rgba(155,155,142,.20)) !important;
 padding:9px 12px !important;margin-bottom:15px !important;
}
.crm-kpi,[data-testid="stMetric"],.v4-kpi {
 backdrop-filter:blur(18px) saturate(125%) !important;
 -webkit-backdrop-filter:blur(18px) saturate(125%) !important;
}
.crm-kpi .lbl,[data-testid="stMetricLabel"] p {color:#F0F6FB !important;text-shadow:0 2px 3px rgba(0,0,0,.65);}
.stApp:has(.crm-hero) .crm-kpi {
 min-height:clamp(182px,14vw,220px) !important;padding:14px 13px 91px !important;
}
.stApp:has(.crm-hero) .crm-kpi .ico {
 bottom:12px !important;right:calc(50% - 46px) !important;width:92px !important;height:85px !important;
 opacity:1 !important;transform:none !important;
 filter:drop-shadow(0 10px 5px rgba(0,9,18,.60)) drop-shadow(0 0 9px rgba(74,187,255,.30)) !important;
}
.stApp:has(.crm-hero) .crm-kpi::after {
 bottom:8px !important;height:10px !important;left:12% !important;right:12% !important;
 border:1px solid rgba(139,218,255,.55);border-radius:50%;
 background:linear-gradient(180deg,rgba(147,221,255,.40),rgba(13,56,91,.75)) !important;
 box-shadow:0 4px 0 rgba(13,42,63,.75),0 0 12px rgba(59,177,255,.45) !important;
 filter:none !important;
}
.crm-kpi::before,[data-testid="stMetric"]::before {animation:none !important;}
.crm-kpi:hover,[data-testid="stMetric"]:hover {transform:none !important;border-color:rgba(222,245,255,.8) !important;}
.crm-kpi .note {position:relative;z-index:1;}
.sti-date-pill {
 background:rgba(27,46,60,.57) !important;border:var(--sti-border) !important;
 box-shadow:var(--sti-shadow);color:#F1F7FC !important;border-radius:14px !important;
 padding:12px 16px !important;
}
/* Beveled blue controls; all remain original Streamlit widgets. */
.stApp button[data-testid="stBaseButton-secondary"],
.stApp button[data-testid="stBaseButton-secondaryFormSubmit"],
.stApp [data-testid="stDownloadButton"] button {
 background:linear-gradient(155deg,rgba(196,223,242,.18),rgba(13,35,53,.76) 65%) !important;
 border:1px solid rgba(203,232,252,.42) !important;border-radius:10px !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.38),inset 0 -1px 0 rgba(109,163,196,.25),0 3px 6px rgba(0,10,22,.22) !important;
 color:#EEF7FF !important;
}
[class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"] {
 background:transparent !important;border-color:transparent !important;box-shadow:none !important;
}
.stApp button[data-testid="stBaseButton-primary"],
.stApp button[data-testid="stBaseButton-primaryFormSubmit"],
[class*="st-key-sb_nav_"] button[data-testid="stBaseButton-primary"] {
 background:linear-gradient(110deg,#1256C8 0%,#167CF2 48%,#43B4FF 100%) !important;
 border:1px solid #8CDEFF !important;border-radius:10px !important;
 box-shadow:inset 0 1px 1px rgba(255,255,255,.55),inset 0 -2px 0 rgba(7,55,129,.65),0 0 0 1px rgba(45,117,255,.35),0 5px 17px rgba(13,101,255,.43),0 0 12px rgba(45,158,255,.28) !important;
}
.stApp button p {text-shadow:0 1px 2px rgba(0,10,26,.7);}
.stApp button:not(:disabled):hover {
 border-color:#B6E9FF !important;filter:brightness(1.08);
}
.stApp button:disabled {opacity:.48 !important;filter:none !important;}
/* Native tabs and segmented controls, including quotation / PO / stock screens. */
.stApp [data-baseweb="tab-list"] {
 gap:5px !important;padding:5px !important;border-radius:13px !important;
 background:rgba(12,29,43,.68) !important;border:1px solid rgba(211,235,249,.27) !important;
 box-shadow:inset 0 1px 4px rgba(0,0,0,.30) !important;overflow-x:auto !important;
}
.stApp button[data-baseweb="tab"] {
 height:auto !important;min-height:38px !important;padding:8px 16px !important;
 border-radius:9px !important;background:linear-gradient(180deg,rgba(187,214,235,.15),rgba(25,47,66,.45)) !important;
 color:#E5F0F9 !important;border:1px solid rgba(215,236,251,.20) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.21),0 2px 3px rgba(0,0,0,.25) !important;
 white-space:nowrap !important;
}
.stApp button[data-baseweb="tab"][aria-selected="true"],
.stApp [data-testid="stButtonGroup"] button[aria-pressed="true"] {
 background:linear-gradient(180deg,#39A8FF,#0968DC) !important;
 color:#FFFFFF !important;border:1px solid #9CE4FF !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.6),inset 0 -2px 0 #0C4B9A,0 3px 10px rgba(13,114,255,.45) !important;
}
.stApp [data-baseweb="tab-highlight"] {background:transparent !important;box-shadow:none !important;}
.stApp [data-baseweb="tab-border"] {background:transparent !important;}
.stApp [data-testid="stExpander"] details {
 background:linear-gradient(120deg,rgba(143,176,201,.18),rgba(12,32,48,.78)) !important;
 border:var(--sti-border) !important;border-radius:12px !important;box-shadow:var(--sti-shadow) !important;
}
.stApp [data-testid="stExpander"] summary {padding:10px 13px !important;color:#F0F7FF !important;}
.stApp [data-baseweb="input"],.stApp [data-baseweb="textarea"],
.stApp [data-baseweb="select"]>div {
 background:rgba(9,27,42,.88) !important;border:1px solid rgba(195,226,246,.42) !important;
 border-radius:9px !important;box-shadow:inset 0 2px 4px rgba(0,0,0,.24),0 1px 0 rgba(255,255,255,.12) !important;
}
.stApp input,.stApp textarea {color:#F2F8FF !important;text-shadow:none !important;}
.stApp input::placeholder,.stApp textarea::placeholder {color:#ADBFCE !important;opacity:1;}
.stApp [data-baseweb="input"]:focus-within,.stApp [data-baseweb="select"]>div:focus-within,
.stApp [data-baseweb="textarea"]:focus-within {
 border-color:#8CDFFF !important;box-shadow:0 0 0 2px rgba(46,160,255,.24) !important;
}
/* Opaque popovers preserve contrast over the bright office photograph. */
[data-testid="stPopoverBody"],[data-baseweb="popover"]>div,
[data-baseweb="menu"],[role="listbox"],[data-testid="stDialog"] [role="dialog"] {
 background:var(--apl-glass-solid) !important;color:#F1F7FD !important;
 border:1px solid rgba(193,227,249,.48) !important;
 box-shadow:0 12px 35px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.25) !important;
}
.stApp [data-testid="stDataFrame"],.stApp [data-testid="stDataEditor"] {
 background:rgba(12,31,47,.93) !important;border:1px solid rgba(200,231,249,.45) !important;
 border-radius:11px !important;box-shadow:inset 0 1px 0 rgba(255,255,255,.3),0 5px 14px rgba(0,0,0,.20) !important;
 transform:none !important;filter:none !important;backdrop-filter:none !important;
}
.stApp table {background:rgba(12,31,47,.92) !important;color:#EBF4FC !important;}
.stApp th {background:rgba(44,77,103,.90) !important;color:#EAF6FF !important;font-weight:600 !important;}
.stApp td,.stApp th {border-color:rgba(159,203,231,.20) !important;text-shadow:none !important;}
.stApp [data-testid="stCaptionContainer"] p,.crm-note,.v4-muted {color:#E1EAF2 !important;}
.stApp [data-testid="stMarkdownContainer"] p,
.sti-panel-meta,.v4-muted,.v4-notice,.crm-note,.crm-kpi .lbl,.crm-kpi .note {
 text-shadow:none !important;
}
.stApp [data-testid="stWidgetLabel"] p {color:#E4EFF8 !important;text-shadow:0 1px 3px #071724;}
.stApp [data-testid="stAlert"] {background:rgba(14,34,51,.93) !important;}
.stApp [data-testid="stVegaLiteChart"],.stApp [data-testid="stArrowVegaLiteChart"] {
 border-radius:12px;background:rgba(15,36,54,.83);border:1px solid rgba(204,231,248,.30);
}
[class*="st-key-dash_action_"] button,[class*="st-key-qa_"] button {
 background:var(--sti-glass) !important;border:var(--sti-border) !important;box-shadow:var(--sti-shadow) !important;
}
[class*="st-key-dash_action_"] button::before,[class*="st-key-qa_"] button::before {
 filter:drop-shadow(0 7px 4px rgba(0,0,0,.60)) drop-shadow(0 0 5px rgba(89,187,255,.25)) !important;
}
.stApp :where(button,input,textarea,select,a,summary):focus-visible {outline:2px solid #A9E8FF !important;outline-offset:3px;}

/* Executive metrics are legacy inline HTML; style their existing card nodes only. */
.stApp [data-testid="stMarkdownContainer"] div:is([style*="border-left:4px"],[style*="border-width: 1px 1px 1px 4px"]) {
 position:relative;min-height:185px;box-sizing:border-box;padding:13px 13px 85px !important;
 background:var(--sti-glass) !important;border:var(--sti-border) !important;
 box-shadow:var(--sti-shadow) !important;backdrop-filter:blur(18px) saturate(125%);
}
.stApp [data-testid="stMarkdownContainer"] div:is([style*="border-left:4px"],[style*="border-width: 1px 1px 1px 4px"])::after {
 content:"";position:absolute;pointer-events:none;bottom:13px;left:calc(50% - 35px);width:70px;height:64px;
 background:var(--apl-exec-icon,url('./app/static/3d/chart_up.png')) center/contain no-repeat;
 filter:drop-shadow(0 7px 4px rgba(0,0,0,.55)) drop-shadow(0 0 9px rgba(73,183,255,.32));
}
.stApp [data-testid="stMarkdownContainer"] div:is([style*="border-left:4px"],[style*="border-width: 1px 1px 1px 4px"])::before {
 content:"";position:absolute;pointer-events:none;bottom:9px;left:15%;right:15%;height:8px;
 background:linear-gradient(180deg,rgba(150,225,255,.52),rgba(18,60,90,.9));
 border:1px solid rgba(177,233,255,.65);border-radius:50%;box-shadow:0 3px 0 #19364B,0 0 9px rgba(61,174,255,.35);
}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(1) {--apl-exec-icon:url('./app/static/3d/moneybag.png');}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(2) {--apl-exec-icon:url('./app/static/3d/bank.png');}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(3) {--apl-exec-icon:url('./app/static/3d/truck.png');}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(4) {--apl-exec-icon:url('./app/static/3d/chart_up.png');}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(5) {--apl-exec-icon:url('./app/static/3d/target.png');}
.stApp button[data-testid="stBaseButton-segmented_control"],.stApp button[data-testid="stBaseButton-segmented_controlActive"] {
 min-height:34px !important;padding:6px 12px !important;border-radius:9px !important;
 background:linear-gradient(180deg,rgba(190,217,235,.19),rgba(15,35,52,.74)) !important;
 border:1px solid rgba(203,231,249,.32) !important;box-shadow:inset 0 1px 0 rgba(255,255,255,.30),0 2px 3px rgba(0,0,0,.25) !important;
}
.stApp button[data-testid="stBaseButton-segmented_controlActive"] {
 background:linear-gradient(180deg,#39A8FF,#0968DC) !important;border-color:#9CE4FF !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.6),inset 0 -2px 0 #0C4B9A,0 3px 10px rgba(13,114,255,.45) !important;
 color:#FFFFFF !important;
}


/* Shared 3x2 transparent 3D atlas, no image processing and no business data. */
.stApp .crm-kpi .ico {
 background-image:url('./app/static/ui/business-icons-atlas.png') !important;
 background-size:300% 200% !important;background-position:0% 0% !important;
 width:84px !important;height:84px !important;
}
.stApp .crm-kpi .ico[style*="chart_up"],.stApp .crm-kpi .ico[style*="chart.png"] {background-position:0% 100% !important;}
.stApp .crm-kpi .ico[style*="package"],.stApp .crm-kpi .ico[style*="truck"] {background-position:100% 0% !important;}
.stApp .crm-kpi .ico[style*="target"] {background-position:50% 100% !important;}
.stApp .crm-kpi .ico[style*="calendar"] {background-position:100% 100% !important;}
.stApp [data-testid="stMarkdownContainer"] div:is([style*="border-left:4px"],[style*="border-width: 1px 1px 1px 4px"])::after {
 background-image:url('./app/static/ui/business-icons-atlas.png') !important;
 background-size:300% 200% !important;background-position:var(--apl-atlas-position,0% 0%) !important;
 width:80px !important;height:80px !important;left:calc(50% - 40px) !important;
}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(1) {--apl-atlas-position:50% 0%;}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(2) {--apl-atlas-position:0% 0%;}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(3) {--apl-atlas-position:100% 0%;}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(4) {--apl-atlas-position:0% 100%;}
.stApp [data-testid="stMarkdownContainer"]>div[style*="grid-template-columns"]>div:nth-child(5) {--apl-atlas-position:50% 100%;}
.stApp [data-testid="stWidgetLabel"] {height:auto !important;min-height:20px;}
.stApp [data-testid="stWidgetLabel"] p {white-space:normal !important;overflow:visible !important;text-overflow:clip !important;line-height:1.35 !important;}

@media(max-width:768px) {
 .stApp.stApp {background-position:right center !important;background-attachment:scroll !important;}
 .crm-hero h1 {font-size:clamp(23px,5.7vw,32px) !important;}
 .crm-greet h1 {font-size:24px !important;}
 .stApp:has(.crm-hero) .crm-kpi {min-height:154px !important;padding:12px 10px 65px !important;}
 .stApp:has(.crm-hero) .crm-kpi .ico {width:60px !important;height:56px !important;right:calc(50% - 30px) !important;}
 .stApp button[data-baseweb="tab"] {padding:7px 12px !important;}
}
@media(prefers-reduced-motion:reduce) {
 .stApp *,.stApp *::before,.stApp *::after {animation:none !important;transition:none !important;}
 .stApp button:hover,.crm-kpi:hover {transform:none !important;}
}
/* Global material and navigation coverage, including V4-specific legacy selectors. */
html body .stApp.stApp [data-testid="stSidebar"] {
 background:linear-gradient(145deg,rgba(30,125,199,.76),rgba(13,67,119,.83) 55%,rgba(32,134,186,.68)) !important;
 border-right:1px solid rgba(159,228,255,.76) !important;
 box-shadow:inset -1px 0 0 rgba(225,249,255,.35),8px 0 26px rgba(9,58,108,.22) !important;
 backdrop-filter:blur(18px) saturate(140%) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"] {
 background:linear-gradient(120deg,rgba(66,167,239,.50),rgba(13,80,145,.80)) !important;
 border:1px solid rgba(139,219,255,.54) !important;
 box-shadow:inset 0 1px 0 rgba(217,247,255,.40),inset 0 -1px 0 rgba(44,137,213,.70),0 3px 8px rgba(5,46,91,.20) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"] p {
 color:#F2FAFF !important;
}
html body .stApp.stApp [data-testid="stSidebar"] .crm-sbgrp {color:#D6F2FF !important;}
html body .stApp.stApp :is(.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
 .st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,.st-key-v4_recent,
 .st-key-v4_status,.st-key-v4_shortcuts,.st-key-v4_risk,.st-key-v4_selected_alert,
 .st-key-v4_dossier,.st-key-v4_drilldown,[class*="st-key-card_"],[data-testid="stForm"],
 [data-testid="stVerticalBlockBorderWrapper"]) {
 background:var(--sti-glass) !important;border:var(--sti-border) !important;box-shadow:var(--sti-shadow) !important;
}
html body .stApp.stApp [data-testid="stSidebar"][aria-expanded="true"] {
 min-width:clamp(280px,17vw,340px) !important;max-width:clamp(280px,17vw,340px) !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button {
 display:flex !important;flex-wrap:nowrap !important;align-items:center !important;
 min-height:43px !important;height:auto !important;max-height:none !important;
 margin:1px 0 !important;padding:7px 12px !important;gap:0 !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button::before {
 width:27px !important;height:27px !important;flex:0 0 27px !important;margin-right:9px !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button :is(div,span) {
 min-width:0 !important;flex-shrink:1 !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button p {
 font-size:clamp(13px,.9vw,15px) !important;font-weight:500 !important;line-height:1.25 !important;
 white-space:nowrap !important;word-break:normal !important;overflow-wrap:normal !important;
 overflow:visible !important;text-overflow:clip !important;letter-spacing:normal !important;
}
html body .stApp.stApp [data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-primary"] p {font-weight:600 !important;}
@media(max-width:768px) {
 html body .stApp.stApp [data-testid="stSidebar"][aria-expanded="true"] {
  min-width:min(88vw,300px) !important;max-width:min(88vw,300px) !important;
 }
}
@media print {
 .stApp.stApp {background:#FFFFFF !important;color:#111827 !important;}
 .stApp h1,.stApp h2,.stApp h3 {text-shadow:none !important;color:#111827 !important;-webkit-text-fill-color:#111827 !important;}
}

</style>
"""
