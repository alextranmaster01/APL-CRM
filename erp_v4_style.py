"""Staging V4 visual layer. No business/DB logic; cascades AFTER ZIP Glass theme."""
V4_STYLE = r"""
<style id="apl-v4-command-center">
/* One-line global header. No fake search, no huge framed empty area. */
.st-key-crm_header{
  margin:0 0 9px !important;padding:5px 9px !important;
  min-height:0 !important;height:auto !important;max-height:none !important;
  border-radius:14px !important;
  background:linear-gradient(135deg,rgba(210,230,245,.12),rgba(36,64,92,.16)) !important;
  border:1px solid rgba(189,235,255,.24) !important;
}
.st-key-crm_header [data-testid="stVerticalBlock"] {gap:0 !important;min-height:0 !important;}
.st-key-crm_header [data-testid="stHorizontalBlock"]{
  display:flex !important;align-items:center !important;flex-wrap:nowrap !important;
  min-height:0 !important;gap:6px !important;
}
.st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{
  min-width:0 !important;width:auto !important;order:initial !important;
  align-self:center !important;display:flex !important;flex-direction:column !important;
}
.st-key-crm_header button{
  min-height:34px !important;max-height:38px !important;
  padding:4px 9px !important;white-space:nowrap !important;
}
.st-key-crm_header button p{font-size:12px !important;white-space:nowrap !important;}
.st-key-crm_header [data-testid="stPopover"] button{white-space:nowrap !important;}
.v4-head-location{
  font-size:12px;color:#E9F5FF;overflow:hidden;text-overflow:ellipsis;
  white-space:nowrap;line-height:34px;font-weight:600;
}
.st-key-v4_menu_panel{
  max-width:400px !important;max-height:64vh !important;
  overflow-y:auto !important;overscroll-behavior:contain;
  background:linear-gradient(150deg,rgba(24,54,86,.96),rgba(7,22,40,.98)) !important;
  border:1px solid rgba(189,235,255,.28) !important;
  border-radius:16px !important;padding:10px 12px !important;
  margin:0 0 10px !important;box-shadow:0 12px 28px rgba(0,0,0,.28) !important;
}
.st-key-v4_menu_panel button{min-height:31px !important;padding:4px 10px !important;}
.st-key-v4_menu_panel [data-testid="stVerticalBlock"]{gap:3px !important;}
/* Only V4 content: retain ZIP dark navy, genuine 3D glass sheen. */
.st-key-v4_command_home{padding:0 !important;}
.st-key-v4_command_home [data-testid="stVerticalBlock"]{gap:.55rem !important;}
.v4-welcome{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 8px;}
.v4-welcome h1{margin:2px 0 0 !important;font-size:clamp(21px,2vw,31px) !important;
  color:#F6FAFF !important;-webkit-text-fill-color:#F6FAFF !important;}
.v4-eyebrow{font-size:10px;color:#7BD9FF;letter-spacing:1.1px;font-weight:700;}
.v4-muted,.v4-date{font-size:12px;color:#C3D2E2;}
.v4-date{white-space:nowrap;}
.st-key-v4_kpi_row [data-testid="stHorizontalBlock"]{gap:9px !important;}
.v4-kpi{
  min-width:0;min-height:106px;padding:14px 16px;margin:0 0 8px;
  display:flex;flex-direction:column;gap:5px;
  background:linear-gradient(145deg,rgba(145,213,255,.17),rgba(32,55,98,.18) 60%,rgba(10,22,38,.83));
  border:1px solid rgba(189,235,255,.25);border-radius:15px;
  box-shadow:0 9px 22px rgba(0,10,32,.28),inset 0 1px 0 rgba(255,255,255,.23);
}
.v4-kpi small{font-size:12px;color:#D7E8F6;line-height:1.15;}
.v4-kpi strong{font-size:clamp(18px,1.45vw,27px);font-weight:750;color:#F6FAFF;letter-spacing:-.4px;}
.v4-kpi span{font-size:10.5px;color:#C3D2E2;line-height:1.3;}
.v4-kpi.v4-teal{border-bottom:2px solid rgba(56,220,190,.65);}
.v4-kpi.v4-violet{border-bottom:2px solid rgba(166,120,255,.65);}
.v4-kpi.v4-green{border-bottom:2px solid rgba(69,226,134,.65);}
.v4-kpi.v4-blue{border-bottom:2px solid rgba(85,168,255,.7);}
.v4-kpi.v4-purple{border-bottom:2px solid rgba(151,139,250,.7);}
.v4-kpi.v4-red{border-bottom:2px solid rgba(245,93,103,.7);}
.st-key-v4_priority,.st-key-v4_my_today,.st-key-v4_workflow,
.st-key-v4_tracking,.st-key-v4_customer_share,.st-key-v4_fin_trend,
.st-key-v4_recent,.st-key-v4_status,.st-key-v4_shortcuts{
  padding:12px 14px !important;margin:0 0 9px !important;border-radius:17px !important;
  background:linear-gradient(130deg,rgba(55,102,158,.20),rgba(10,27,51,.76)) !important;
  border:1px solid rgba(189,235,255,.26) !important;
  box-shadow:0 10px 27px rgba(0,12,30,.27),inset 0 1px 0 rgba(255,255,255,.22) !important;
}
.st-key-v4_command_home h3{font-size:15px !important;font-weight:700 !important;margin:0 0 4px !important;}
.st-key-v4_command_home .stButton button{font-size:12px !important;min-height:34px !important;padding:4px 9px !important;}
.st-key-v4_priority .stButton button p{font-size:11.5px !important;}
.v4-task{display:flex;flex-direction:column;gap:4px;padding:6px 1px;}
.v4-task b{font-size:12.5px;color:#F6FAFF;font-weight:600;}
.v4-task small{font-size:10.5px;color:#C3D2E2;line-height:1.35;}
[class*="st-key-v4_alert_line_"]{
  border-bottom:1px solid rgba(189,235,255,.12);padding:2px 0 !important;
}
.v4-notice{font-size:12px;padding:7px 1px;border-bottom:1px solid rgba(189,235,255,.12);color:#D8E9F8;}
.st-key-v4_command_home [data-testid="stCaptionContainer"] p{font-size:11.5px !important;line-height:1.35 !important;}
/* Avoid the old theme's exaggerated KPI heights in the command center. */
.stApp:has(.v4-welcome) .v4-kpi{max-height:160px !important;}
@media (max-width:1000px){
  .st-key-crm_header [data-testid="stHorizontalBlock"]{
    flex-wrap:nowrap !important;gap:4px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{
    flex:0 0 auto !important;width:auto !important;min-width:0 !important;order:initial !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(n+2):nth-child(-n+5){
    display:none !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(6){
    flex:1 1 0 !important;
  }
  .st-key-crm_header button{padding:4px 6px !important;}
  .v4-kpi{min-height:91px;padding:10px !important;}
  .v4-welcome h1{font-size:21px !important;}
}
@media (max-width:600px){
  .st-key-crm_header{padding:4px 5px !important;margin-bottom:5px !important;}
  .st-key-crm_header [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;}
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1){
    flex:0 0 112px !important;width:112px !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(6){
    flex:1 1 0 !important;min-width:0 !important;
  }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(7),
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(8){
    flex:0 0 auto !important;
  }
  .v4-head-location{font-size:11px;}
  .v4-date{display:none;}
  .v4-welcome h1{font-size:19px !important;}
  .v4-kpi strong{font-size:19px;}
  .st-key-v4_command_home [data-testid="stVerticalBlock"]{gap:.42rem !important;}
}
@media (prefers-reduced-motion:reduce){
  .st-key-v4_command_home *{animation:none !important;transition:none !important;}
}
</style>
""".strip()
