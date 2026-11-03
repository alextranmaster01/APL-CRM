"""STI CRM / APL ERP Streamlit-only 3D Glass cinematic visual layer.

Presentation only. No Streamlit widget state, data access, auth, PO or financial logic.
Loaded after the application's legacy CSS, for dark UI only.
"""
STAGING_GLASS_CSS = "\n".join(line for line in r"""
<style id="sti-streamlit-glass-v1">
:root {
  --sti-navy:#101E30; --sti-midnight:#0A1626; --sti-royal:#1479FF;
  --sti-electric:#2F9BFF; --sti-cyan:#58D5FF; --sti-ice:#BDEBFF;
  --sti-silver:#D8E5EF; --sti-champagne:#E8C89D; --sti-gold:#F4C46A;
  --sti-success:#26D991; --sti-warn:#FFB547; --sti-danger:#F45D67;
  --sti-ink:#F6FAFF; --sti-sub:#C3D2E2;
  --crm-glass:rgba(145,183,217,.16);
  --crm-glass2:rgba(91,140,182,.20);
  --crm-glass-solid:rgba(16,30,48,.97);
  --crm-edge:rgba(225,245,255,.37);
  --crm-hi:rgba(255,255,255,.40);
  --crm-grid:rgba(189,235,255,.022);
  --crm-glow1:rgba(47,155,255,.31);
  --crm-glow2:rgba(88,213,255,.16);
  --crm-glow3:rgba(232,200,157,.13);
  --crm-sun:rgba(232,200,157,.36);
  --crm-mullion:rgba(189,235,255,.06);
  --crm-tshadow:0 2px 14px rgba(47,155,255,.23);
  --crm-shadow:0 12px 32px rgba(0,12,30,.35),inset 0 1px 0 rgba(255,255,255,.40),inset 0 -1px 0 rgba(88,213,255,.18);
  --crm-shadow-lg:0 20px 44px rgba(0,12,30,.43),0 0 24px rgba(47,155,255,.13),inset 0 1px 0 rgba(255,255,255,.46);
}
/* ATMOSPHERE: deep-blue architectural office, golden-hour sunlight, distant skyline.
   Decorative only: no financial data or embedded numbers. */
.stApp {
  color:var(--sti-ink) !important;
  background-color:#0A1626 !important;
  background-image:
    radial-gradient(ellipse 46% 38% at 92% 5%,rgba(250,213,161,.43),rgba(232,200,157,.15) 48%,transparent 80%),
    linear-gradient(118deg,transparent 48%,rgba(241,203,154,.10) 68%,transparent 89%),
    radial-gradient(ellipse 66% 52% at 2% -3%,rgba(47,155,255,.34),transparent 72%),
    radial-gradient(ellipse 60% 48% at 59% 118%,rgba(88,213,255,.11),transparent 75%),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 350' preserveAspectRatio='none'%3E%3Cpath fill='%234F7798' fill-opacity='.18' d='M0 350V205h60v-44h47v75h48V115h72v113h35v-68h61v-80h29v-45h30v148h45v75h54V146h71v74h26V84h27V35h33v40h27v130h46v-66h70v-54h36v141h55V138h73v84h39v-53h60v-95h28V48h30v118h55v61h43v-62h60v53h54v-81h47v96h43v-48h49v165z'/%3E%3Cpath fill='%2308172A' fill-opacity='.50' d='M0 350v-72h120v-39h46v70h67v-80h53v93h91v-61h64v61h75v-92h47v76h73v-65h43v81h69v-48h75v63h82v-94h53v87h69v-81h60v87h88v-73h60v77h70v-62h66v74z'/%3E%3C/svg%3E"),
    repeating-linear-gradient(90deg,transparent 0,transparent calc(24vw - 3px),rgba(189,235,255,.055) calc(24vw - 2px),rgba(189,235,255,.075) 24vw),
    linear-gradient(180deg,#142A44 0%,#10233C 38%,#0A1626 80%,#071321 100%) !important;
  background-position:center,center,center,center,center bottom,center,center !important;
  background-size:auto,auto,auto,auto,100% 38vh,auto,auto !important;
  background-repeat:no-repeat,no-repeat,no-repeat,no-repeat,no-repeat,repeat,no-repeat !important;
  background-attachment:fixed !important;
}
[data-testid="stMain"],[data-testid="stAppViewContainer"] {background:transparent !important;}
/* GLASS: only apply backdrop blur to isolated containers.
   DO NOT blur or transform chart/dataframe/editor wrappers: fixed overlays break. */
.st-key-crm_header {
  background:linear-gradient(133deg,rgba(216,229,239,.26),rgba(45,75,105,.24)) !important;
  border:1px solid rgba(225,245,255,.42) !important;
  border-radius:20px !important;
  backdrop-filter:blur(24px) saturate(150%) !important;
  -webkit-backdrop-filter:blur(24px) saturate(150%) !important;
  box-shadow:0 12px 32px rgba(0,12,30,.29),inset 0 1px 0 rgba(255,255,255,.43) !important;
}
[class*="st-key-card_"],[data-testid="stExpander"] details,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]),
.crm-total > div {
  background:
    linear-gradient(133deg,rgba(216,229,239,.24),rgba(45,75,105,.23)),
    linear-gradient(15deg,rgba(7,20,38,.31),transparent 75%) !important;
  border:1px solid rgba(225,245,255,.30) !important;
  border-radius:19px !important;
  box-shadow:0 12px 32px rgba(0,12,30,.28),inset 0 1px 0 rgba(255,255,255,.31),inset 0 -1px 0 rgba(88,213,255,.12) !important;
}
[class*="st-key-card_"]::before {
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.77),rgba(88,213,255,.36),transparent) !important;
}
[class*="st-key-card_"]:hover,[data-testid="stExpander"] details:hover {
  border-color:rgba(189,235,255,.48) !important;
  box-shadow:var(--crm-shadow-lg) !important;
}
[data-testid="stMetric"],.crm-kpi {
  background:
    radial-gradient(ellipse 74% 81% at 104% 99%,rgba(88,213,255,.14),transparent 70%),
    linear-gradient(134deg,rgba(216,229,239,.29),rgba(84,132,171,.18) 48%,rgba(45,75,105,.23)) !important;
  backdrop-filter:blur(20px) saturate(145%);
  -webkit-backdrop-filter:blur(20px) saturate(145%);
  border:1px solid rgba(225,245,255,.41) !important;
  border-radius:20px !important;
  box-shadow:0 14px 32px rgba(0,12,30,.34),inset 0 1px 0 rgba(255,255,255,.46),inset 0 -1px 0 rgba(88,213,255,.15) !important;
}
[data-testid="stMetric"]::after,.crm-kpi::after {
  background:linear-gradient(90deg,transparent,rgba(88,213,255,.85),rgba(244,196,106,.40),transparent) !important;
}
[data-testid="stMetric"]:hover,.crm-kpi:hover {
  transform:translateY(-3px) !important;
  border-color:rgba(189,235,255,.60) !important;
  box-shadow:0 19px 42px rgba(0,12,30,.43),0 0 18px rgba(47,155,255,.17),inset 0 1px 0 rgba(255,255,255,.47) !important;
}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *,.crm-kpi .val {
  color:var(--sti-ink) !important;
  font-variant-numeric:tabular-nums;
  text-shadow:0 2px 14px rgba(0,24,57,.25) !important;
  overflow-wrap:anywhere;
}
[data-testid="stMetricLabel"] p,.crm-kpi .lbl {color:var(--sti-sub) !important;}
.crm-kpi .note.good {color:var(--sti-success) !important;}
.crm-kpi .note.warn {color:var(--sti-warn) !important;}
.crm-kpi .note.bad {color:var(--sti-danger) !important;}
/* BLUE METALLIC NAVIGATION */
[data-testid="stSidebar"] {
  background:
    radial-gradient(ellipse 110% 55% at 0% -12%,rgba(47,155,255,.19),transparent 76%),
    linear-gradient(180deg,#101E30 0%,#0A1626 100%) !important;
  border-right:1px solid rgba(189,235,255,.22) !important;
  box-shadow:10px 0 34px rgba(0,6,18,.30) !important;
}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primary"],
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primaryFormSubmit"] {
  background:linear-gradient(130deg,#2F9BFF 0%,#1479FF 72%,#1658B5 100%) !important;
  border:1px solid rgba(189,235,255,.67) !important;
  box-shadow:0 8px 22px rgba(20,121,255,.47),0 0 17px rgba(88,213,255,.18),inset 0 1px 0 rgba(255,255,255,.48) !important;
}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primary"] p {color:#fff !important;text-shadow:none !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-secondary"]:hover {
  background:rgba(47,155,255,.13) !important;
  border-color:rgba(189,235,255,.26) !important;
}
.crm-logo {
  border-color:rgba(189,235,255,.66) !important;
  background:linear-gradient(135deg,rgba(88,213,255,.54),rgba(20,121,255,.28) 60%,rgba(10,22,38,.34)) !important;
  box-shadow:0 9px 22px rgba(20,121,255,.25),inset 0 1px 0 rgba(255,255,255,.49) !important;
}
/* INTERACTIVE CONTROLS: royal blue primary, legible white text; safe form inputs. */
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"] {
  background:linear-gradient(180deg,#2F9BFF 0%,#1479FF 74%,#0D60CF 100%) !important;
  color:#fff !important;
  border:1px solid rgba(189,235,255,.40) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.46),0 8px 20px rgba(20,121,255,.23) !important;
}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p {color:#fff !important;text-shadow:none !important;}
[data-testid="stBaseButton-primary"]:hover,[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background:linear-gradient(180deg,#58D5FF,#1479FF) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.47),0 13px 24px rgba(20,121,255,.31) !important;
}
[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-secondaryFormSubmit"],
[data-testid="stPopoverButton"],div.stPopover > div > button {
  background:linear-gradient(137deg,rgba(216,229,239,.20),rgba(45,75,105,.23)) !important;
  border:1px solid rgba(225,245,255,.30) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 4px 12px rgba(0,12,30,.19) !important;
  color:var(--sti-ink) !important;
}
[class*="st-key-qa_"] button {
  background:
    radial-gradient(ellipse at 50% 110%,rgba(47,155,255,.19),transparent 69%),
    linear-gradient(137deg,rgba(216,229,239,.25),rgba(45,75,105,.20)) !important;
  border:1px solid rgba(225,245,255,.39) !important;
  border-radius:18px !important;
  box-shadow:0 12px 28px rgba(0,12,30,.31),inset 0 1px 0 rgba(255,255,255,.36) !important;
}
[class*="st-key-qa_"] button:hover {transform:translateY(-4px) !important;border-color:rgba(189,235,255,.61) !important;box-shadow:var(--crm-shadow-lg) !important;}
/* Tables must be opaque enough to read and must never receive backdrop-filter. */
[data-testid="stDataFrame"],[data-testid="stDataEditor"] {
  background:rgba(16,30,48,.81) !important;
  border:1px solid rgba(189,235,255,.33) !important;
  box-shadow:0 7px 22px rgba(0,12,30,.22),inset 0 1px 0 rgba(255,255,255,.11) !important;
  transform:none !important;
  backdrop-filter:none !important;
  -webkit-backdrop-filter:none !important;
}
[data-baseweb="input"],[data-baseweb="select"] > div,[data-baseweb="textarea"] {
  background:rgba(10,22,38,.88) !important;
  border-color:rgba(189,235,255,.30) !important;
  color:var(--sti-ink) !important;
}
[data-baseweb="input"]:focus-within,[data-baseweb="select"] > div:focus-within,[data-baseweb="textarea"]:focus-within {
  border-color:var(--sti-cyan) !important;
  box-shadow:inset 0 1px 4px rgba(0,0,0,.19),0 0 0 3px rgba(47,155,255,.22) !important;
}
div.st-key-quote_mode div[role="radiogroup"] > label:has(input:checked) {
  background:linear-gradient(180deg,#2F9BFF,#1479FF) !important;
}
div.st-key-quote_mode div[role="radiogroup"] > label:has(input:checked) p {color:#fff !important;}
[data-baseweb="tab-highlight"] {background:linear-gradient(90deg,#58D5FF,#1479FF) !important;box-shadow:0 0 12px rgba(88,213,255,.36) !important;}
[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"],.crm-sub {color:var(--sti-sub) !important;}
.crm-sec h2,.crm-greet h1 {color:var(--sti-ink) !important;}
.crm-eyebrow {color:var(--sti-cyan) !important;}
/* KPI/chart decorative icons are already served by static/3d: no new network assets. */
.crm-kpi .ico,[class*="st-key-tk_"]::after,[class*="st-key-qa_"] button::before {
  filter:drop-shadow(0 11px 11px rgba(0,0,0,.42)) drop-shadow(0 0 13px rgba(47,155,255,.26)) !important;
}
/* Accessibility and performance. */
:where(button,input,textarea,select,a,summary):focus-visible {
  outline:2px solid var(--sti-ice) !important;outline-offset:2px;
}
@supports not ((-webkit-backdrop-filter:blur(1px)) or (backdrop-filter:blur(1px))) {
  .st-key-crm_header,[data-testid="stMetric"],.crm-kpi {background:rgba(16,30,48,.95) !important;}
}
@media (min-width:1200px) {
  [data-testid="stSidebar"][aria-expanded="true"] {min-width:248px !important;max-width:248px !important;}
}
@media (max-width:768px) {
  .stApp {background-image:
    radial-gradient(ellipse 70% 30% at 100% 0%,rgba(232,200,157,.23),transparent 77%),
    radial-gradient(ellipse 85% 40% at 0% 0%,rgba(47,155,255,.22),transparent 75%),
    linear-gradient(180deg,#142840,#0A1626) !important;
    background-attachment:scroll !important;background-size:auto !important;
  }
  .st-key-crm_header {padding:8px 10px !important;border-radius:14px !important;backdrop-filter:blur(16px) !important;-webkit-backdrop-filter:blur(16px) !important;}
  [data-testid="stMetric"],.crm-kpi {border-radius:14px !important;padding:11px !important;backdrop-filter:blur(14px) !important;-webkit-backdrop-filter:blur(14px) !important;}
  .crm-kpi {padding-right:48px !important;}
  [data-testid="stMetricValue"],[data-testid="stMetricValue"] *,.crm-kpi .val {font-size:clamp(18px,4.6vw,25px) !important;white-space:normal !important;}
  [class*="st-key-qa_"] button {min-height:84px !important;}
  [data-testid="stMetric"]:hover,.crm-kpi:hover,[class*="st-key-qa_"] button:hover {transform:none !important;}
}
@media (max-width:360px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .crm-kpi) > [data-testid="stColumn"] {
    flex:1 1 100% !important;min-width:100% !important;width:100% !important;
  }
}
@media (prefers-reduced-motion:reduce) {
  .block-container [data-testid="stElementContainer"] {animation:none !important;}
  [data-testid="stMetric"],.crm-kpi,[class*="st-key-qa_"] button {transition:none !important;transform:none !important;}
  [data-testid="stMetric"]:hover,.crm-kpi:hover,[class*="st-key-qa_"] button:hover {transform:none !important;}
}
</style>
""".splitlines() if line.strip())


# Reference layout overlay: no new business page names, routes, or state.
STAGING_GLASS_CSS += "\n".join(line for line in r"""
<style id="sti-ui-layout-20261103">
/* Exact visual direction from user's reference: sunset office / warm-blue glass.
   Keep all interactive cells untransformed and opaque to protect editing. */
.stApp {
 background-image:
   linear-gradient(112deg,rgba(5,17,33,.58) 0%,rgba(7,25,43,.16) 40%,rgba(250,214,157,.13) 80%,rgba(255,214,147,.15) 100%),
   radial-gradient(ellipse 48% 48% at 95% 6%,rgba(255,229,177,.69),rgba(250,192,115,.16) 40%,transparent 82%),
   radial-gradient(ellipse 50% 62% at 7% 6%,rgba(42,133,224,.32),transparent 83%),
   repeating-linear-gradient(90deg,transparent 0,transparent calc(18vw - 3px),rgba(25,50,71,.23) calc(18vw - 2px),rgba(157,204,237,.20) calc(18vw - 1px),rgba(32,56,72,.26) 18vw),
   url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1500 350' preserveAspectRatio='none'%3E%3Cpath fill='%233F6882' fill-opacity='.28' d='M0 350V180h60v-22h42v115h49v-135h51v104h28v-65h64v-44h44v129h62v-90h65v99h40v-150h32v-40h30v175h61v-98h41v-48h39v159h46v-98h65v100h43v-151h62v126h65v-81h51v60h38v-113h57v93h49v-135h74v91h60v-58h44v139h63v-83h45v168z'/%3E%3Cpath fill='%230D2237' fill-opacity='.43' d='M0 350v-67h103v-45h52v65h79v-91h73v106h50v-60h63v55h71v-89h54v89h56v-45h91v60h70v-89h45v78h69v-54h65v75h67v-60h72v77h63v-91h42v100z'/%3E%3C/svg%3E"),
   linear-gradient(180deg,#102944 0%,#15304A 35%,#1D3447 55%,#0A1626 100%) !important;
 background-position:center,center,center,center,center bottom,center !important;
 background-size:cover,cover,cover,auto,100% 42vh,cover !important;
 background-repeat:no-repeat,no-repeat,no-repeat,repeat,no-repeat,no-repeat !important;
 background-attachment:fixed !important;
}
/* Subtle luminous edges; panels keep native Streamlit widgets functional. */
[class*="st-key-card_"],[data-testid="stExpander"] details,[data-testid="stMetric"],.crm-kpi,.st-key-crm_header {
 border:1px solid rgba(217,240,255,.43) !important;
 box-shadow:0 14px 30px rgba(0,13,31,.29),inset 0 1px 0 rgba(255,255,255,.48),inset 0 -1px 0 rgba(106,215,255,.16) !important;
}
.st-key-crm_header {
 border-radius:16px !important;
 padding:10px 14px !important;
 background:linear-gradient(130deg,rgba(6,23,40,.69),rgba(22,58,84,.42)) !important;
 position:relative;z-index:3;
}
.st-key-crm_header [data-testid="stHorizontalBlock"] {gap:8px !important;}
.st-key-crm_global_search_trigger button {
 border:1px solid rgba(218,237,251,.58) !important;
 border-radius:999px !important;
 background:linear-gradient(180deg,rgba(7,26,45,.94),rgba(11,33,53,.75)) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.23),0 6px 15px rgba(2,8,21,.19) !important;
 min-height:39px !important;
 justify-content:flex-start !important;
 padding:0 16px !important;
 white-space:nowrap;
}
.st-key-crm_global_search_trigger button p {
 font-size:13px !important;color:#D8E5EF !important;
 text-overflow:ellipsis;overflow:hidden;
}
.st-key-crm_global_search_trigger {min-width:clamp(180px,27vw,470px) !important;max-width:470px;}
.st-key-main_nav {min-width:160px !important;}
/* Left navigation: actual role-authorized pages only, each with real callback. */
[data-testid="stSidebar"] {
 background:
   linear-gradient(180deg,rgba(5,18,33,.90),rgba(11,26,44,.94) 52%,rgba(12,22,36,.98)),
   radial-gradient(ellipse at 20% 15%,rgba(47,155,255,.25),transparent 65%) !important;
}
[data-testid="stSidebar"][aria-expanded="true"] {min-width:242px !important;max-width:242px !important;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:3px;}
[data-testid="stSidebar"] .crm-sbbrand {font-size:23px;font-weight:800;padding:8px 8px 14px;}
[data-testid="stSidebar"] .crm-sbgrp,[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {font-size:10px !important;letter-spacing:.75px;}
[class*="st-key-sb_nav_"] button {
 min-height:43px !important;max-height:48px !important;
 padding:5px 11px !important;border-radius:12px !important;
 margin:1px 0 !important;
}
[class*="st-key-sb_nav_"] button p {font-size:13.5px !important;line-height:1.2 !important;}
[class*="st-key-sb_nav_"] button::before {width:23px !important;height:23px !important;margin-right:10px !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primary"] {
 background:linear-gradient(105deg,#1654C6,#298AF9 70%,#35A9FF) !important;
 box-shadow:0 0 19px rgba(47,155,255,.54),inset 0 1px 0 rgba(255,255,255,.54) !important;
}
/* Welcome and dashboard: same hierarchy as screenshot, while retaining real metrics. */
.crm-hero {margin:4px 0 14px;}
.crm-hero h1 {font-family:'Plus Jakarta Sans','Inter',sans-serif !important;font-weight:800 !important;font-size:clamp(27px,2.7vw,41px) !important;margin:0 0 2px !important;letter-spacing:-1px !important;}
.crm-hero .sti-greeting-sub {font-size:13.5px;color:#DFEAF3;}
.crm-hero .sti-eyebrow {font:600 11px 'IBM Plex Mono',monospace;color:#7ECAFF;letter-spacing:1px;text-transform:uppercase;}
.sti-date-pill {background:rgba(10,26,45,.39);border:1px solid rgba(232,243,255,.36);border-radius:15px;padding:7px 12px;margin-bottom:6px;font-size:12px;color:#F6FAFF;text-align:center;white-space:nowrap;}
.sti-date-pill b {font-size:14px;color:#fff;}
.st-key-sti_dashboard_actions {gap:9px !important;}
[class*="st-key-dash_action_"] button {
 min-height:82px !important;
 display:flex !important;flex-direction:column !important;
 justify-content:center !important;gap:7px !important;
 background:linear-gradient(144deg,rgba(167,209,239,.29),rgba(15,46,72,.50)) !important;
 border:1px solid rgba(225,245,255,.51) !important;border-radius:16px !important;
 box-shadow:0 11px 26px rgba(0,13,31,.28),inset 0 1px 0 rgba(255,255,255,.44) !important;
}
[class*="st-key-dash_action_"] button::before {
 content:"";height:30px;width:30px;flex-shrink:0;
 background:var(--ico) center / contain no-repeat;
 filter:drop-shadow(0 5px 4px rgba(0,11,26,.56));
}
[class*="st-key-dash_action_"] button p {font-size:12px !important;color:#F6FAFF !important;line-height:1.15;}
[class*="st-key-dash_action_"] button:hover {transform:translateY(-2px) !important;border-color:#9ADFFF !important;}
.st-key-card_dash_sales_trend,.st-key-card_dash_order_status,.st-key-card_dash_top_customers,
.st-key-card_dash_recent_orders,.st-key-card_dash_tracking,.st-key-card_dash_activity {
 min-height:306px;
 padding:14px !important;
 background:linear-gradient(138deg,rgba(22,54,82,.49),rgba(7,27,45,.61)) !important;
 border:1px solid rgba(225,245,255,.40) !important;
}
.st-key-card_dash_sales_trend {min-height:332px;}
.st-key-card_dash_sales_trend [data-testid="stAltairChart"] {min-height:190px;}
[class*="st-key-card_dash_"] [data-testid="stVerticalBlock"] {gap:.5rem !important;}
.sti-panel-h {font-size:15px;color:#F6FAFF;font-weight:700;margin:1px 0 8px;}
.sti-panel-meta {font-size:11px;color:#C3D2E2;}
.sti-alert-count {color:#58D5FF;font-size:25px;font-weight:800;font-variant-numeric:tabular-nums;}
/* KPI dimensions remain auto for non-dashboard tabs to avoid row-height regression. */
.stApp:has(.crm-hero) .crm-kpi {min-height:148px !important;max-height:210px !important;padding:15px 75px 15px 17px !important;}
.stApp:has(.crm-hero) .crm-kpi .val {font-size:clamp(21px,1.8vw,34px) !important;}
.stApp:has(.crm-hero) .crm-kpi .ico {width:clamp(46px,4.6vw,82px);height:clamp(46px,4.6vw,82px);}
.stApp:has(.crm-hero) [data-testid="stHorizontalBlock"] {align-items:stretch;}
/* Opaque editor/data tables to preserve grid focus, popovers and dropdowns. */
[data-testid="stDataFrame"],[data-testid="stDataEditor"],[data-baseweb="popover"] {transform:none !important;backdrop-filter:none !important;}
[data-testid="stDataFrame"],[data-testid="stDataEditor"] {background:rgba(10,26,43,.89) !important;}
@media (max-width:1199px) {
 .st-key-crm_global_search_trigger {min-width:160px !important;max-width:260px;}
 [data-testid="stSidebar"][aria-expanded="true"] {min-width:220px !important;max-width:220px !important;}
}
@media (max-width:768px) {
 .stApp {background-image:radial-gradient(ellipse at 100% 0,rgba(243,204,143,.24),transparent 54%),linear-gradient(180deg,#15304B,#091729) !important;background-attachment:scroll !important;}
 .st-key-crm_global_search_trigger {min-width:0 !important;max-width:100% !important;flex:1 1 100%;}
 .st-key-crm_global_search_trigger button p {max-width:100%;font-size:12px !important;}
 .crm-hero h1 {font-size:clamp(24px,6vw,33px) !important;}
 .stApp:has(.crm-hero) .crm-kpi {min-height:120px !important;max-height:none !important;padding:10px 49px 10px 11px !important;}
 .stApp:has(.crm-hero) .crm-kpi .ico {width:38px;height:38px;}
 [class*="st-key-dash_action_"] {min-width:31% !important;flex:1 1 31% !important;}
 [class*="st-key-dash_action_"] button {min-height:74px !important;}
 [class*="st-key-card_dash_"] {min-height:unset !important;}
}
@media (prefers-reduced-motion:reduce) {[class*="st-key-dash_action_"] button {transition:none !important;transform:none !important;}}
</style>
""".splitlines() if line.strip())
