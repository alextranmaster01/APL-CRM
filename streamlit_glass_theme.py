"""Visual-only Streamlit port of user ZIP APL-CRM-20261101(1).zip.
Source: web/app/globals.css, web/tailwind.config.js, web/components/Sidebar.tsx,
web/app/(app)/layout.tsx and web/app/(app)/page.tsx.
Render using st.html, never st.markdown. No workflow or database writes.
"""
STAGING_GLASS_CSS = r"""
<style id="sti-zip-vercel-glass-20261101">
:root {
 --sti-navy:#101E30;--sti-midnight:#0A1626;--sti-royal:#1479FF;
 --sti-electric:#2F9BFF;--sti-cyan:#58D5FF;--sti-ice:#BDEBFF;
 --sti-champagne:#E8C89D;--sti-gold:#F4C46A;--sti-ok:#26D991;
 --sti-warn:#FFB547;--sti-bad:#F45D67;--sti-ink:#F6FAFF;--sti-sub:#C3D2E2;
 --sti-glass:linear-gradient(135deg,rgba(210,230,245,.16),rgba(45,75,105,.18));
 --sti-border:1px solid rgba(225,245,255,.22);
 --sti-shadow:0 12px 32px rgba(0,12,30,.35),inset 0 1px 0 rgba(255,255,255,.30),inset 0 -1px 0 rgba(90,170,220,.14);
}
/* Background source: ZIP web/app/globals.css. ZIP has CSS skyline, no office photograph. */
.stApp {
 color:#F6FAFF !important;
 background:
  radial-gradient(900px 620px at 92% 0%,rgba(232,200,157,.30),transparent 60%),
  radial-gradient(1000px 600px at 5% -10%,rgba(47,155,255,.30),transparent 60%),
  radial-gradient(800px 600px at 60% 115%,rgba(88,213,255,.12),transparent 60%),
  url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 300' preserveAspectRatio='none'%3E%3Cpath fill='%238CB4F0' fill-opacity='.08' d='M0 300V170h60v-40h50v60h40V90h70v100h30v-60h60v-50h20v-30h30v80h50v100h40V120h80v70h30V60h25V30h30v30h25v130h40v-70h60v-40h40v110h50V100h70v90h40v-50h50v-90h20v-20h30v110h60v60h40V130h60v60h50v-80h40v80h45V150h55v150z'/%3E%3C/svg%3E") bottom/100% 34vh no-repeat,
  repeating-linear-gradient(90deg,transparent 0 15vw,rgba(189,235,255,.035) 15vw calc(15vw + 4px)),
  linear-gradient(180deg,#0E2036 0%,#0A1626 55%,#081120 100%) !important;
 background-attachment:fixed !important;
}
[data-testid="stMain"],[data-testid="stAppViewContainer"] {background:transparent !important;}
/* Vercel ZIP glass: 15-30% sheen, 24px blur, ice border and inset highlights.
   Never blur data-editor containers, which break Streamlit's fixed overlays. */
.st-key-crm_header,[data-testid="stMetric"],.crm-kpi,
[class*="st-key-qa_"] button,[class*="st-key-dash_action_"] button {
 background:var(--sti-glass) !important;
 backdrop-filter:blur(24px) saturate(150%) !important;
 -webkit-backdrop-filter:blur(24px) saturate(150%) !important;
 border:var(--sti-border) !important;
 border-radius:20px !important;
 box-shadow:var(--sti-shadow) !important;
}
[class*="st-key-card_"],[data-testid="stExpander"] details,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]),
.crm-total>div {
 background:var(--sti-glass) !important;
 border:var(--sti-border) !important;
 border-radius:20px !important;
 box-shadow:var(--sti-shadow) !important;
 transform:none !important;backdrop-filter:none !important;-webkit-backdrop-filter:none !important;
}
[class*="st-key-card_"] {position:relative !important;}
[class*="st-key-card_"]::before {
 content:"";position:absolute;inset:0;pointer-events:none;border-radius:inherit;
 background:linear-gradient(125deg,rgba(255,255,255,.12),transparent 45%,rgba(95,180,255,.05)) !important;
}
[class*="st-key-card_"]:hover {
 border-color:rgba(189,235,255,.42) !important;
 box-shadow:0 20px 40px rgba(0,12,30,.42),0 0 18px rgba(47,155,255,.16),inset 0 1px 0 rgba(255,255,255,.35) !important;
}
/* Left menu is identical in concept to ZIP: dynamic width 15.3vw; no dummy tabs. */
[data-testid="stSidebar"] {
 background:linear-gradient(180deg,#101E30,rgba(10,22,38,.95)) !important;
 border-right:1px solid rgba(255,255,255,.10) !important;
 box-shadow:10px 0 34px -14px rgba(0,0,0,.70) !important;
}
[data-testid="stSidebar"][aria-expanded="true"] {
 min-width:clamp(220px,15.3vw,320px) !important;
 max-width:clamp(220px,15.3vw,320px) !important;
}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:4px !important;}
.crm-sbbrand {
 padding:8px 7px 14px !important;font-size:clamp(20px,1.55vw,27px) !important;
 font-weight:800 !important;font-family:'Plus Jakarta Sans','Inter',sans-serif !important;
}
.crm-sbbrand .crm-logo {
 width:44px !important;height:44px !important;
 border-radius:12px !important;
 background:linear-gradient(135deg,rgba(47,155,255,.5),rgba(20,121,255,.2),rgba(88,213,255,.3)) !important;
 border:1px solid rgba(88,213,255,.4) !important;
 box-shadow:0 0 22px rgba(47,155,255,.35),inset 0 1px 0 rgba(255,255,255,.35) !important;
}
.crm-brand-txt b {
 background:linear-gradient(90deg,#2F9BFF,#58D5FF) !important;
 -webkit-background-clip:text !important;background-clip:text !important;color:transparent !important;
}
.crm-sbgrp {font-size:10.5px !important;color:rgba(195,210,226,.65) !important;letter-spacing:1.2px !important;padding:9px 10px 5px !important;}
[class*="st-key-sb_nav_"] button {
 min-height:43px !important;max-height:none !important;
 margin:1px 0 !important;padding:7px 12px !important;
 border-radius:12px !important;transform:none !important;
 transition:background .22s,border-color .22s,box-shadow .22s !important;
}
[class*="st-key-sb_nav_"] button::before {
 content:"";width:27px !important;height:27px !important;flex:none;margin-right:9px !important;
 background:var(--ico) center/contain no-repeat;
 filter:drop-shadow(0 3px 3px rgba(0,0,0,.45));
}
[class*="st-key-sb_nav_"] button p {font-size:clamp(13px,.9vw,15px) !important;line-height:1.25 !important;font-weight:500 !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-secondary"] {background:transparent !important;border:1px solid transparent !important;box-shadow:none !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-secondary"] p {color:#C3D2E2 !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-secondary"]:hover {background:rgba(47,155,255,.10) !important;}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primary"] {
 background:linear-gradient(180deg,#2F9BFF,#1479FF) !important;
 border:1px solid rgba(88,213,255,.50) !important;
 box-shadow:0 8px 22px -6px rgba(20,121,255,.85),0 0 18px rgba(88,213,255,.25),inset 0 1px 0 rgba(255,255,255,.35) !important;
}
[class*="st-key-sb_nav_"] [data-testid="stBaseButton-primary"] p {color:#F6FAFF !important;font-weight:600 !important;}
.st-key-crm_header {
 padding:7px 13px !important;margin:0 0 9px !important;border-radius:16px !important;
 background:linear-gradient(135deg,rgba(210,230,245,.13),rgba(45,75,105,.15)) !important;
}
.st-key-crm_global_search_trigger {min-width:190px !important;max-width:520px !important;flex:1 1 230px !important;}
.st-key-crm_global_search_trigger button {
 min-height:42px !important;display:flex !important;justify-content:flex-start !important;
 border-radius:999px !important;padding:4px 15px !important;
 border:1px solid rgba(189,235,255,.27) !important;
 background:rgba(10,22,38,.70) !important;box-shadow:inset 0 1px 0 rgba(255,255,255,.16) !important;
}
.st-key-crm_global_search_trigger button p {color:#C3D2E2 !important;white-space:nowrap !important;overflow:hidden;text-overflow:ellipsis;font-size:13px !important;}
.st-key-main_nav {min-width:160px !important;max-width:300px !important;}

/* KPI layout: exact ZIP idea of six compact cards with 3D image on a glow base. */
.stApp:has(.crm-hero) .crm-kpi {
 position:relative !important;overflow:hidden !important;
 min-height:clamp(156px,13vw,230px) !important;max-height:none !important;
 display:flex !important;flex-direction:column !important;
 padding:13px 11px 77px 14px !important;gap:5px !important;
}
.stApp:has(.crm-hero) .crm-kpi .lbl {
 font-size:clamp(11px,.88vw,15px) !important;font-weight:600 !important;color:#F6FAFF !important;
}
.stApp:has(.crm-hero) .crm-kpi .val {
 font-family:'Plus Jakarta Sans','Inter',sans-serif !important;
 font-size:clamp(20px,1.82vw,36px) !important;font-weight:800 !important;
 line-height:1.12 !important;letter-spacing:-.6px !important;
 color:#F6FAFF !important;white-space:normal !important;overflow-wrap:anywhere !important;
 text-shadow:none !important;
}
.stApp:has(.crm-hero) .crm-kpi .note {color:#C3D2E2 !important;font-size:clamp(10px,.74vw,13px) !important;}
.stApp:has(.crm-hero) .crm-kpi .note.good {color:#26D991 !important;}
.stApp:has(.crm-hero) .crm-kpi .note.warn {color:#FFB547 !important;}
.stApp:has(.crm-hero) .crm-kpi .note.bad {color:#F45D67 !important;}
.stApp:has(.crm-hero) .crm-kpi .ico {
 position:absolute !important;top:auto !important;bottom:9px !important;
 right:10px !important;transform:none !important;
 width:clamp(53px,6.2vw,120px) !important;height:clamp(53px,6.2vw,120px) !important;
 filter:drop-shadow(0 14px 14px rgba(0,0,0,.45)) drop-shadow(0 0 18px rgba(47,155,255,.30)) !important;
}
.stApp:has(.crm-hero) .crm-kpi::after {
 content:"";position:absolute;bottom:5px;left:13%;right:13%;
 height:15px;width:auto;pointer-events:none;border-radius:50%;
 background:radial-gradient(closest-side,rgba(88,213,255,.75),rgba(47,155,255,.25) 60%,transparent) !important;
 box-shadow:none !important;filter:blur(2px);
}
.stApp:has(.crm-hero) .crm-kpi:hover,[class*="st-key-dash_action_"] button:hover {
 transform:translateY(-4px) !important;
 border-color:rgba(189,235,255,.45) !important;
 box-shadow:0 20px 40px rgba(0,12,30,.45),0 0 24px rgba(47,155,255,.25),inset 0 1px 0 rgba(255,255,255,.4) !important;
}
.crm-hero h1 {
 font-family:'Plus Jakarta Sans','Inter',sans-serif !important;
 font-size:clamp(27px,2.5vw,56px) !important;font-weight:800 !important;
 color:#F6FAFF !important;-webkit-text-fill-color:#F6FAFF !important;
 text-shadow:0 2px 18px rgba(47,155,255,.35) !important;
}
.crm-hero .sti-greeting-sub {color:#C3D2E2;font-size:clamp(12px,1vw,18px);}
.crm-hero .sti-eyebrow {color:#BDEBFF;font-size:10px;}
.sti-date-pill {padding:9px 13px;border-radius:14px;border:var(--sti-border);background:var(--sti-glass);color:#C3D2E2;font-size:12px;}
.st-key-sti_dashboard_actions {gap:clamp(6px,.8vw,14px) !important;}
[class*="st-key-dash_action_"] {flex:1 1 0 !important;min-width:115px !important;}
[class*="st-key-dash_action_"] button {
 width:100%;min-height:clamp(84px,7vw,135px) !important;
 flex-direction:column !important;gap:5px !important;padding:10px 6px !important;
}
[class*="st-key-dash_action_"] button::before {
 content:"";width:clamp(40px,3.3vw,67px);height:clamp(40px,3.3vw,67px);
 background:var(--ico) center/contain no-repeat;flex:none;
 filter:drop-shadow(0 14px 14px rgba(0,0,0,.45)) drop-shadow(0 0 18px rgba(47,155,255,.30));
}
[class*="st-key-dash_action_"] button p {color:#F6FAFF !important;font-size:clamp(11px,.8vw,15px) !important;}
[class*="st-key-card_dash_"] {padding:16px 18px !important;min-height:clamp(250px,18vw,420px) !important;}
.sti-panel-h {font-size:clamp(14px,1vw,19px);font-weight:600;color:#F6FAFF;margin:0 0 9px;}
.sti-panel-meta {font-size:11px;color:#C3D2E2;}
.sti-alert-count {font-size:29px;font-weight:800;color:#F6FAFF;}
/* Preserve original Streamlit grid editing and popovers. */
[data-testid="stDataFrame"],[data-testid="stDataEditor"] {
 background:rgba(16,30,48,.81) !important;border:1px solid rgba(225,245,255,.22) !important;
 border-radius:13px !important;box-shadow:0 6px 18px rgba(0,12,30,.19) !important;
 transform:none !important;backdrop-filter:none !important;-webkit-backdrop-filter:none !important;
}
[data-baseweb="input"],[data-baseweb="select"]>div,[data-baseweb="textarea"] {background:rgba(17,27,42,.72) !important;border-color:rgba(189,235,255,.25) !important;}
[data-baseweb="input"]:focus-within,[data-baseweb="select"]>div:focus-within,[data-baseweb="textarea"]:focus-within {border-color:#58D5FF !important;box-shadow:0 0 0 2px rgba(47,155,255,.20) !important;}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"] {
 background:linear-gradient(180deg,#2F9BFF,#1479FF) !important;
 border:1px solid rgba(88,213,255,.46) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 4px 14px rgba(20,121,255,.29) !important;
}
[data-testid="stBaseButton-primary"] p,[data-testid="stBaseButton-primaryFormSubmit"] p {color:#F6FAFF !important;}
[data-baseweb="tab-highlight"] {background:#58D5FF !important;box-shadow:0 0 9px rgba(47,155,255,.35) !important;}
.stApp :where(button,input,textarea,select,a,summary):focus-visible {outline:2px solid #BDEBFF !important;outline-offset:2px;}
@media (min-width:1200px) {
 [data-testid="stSidebar"][aria-expanded="true"] {
  min-width:clamp(220px,15.3vw,320px) !important;max-width:clamp(220px,15.3vw,320px) !important;
 }
 .block-container {padding:2.8rem 1.6vw 2rem !important;}
}
@media (max-width:768px) {
 .stApp {background-attachment:scroll !important;}
 .block-container {padding:3.1rem .6rem 2rem !important;}
 [data-testid="stSidebar"][aria-expanded="true"] {min-width:min(80vw,300px) !important;max-width:min(80vw,300px) !important;}
 .st-key-crm_global_search_trigger {max-width:100% !important;flex:1 1 100% !important;}
 .crm-hero h1 {font-size:clamp(23px,5.7vw,32px) !important;}
 .stApp:has(.crm-hero) .crm-kpi {min-height:130px !important;padding:11px 9px 53px 12px !important;}
 .stApp:has(.crm-hero) .crm-kpi .ico {width:45px !important;height:45px !important;bottom:6px !important;}
 .stApp:has(.crm-hero) .crm-kpi .val {font-size:clamp(18px,4.5vw,24px) !important;}
 [class*="st-key-dash_action_"] {min-width:31% !important;flex:1 1 31% !important;}
 [class*="st-key-card_dash_"] {min-height:unset !important;padding:12px !important;}
}
@media (prefers-reduced-motion:reduce) {
 .block-container [data-testid="stElementContainer"] {animation:none !important;}
 .crm-kpi,[class*="st-key-dash_action_"] button {transition:none !important;transform:none !important;}
 .crm-kpi:hover,[class*="st-key-dash_action_"] button:hover {transform:none !important;}
}
</style>
""".strip()