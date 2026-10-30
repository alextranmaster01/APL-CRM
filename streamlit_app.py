import streamlit as st

# =============================================================================
# 1. CẤU HÌNH & KHỞI TẠO
# =============================================================================
APP_VERSION = "APL CRM SYSTEM"
st.set_page_config(page_title="APL CRM", layout="wide", page_icon="💠")
# Lần đầu sau khi bật app, nạp thư viện + kết nối mất ~20s -> báo ngay để người dùng không tưởng app treo (xóa khi menu hiện ra)
_boot = st.empty()
if not st.session_state.get("_crm_initialized"):
    _boot.info("⏳ Đang khởi động CRM & kết nối dữ liệu… Lần đầu sau khi bật app có thể mất 20–30 giây, vui lòng chờ.")

import pandas as pd
import datetime
from datetime import datetime, timedelta
import re
import collections
import io
import time
import json
import mimetypes
import numpy as np
import altair as alt # Thêm thư viện vẽ biểu đồ

# Bảng sửa được bắt đầu TRỐNG (dự án mới, danh sách email…): cột toàn rỗng bị Streamlit coi là kiểu "empty"
# -> giá trị gõ vào trả về dạng LIST ['abc'] (lỗi 24/10: "Email sai định dạng: ['Alextran.master@gmail.com']").
# Gán kiểu theo column_config trước khi hiện (số / ngày / tick / chữ), trả về lại kiểu thường (None thay cho NA).
DEL_COL = "🗑"
def _typed_editor(fn):
    def kind(cfg):
        t = ((cfg or {}).get("type_config") or {}).get("type") if isinstance(cfg, dict) else None
        return {"number": "float64", "progress": "float64", "date": "datetime64[ns]", "datetime": "datetime64[ns]",
                "checkbox": "boolean"}.get(t, "string")
    def wrapped(data, *a, **kw):
        fixed, add_del = [], False
        # Bảng thêm dòng được (num_rows="dynamic") -> cột "🗑 Xoá": tick rồi bấm Lưu là xoá dòng (user 24/10: mọi thứ nhập được phải xoá được;
        # nút xoá sẵn của Streamlit ẩn, không ai thấy). Dòng đã tick bị bỏ khỏi kết quả -> code lưu (diff_rows) tự xoá trong DB.
        if isinstance(data, pd.DataFrame) and kw.get("num_rows") == "dynamic" and DEL_COL not in data.columns:
            add_del = True
            data = data.copy(); data.insert(0, DEL_COL, False)
            kw["column_config"] = {DEL_COL: st.column_config.CheckboxColumn("🗑 Xoá", help="Tick rồi bấm Lưu để xoá dòng", width="small"),
                                   **(kw.get("column_config") or {})}
            if kw.get("column_order") is not None: kw["column_order"] = [DEL_COL] + [c for c in kw["column_order"] if c != DEL_COL]
        if isinstance(data, pd.DataFrame):
            cc = kw.get("column_config") or {}
            empty = [c for c in data.columns if data[c].dtype == object and data[c].isna().all()]
            if empty:
                data = data.copy()
                for c in empty: data[c] = data[c].astype(kind(cc.get(c))); fixed.append(c)
        out = fn(data, *a, **kw)
        if fixed and isinstance(out, pd.DataFrame):
            out = out.copy()
            for c in fixed:
                if c not in out.columns: continue
                dt = str(out[c].dtype).startswith("datetime")
                out[c] = [None if pd.isna(v) else (v.date() if dt else (v.item() if hasattr(v, "item") else v)) for v in out[c]]
        if add_del and isinstance(out, pd.DataFrame) and DEL_COL in out.columns:
            out = out[~out[DEL_COL].apply(is_true)].drop(columns=[DEL_COL])
        return out
    wrapped._crm_orig = fn
    return wrapped
# MỌI BẢNG TỰ XUỐNG DÒNG (user 25/10): bảng của Streamlit chỉ xuống dòng khi dòng đủ cao -> tự tăng row_height theo chữ dài nhất / độ rộng cột
_COL_PX = {"small": 75, "medium": 200, "large": 400}
def _auto_row_height(df, cfg, max_lines=None):
    import textwrap
    lines = 1
    for c in df.columns:
        config = cfg.get(c) if isinstance(cfg.get(c),dict) else {}
        if (config.get("type_config") or {}).get("type") in ("image","link","checkbox"): continue
        if not (df[c].dtype == object or str(df[c].dtype) == "string"): continue
        w = (cfg.get(c) or {}).get("width") if isinstance(cfg.get(c), dict) else None
        px = _COL_PX.get(w, w if isinstance(w, int) else 260)       # cột tự co giãn: rộng tối đa ~260px rồi xuống dòng
        width = max(3, int((px - 20) / 7))
        wrap = textwrap.TextWrapper(width=width, replace_whitespace=False)
        vals = df[c].dropna().astype(str)
        for value in vals[(vals.str.len() > width) | vals.str.contains("\n", regex=False)]:
            lines = max(lines, sum(max(1, len(wrap.wrap(part))) for part in value.split('\n')))
            if max_lines and lines >= max_lines: return 16+20*max_lines
    return 16 + 20 * lines

def grid_column_pages(df, cfg, order=None, budget=1040):
    """One continuous grid: compact widths, no pagination or hidden column groups."""
    columns = [c for c in (list(order) if order is not None else list(df.columns)) if c in df and (c not in cfg or cfg[c] is not None)]
    anchor = [c for c in columns if c in ("Select", "✅", "Chọn", DEL_COL, "No", "no")][:2]
    rest = [c for c in columns if c not in anchor]
    widths = {}
    for c in columns:
        config = cfg.get(c) if isinstance(cfg.get(c), dict) else {}
        label = str(config.get("label") or c)
        typ = (config.get("type_config") or {}).get("type")
        header = 28 + len(label) * 7
        sample = max([len(str(v)) for v in df[c].dropna().head(100)] + [0])
        widths[c] = 44 if typ == "checkbox" or c in ("Select", "✅", "Chọn", DEL_COL) else max(header, min(220, 24 + sample * 7), 70)
        if c in ("No", "no"): widths[c] = max(header, 48)
    for c in columns:
        config = cfg.get(c) if isinstance(cfg.get(c), dict) else {}
        typ = (config.get("type_config") or {}).get("type")
        if typ == "image": widths[c] = 64
        elif c in anchor: widths[c] = max(44,min(widths[c],60))
        else:
            label=str(config.get("label") or c)
            widths[c]=max(112,32+len(label)*7,min(widths[c],260))
    return [columns], widths

COST_OVERVIEW = {
    "GAP":"GAP", "End user(%)":"End user", "Buyer(%)":"Buyer",
    "Import tax(%)":"Thuế nhập khẩu", "VAT":"VAT", "Transportation":"Vận chuyển",
    "Management fee(%)":"Quản lý", "Payback(%)":"Payback",
}

def cost_overview_data(df, cfg=None):
    """Aggregate money only, excluding total rows; never read hidden/private columns."""
    cfg=cfg or {}
    costs=[c for c in COST_OVERVIEW if c in df and (c not in cfg or cfg[c] is not None)]
    rows=df.copy()
    if "No" in rows:
        rows=rows[~rows["No"].astype(str).str.strip().str.upper().isin(["TOTAL","TỔNG","TỔNG CỘNG"])]
    totals={c:sum(parse_number(v,0) for v in rows[c]) for c in costs}
    return rows,costs,totals

def render_cost_overview(df, cfg, identity, finance=None, editable=False):
    rows,costs,totals=cost_overview_data(df,cfg)
    if not costs:return []
    finance=finance or {}
    changes=[]
    with st.container(border=True,key="cost_card_"+identity):
        heading,more=st.columns([4,1],vertical_alignment="center")
        heading.caption("CHI PHÍ BÁO GIÁ" if st.session_state.get("main_nav")=="Báo giá" else "CHI PHÍ")
        with more:
            if all(c in rows and (c not in cfg or cfg[c] is not None) for c in ("Total price(VND)","Profit(VND)")):
                with st.popover("Tài chính",use_container_width=True):
                    records=rows.to_dict("records")
                    tax=estimate_after_tax(records,finance.get("cit",CIT_DEFAULT),finance.get("nondeduct",NONDEDUCT_DEFAULT))
                    for label,value in [("Doanh số",sum(parse_number(r.get("Total price(VND)"),0) for r in records)),
                                        ("Lãi trước thuế",tax["pre"]),("Thuế TNDN ước tính",tax["cit"]),("Lãi sau thuế",tax["after"])]:
                        st.caption(label);st.markdown(f"**{value:,.0f} VND**")
                    revenue=sum(parse_number(r.get("Total price(VND)"),0) for r in records)
                    st.caption("Lãi trước thuế (%)");st.markdown(f"**{tax['pre']/revenue*100 if revenue else 0:.2f}%**")
        with st.expander(f"{len(costs)} khoản chi phí · VND",expanded=False):
            for start in range(0,len(costs),4):
                cards=st.columns(4)
                for slot,c in zip(cards,costs[start:start+4]):
                    slot.caption(COST_OVERVIEW[c]);slot.markdown(f"**{totals[c]:,.0f}**")
            with st.popover("⚙️ Chi phí từng dòng",use_container_width=True):
                st.caption("Đơn vị: VND. GAP được tính từ giá bán và AP; các tỷ lệ vẫn xem ở Cấu hình chi phí.")
                identifiers=[c for c in ("No","Item code","Item name") if c in rows]
                detail=rows[identifiers+costs].copy()
                for c in costs:detail[c]=detail[c].map(lambda v:parse_number(v,0))
                config={c:st.column_config.NumberColumn(COST_OVERVIEW[c]+" (VND)",format="%.0f",disabled=not editable or c=="GAP") for c in costs}
                config.update({c:{"pinned":True} for c in identifiers if c!="No"})
                if editable:
                    updated=_st_base(st.data_editor)(detail,hide_index=True,column_config=config,disabled=identifiers,
                        key="cost_detail_"+identity,width="stretch")
                    for idx in detail.index:
                        for c in costs:
                            if c!="GAP" and parse_number(updated.at[idx,c],0)!=detail.at[idx,c]:changes.append((idx,c,parse_number(updated.at[idx,c],0)))
                else:_st_base(st.dataframe)(detail,hide_index=True,column_config=config,width="stretch")
    return changes

def grid_identity_columns(columns):
    """Stable leading identifiers across quote, PO, stock and tracking grids."""
    groups = [
        {"select", "chọn", "pick", "✅", "✓", "🗑", "chọn nhận"},
        {"no", "stt"},
        {"itemcode", "partnumber", "partnumbercode", "hevcode", "mãhàng"},
        {"itemname", "name", "tênhàng", "tênhạngmục", "tênhànghạngmục", "hàngbáogiá", "hàngtrongkho"},
        {"specs", "specspartnumber", "quycách"},
    ]
    def normalized(c):
        return re.sub(r"[\W_]+", "", str(c).lower(), flags=re.UNICODE)
    leading = []
    for group in groups:
        leading.extend(c for c in columns if (str(c).strip().lower() in group or normalized(c) in group) and c not in leading)
    return leading


def _wrap_rows(fn):
    def wrapped(data, *a, **kw):
        df = data if isinstance(data, pd.DataFrame) else getattr(data, "data", None)      # DataFrame hoặc Styler (.data)
        if not isinstance(df, pd.DataFrame): return fn(data, *a, **kw)
        import hashlib
        cfg = dict(kw.get("column_config") or {})
        finance=kw.pop("_crm_finance",None)
        edit_costs=kw.pop("_crm_edit_costs",False)
        owner = getattr(fn, "__self__", None) or st._main
        path = owner._get_delta_path_str() if hasattr(owner, "_get_delta_path_str") else st._main._get_delta_path_str()
        identity = hashlib.sha1((re.sub(r"_\d+$", "", str(kw.get("key") or path)) + '|'+str(st.session_state.get('main_nav', ''))).encode()).hexdigest()[:12]
        _,costs,_=cost_overview_data(df,cfg)
        if not (can("see_cost") and can("see_price")) or (len(costs)<2 and "GAP" not in costs):costs=[]
        order=[c for c in kw.get("column_order",df.columns) if c not in costs]
        pages, widths = grid_column_pages(df, cfg, order, budget=320 if _is_mobile() else 1480)
        with st.container(key="crm_grid_" + identity):
            changes=render_cost_overview(df,cfg,identity,finance,edit_costs) if costs else []
            for c in costs:cfg[c]=None
            leading = grid_identity_columns(pages[0])
            visible = leading + [c for c in pages[0] if c not in leading]
            for c in visible:
                config = dict(cfg.get(c) or {}) if isinstance(cfg.get(c), dict) or cfg.get(c) is None else {"label": str(cfg[c])}
                config["width"] = widths[c]; cfg[c] = config
                config["pinned"] = c in leading
            kw["column_config"], kw["column_order"] = cfg, visible
            kw["width"] = "stretch"
            rh = _auto_row_height(df[visible], cfg) if visible and len(df) else 36
            image_height=64 if any((cfg.get(c,{}).get("type_config") or {}).get("type")=="image" for c in visible) else 0
            # Streamlit enables text wrapping only above 4rem (~64px).
            kw["row_height"] = max(68 if rh>36 else 34,image_height,rh)
            result = fn(data, *a, **kw)
            if changes and isinstance(result,pd.DataFrame) and len(result)==len(df):
                result=result.astype(object).copy()
                for idx,c,value in changes:
                    if idx in result.index:result.at[idx,c]=value
            long_text = any((df[c].dtype == object or str(df[c].dtype)=="string") and
                (cfg[c].get("type_config") or {}).get("type") not in ("image","link","checkbox") and
                df[c].dropna().astype(str).str.len().max() > max(12,3*(widths[c]-20)//7) for c in visible) if len(df) else False
            if long_text:
                with st.popover("📖 Xem đủ nội dung dòng",help="Đọc nguyên văn nội dung dài mà không làm mọi dòng trong bảng cao lên."):
                    detail_key="_grid_detail_"+identity
                    if not 1 <= st.session_state.get(detail_key,1) <= len(df): st.session_state[detail_key]=1
                    n = st.number_input("Dòng",min_value=1,max_value=len(df),step=1,key=detail_key)
                    import html
                    row=df.iloc[int(n)-1]
                    for c in visible:
                        value=row[c]
                        if value is None or str(value) in ("","nan","None"): continue
                        label=cfg[c].get("label") or c
                        st.markdown('<div style="margin-bottom:8px;white-space:pre-wrap;overflow-wrap:anywhere"><b>'+html.escape(str(label))+':</b> '+html.escape(str(value))+'</div>',unsafe_allow_html=True)
            return result
    wrapped._crm_orig = fn
    return wrapped
def _st_base(f):
    while hasattr(f, "_crm_orig"): f = f._crm_orig
    return f
st.dataframe = _wrap_rows(_st_base(st.dataframe))
st.data_editor = _typed_editor(_wrap_rows(_st_base(st.data_editor)))   # bọc lại bản gốc mỗi lần chạy (server không khởi động lại vẫn lấy code mới)

def grid_focus_keeper():
    """Preserve grid viewport and cell focus when Streamlit replaces edited data."""
    import streamlit.components.v1 as components
    components.html(r'''<script>
(() => {
  const w = window.parent, d = w.document;
  if (w.__crmGridKeeperV2) return;
  const states = new Map(); let restoring = false, lastRoot = null;
  const rootOf = e => e && e.closest && e.closest('[class*="st-key-crm_grid_"]');
  const keyOf = r => [...r.classList].find(c => c.startsWith('st-key-crm_grid_'));
  const scrolls = r => [...r.querySelectorAll('div')].filter(e => e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2);
  const remember = (event) => {
    if(w.__crmGridKeeper && w.__crmGridKeeper!==w.__crmGridKeeperV2) w.__crmGridKeeper.states.clear();
    if (restoring || !event.isTrusted) return;
    if(event.type==='wheel' || event.type==='pointerdown') states.forEach(s=>{s.pending=false;});
    const r = rootOf(event.target) || (event.target.closest && event.target.closest('.gdg-input,[id^="gdg-overlay-"]') ? lastRoot : null);
    if (!r) {
      if(event.type==='pointerdown') states.forEach(s=>{s.pending=false;});
      return;
    }
    lastRoot = r;
    const key = keyOf(r), old = states.get(key) || {};
    if (event.type === 'pointerdown') {
      const canvas = r.querySelector('canvas');
      if (canvas) {const box=canvas.getBoundingClientRect();
        if(event.clientX>=box.left && event.clientX<=box.right && event.clientY>=box.top && event.clientY<=box.bottom)
          old.point=[event.clientX-box.left,event.clientY-box.top];
      }
    }
    const offsets = scrolls(r).map(e => [e.scrollLeft,e.scrollTop]);
    // Keep non-zero offsets while an edit is submitting and the old grid unmounts.
    if (!old.pending || offsets.some(p=>p[0] || p[1])) old.offsets=offsets;
    if(!old.pending) old.canvas=r.querySelector('canvas');
    if (event.type==='keyup' && ['Enter','Tab'].includes(event.key)) {
      w.requestAnimationFrame(()=>{
        const selected=d.activeElement && d.activeElement.id.startsWith('glide-cell-') ? d.activeElement : r.querySelector('[aria-selected="true"][id^="glide-cell-"]');
        if(selected) {
          const cell=selected.id.match(/^glide-cell-(\d+)-(\d+)$/);
          old.cell=cell && event.key==='Enter' ? 'glide-cell-'+cell[1]+'-'+Math.max(0,Number(cell[2])+(event.shiftKey?1:-1)) : selected.id;
          r.dataset.crmRequestedCell=old.cell;
        }
      });
    }
    if (['keydown','keyup'].includes(event.type) && ['Enter','Tab'].includes(event.key) || event.type==='input') {
      old.pending=true; old.until=Date.now()+4000;
    }
    states.set(key,old);
  };
  ['pointerdown','keydown','keyup','input','scroll','wheel'].forEach(t=>d.addEventListener(t,remember,true));
  let scheduled=false;
  const restore=()=> {
    scheduled=false;
    for (const [key,s] of states) {
      if (!s.pending || Date.now()>s.until) continue;
      const r=d.querySelector('.'+key), canvas=r && r.querySelector('canvas'); if (!canvas) continue;
      const parts=scrolls(r);
      const changed=canvas!==s.canvas;
      if (!changed) continue;
      restoring=true;
      parts.forEach((e,i)=>{if(s.offsets && s.offsets[i]) {e.scrollLeft=s.offsets[i][0];e.scrollTop=s.offsets[i][1];}});
      // A single click selects the cell without reopening the input editor.
      if ((s.cell || s.point) && !r.querySelector('input:focus,textarea:focus')) {
        const cell=s.cell && r.querySelector('[id="'+s.cell+'"]');
        if(cell) {
          cell.focus({preventScroll:true});
          w.requestAnimationFrame(()=>w.requestAnimationFrame(()=>{if(cell.isConnected) cell.focus({preventScroll:true});}));
          r.dataset.crmRestoredCell=s.cell;
        }
        else {
          // Glide creates its accessible cells only after canvas focus.
          // Wait for that table before selecting the remembered cell.
          canvas.focus({preventScroll:true});

        }
      }
      s.canvas=canvas; s.pending=false;
      w.requestAnimationFrame(()=>{restoring=false;});
    }
  };
  new MutationObserver(()=>{if(!scheduled){scheduled=true;w.requestAnimationFrame(()=>w.requestAnimationFrame(restore));}}).observe(d.body,{childList:true,subtree:true});
  w.__crmGridKeeperV2={states};
})();
</script>''', height=0, scrolling=False)

grid_focus_keeper()

# =============================================================================
# GIAO DIỆN – theo mẫu "Semicon AI CRM" v3: nền tối #070A0E, thẻ #0D141B / ô #111B24, viền #1F2B38,
# chữ #E6EDF3, phụ #A9B5C3 / #8B98A8, nhấn teal #3DD6C3 (chữ trên nền teal #062320), vàng #F5B54A, đỏ #E5706F,
# IBM Plex Sans (chữ) + IBM Plex Mono (số, nhãn mục). Màu/font gốc nằm ở .streamlit/config.toml; CSS dưới đây
# giữ đúng giao diện kể cả khi chạy không có config.toml.
# =============================================================================
UI = {"bg": "#070A0E", "card": "#0D141B", "tile": "#111B24", "line": "#1F2B38", "line2": "#22303E", "text": "#E6EDF3",
      "muted": "#A9B5C3", "dim": "#8B98A8", "accent": "#3DD6C3", "on_accent": "#062320", "warn": "#F5B54A", "bad": "#E5706F"}

# Bảng màu thật được dùng: CSS bên dưới viết bằng mã màu "gốc" ở trên, lúc chạy đổi 1-1 sang bảng DỊU MẮT (tối) hoặc SÁNG
# theo theme đang dùng -> không bao giờ còn cảnh ô trắng / chữ trắng trên nền đen (lỗi 23/10: thiếu config.toml trên Cloud).
# Tối "dịu": nền không đen tuyền, chữ không trắng tinh (user: nền đen quá + chữ sáng quá -> lóa).
PALETTE = {
    "dark": {"#070A0E": "#151B22", "#0D141B": "#1A222B", "#111B24": "#1F2833", "#1F2B38": "#2C3846", "#22303E": "#303D4C",
             "#E6EDF3": "#D2D9E1", "#A9B5C3": "#A6B1BE", "#8B98A8": "#8C98A6", "#0E151C": "#19212A", "#121C26": "#232D38",
             "#1A2531": "#2A3644", "#111821": "#1D2530", "#1C2631": "#2B3643", "#18212B": "#26303B", "#2E3E4E": "#3C4A5A",
             "#0F1E22": "#18292C", "#1E4A46": "#2B5E58", "#131B23": "#1E2630", "#24303C": "#313D4A", "#C3CDD8": "#BEC8D2",
             "#6B7886": "#7C8896", "#3DD6C3": "#4CC7B7", "#5FE0D0": "#66D2C4", "#062320": "#0B2A27"},
    "light": {"#070A0E": "#F4F6F8", "#0D141B": "#FFFFFF", "#111B24": "#FFFFFF", "#1F2B38": "#D6DDE4", "#22303E": "#CDD6DF",
              "#E6EDF3": "#1F2933", "#A9B5C3": "#4A5664", "#8B98A8": "#66727F", "#0E151C": "#EBEFF3", "#121C26": "#E2E8EE",
              "#1A2531": "#D8E3EC", "#111821": "#FFFFFF", "#1C2631": "#D9E0E7", "#18212B": "#E1E6EB", "#2E3E4E": "#C2CCD6",
              "#0F1E22": "#E5F5F2", "#1E4A46": "#9AD6CD", "#131B23": "#F0F3F6", "#24303C": "#D0D8E0", "#C3CDD8": "#38434F",
              "#6B7886": "#8B97A3", "#3DD6C3": "#16917F", "#5FE0D0": "#1BA592", "#062320": "#FFFFFF", "#7FE3D6": "#0F7A6C",
              "#B3F0E8": "#0A5A50", "#F4A3A3": "#B03A3A", "#F2CC8A": "#8A5A00", "#A8CBF4": "#1F5FA8", "#8FE6DA": "#0F7A6C",
              "#F5B54A": "#B7791F", "#E5706F": "#C24141"},
}
# Theme gốc (giống .streamlit/config.toml) – nếu máy chủ thiếu file config.toml (dễ sót khi upload GitHub vì thư mục .streamlit bị ẩn)
# thì app tự đặt theme này để các ô nhập / bảng / popover cũng tối dịu như nền.
THEME_OPTS = {"base": "dark", "primaryColor": "#4CC7B7", "backgroundColor": "#151B22", "secondaryBackgroundColor": "#1F2833",
              "textColor": "#D2D9E1", "borderColor": "#2C3846", "showWidgetBorder": True, "dataframeBorderColor": "#26303B",
              "dataframeHeaderBackgroundColor": "#1A222B", "linkColor": "#7FE3D6", "baseRadius": "10px", "buttonRadius": "9px",
              "baseFontSize": 14}

def _ui_theme():
    """'dark' / 'light' – theo theme thật đang dùng. Thiếu config.toml -> tự đặt THEME_OPTS (dùng chung cho cả máy chủ) rồi chạy lại 1 lần."""
    try:
        if st.get_option("theme.base") is None and not st.session_state.get("_theme_set"):
            for k, v in THEME_OPTS.items(): st._config.set_option(f"theme.{k}", v, "<app THEME_OPTS>")
            st.session_state["_theme_set"] = True
            if st.get_option("theme.base") == "dark": st.rerun()
        base = st.get_option("theme.base")
        if base in ("dark", "light"): return base
        t = getattr(getattr(st.context, "theme", None), "type", None)
        return t if t in ("dark", "light") else "dark"
    except Exception as _e:
        if type(_e).__name__ in ("RerunException", "StopException"): raise
        return "dark"

UI_THEME = _ui_theme()

def _is_mobile():
    """Đang mở bằng điện thoại (theo trình duyệt) -> bảng mặc định chỉ hiện CỘT CHÍNH (bật 'Đủ cột' để xem hết)."""
    try: ua = str((st.context.headers or {}).get("User-Agent", ""))
    except Exception: ua = ""
    return bool(re.search(r"Mobi|Android|iPhone|iPod", ua, re.I)) and not re.search(r"iPad|Tablet", ua, re.I)

IS_MOBILE = _is_mobile()
UI = {k: PALETTE[UI_THEME].get(v, v) for k, v in UI.items()}

# (bỏ dòng trống: markdown của Streamlit gặp dòng trống sẽ cắt khối <style> và in phần còn lại ra thành chữ)
_css_raw = "\n".join(_l for _l in """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
@keyframes crmPulse{0%{box-shadow:0 0 0 0 rgba(61,214,195,.55)}70%{box-shadow:0 0 0 8px rgba(61,214,195,0)}100%{box-shadow:0 0 0 0 rgba(61,214,195,0)}}
.stApp, [data-testid="stAppViewContainer"] { background: #070A0E; color: #E6EDF3; }
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button { font-family: 'IBM Plex Sans', system-ui, sans-serif; }
[data-testid="stHeader"] { background: transparent; pointer-events: none; }   /* Cloud hiện thanh công cụ -> header chặn click menu ☰ trên máy tính */
[data-testid="stHeader"] [data-testid="stToolbar"] { pointer-events: auto; }
.block-container { padding: 3.4rem 1.75rem 2.5rem !important; max-width: 1680px; }   /* chừa chỗ thanh công cụ Streamlit phía trên */
[data-testid="stVerticalBlock"] { gap: 0.7rem; }
hr { margin: 0.6rem 0 !important; border-color: #18212B !important; }
a { color: #7FE3D6; } a:hover { color: #B3F0E8; }

/* Tiêu đề */
.block-container h1 { font-size: 1.6rem !important; font-weight: 600 !important; letter-spacing: -0.3px; }
.block-container h2 { font-size: 1.15rem !important; font-weight: 600 !important; padding: 0.3rem 0 0.1rem !important; }
.block-container h3 { font-size: 1.1rem !important; font-weight: 600 !important; padding: 0.3rem 0 0.1rem !important; }
.block-container h4 { font-size: 1.02rem !important; font-weight: 600 !important; padding: 0.2rem 0 0.1rem !important; }
.crm-sec { display: flex; flex-direction: column; gap: 3px; margin: 0.35rem 0 0.15rem; }
.crm-eyebrow { font-family: 'IBM Plex Mono', monospace; font-size: 12px; color: #3DD6C3; letter-spacing: 0.8px; text-transform: uppercase; }
.crm-sec h2 { margin: 0 !important; padding: 0 !important; font-size: 18px !important; font-weight: 600 !important; color: #E6EDF3; }
.crm-sub { font-size: 13px; color: #8B98A8; }

/* Thanh đầu trang: logo + menu dạng pill + trạng thái */
.crm-brand { display: flex; align-items: center; gap: 10px; height: 44px; font-weight: 600; font-size: 16px; color: #E6EDF3; white-space: nowrap; }
.crm-status { display: flex; align-items: center; justify-content: flex-end; gap: 8px; height: 44px; font-family: 'IBM Plex Mono', monospace; font-size: 12px; color: #A9B5C3; white-space: nowrap; }
.crm-dot { width: 8px; height: 8px; border-radius: 50%; background: #3DD6C3; animation: crmPulse 2s infinite; flex: none; }
.crm-dot.warn { background: #F5B54A; animation: none; }
div.st-key-main_nav div[role="radiogroup"] { gap: 4px; flex-wrap: wrap; background: #0E151C; border: 1px solid #1F2B38; border-radius: 10px; padding: 4px; width: fit-content; }
div.st-key-main_nav div[role="radiogroup"] > label { background: transparent; border: 0; border-radius: 7px; padding: 7px 14px; margin: 0; cursor: pointer; }
div.st-key-main_nav div[role="radiogroup"] > label:hover { background: #121C26; }
div.st-key-main_nav div[role="radiogroup"] > label:has(input:checked) { background: #1A2531; }
div.st-key-main_nav div[role="radiogroup"] > label p { font-size: 13px !important; font-weight: 500 !important; color: #A9B5C3; }
div.st-key-main_nav div[role="radiogroup"] > label:has(input:checked) p { color: #E6EDF3; }
div.st-key-main_nav div[role="radiogroup"] > label > div:first-child { display: none; }
.st-key-crm_header { border-bottom: 1px solid #18212B; padding-bottom: 10px; margin-bottom: 4px; }
/* Ô chọn 8-9 mục: Streamlit chỉ cao 7,5 mục -> mục cuối (Người dùng) bị che, phải cuộn mới thấy. Cho cao đủ hết mục. */
[data-testid="stSelectboxVirtualDropdown"] > div:has(> div[style*="height: 280px"]) { height: 280px !important; }
[data-testid="stSelectboxVirtualDropdown"] > div:has(> div[style*="height: 315px"]) { height: 315px !important; }
/* Chọn chế độ dạng pill (vd Hàng mới / Dịch vụ ở trang Báo giá) */
div.st-key-quote_mode div[role="radiogroup"] { gap: 2px; background: #0E151C; border: 1px solid #1F2B38; border-radius: 9px; padding: 3px; flex-wrap: nowrap; }
div.st-key-quote_mode div[role="radiogroup"] > label { border-radius: 7px; padding: 5px 12px; margin: 0; cursor: pointer; }
div.st-key-quote_mode div[role="radiogroup"] > label:has(input:checked) { background: #1A2531; }
div.st-key-quote_mode div[role="radiogroup"] > label p { font-size: 12.5px !important; color: #A9B5C3; white-space: nowrap; }
div.st-key-quote_mode div[role="radiogroup"] > label:has(input:checked) p { color: #E6EDF3; }
div.st-key-quote_mode div[role="radiogroup"] > label > div:first-child { display: none; }

/* Thẻ / khung – st.container(key="card_...") = 1 thẻ khu vực như mẫu */
[class*="st-key-card_"] { background: #0D141B; border: 1px solid #1F2B38; border-radius: 16px; padding: 18px 20px !important; }
[data-testid="stExpander"] details { background: #0D141B; border: 1px solid #1F2B38 !important; border-radius: 12px; }
[data-testid="stExpander"] summary p { font-size: 14px; font-weight: 500; }
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) { border-color: #1F2B38; }
div[data-testid="stPopoverBody"] { background: #0D141B; border: 1px solid #1F2B38; }
button[data-baseweb="tab"] div p { font-size: 13.5px !important; font-weight: 500 !important; }
[data-testid="stWidgetLabel"] p { font-size: 13px; color: #A9B5C3; }
.stCaption, [data-testid="stCaptionContainer"] { color: #8B98A8 !important; }

/* Số liệu (metric) = thẻ KPI: nhãn xám, số IBM Plex Mono */
[data-testid="stMetric"] { background: #111B24; border: 1px solid #22303E; border-radius: 12px; padding: 12px 16px; }
[data-testid="stMetricLabel"] p { font-size: 13px !important; color: #8B98A8 !important; }
[data-testid="stMetricValue"] { font-family: 'IBM Plex Mono', monospace !important; font-size: 1.55rem !important; font-weight: 500 !important; line-height: 1.3; }
[data-testid="stMetricDelta"] { font-size: 12px !important; }
[data-testid="stMetricDelta"] div { color: #A9B5C3 !important; }
.crm-kpi { background: #111821; border: 1px solid #1C2631; border-radius: 12px; padding: 16px 18px; display: flex; flex-direction: column; gap: 8px; margin-bottom: 6px; }
.crm-kpi .lbl { font-size: 13px; color: #8B98A8; }
.crm-kpi .val { font-family: 'IBM Plex Mono', monospace; font-size: 28px; font-weight: 500; color: #E6EDF3; line-height: 1.15; }
.crm-kpi .note { font-size: 12px; color: #A9B5C3; }
.crm-kpi .note.good { color: #3DD6C3; } .crm-kpi .note.warn { color: #F5B54A; } .crm-kpi .note.bad { color: #E5706F; }
.crm-total { display: flex; justify-content: flex-end; margin-top: 6px; }
.crm-total > div { background: #111B24; border: 1px solid #22303E; border-radius: 10px; padding: 9px 16px; font-size: 13px; color: #8B98A8; display: flex; gap: 12px; align-items: baseline; }
.crm-total b { font-family: 'IBM Plex Mono', monospace; font-size: 18px; font-weight: 500; color: #3DD6C3; }
.crm-total.bad b { color: #E5706F; }

/* Nút: vừa chữ; nút phụ viền mảnh nền trong, nút chính teal chữ tối */
div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button, div.stPopover > div > button {
    border-radius: 9px; font-weight: 500; padding: 0.2rem 0.85rem; min-height: 2.2rem; line-height: 1.2; }
div.stButton > button p, div.stDownloadButton > button p, div.stFormSubmitButton > button p, div.stPopover button p { font-size: 13px !important; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { background: transparent; color: #E6EDF3; border: 1px solid #2E3E4E; }
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-secondaryFormSubmit"]:hover { background: #121C26; color: #E6EDF3; border-color: #3DD6C3; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background: #3DD6C3; border: 0; color: #062320; font-weight: 600; }
[data-testid="stBaseButton-primary"] p { color: #062320 !important; font-weight: 600; }
[data-testid="stBaseButton-primary"]:hover { background: #5FE0D0; color: #062320; }

/* Ô nhập, bảng, thanh tiến độ, thông báo */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { background: #111B24 !important; border-color: #22303E !important; border-radius: 9px !important; }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border: 1px solid #1F2B38; border-radius: 12px; overflow: hidden; }
[data-testid="stDataFrame"] > div { max-height: 750px; }
/* Nút / nút xổ xuống GỌN (user 24/10: nút chức năng quá to, chật) – chỉ máy tính; điện thoại giữ nút to dễ bấm (@media bên dưới) */
@media (min-width: 769px) {
  .stButton > button, .stDownloadButton > button, [data-testid="stPopover"] > div > button, .stFormSubmitButton > button, .stLinkButton > a {
    min-height: 2.15rem; padding: 0.2rem 0.85rem; font-size: 0.9rem; }
  .st-key-crm_header { padding-bottom: 6px; }
  .st-key-crm_header [data-baseweb="select"] > div { min-height: 2.15rem; }
}
/* Thanh cuộn bảng LUÔN HIỆN + to, kéo được bằng chuột (user 24/10: thanh mảnh, chỉ hiện khi rê chuột -> phải bấm vào bảng mới cuộn được) */
[data-testid="stDataFrame"] .dvn-scroller, [data-testid="stDataEditor"] .dvn-scroller {
  scrollbar-width: auto !important; scrollbar-color: #8FA3B8 #1A2633 !important; }
[data-testid="stDataFrame"] .dvn-scroller::-webkit-scrollbar, [data-testid="stDataEditor"] .dvn-scroller::-webkit-scrollbar {
  width: 14px !important; height: 14px !important; display: block !important; }
[data-testid="stDataFrame"] .dvn-scroller::-webkit-scrollbar-thumb, [data-testid="stDataEditor"] .dvn-scroller::-webkit-scrollbar-thumb {
  background: #8FA3B8 !important; border-radius: 7px; border: 3px solid #1A2633; min-width: 40px; }
[data-testid="stDataFrame"] .dvn-scroller::-webkit-scrollbar-thumb:hover, [data-testid="stDataEditor"] .dvn-scroller::-webkit-scrollbar-thumb:hover { background: #3DD6C3 !important; }
[data-testid="stDataFrame"] .dvn-scroller::-webkit-scrollbar-track, [data-testid="stDataEditor"] .dvn-scroller::-webkit-scrollbar-track { background: #1A2633 !important; }
.stProgress > div > div > div { background-color: #1A2531; }
.stProgress > div > div > div > div { background-color: #3DD6C3; }
[data-testid="stAlert"] { border-radius: 12px; }
.highlight-low { color: #E5706F !important; font-weight: 600; }
/* ⓘ hướng dẫn (rê chuột) thay cho banner to */
.crm-help { display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; margin-left: 6px; border-radius: 50%;
  border: 1px solid #2E3E4E; color: #8B98A8; font-size: 11px; font-weight: 500; cursor: help; vertical-align: middle; }
.crm-help:hover { border-color: #3DD6C3; color: #3DD6C3; }
/* Thanh hành động khi tick chọn dòng */
[class*="st-key-selbar_"] { background: #0F1E22; border: 1px solid #1E4A46; border-radius: 10px; padding: 6px 12px !important; }
[class*="st-key-selslot_"] { min-height: 46px; justify-content: center; }
[class*="st-key-selbar_"] button { min-height: 32px; padding: 2px 10px; }
.crm-selhint { font-size: 12px; color: #6F7C8C; }
.crm-selcount { font-size: 13px; color: #A9B5C3; margin-right: 6px; } .crm-selcount b { color: #3DD6C3; font-family: 'IBM Plex Mono', monospace; }
/* Cảnh báo dạng chip (thay banner màu to) */
.crm-chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 8px; }
.crm-chip { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 999px; font-size: 12px; line-height: 1.5; border: 1px solid #24303C; background: #131B23; color: #C3CDD8; white-space: nowrap; }
.crm-chip.bad { border-color: rgba(240,96,96,.45); background: rgba(240,96,96,.10); color: #F4A3A3; }
.crm-chip.warn { border-color: rgba(240,180,80,.45); background: rgba(240,180,80,.10); color: #F2CC8A; }
.crm-chip.info { border-color: rgba(90,160,240,.45); background: rgba(90,160,240,.10); color: #A8CBF4; }
.crm-chip.ok { border-color: rgba(61,214,195,.40); background: rgba(61,214,195,.08); color: #8FE6DA; }
/* Chuông thông báo */
.crm-notice { display: flex; gap: 10px; align-items: flex-start; padding: 8px 4px; border-bottom: 1px solid #18212B; font-size: 13px; line-height: 1.45; color: #C3CDD8; }
.crm-notice:last-child { border-bottom: 0; }
.crm-ndot { width: 8px; height: 8px; border-radius: 50%; margin-top: 6px; flex: none; background: #8B98A8; }
.crm-ndot.bad { background: #E5706F; } .crm-ndot.warn { background: #F5B54A; } .crm-ndot.info { background: #5B8CFF; }
/* Ô tìm kiếm gọn */
[data-testid="stTextInput"] input::placeholder { color: #6B7886; }
/* Chữ trong ô nhập / ô chọn / popover / expander luôn theo bảng màu (không trắng trên trắng) */
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] div, [data-testid="stNumberInput"] input { color: #E6EDF3 !important; }
[data-baseweb="input"] input:disabled, [data-baseweb="select"] [aria-disabled="true"] { color: #8B98A8 !important; -webkit-text-fill-color: #8B98A8; }
[data-testid="stNumberInputContainer"] button { background: #111B24; color: #A9B5C3; border-color: #22303E; }
[data-testid="stPopoverButton"], div.stPopover > div > button { background: transparent !important; color: #E6EDF3 !important; border: 1px solid #2E3E4E !important; }
[data-testid="stPopoverButton"] p, div.stPopover > div > button p { color: #E6EDF3 !important; }
[data-testid="stPopoverButton"]:hover { border-color: #3DD6C3 !important; background: #121C26 !important; }
[data-testid="stExpander"] summary { background: #0D141B; color: #E6EDF3; border-radius: 12px; }
[data-testid="stExpander"] summary:hover { background: #121C26; }
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary svg { color: #E6EDF3 !important; fill: #A9B5C3; }
[data-baseweb="tag"] { background: #1A2531 !important; } [data-baseweb="tag"] span { color: #E6EDF3 !important; }
[data-baseweb="popover"] ul, [data-baseweb="menu"] { background: #0D141B !important; } [data-baseweb="menu"] li { color: #E6EDF3; }
/* Ô upload GỌN: 1 dòng thấp, bỏ biểu tượng to + dòng "Limit 200MB" (user: ô upload RFQ to quá) */
[data-testid="stFileUploaderDropzone"] { background: #111B24 !important; border: 1px dashed #2E3E4E !important; border-radius: 9px; padding: 5px 10px !important; min-height: 0 !important; height: auto !important; }
[data-testid="stFileUploaderDropzone"] svg { width: 18px; height: 18px; color: #8B98A8; }
[data-testid="stFileUploaderDropzoneInstructions"] small, [data-testid="stFileUploaderDropzoneInstructions"] span + span { display: none; }
[data-testid="stFileUploaderDropzoneInstructions"] { align-items: center; }
[data-testid="stFileUploaderDropzoneInstructions"] span { font-size: 13px; color: #A9B5C3; }
[data-testid="stFileUploaderDropzoneInstructions"] > div { gap: 6px; }
[data-testid="stFileUploaderDropzone"] button { min-height: 1.9rem !important; padding: 0.1rem 0.7rem !important; background: transparent !important; color: #E6EDF3 !important; border: 1px solid #2E3E4E !important; }
[data-testid="stFileUploaderFile"] { padding: 2px 0; } [data-testid="stFileUploaderFileName"] { color: #E6EDF3; }
[data-testid="stFileUploader"] section + div { margin-top: 2px; }
/* Tab, chữ thường */
button[data-baseweb="tab"] p { color: #A9B5C3; } button[data-baseweb="tab"][aria-selected="true"] p { color: #E6EDF3; }
.stApp .stMarkdown p, .stApp .stMarkdown li { color: #E6EDF3; }
/* ===== KHÔNG BAO GIỜ TRÀN NGANG (mọi màn hình, mọi khung mở/đóng): chỉ BẢNG được cuộn ngang bên trong khung của nó ===== */
[data-testid="stMain"], [data-testid="stAppViewContainer"] { overflow-x: hidden; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0; }
.block-container img, .block-container svg, .block-container video, .block-container iframe { max-width: 100%; }
.stMarkdown, [data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-testid="stAlert"] { overflow-wrap: anywhere; word-break: break-word; }
[data-testid="stMarkdownContainer"] table { display: block; max-width: 100%; overflow-x: auto; }
.block-container pre, .block-container code { white-space: pre-wrap; word-break: break-all; }
[data-testid="stElementContainer"], [data-testid="stVerticalBlock"], [data-testid="stColumn"] { max-width: 100%; }
[data-testid="stTable"] { max-width: 100%; overflow-x: auto; }
/* Bảng glide: KHÔNG overflow-x:auto ở khung ngoài (user 25/10: khung ngoài dư ~10px -> mọc thanh cuộn giả full-width che thanh cuộn thật của bảng, kéo không sang phải được) */
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { max-width: 100%; overflow: hidden !important; }
div[data-testid="stPopoverBody"], [data-baseweb="popover"] { max-width: min(96vw, 900px) !important; }
/* ===== ĐIỆN THOẠI (user 24/10: dùng CRM trên điện thoại khi không có máy tính) ===== */
@media (max-width: 768px) {
  .block-container { padding: 3.1rem 0.55rem 2.2rem !important; }   /* chừa chỗ thanh công cụ Streamlit phía trên */
  /* Mọi cột (kể cả cột lồng trong cột) xếp dọc full bề ngang – không ép chữ thành từng mẩu */
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }
  /* Ô số liệu (KPI): 2 ô / hàng thay vì xếp dọc 1 cột */
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .crm-kpi) > [data-testid="stColumn"] {
    flex: 1 1 calc(50% - 4px) !important; width: calc(50% - 4px) !important; min-width: calc(50% - 4px) !important; }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]),
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .crm-kpi) { gap: 8px !important; }
  .block-container h1 { font-size: 1.25rem !important; }
  .crm-sec h2 { font-size: 16px !important; }
  [class*="st-key-card_"] { padding: 12px 10px !important; border-radius: 12px; }
  [data-testid="stVerticalBlock"] { gap: 0.55rem; }
  /* Thanh đầu: logo · chuông · tài khoản trên 1 hàng; menu trang = dải vuốt ngang; ẩn dòng trạng thái */
  .st-key-crm_header [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 6px !important; }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { width: auto !important; flex: 0 0 auto !important; min-width: 0 !important; }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) { flex: 1 1 auto !important; }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) { order: 9; flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }
  .st-key-crm_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) { display: none !important; }
  .st-key-crm_header [data-testid="stColumn"]:nth-child(5) button p { max-width: 34vw; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .crm-brand { height: 36px; font-size: 15px; }
  /* thanh đầu trang điện thoại: 1 dòng – logo (chỉ biểu tượng) · ☰ trang ▾ · 🔔 · 👤 */
  .stHorizontalBlock.st-key-crm_header { flex-wrap: nowrap !important; gap: 6px !important; }
  .st-key-crm_header .crm-brand { font-size: 0; gap: 0; }
  .st-key-crm_header .st-key-main_nav { width: 150px !important; min-width: 0 !important; flex: 0 1 150px !important; }
  .st-key-crm_header [data-testid="stPopover"] button { padding: 0.2rem 0.5rem !important; }
  div.st-key-main_nav div[role="radiogroup"] { flex-wrap: nowrap !important; overflow-x: auto; width: 100% !important; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
  div.st-key-main_nav div[role="radiogroup"]::-webkit-scrollbar { display: none; }
  div.st-key-main_nav div[role="radiogroup"] > label { flex: 0 0 auto; padding: 8px 12px; }
  div.st-key-main_nav div[role="radiogroup"] > label p { white-space: nowrap; }
  /* Hàng nút / công cụ ngang: tự xuống dòng thay vì tràn màn hình */
  [data-testid="stHorizontalBlock"], [class*="st-key-selbar_"], .stVerticalBlock[class*="horizontal"] { flex-wrap: wrap !important; }
  [data-testid="stTextInput"][style*="width"] { width: 100% !important; }
  /* Dễ bấm bằng ngón tay; chữ ô nhập 16px để iPhone không tự phóng to khi gõ */
  div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button, div.stPopover > div > button { min-height: 2.6rem; padding: 0.3rem 0.9rem; }
  [data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] div, [data-testid="stNumberInput"] input { font-size: 16px !important; }
  /* Số liệu / KPI gọn hơn */
  [data-testid="stMetric"] { padding: 10px 12px; }
  [data-testid="stMetricValue"] { font-size: 1.2rem !important; }
  .crm-kpi { padding: 12px 14px; } .crm-kpi .val { font-size: 22px; }
  /* Bảng: vừa khung, vuốt ngang xem thêm cột; ảnh co theo màn hình */
  [data-testid="stDataFrame"], [data-testid="stDataEditor"] { max-width: 100%; }
  [data-testid="stDataFrame"] > div { max-height: 70vh; }
  [data-testid="stImage"] img, .stImage img { max-width: 100% !important; height: auto !important; }
  /* Upload: nút to, bấm là mở ảnh / camera / file của điện thoại */
  [data-testid="stFileUploaderDropzone"] { padding: 8px 10px !important; }
  [data-testid="stFileUploaderDropzone"] button { min-height: 2.5rem !important; width: 100%; }
  [data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
  /* Tab cuộn ngang; popover / hộp thoại vừa màn hình */
  [data-baseweb="tab-list"] { overflow-x: auto; flex-wrap: nowrap; scrollbar-width: none; }
  div[data-testid="stPopoverBody"] { max-width: 94vw !important; }
  div[role="dialog"] { width: 96vw !important; max-width: 96vw !important; }
  .crm-total { justify-content: stretch; } .crm-total > div { width: 100%; justify-content: space-between; }
}
</style>""".splitlines() if _l.strip())
st.markdown(re.sub(r"#[0-9A-Fa-f]{6}\b", lambda m: PALETTE[UI_THEME].get(m.group(0).upper(), m.group(0)), _css_raw), unsafe_allow_html=True)

def _esc(s):
    import html
    return html.escape(str(s), quote=True)

def sec(eyebrow, title, sub="", help=""):
    """Tiêu đề mục kiểu mẫu thiết kế: nhãn nhỏ IBM Plex Mono màu nhấn ('01 · TERRITORY MAP') + tiêu đề 18px (+ dòng phụ).
    help = hướng dẫn hiện khi rê chuột vào ⓘ (thay cho các banner hướng dẫn to chiếm chỗ)."""
    tip = f' <span class="crm-help" title="{_esc(help)}">ⓘ</span>' if help else ""
    st.markdown(f'<div class="crm-sec"><span class="crm-eyebrow">{eyebrow}</span><h2>{title}{tip}</h2>'
                + (f'<span class="crm-sub">{sub}</span>' if sub else "") + "</div>", unsafe_allow_html=True)

# ---------------- THÀNH PHẦN GIAO DIỆN DÙNG CHUNG (gọn, chuyên nghiệp) ----------------
def notify(text, level="warn", key=None):
    """Đưa 1 thông báo vào CHUÔNG 🔔 ở thanh đầu (thay cho banner to giữa trang). level: bad / warn / info."""
    lst = st.session_state.setdefault("_notices", {})
    lst[key or text] = {"text": text, "level": level}

def search_box(key, placeholder="Tìm…", width=240):
    """Ô tìm kiếm gọn trên thanh công cụ (không nhãn, không chiếm 1 hàng riêng)."""
    return st.text_input("Tìm", key=key, placeholder=f"🔍  {placeholder}", label_visibility="collapsed", width=width)

def toolbar():
    """1 hàng công cụ ngang, căn phải: ô tìm · nút · menu ⋯ (đặt ngay dưới tiêu đề trang/bảng)."""
    return st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")

def verify_password(pw):
    """Xác nhận lại mật khẩu người đang đăng nhập trước thao tác nguy hiểm (xóa). Tài khoản tạm/test: mật khẩu admin."""
    u = st.session_state.get("auth_user") or {}
    if not safe_str(pw): return False
    users = load_users() or []
    me = next((x for x in users if x.get("username") == u.get("username")), None)
    return check_pw(pw, me.get("pw_hash")) if me else pw == ADMIN_PASS

def sel_slot(key):
    """Chỗ đặt thanh tick NGAY TRÊN bảng (gọi trước st.data_editor) -> không phải cuộn xuống dưới bảng mới thấy nút (user 25/10)."""
    return st.container(key=f"selslot_{key}")

def set_ticks(ver_key, ed_key=None, col=None, before=None):
    """Callback tick TẤT CẢ (on=True) / bỏ tick (on=False – nút ✕, phím Esc): đổi key bảng. Bảng còn ô sửa chưa lưu (ngoài cột tick)
    -> không làm, báo lưu trước. before(on): bảng giữ dữ liệu trong session (báo giá, PO) tự đặt cột tick. Bảng khác đọc ticks_all()."""
    def _f(on=False):
        rows = (st.session_state.get(ed_key) or {}).get("edited_rows", {}) if ed_key else {}
        if any(c != col for r in rows.values() for c in r):
            st.toast("Còn ô đã sửa chưa lưu – bấm Lưu trước", icon="⚠️"); return
        if before: before(on)
        st.session_state[ver_key] = st.session_state.get(ver_key, 0) + 1
        if on: st.session_state[f"_all_{ver_key}"] = st.session_state[ver_key]
        else: st.session_state.pop(f"_all_{ver_key}", None)
    return _f

def ticks_all(ver_key):
    """True nếu vừa bấm 'Tất cả' cho đúng phiên bản bảng này (đổi key bảng vì lý do khác -> tự hết)."""
    return st.session_state.get(f"_all_{ver_key}") == st.session_state.get(ver_key, 0)

# ===== CHẾ ĐỘ BẢO VỆ DỮ LIỆU (user 25/10): mọi thao tác XOÁ dữ liệu phải xác nhận + nhập mật khẩu của chính người đang dùng =====
def gone(old, new):
    """Số dòng có id trong dữ liệu cũ nhưng đã bị bỏ khỏi bảng sửa (xoá dòng ở bảng num_rows='dynamic')."""
    keep = {r.get("id") for r in new if r.get("id") is not None and not (isinstance(r.get("id"), float) and pd.isna(r.get("id")))}
    return sum(1 for r in old if r.get("id") is not None and r.get("id") not in keep)

def cleared(ed_key, df):
    """Số ô ĐANG CÓ dữ liệu bị xoá trắng (bôi đen + phím Delete) trong bảng sửa ed_key, so với dữ liệu gốc df."""
    n = 0
    for i, ch in ((st.session_state.get(ed_key) or {}).get("edited_rows") or {}).items():
        i = int(i)
        if i >= len(df): continue
        for c, v in ch.items():
            if c in df.columns and safe_str(v) in ("", "None", "nan") and safe_str(df.iloc[i][c]) not in ("", "0", "None", "nan", "False"): n += 1
    return n

def del_ok(key, n, what="dòng"):
    """Đặt TRƯỚC nút Lưu: có n>0 dòng sắp bị xoá -> hiện ô mật khẩu. True = được phép lưu."""
    if n <= 0: return True
    return verify_password(st.text_input(f"🔒 Sẽ XOÁ {n} {what} – nhập mật khẩu của bạn để xác nhận", type="password", key=f"delpw_{key}"))

def del_pass(ok):
    """Dùng: `if st.button('Lưu') and del_pass(ok):` – sai / thiếu mật khẩu khi có xoá -> báo lỗi, không lưu gì."""
    if not ok: st.error("🔒 Có dữ liệu bị XOÁ (dòng hoặc ô xoá trắng) – nhập đúng mật khẩu vào ô 🔒 rồi bấm Lưu lại. Chưa lưu gì.")
    return ok

def pw_button(label, key, where=None, help=None):
    """Nút xoá dạng hộp xác nhận + mật khẩu. True khi bấm 'Xác nhận xoá' với đúng mật khẩu."""
    with (where or st).popover(label, help=help):
        pw = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key=f"{key}_pw")
        if st.button("Xác nhận xoá", key=key, type="primary"):
            if verify_password(pw): return True
            st.error("Sai mật khẩu – chưa xoá.")
    return False

def selection_bar(n, key, on_delete=None, on_copy=None, what="dòng", extra=None, need_pw=True, slot=None, on_clear=None, total=0):
    """Hiện khi có dòng được tick: 'Đã chọn N · 📋 · 🗑 · ✕'. Xóa mở hộp nhỏ yêu cầu MẬT KHẨU (chống xóa nhầm).
    on_delete / on_copy: hàm không tham số (tự rerun). extra: hàm vẽ thêm nút (vd 'Ảnh').
    slot: sel_slot() đặt trên bảng. on_clear: set_ticks(...) – nút ☑ Tất cả (bấm lần 2 = bỏ hết), nút ✕ và phím Esc. total: số dòng của bảng."""
    if n <= 0 and not (slot and on_clear and total):
        if slot: slot.markdown('<span class="crm-selhint">☐ Tick dòng để 📋 sao chép / 🗑 xóa · Esc = bỏ chọn</span>', unsafe_allow_html=True)
        return
    with (slot or st.container()), st.expander(f"⋯ Chức năng bảng · {n} {what} đã chọn",expanded=False), st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"selbar_{key}" if n > 0 else f"selidle_{key}"):
        if on_clear and total:
            all_on = n >= total
            st.button("☐ Bỏ tất cả" if all_on else "☑ Tất cả", key=f"{key}_all", on_click=on_clear, args=(not all_on,),
                      help=f"Bỏ chọn cả {total} {what}" if all_on else f"Chọn cả {total} {what} đang hiện")
        if n <= 0:
            st.markdown('<span class="crm-selhint">hoặc tick từng dòng để 📋 sao chép / 🗑 xóa · Esc = bỏ chọn</span>', unsafe_allow_html=True, width="content")
            return
        st.markdown(f'<span class="crm-selcount">Đã chọn <b>{n}</b> {what}</span>', unsafe_allow_html=True, width="content")
        if on_copy and st.button("📋", key=f"{key}_copy", help=f"Sao chép (nhân bản) {n} {what} đã chọn"): on_copy()
        if on_delete:
            with st.popover("🗑 Xóa dòng", help=f"Xóa {n} {what} đã chọn"):
                if not need_pw:
                    st.markdown(f"**Bỏ {n} {what} khỏi bảng đang soạn?**")
                    if st.button("Xóa", key=f"{key}_delok", type="primary"): on_delete()
                else:
                    st.markdown(f"**Xóa {n} {what}?** Không hoàn tác được.")
                    pw = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key=f"{key}_delpw")
                    if st.button("Xóa vĩnh viễn", key=f"{key}_delok", type="primary"):
                        if verify_password(pw): on_delete()
                        else: st.error("Sai mật khẩu – chưa xóa.")
        if extra: extra()
        if on_clear: st.button("✕", key=f"{key}_clr", help="Bỏ chọn (phím Esc)", on_click=on_clear, args=(False,), shortcut="Esc")

def panel_cb(name, value=None, **extra):
    """Callback mở/đóng panel ẩn. Dùng on_click (KHÔNG st.rerun giữa trang) để ô đang nhập phía dưới (số PO, khách…) không bị mất."""
    def _f():
        if value is None: st.session_state.pop(name, None)
        else: st.session_state[name] = value
        st.session_state.update(extra)
    return _f

def reset_box(key, label, plan, button="⚠️ Reset tab này"):
    """Nút nhỏ 'Reset' (Giám đốc/Admin): xóa sạch dữ liệu của 1 tab để import lại từ đầu – phải nhập MẬT KHẨU, có tải sao lưu trước.
    plan = [(bảng, hàm lọc dòng hoặc None = cả bảng), ...]. Không đụng sổ đăng ký mã kín."""
    if not can("danger"): return
    with st.popover(button, help=f"Xóa toàn bộ {label} (cần mật khẩu)"):
        data = {}
        for t, f in plan:
            try: rs = fetch_all_rows(t)
            except Exception: rs = []
            data[t] = [r for r in rs if f is None or f(r)]
        total = sum(len(v) for v in data.values())
        st.markdown(f"**Xóa toàn bộ {label}: {total:,} dòng.** Không hoàn tác được.")
        if total:
            st.download_button("⬇️ Tải sao lưu trước khi xóa", lambda d=data: xlsx_bytes({t: pd.DataFrame(v) for t, v in d.items() if v}),
                               f"SAO_LUU_{key.upper()}_{datetime.now():%Y%m%d_%H%M}.xlsx", key=f"dl_rst_{key}")
        pw = st.text_input("Mật khẩu của bạn", type="password", key=f"pw_rst_{key}")
        if st.button(f"Xóa toàn bộ {total:,} dòng", key=f"btn_rst_{key}", type="primary", disabled=not total):
            if not verify_password(pw): st.error("Sai mật khẩu – chưa xóa."); return
            for t, f in plan:
                if f is None: supabase.table(t).delete().neq("id", 0).execute()
                else:
                    ids = [r.get("id") for r in data[t] if r.get("id") is not None]
                    for i in range(0, len(ids), 300): supabase.table(t).delete().in_("id", ids[i:i + 300]).execute()
            audit("reset", ",".join(t for t, _ in plan), f"{label}: xóa {total} dòng")
            st.toast(f"Đã xóa {total:,} dòng – {label}", icon="🗑️"); st.rerun()

def total_box(label, value, tone=""):
    """Ô tổng tiền cuối bảng (thay các hộp chữ xanh lá cũ)."""
    st.markdown(f'<div class="crm-total {tone}"><div>{label}<b>{value}</b></div></div>', unsafe_allow_html=True)

# LIBRARIES & CONNECTIONS
try:
    from supabase import create_client, Client
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
    from openpyxl import load_workbook, Workbook
    from openpyxl.styles import Border, Side, Alignment, Font
except ImportError:
    st.error("⚠️ Thiếu thư viện. Vui lòng chạy lệnh: pip install streamlit pandas supabase google-api-python-client google-auth-oauthlib openpyxl altair")
    st.stop()

# CONNECT SERVER
try:
    if "supabase" not in st.secrets or "google_oauth" not in st.secrets:
        st.error("⚠️ Chưa cấu hình secrets.toml. Vui lòng kiểm tra lại file secrets.")
        st.stop()

    SUPABASE_URL = st.secrets["supabase"]["url"]
    SUPABASE_KEY = st.secrets["supabase"]["key"]

    @st.cache_resource(show_spinner=False)
    def _make_supabase(url, key):
        """Kết nối HTTP/1.1 (KHÔNG dùng HTTP/2 mặc định của postgrest): với gói h2 cũ, HTTP/2 làm lỗi
        'httpx.LocalProtocolError' sau vài lệnh update liên tiếp (đã tái hiện trên Supabase thật).
        Tạo 1 lần & dùng lại giữa các lần chạy -> không phải bắt tay TLS lại mỗi thao tác."""
        try:
            import httpx
            from supabase import ClientOptions
            hc = httpx.Client(http2=False, timeout=httpx.Timeout(20.0, connect=8.0), follow_redirects=True,
                              limits=httpx.Limits(max_keepalive_connections=10, keepalive_expiry=30))
            return create_client(url, key, options=ClientOptions(httpx_client=hc))
        except Exception:
            return create_client(url, key)   # thư viện supabase cũ chưa có tùy chọn httpx_client
    _raw_supabase: Client = _make_supabase(SUPABASE_URL, SUPABASE_KEY)

    OAUTH_INFO = st.secrets["google_oauth"]
    ROOT_FOLDER_ID = OAUTH_INFO.get("root_folder_id", "1R25mnCtDNzeLTBa2uSBruD0XXf1Zqn9M")
    # Mật khẩu admin: secrets.toml cấp ngoài cùng HOẶC trong [google_oauth] (file của user đặt ở đó – trước đây bị bỏ qua
    # nên mật khẩu thật luôn là mặc định "admin")
    ADMIN_PASS = str(st.secrets.get("admin_password", OAUTH_INFO.get("admin_password", "admin")))
    PRJ_ADMIN_PASS = str(st.secrets.get("project_admin_password", OAUTH_INFO.get("project_admin_password", "admin123")))
except Exception as e:
    st.error(f"⚠️ Lỗi Config: {e}"); st.stop()

# --- CACHE THEO TỪNG LẦN CHẠY: 1 bảng chỉ đọc 1 lần/lần render (trước đây crm_customers đọc 3-4 lần) ---
# Mọi lệnh ghi (insert/update/delete) đều tự xóa cache để dữ liệu luôn mới.
_RUN_CACHE = {}

def _execute_with_retry(fn, is_write, a, k, tries=3):
    """Thử lại khi lỗi mạng tạm thời. Lệnh ĐỌC: thử lại mọi lỗi kết nối.
    Lệnh GHI: chỉ thử lại khi chắc chắn yêu cầu CHƯA tới server (lỗi phía máy mình / không kết nối được)
    -> không bao giờ ghi trùng 2 lần."""
    try:
        import httpx
        safe_write = (httpx.LocalProtocolError, httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)
        any_net = (httpx.TransportError,)
    except Exception:
        return fn(*a, **k)
    for attempt in range(tries):
        try:
            return fn(*a, **k)
        except (safe_write if is_write else any_net):
            if attempt == tries - 1: raise
            time.sleep(0.6 * (attempt + 1))

# --- DÙNG CHUNG GIỮA MỌI NGƯỜI DÙNG (1 tiến trình server): phiên bản từng bảng + hàng đợi nhật ký ---
# Đọc bảng được cache CHUNG (20 người không mỗi người đọc lại cả bảng mỗi thao tác); ai ghi vào bảng nào thì phiên bản
# bảng đó tăng -> mọi người đọc bản mới ngay. Thay đổi ngoài app (sửa thẳng trên Supabase) hiện sau tối đa CACHE_TTL giây.
CACHE_TTL = int(st.secrets.get("cache_ttl", 90))
AUDIT_SKIP = {"crm_audit", "crm_sessions", "crm_quote_drafts"}   # không ghi nhật ký (quá nhiều / chính nó)

@st.cache_resource(show_spinner=False)
def _shared():
    import threading, queue
    return {"ver": collections.defaultdict(int), "lock": threading.Lock(), "audit_q": queue.Queue(), "audit_thread": None}

@st.cache_resource(show_spinner=False)
def _quote_save_lock():
    """1 khoá chung cho mọi người dùng: lưu báo giá lần lượt từng người (đọc số BG mới nhất -> chọn số / -R -> ghi) – 20 người bấm Lưu cùng lúc
    không lấy trùng số, không nhập 2 báo giá khác nhau vào cùng 1 số."""
    import threading
    return threading.Lock()

def _bump(table):
    sh = _shared()
    with sh["lock"]: sh["ver"][table] += 1

def _audit_worker(client, q):
    """Ghi nhật ký NỀN theo lô (không làm chậm thao tác của người dùng)."""
    while True:
        batch = [q.get()]
        time.sleep(1.5)
        while not q.empty() and len(batch) < 200: batch.append(q.get_nowait())
        try: client.table("crm_audit").insert(batch).execute()
        except Exception: pass          # chưa chạy SQL / mất mạng: bỏ qua, không ảnh hưởng nghiệp vụ

def audit(action, table="", detail=""):
    """Ghi 1 dòng nhật ký: ai (đang đăng nhập), lúc nào, làm gì."""
    import threading
    u = st.session_state.get("auth_user") or {}
    sh = _shared()
    sh["audit_q"].put({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "username": u.get("username", "?"), "role": u.get("role", ""),
                       "action": action, "tbl": table, "detail": safe_str(detail)[:500]})
    with sh["lock"]:
        if sh["audit_thread"] is None or not sh["audit_thread"].is_alive():
            sh["audit_thread"] = threading.Thread(target=_audit_worker, args=(_raw_supabase, sh["audit_q"]), daemon=True)
            sh["audit_thread"].start()

def audit_flush():
    """Ghi ngay mọi nhật ký đang chờ (dùng khi test / trước khi xuất nhật ký)."""
    q, batch = _shared()["audit_q"], []
    while not q.empty(): batch.append(q.get_nowait())
    if batch:
        try: _raw_supabase.table("crm_audit").insert(batch).execute()
        except Exception: pass

def _describe(op, a, filters):
    """Tóm tắt lệnh ghi cho nhật ký: số dòng + vài khóa nhận diện + điều kiện."""
    if op == "insert":
        rows = a[0] if a and isinstance(a[0], list) else [a[0]] if a else []
        keys = [safe_str(r.get(k)) for r in rows[:5] for k in ("quote_no", "po_number", "po_no", "short_name", "sku", "code", "username", "item_code")
                if isinstance(r, dict) and safe_str(r.get(k))][:5]
        return f"{len(rows)} dòng" + (f": {', '.join(keys)}" if keys else "")
    if op == "update":
        cols = list(a[0].keys())[:8] if a and isinstance(a[0], dict) else []
        return f"sửa {', '.join(cols)}" + (f" | {'; '.join(filters)}" if filters else "")
    return "; ".join(filters)

class _QueryProxy:
    def __init__(self, inner, is_write=False, table="", op="", desc_args=(), filters=None):
        self._inner, self._is_write, self._table, self._op = inner, is_write, table, op
        self._args, self._filters = desc_args, filters if filters is not None else []
    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr): return attr
        def _call(*a, **k):
            if name == "execute":
                res = _execute_with_retry(attr, self._is_write, a, k)
                if self._is_write:
                    _RUN_CACHE.clear(); _bump(self._table)
                    if self._table not in AUDIT_SKIP: audit(self._op, self._table, _describe(self._op, self._args, self._filters))
                return res
            res = attr(*a, **k)
            op, args, filters = self._op, self._args, list(self._filters)
            if name in ("insert", "update", "delete", "upsert"): op, args = name, a
            if name in ("eq", "neq", "in_") and a: filters.append(f"{a[0]} {name} {safe_str(a[1])[:60] if len(a) > 1 else ''}")
            return _QueryProxy(res, self._is_write or name in ("insert", "update", "delete", "upsert"), self._table, op, args, filters)
        return _call

class _ClientProxy:
    def __init__(self, inner): self._inner = inner
    def table(self, name): return _QueryProxy(self._inner.table(name), table=name)

supabase = _ClientProxy(_raw_supabase)

def _missing_column(err):
    """Lấy tên cột không tồn tại từ thông báo lỗi Supabase/PostgREST (nếu là lỗi thiếu cột)."""
    s = str(err)
    m = re.search(r"Could not find the '([^']+)' column", s) or re.search(r'column "([^"]+)" of relation', s)
    return m.group(1) if m else None

def _warn_missing(table, col):
    key = f"{table}.{col}"
    warned = st.session_state.setdefault("_missing_cols", set())
    if key not in warned:
        warned.add(key)
        msg = f"Bảng `{table}` chưa có cột `{col}` → dữ liệu cột này không được lưu. Chạy SUPABASE_MIGRATION.sql trong Supabase SQL Editor."
        notify(msg, "warn", key=f"col:{key}"); st.toast(msg, icon="⚠️")

def db_insert(table, rows):
    """Insert an toàn: nếu DB thiếu cột (chưa chạy migration) thì bỏ cột đó và lưu phần còn lại thay vì lỗi cả lệnh."""
    rows = [dict(r) for r in rows]
    if not rows: return None
    dropped = set()
    while True:
        try:
            return supabase.table(table).insert(rows).execute()
        except Exception as e:
            col = _missing_column(e)
            if not col or col in dropped: raise
            dropped.add(col); _warn_missing(table, col)
            for r in rows: r.pop(col, None)

def db_update(table, payload, col, val):
    payload = dict(payload); dropped = set()
    while True:
        try:
            return supabase.table(table).update(payload).eq(col, val).execute()
        except Exception as e:
            mc = _missing_column(e)
            if not mc or mc in dropped: raise
            dropped.add(mc); _warn_missing(table, mc); payload.pop(mc, None)
            if not payload: return None

# =============================================================================
# 2. HÀM HỖ TRỢ (UTILS)
# =============================================================================

def get_drive_service():
    try:
        cred_info = OAUTH_INFO
        creds = Credentials(None, refresh_token=cred_info["refresh_token"], 
                            token_uri="https://oauth2.googleapis.com/token", 
                            client_id=cred_info["client_id"], client_secret=cred_info["client_secret"])
        return build('drive', 'v3', credentials=creds)
    except: return None

@st.cache_data(ttl=600, show_spinner=False)
def drive_health():
    """'' = Drive OK; ngược lại là lý do lỗi. Kiểm 10 phút/lần (OAuth client bị xóa / token hết hạn -> mọi lưu file lên Drive đều hỏng)."""
    try:
        srv = get_drive_service()
        if srv is None: return "không tạo được kết nối (thiếu google_oauth trong secrets.toml?)"
        srv.about().get(fields="user(emailAddress)").execute()
        return ""
    except Exception as e:
        s = str(e)
        if "deleted_client" in s: return "OAuth client của app trên Google Cloud ĐÃ BỊ XÓA"
        if "invalid_grant" in s: return "refresh_token hết hạn / bị thu hồi"
        return s[:200]

# Escape tên cho truy vấn Drive (tên có dấu ' như O'Neil sẽ làm hỏng query)
def drive_q(s):
    return str(s).replace("\\", "\\\\").replace("'", "\\'")

# Hàm tạo folder đệ quy
def get_or_create_folder_hierarchy(srv, path_list, parent_id, public=True):
    current_parent_id = parent_id
    for folder_name in path_list:
        q = f"'{current_parent_id}' in parents and name='{drive_q(folder_name)}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        results = srv.files().list(q=q, fields="files(id)").execute().get('files', [])
        
        if results:
            current_parent_id = results[0]['id']
        else:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [current_parent_id]
            }
            folder = srv.files().create(body=file_metadata, fields='id').execute()
            current_parent_id = folder.get('id')
            if not public: continue          # thư mục chứng từ: KHÔNG mở 'ai có link cũng xem'
            try: srv.permissions().create(fileId=current_parent_id, body={'role': 'reader', 'type': 'anyone'}).execute()
            except: pass
            
    return current_parent_id

def upload_to_drive_structured(file_obj, path_list, file_name, public=True):
    srv = get_drive_service()
    if not srv: return "", ""
    try:
        folder_id = get_or_create_folder_hierarchy(srv, path_list, ROOT_FOLDER_ID, public=public)
        media = MediaIoBaseUpload(file_obj, mimetype=mimetypes.guess_type(file_name)[0] or 'application/octet-stream', resumable=True)
        file_meta = {'name': file_name, 'parents': [folder_id]}
        q_ex = f"'{folder_id}' in parents and name='{drive_q(file_name)}' and trashed=false"
        exists = srv.files().list(q=q_ex, fields="files(id)").execute().get('files', [])
        if exists:
            file_id = exists[0]['id']
            srv.files().update(fileId=file_id, media_body=media).execute()
        else:
            file_id = srv.files().create(body=file_meta, media_body=media, fields='id').execute()['id']
        try:
            if public: srv.permissions().create(fileId=file_id, body={'role': 'reader', 'type': 'anyone'}).execute()
        except: pass
        folder_link = f"https://drive.google.com/drive/folders/{folder_id}"
        return folder_link, file_id
    except Exception as e: 
        st.error(f"Lỗi upload Drive: {e}")
        return "", ""

def upload_to_drive_simple(file_obj, sub_folder, file_name):
    srv = get_drive_service()
    if not srv: return "", ""
    try:
        folder_id = get_or_create_folder_hierarchy(srv, [sub_folder], ROOT_FOLDER_ID)
        media = MediaIoBaseUpload(file_obj, mimetype=mimetypes.guess_type(file_name)[0] or 'application/octet-stream', resumable=True)
        file_meta = {'name': file_name, 'parents': [folder_id]}
        q_ex = f"'{folder_id}' in parents and name='{drive_q(file_name)}' and trashed=false"
        exists = srv.files().list(q=q_ex, fields="files(id)").execute().get('files', [])
        if exists:
            file_id = exists[0]['id']
            srv.files().update(fileId=file_id, media_body=media).execute()
        else:
            file_id = srv.files().create(body=file_meta, media_body=media, fields='id').execute()['id']
        try: srv.permissions().create(fileId=file_id, body={'role': 'reader', 'type': 'anyone'}).execute()
        except: pass
        return f"https://drive.google.com/thumbnail?id={file_id}&sz=w1000", file_id
    except: return "", ""

# ẢNH SẢN PHẨM: file gốc ở Google Drive, DB chỉ giữ link. Link hiển thị = ảnh xem trước của Drive ở độ phân giải cao
# (bản cũ sz=w200 nên phóng to bị mờ).
_DRIVE_ID_RE = re.compile(r"(?:thumbnail\?id=|[?&]id=|/file/d/|/d/)([A-Za-z0-9_-]{20,})")
def drive_img_url(link_or_id, w=1000):
    s = safe_str(link_or_id) if "safe_str" in globals() else str(link_or_id or "").strip()
    if not s: return ""
    if re.fullmatch(r"[A-Za-z0-9_-]{20,}", s): fid = s
    elif "google.com" in s or "googleusercontent.com" in s:
        m = _DRIVE_ID_RE.search(s)
        if not m: return s
        fid = m.group(1)
    else: return s
    return f"https://drive.google.com/thumbnail?id={fid}&sz=w{w}"

# --- TỰ TÌM ẢNH CHO HÀNG TIÊU CHUẨN (driver, motor, inverter, sensor…) ---
# Chỉ nhận ảnh khi MÃ HÀNG (part number) xuất hiện NGUYÊN VẸN là 1 từ trong tiêu đề / đường dẫn trang nguồn → không lấy ảnh "na ná".
STANDARD_ITEM_WORDS = ["driver", "servo", "motor", "dong co", "inverter", "bien tan", "sensor", "cam bien", "encoder", "plc", "hmi",
                       "relay", "ro le", "contactor", "khoi dong tu", "aptomat", "mcb", "mccb", "power supply", "bo nguon", "timer",
                       "counter", "bo dem", "van dien tu", "solenoid", "valve", "xi lanh", "xylanh", "cylinder", "num hut", "vacuum pad",
                       "cong tac", "switch", "fiber", "photoelectric", "proximity", "laser", "reducer", "hop so", "gear head", "bearing",
                       "vong bi", "ac servo", "stepping", "step motor", "touch panel", "module", "regulator", "filter", "cam bien quang"]
OFFICIAL_IMG_DOMAINS = ["smcworld", "smc.", "mitsubishielectric", "autonics", "omron", "keyence", "panasonic", "yaskawa", "orientalmotor",
                        "misumi", "siemens", "schneider", "festo", "deltaww", "fujielectric", "abb.", "sick.", "ifm.", "bannerengineering",
                        "idec", "ckd.", "koganei", "thk.", "nsk.", "skf.", "hiwin", "lsis", "ls-electric",
                        "smcpneumatics", "rs-online", "misumi-ec", "digikey", "mouser", "automation24", "farnell", "element14"]

def _pn_norm(s): return re.sub(r"[^A-Z0-9]", "", str(s).upper())

# Thông số kỹ thuật KHÔNG phải mã hàng (24/10: 'Safety relay 24VDC' tìm theo '24VDC' -> ảnh BỘ NGUỒN 24V)
_UNIT = r"(?:VDC|VCD|VAC|DC|AC|KVA|KW|W|V|MA|A|HZ|KHZ|MM|CM|M|PINS|PIN|KG|BAR|MPA|KPA|PSI|RPM|NM|ML|INCH|PCS|PC|EA|SET|PH|UF|NF|PF|OHM|DEG)"
# Mỗi nhóm số phải đi kèm đơn vị ('220V50HZ', '24VDC', 'DC24'); '42CM08' / 'V-65072' là MÃ HÀNG, không phải thông số
_SPEC_RE = re.compile(rf"(?:{_UNIT})?\d+(?:[.,]\d+)?(?:{_UNIT})+(?:\d+(?:[.,]\d+)?(?:{_UNIT})+)*|(?:{_UNIT})+\d{{1,4}}(?:[.,]\d+)?(?:{_UNIT})*")

def is_spec_value(tok):
    """'24VDC', 'DC24V', '4.8W', '8PIN', '220VAC', '10MM', 'M8X1.25' kiểu thông số -> True (không dùng làm mã tìm ảnh)."""
    n = re.sub(r"[^A-Z0-9.,]", "", str(tok).upper())
    return bool(_SPEC_RE.fullmatch(n)) or bool(re.fullmatch(r"M\d+(?:X\d+(?:[.,]\d+)?)?", n)) \
        or bool(re.fullmatch(rf"\d+(?:[.,]\d+)?(?:X\d+(?:[.,]\d+)?)+(?:{_UNIT})?", n)) \
        or bool(re.fullmatch(r"\d+(?:AXES|AXIS|AX|CH|CHANNEL|PHASE|WAY|WAYS|PORT|PORTS|POLE|POLES|CORE|CORES|LINE|STEP|SPEED)", n))

def part_numbers(text):
    """Mã hàng dạng chuẩn trong tên/specs: có cả chữ và số, ≥5 ký tự; bỏ kích thước (1700*7*1mm) và thông số (24VDC, DC24V, 4.8W, 8PIN)."""
    out = []
    for tok in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-./]{3,}[A-Za-z0-9]", str(text or "")):
        n = _pn_norm(tok)
        if len(n) >= 5 and re.search(r"[A-Z]", n) and re.search(r"\d", n) and "*" not in tok and n not in [_pn_norm(o) for o in out]:
            if not re.fullmatch(r"\d+(MM|CM|M|V|W|KW|A|HZ|MA)?", n) and not is_spec_value(tok): out.append(tok.upper())
    return out

# Mã NGẮN (< 8 ký tự, vd 3932K) trùng với hàng nghìn thứ khác trên mạng (24/10: ra ảnh mồi câu cá) -> chỉ nhận khi trang có thêm bằng chứng
# (1 mã khác của hàng, hoặc tên hãng / từ khóa trong tên hàng). Không bao giờ tìm bằng mã NỘI BỘ của khách (HEV CODE / IMV CODE).
STRONG_PN_LEN = 8

def kho_customer_codes(rows):
    """Mọi mã NỘI BỘ của khách (HEV CODE / IMV CODE) có trong kho – mã này nằm lẫn ở Specs / tên dòng khác cũng không được đem tìm ảnh."""
    return {_pn_norm(r.get(k)) for r in rows for k in ("hev_code", "imv_code") if safe_str(r.get(k))}

# Mã của MÁY (model máy, số serial) KHÔNG phải mã của linh kiện (24/10: 'Model máy: RD-SR06, SN: RDR-0139' -> ảnh đĩa DVD guitar 'rdr0139')
_MACHINE_CODE_RE = re.compile(r"(?i)\b(?:s\s*/\s*n|sn|serial(?:\s*(?:no|number))?|seri(?:al)?|số\s*seri|so\s*seri|model\s*máy|model\s*may|"
                              r"máy\s*model|may\s*model|machine(?:\s*model)?|mã\s*máy|ma\s*may|lot(?:\s*no)?|date\s*code)\b\.?\s*[:#.\-]?\s*"
                              r"[A-Za-z0-9][A-Za-z0-9\-./]*"
                              # 'nozzle FOR HM520 MOUNTER', 'of MOUNTER YAMAHA YSM20R', 'dùng cho máy mounter yamaha ys12f' -> mã MÁY
                              r"|\b(?:for|of|cho\s*máy|của\s*máy|cua\s*may|cho\s*may|dùng\s*cho|dung\s*cho|mounter|machine|máy|may)"
                              r"(?:\s+(?:the|máy|may|mounter|machine|smt|chip|router|printer|[A-Za-z]{3,}(?=\s+[A-Za-z0-9\-]*\d)))"
                              r"{0,2}\s+(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-./]*")
# Hàng gia công / OEM riêng / cải tiến theo yêu cầu: không có ảnh chuẩn trên mạng -> không tự tìm (người dùng tự upload)
CUSTOM_ITEM_WORDS = ["oem rieng", "cai tien", "khao sat", "gia cong", "che tao", "ban ve", "theo mau", "dat lam", "custom made",
                     "drawing", "lam moi theo", "thiet ke rieng"]

def strip_machine_codes(text):
    return _MACHINE_CODE_RE.sub(" ", str(text or ""))

def is_custom_item(row):
    """Linh kiện riêng của 1 máy / hàng gia công: mã trong dòng là mã MÁY hoặc mã bản vẽ, tìm mạng chỉ ra ảnh sai."""
    t = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/.]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))) + " "
    return any(f" {w} " in t for w in CUSTOM_ITEM_WORDS)

def row_part_numbers(row, cust_codes_all=None):
    """Mã hàng để tìm ảnh: từ Specs + tên hàng (+ Code nếu Code KHÔNG phải mã nội bộ của khách); mã dài/đặc trưng trước.
    Bỏ mã máy / số serial; hàng gia công – linh kiện riêng của máy -> [] (không tự tìm ảnh)."""
    if is_custom_item(row): return []
    cust_codes = {_pn_norm(row.get(k)) for k in ("hev_code", "imv_code") if safe_str(row.get(k))} | set(cust_codes_all or ())
    txt = strip_machine_codes(" ".join(safe_str(row.get(c)) for c in ("specs", "item_name")))
    if _pn_norm(row.get("item_code")) not in cust_codes: txt += " " + safe_str(row.get("item_code"))
    pns = [p for p in part_numbers(txt) if _pn_norm(p) not in cust_codes]
    return sorted(pns, key=lambda p: -min(len(_pn_norm(p)), STRONG_PN_LEN))      # sort ổn định: mã ≥ 8 ký tự lên trước

def row_context_words(row):
    """Từ khóa xác nhận (tên hãng, loại hàng tiếng Anh…) lấy từ tên hàng / specs: chữ cái La-tinh ≥ 4 ký tự."""
    return {w.lower() for w in re.findall(r"(?<![^\W\d_])[A-Za-z]{4,}(?![^\W\d_])", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))}

def is_standard_item(row):
    txt = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs", "item_code", "type")))) + " "
    return bool(part_numbers(" ".join(safe_str(row.get(c)) for c in ("specs", "item_name", "item_code")))) and \
        any(re.search(rf"(^|[^a-z]){re.escape(w)}([^a-z]|$)", txt) for w in STANDARD_ITEM_WORDS)

def image_search_cfg():
    """Mặc định 'free' = thư viện ddgs (tìm ảnh qua máy tìm kiếm công khai, MIỄN PHÍ, không cần khóa).
    Tùy chọn: secrets [image_search] provider = serpapi | brave + api_key; google (+ api_key, cx) chỉ cho tài khoản Google Custom Search
    CŨ – Google đã ngừng nhận khách mới (2026) và tắt hẳn 01/01/2027. Bing Search API chính thức đã đóng 11/08/2025."""
    try: c = dict(st.secrets.get("image_search", {})) if hasattr(st, "secrets") else {}
    except Exception: c = {}
    key = safe_str(c.get("api_key"))
    prov = (safe_str(c.get("provider")) or ("serpapi" if key else "free")).lower()
    return (prov if key or prov == "free" else "free"), key

def image_search(q, n=15):
    """Tìm ảnh. Trả về [{img, title, page, w, h}]. 'free' bị giới hạn tốc độ -> gọi cách nhau ~1-2 giây."""
    import httpx
    prov, key = image_search_cfg()
    if prov == "free":
        try: from ddgs import DDGS
        except ImportError: raise RuntimeError("Thiếu thư viện tìm ảnh miễn phí – chạy: pip install ddgs")
        # Bing (qua ddgs, miễn phí, không cần khóa) ra ảnh linh kiện tốt hơn hẳn DuckDuckGo (đo 24/10: 7/33 vs 0/33) -> Bing trước
        res = []
        for be in ("bing", "duckduckgo"):
            try:
                with DDGS() as d: res = list(d.images(q, max_results=n, backend=be))
            except Exception:
                if be == "duckduckgo": raise
            if res: break
        return [{"img": safe_str(x.get("image")), "title": safe_str(x.get("title")), "page": safe_str(x.get("url")),
                 "w": to_float(x.get("width")), "h": to_float(x.get("height"))} for x in res]
    if prov == "google":           # Google Programmable Search (JSON API): Google có ảnh Taobao / 1688 tốt hơn hẳn Bing (user 24/10)
        try: cx = safe_str(dict(st.secrets.get("image_search", {})).get("cx"))
        except Exception: cx = ""
        r = httpx.get("https://www.googleapis.com/customsearch/v1",
                      params={"key": key, "cx": cx, "q": q, "searchType": "image", "num": min(n, 10), "safe": "active"}, timeout=20)
        r.raise_for_status()
        return [{"img": safe_str(x.get("link")), "title": safe_str(x.get("title")), "page": safe_str((x.get("image") or {}).get("contextLink")),
                 "w": to_float((x.get("image") or {}).get("width")), "h": to_float((x.get("image") or {}).get("height"))}
                for x in r.json().get("items", [])]
    if prov == "brave":
        r = httpx.get("https://api.search.brave.com/res/v1/images/search", params={"q": q, "count": n, "safesearch": "strict"},
                      headers={"X-Subscription-Token": key, "Accept": "application/json"}, timeout=20)
        r.raise_for_status()
        return [{"img": safe_str((x.get("properties") or {}).get("url")), "title": safe_str(x.get("title")), "page": safe_str(x.get("url")),
                 "w": to_float((x.get("properties") or {}).get("width")), "h": to_float((x.get("properties") or {}).get("height"))}
                for x in r.json().get("results", [])][:n]
    r = httpx.get("https://serpapi.com/search.json", params={"engine": "google_images", "q": q, "api_key": key}, timeout=30)
    r.raise_for_status()
    return [{"img": safe_str(x.get("original")), "title": safe_str(x.get("title")), "page": safe_str(x.get("link")),
             "w": to_float(x.get("original_width")), "h": to_float(x.get("original_height"))} for x in r.json().get("images_results", [])][:n]

def _exact_token(pn, text):
    p = _pn_norm(pn)
    return any(_pn_norm(t) == p for t in re.split(r"[\s,;:|()\[\]{}_/?=&#+]+|\.(?=[A-Za-z]{2,4}\b)", str(text or "")) if t)

# CHUYÊN NGÀNH (user 24/10: máy móc, kỹ thuật, bán dẫn): trang nguồn phải là trang công nghiệp – trang nhạc / sách / DVD / đồ chơi /
# thời trang / câu cá… trùng mã ngẫu nhiên thì loại hết.
OFFTOPIC_IMG_WORDS = {
    "dvd", "bluray", "guitar", "bass", "piano", "music", "musical", "album", "vinyl", "song", "songs", "lyrics",
    "concert", "karaoke", "ukulele", "violin", "lesson", "lessons", "lick", "book", "books", "novel", "ebook", "paperback", "hardcover",
    "isbn", "magazine", "comic", "comics", "manga", "anime", "movie", "movies", "film", "films", "poster", "posters", "sticker", "stickers",
    "toy", "toys", "lego", "doll", "dolls", "figurine", "plush", "puzzle", "games", "gaming", "playstation", "xbox",
    "nintendo", "fishing", "lure", "lures", "bait", "hunting", "shirt", "tshirt", "dress", "shoe", "shoes", "sneaker",
    "sneakers", "jeans", "jacket", "hoodie", "fashion", "clothing", "apparel", "handbag", "wallet", "jewelry", "jewellery", "necklace",
    "earring", "earrings", "bracelet", "perfume", "cosmetic", "cosmetics", "makeup", "lipstick", "skincare", "shampoo", "recipe",
    "recipes", "snack", "wine", "beer", "coffee", "candy", "aquarium", "wedding",
    "bike", "bicycle", "golf", "tennis", "football", "soccer", "basketball", "yoga", "fitness", "tattoo", "wallpaper", "painting",
    "artwork", "craft", "crafts", "knitting", "sewing", "quilt", "pokemon", "tarot", "horoscope",
    "gold", "diamond", "gemstone", "gem", "sapphire", "ruby", "emerald", "restaurant", "cafe", "interior", "decor",
    "hotel", "travel", "realestate", "apartment", "furniture", "sofa", "mattress", "bedding", "kitchen", "cookware"}
OFFTOPIC_IMG_DOMAINS = ["music", "guitar", "dvd", "book", "imdb", "spotify", "discogs", "goodreads", "pinterest", "etsy", "fashion",
                        "shoe", "toy", "fishing", "tackle", "game", "steam", "wattpad", "fandom", "genius.com", "lyrics", "recipe",
                        "youtube", "tiktok", "instagram", "facebook"]
INDUSTRIAL_IMG_WORDS = {
    "automation", "industrial", "industry", "electric", "electrical", "electronic", "electronics", "pneumatic", "pneumatics",
    "hydraulic", "semiconductor", "wafer", "chip", "pcb", "smt", "cnc", "machine", "machinery", "spare", "parts", "part", "plc", "hmi",
    "servo", "motor", "drive", "driver", "inverter", "sensor", "encoder", "relay", "contactor", "breaker", "switch", "valve", "solenoid",
    "cylinder", "actuator", "gripper", "vacuum", "pump", "bearing", "linear", "guide", "rail", "ballscrew", "screw", "gear", "reducer",
    "gearbox", "coupling", "nozzle", "fitting", "regulator", "filter", "controller", "module", "power", "supply", "transformer", "cable",
    "connector", "terminal", "fiber", "laser", "photoelectric", "proximity", "camera", "vision", "robot", "spindle", "heater",
    "thermocouple", "probe", "gauge", "meter", "pressure", "flow", "temperature", "transistor", "diode", "capacitor", "resistor", "ic",
    "mosfet", "igbt", "thyristor", "fuse", "board", "unit", "amplifier", "timer", "counter", "stepping", "stepper", "brake", "clutch",
    "seal", "oring", "bushing", "shaft", "pulley", "belt", "chain", "sprocket", "tool", "tooling", "jig", "fixture", "mold", "mould",
    "equipment", "factory", "electrode", "magnet", "coil", "lamp", "led", "panel", "touch", "display", "datasheet", "catalog",
    "automatic", "plant", "mro", "component", "components", "assy", "assembly", "kit", "ac", "dc",
    # tiếng Nhật / Trung / Việt hay gặp trên trang bán linh kiện
    "モーター", "センサー", "センサ", "シリンダ", "シリンダー", "リレー", "電磁弁", "バルブ", "サーボ", "インバータ", "ドライバ", "ユニット",
    "部品", "制御", "工業", "産業", "機械", "ボールねじ", "ねじ", "リニアガイド", "空圧", "エアー", "電機", "電子", "基板", "ノズル", "吸着",
    "ヘッド", "機器", "装置", "工具", "ギア", "減速機", "エンコーダ", "フィルタ", "コネクタ", "ケーブル", "半導体", "ベアリング", "ポンプ", "スイッチ", "電源", "コントローラ", "传感器", "电机", "气缸", "继电器",
    "贴片机", "吸嘴", "过滤", "滤芯", "飞达", "螢光", "荧光", "配件", "富士", "松下", "雅马哈", "欧姆龙", "韩华",
    # hãng máy SMT / tự động hoá (tên hãng trên trang Taobao / NPP linh kiện)
    "fuji", "nxt", "panasonic", "yamaha", "hanwha", "juki", "omron", "smc", "keyence", "mitsubishi", "heller", "mpm", "dek",
    "electrovert", "koganei", "ckd", "festo", "sick", "autonics", "oriental", "yaskawa", "thk", "hiwin", "misumi",
    "电磁阀", "伺服", "变频器", "驱动器", "轴承", "开关", "电源", "控制器", "模块", "工业", "机械", "配件", "cam bien", "dong co", "linh kien",
    "thiet bi", "cong nghiep", "tu dong hoa"}

# LOẠI HÀNG phải khớp (24/10: 'Belt NPM-W2' ra ảnh cả MÁY; '2AXES board' ra ảnh nhà hàng; 'nozzle 6x4mm' ra ảnh nhẫn):
# loại hàng đọc từ tên hàng (Việt/Anh) -> trang ảnh phải nhắc đúng loại đó (Anh / Nhật / Trung).
ITEM_TYPES = {   # loại: (từ nhận ra trong tên hàng – đã bỏ dấu, từ phải có trên trang nguồn)
    "belt": (["belt", "day curoa", "bang tai", "day dai", "curoa"], ["belt", "ベルト", "皮带", "同步带"]),
    "nozzle": (["nozzle", "voi hut", "voi phun", "dau hut"], ["nozzle", "ノズル", "吸嘴"]),
    "pad": (["vacuum pad", "vaccum pad", "vacum pad", "tool hut", "num hut", "num cao su", "giac hut", "suction cup", "suction pad"], ["pad", "vacuum", "suction", "吸盘", "パッド"]),
    "sensor": (["sensor", "cam bien"], ["sensor", "photoelectric", "proximity", "fiber", "switch", "autoswitch", "photomicrosensor", "amplifier", "センサ", "传感器", "光电", "开关"]),
    "filter": (["filter", "loc"], ["filter", "element", "フィルタ", "过滤", "滤芯", "滤"]),
    "spring": (["spring", "lo xo", "gas spring"], ["spring", "damper", "スプリング", "ばね", "弹簧"]),
    "valve": (["valve", "van dien tu", "van khi", "van"], ["valve", "solenoid", "バルブ", "電磁弁", "阀"]),
    "board": (["board", "ban mach", "bo mach", "pcb", "card"], ["board", "pcb", "card", "amp", "amplifier", "基板", "板卡", "主板", "电路板"]),
    "motor": (["motor", "dong co", "servo motor"], ["motor", "servo", "モーター", "モータ", "电机", "马达"]),
    "drive": (["driver", "servo drive", "amplifier", "servo amplifier", "driver unit"], ["drive", "driver", "amplifier", "servo", "ドライバ", "アンプ", "驱动"]),
    "cylinder": (["cylinder", "xi lanh", "xylanh"], ["cylinder", "シリンダ", "气缸"]),
    "screw": (["screw", "oc", "vit", "bulong", "bolt"], ["screw", "bolt", "ねじ", "ネジ", "螺丝", "螺钉"]),
    "pulley": (["pulley", "puly", "buli", "pully"], ["pulley", "プーリ", "皮带轮", "带轮"]),
    "relay": (["relay", "ro le"], ["relay", "リレー", "继电器"]),
    "battery": (["battery", "pin nuoi", "pin lithium", "pin"], ["battery", "lithium", "バッテリ", "电池"]),
    "pump": (["pump", "bom"], ["pump", "ポンプ", "泵"]),
    "bearing": (["bearing", "vong bi", "bac dan"], ["bearing", "ベアリング", "轴承"]),
    "switch": (["button", "nut nhan", "cong tac", "switch"], ["switch", "button", "スイッチ", "开关", "按钮"]),
    "memory": (["memory", "bo nho", "ram"], ["memory", "ram", "ddr", "dimm", "内存"]),
    "feeder": (["feeder", "bo cap linh kien"], ["feeder", "フィーダ", "飞达", "供料器"]),
    "cable": (["cable", "day cap", "day dien"], ["cable", "harness", "ケーブル", "电缆", "线"]),
    "rail": (["lm guide", "linear guide", "sliding rail", "slide rail", "guide rail", "rail", "ray truot", "thanh truot", "thanh ray", "con truot"],
             ["guide", "rail", "linear", "slide", "ガイド", "导轨", "滑轨"]),
    "seal": (["packing", "gasket", "seal", "oring", "o ring", "gioang", "ron"], ["packing", "gasket", "seal", "oring", "パッキン", "シール", "密封", "垫片"]),
}

IMG_DOC_RE = re.compile(r"(?i)\b(?:datasheet|data\s*sheet|manual|instruction|user\s*guide|\.pdf)\b|\.pdf(?:$|[?#\s])")

def row_item_types(row):
    """Loại hàng nhận ra từ tên hàng / specs (bỏ dấu): {'belt', 'sensor', …}."""
    t = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/.|\-]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))) + " "
    return {k for k, (vi, _) in ITEM_TYPES.items() if any(f" {w} " in t for w in vi)}

def page_types(x):
    """Loại hàng mà trang nguồn nhắc tới (tiêu đề + đường dẫn)."""
    low = f"{x.get('title', '')} {x.get('page', '')}".lower()
    words = set(re.findall(r"[a-z]+", low))
    return {k for k, (_, en) in ITEM_TYPES.items() if any((w in words) if w.isascii() else (w in low) for w in en)}

def _img_dom(page): return (re.findall(r"https?://([^/]+)", str(page or "")) or [""])[0].lower()

def img_page_on_topic(x, context=()):
    """Trang nguồn thuộc chuyên ngành máy móc – kỹ thuật – bán dẫn? Loại trang chủ đề khác (trừ khi hàng tự nhắc từ đó);
    phải có web hãng / NPP, hoặc từ khóa công nghiệp, hoặc tên hãng của hàng trong tiêu đề / đường dẫn."""
    blob = f"{x.get('title', '')} {x.get('page', '')}"
    low = blob.lower()
    words = set(re.findall(r"[a-z]+", low))
    dom = _img_dom(x.get("page"))
    ctx = {str(c).lower() for c in context}
    if (words & OFFTOPIC_IMG_WORDS) - ctx: return False
    if any(d in dom for d in OFFTOPIC_IMG_DOMAINS) and not any(d in dom for d in OFFICIAL_IMG_DOMAINS): return False
    if any(d in dom for d in OFFICIAL_IMG_DOMAINS): return True
    if words & INDUSTRIAL_IMG_WORDS or any(w in low for w in INDUSTRIAL_IMG_WORDS if not w.isascii() or " " in w): return True
    return bool((ctx - GENERIC_IMG_WORDS) & words)

def rank_images(pn, results, others=(), context=(), types=()):
    """Các ảnh KHỚP ĐÚNG MÃ (mã là 1 từ trong tiêu đề hoặc đường dẫn trang), ảnh ≥ 300px; xếp: web hãng > mã trong tiêu đề > ảnh to.
    Mã ngắn (< STRONG_PN_LEN): trang phải có thêm 1 mã khác của hàng (others) hoặc 1 từ khóa của hàng (context, vd tên hãng).
    Mọi trang phải đúng chuyên ngành máy móc / kỹ thuật / bán dẫn (img_page_on_topic)."""
    ok = []
    weak = len(_pn_norm(pn)) < STRONG_PN_LEN
    allp = list(dict.fromkeys([pn] + [o for o in others if o]))
    for x in results:
        if not x.get("img", "").startswith("http"): continue
        blob = f"{x.get('title', '')} {x.get('page', '')}"
        if not (_exact_token(pn, x.get("title")) or _exact_token(pn, x.get("page"))): continue
        if not img_page_on_topic(x, context): continue
        if types:                                                   # loại hàng: mã ngắn phải khớp loại; mã dài không được trái loại
            pt = page_types(x)
            if weak and not (pt & set(types)): continue             # web hãng cũng vậy (24/10: 'BELT NPM-W2' -> trang MÁY NPM-W2 của Panasonic)
            if pt and not (pt & set(types)): continue
        if IMG_DOC_RE.search(f"{x.get('title', '')} {x.get('page', '')}"): continue    # trang tài liệu (datasheet / manual / pdf) -> không phải ảnh SP
        # Hàng có nhiều mã (mã chính + mã phụ): trang phải chứa ĐỦ TẤT CẢ các mã, khớp tuyệt đối (user 24/10)
        if len({_pn_norm(o) for o in allp}) >= 2 and not all(_exact_token(o, blob) for o in allp): continue
        if weak and len(allp) < 2:                                  # 1 mã ngắn: phải có thêm tên hãng của hàng, hoặc trang của HÃNG / NPP lớn
            words = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", blob)}
            dom0 = (re.findall(r"https?://([^/]+)", x.get("page", "")) or [""])[0].lower()
            if not ((set(context) - GENERIC_IMG_WORDS) & words or any(d in dom0 for d in OFFICIAL_IMG_DOMAINS)): continue
        if (x.get("w") and x["w"] < 300) or (x.get("h") and x["h"] < 300): continue
        dom = (re.findall(r"https?://([^/]+)", x.get("page", "")) or [""])[0].lower()
        ok.append(((3 if any(d in dom for d in OFFICIAL_IMG_DOMAINS) else 0) + (1 if _exact_token(pn, x.get("title")) else 0)
                   + min((x.get("w") or 0), 2000) / 2000, x))
    return [x for _, x in sorted(ok, key=lambda t: -t[0])]

def pick_image(pn, results, others=(), context=(), types=()):
    """Ảnh tốt nhất khớp đúng mã (kèm 'alts' = ảnh dự phòng khi trang chặn tải ảnh) hoặc None."""
    r = rank_images(pn, results, others, context, types)
    return dict(r[0], alts=[a["img"] for a in r[1:4]]) if r else None

# Từ chỉ LOẠI hàng / từ chung – KHÔNG phải bằng chứng đúng hàng (24/10: chữ 'relay' khớp trang khác) -> chỉ tên HÃNG mới tính
GENERIC_IMG_WORDS = {w for p in STANDARD_ITEM_WORDS for w in p.split()} | {
    "handle", "sensor", "motor", "switch", "valve", "cylinder", "bearing", "module", "filter", "cable", "plastic", "rubber", "spare",
    "part", "parts", "replacement", "repair", "service", "with", "type", "model", "size", "relay", "safety", "power", "supply", "electric",
    "electronic", "industrial", "original", "used", "japan", "china", "coil", "pump", "belt", "nozzle", "vacuum", "ring", "seal",
    "connector", "board", "card", "controller", "amplifier", "unit", "assy", "assembly", "kit", "set", "pack", "black", "white", "blue",
    "green", "yellow", "steel", "metal", "brass", "copper", "glass", "machine", "spring", "screw", "bolt", "washer", "gear", "shaft",
    "copy", "tool", "head", "base", "cover", "plate", "holder", "block", "button", "lamp", "light", "heater", "fuse", "breaker", "camera"}

def image_queries(row, cust_codes_all=None):
    """Câu tìm ảnh, giống người tìm Google: (1) ghép các mã của hàng, (2) mã dài nhất + tên hãng, (3) từng mã (tối đa 3 câu),
    (4) dự phòng '<mã> 淘宝' (chỉ chạy khi 3 câu đầu không ra ảnh đúng)."""
    pns = row_part_numbers(row, cust_codes_all)
    if not pns: return []
    brand = [w for w in re.findall(r"(?<![^\W\d_])[A-Za-z]{4,}(?![^\W\d_])", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))
             if w.lower() not in GENERIC_IMG_WORDS]
    qs = []
    if len(pns) >= 2: qs.append(" ".join(pns[:3]))
    if brand: qs.append(f"{pns[0]} {brand[0]}")
    qs += pns[:2]
    # Câu dự phòng (user 24/10: tìm kèm Taobao): '<mã> 淘宝' kéo về trang Taobao / 1688 / JD / NPP linh kiện TQ.
    # 'taobao' viết Latin ra toàn rác (Taobao chặn máy tìm kiếm) -> dùng chữ Trung. Kết quả vẫn qua đủ luật khớp mã / chuyên ngành / loại hàng.
    return list(dict.fromkeys(qs))[:3] + [f"{pns[0]} 淘宝"]

def loose_image_candidates(row, results, n=4):
    """GỢI Ý CHỌN TAY (không bao giờ tự gắn): trang đúng chuyên ngành + đúng LOẠI hàng nhưng tiêu đề không có mã
    (vd Taobao 'FUJI H24頭螢光圈' – Google khớp mã trong nội dung trang). Người dùng nhìn ảnh rồi tự tick."""
    typ, ctx, out, seen = row_item_types(row), row_context_words(row), [], set()
    for x in results:
        if not x.get("img", "").startswith("http") or x["img"] in seen: continue
        if (x.get("w") and x["w"] < 300) or (x.get("h") and x["h"] < 300): continue
        if not img_page_on_topic(x, ctx) or IMG_DOC_RE.search(f"{x.get('title', '')} {x.get('page', '')}"): continue
        if typ and not (page_types(x) & typ): continue
        seen.add(x["img"]); out.append(x)
        if len(out) >= n: break
    return out

def find_item_image(row, search, delay=0.0, cust_codes_all=None, collect=None):
    """Tìm ảnh cho 1 dòng kho: thử lần lượt các câu tìm; mỗi kết quả phải KHỚP ĐÚNG MÃ (mã ngắn cần thêm bằng chứng).
    Trả hit (có 'pn') hoặc None. Lỗi máy tìm kiếm -> ném lỗi cho bên gọi (dừng vòng, thử lại sau).
    collect: list nhận mọi kết quả đã thấy (để gợi ý chọn tay khi không có ảnh chắc chắn)."""
    pns, ctx, typ = row_part_numbers(row, cust_codes_all), row_context_words(row), row_item_types(row)
    for q in image_queries(row, cust_codes_all):
        res = search(q) or []
        if collect is not None: collect.extend(res)
        if delay: time.sleep(delay)
        for pn in pns:
            hit = pick_image(pn, res, pns, ctx, typ)
            if hit: hit["pn"] = pn; hit["query"] = q; return hit
    return None

def fetch_image_jpeg(url, max_side=1200):
    """Tải ảnh (≤ 8 MB, đúng loại ảnh), chuyển JPEG nét (cạnh dài ≤ 1200px). Ảnh quá nhỏ (< 250px) → None."""
    import httpx
    from PIL import Image as _Image
    if not str(url).lower().startswith(("http://", "https://")): return None
    with httpx.stream("GET", url, timeout=20, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (CRM image fetch)"}) as r:
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"): return None
        data = b""
        for chunk in r.iter_bytes():
            data += chunk
            if len(data) > 8_000_000: return None
    im = _Image.open(io.BytesIO(data)); im.load()
    if min(im.size) < 250: return None
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = _Image.new("RGB", im.size, (255, 255, 255)); bg.paste(im, mask=im.split()[-1]); im = bg
    else: im = im.convert("RGB")
    im.thumbnail((max_side, max_side))
    out = io.BytesIO(); im.save(out, "JPEG", quality=90); return out.getvalue()

def item_image_name(row, pn=""):
    """Tên file ảnh = MÃ HÀNG (part) - SPECS -> trên Google Drive gõ part hoặc specs là tìm ra ảnh. Vd 'MR-J4-20A - Dong co MR-J4-20A.jpg'."""
    pn = safe_str(pn) or (row_part_numbers(row) or [""])[0]
    specs = safe_str(row.get("specs")) or safe_str(row.get("item_name")) or safe_str(row.get("item_code"))
    name = " - ".join(x for x in dict.fromkeys([pn, specs]) if x) or f"ITEM {row.get('id')}"
    return re.sub(r"\s+", " ", re.sub(r'[\\/*?:"<>|\r\n\t]+', " ", name)).strip()[:120] + ".jpg"

def save_item_image(row, jpeg, source="", pn=""):
    """Lưu ảnh sản phẩm lên Google Drive (CRM_PRODUCT_IMAGES, tên = part - specs) rồi ghi LINK vào crm_purchases. Drive lỗi → False."""
    link, fid = upload_to_drive_simple(io.BytesIO(jpeg), "CRM_PRODUCT_IMAGES", item_image_name(row, pn))
    if not link: return False
    db_update("crm_purchases", {"image_path": link, **({"image_source": source} if source else {})}, "id", row.get("id"))
    return True

def image_targets(rows, sel_ids):
    """Dòng chịu ảnh khi XOÁ / THAY ảnh cho các dòng đã tick: chính các dòng đó + mọi dòng đang dùng CÙNG link ảnh
    + các dòng cùng item (cùng mã/tên/specs) chưa có ảnh -> sửa 1 lần là sạch cả kho, không còn sót ảnh sai ở dòng lịch sử khác."""
    sel = set(sel_ids)
    links = {safe_str(r.get("image_path")) for r in rows if r.get("id") in sel and safe_str(r.get("image_path")).startswith("http")}
    keys = {kho_item_key(r) for r in rows if r.get("id") in sel}
    return [r.get("id") for r in rows if r.get("id") in sel or (links and safe_str(r.get("image_path")) in links)
            or (kho_item_key(r) in keys and not safe_str(r.get("image_path")).startswith("http"))]

def image_clear_payload(today=None):
    """Xoá ảnh: bỏ link + nguồn; đánh dấu 'bad:' -> luồng tự tìm ảnh KHÔNG tự gắn lại (người dùng upload ảnh đúng)."""
    import datetime as _dt
    return {"image_path": "", "image_source": "", "image_auto": f"bad:{(today or _dt.date.today()).isoformat()}"}

def is_auto_image(r):
    """Ảnh do app / tool TỰ TÌM trên mạng (có trang nguồn http). Ảnh upload tay / ảnh dán trong file Excel import: không có nguồn web."""
    return safe_str(r.get("image_path")).startswith("http") and safe_str(r.get("image_source")).lower().startswith("http")

def image_reset_plan(rows, only_auto=True):
    """XOÁ HÀNG LOẠT ảnh để tìm lại (user 24/10): trả (id các dòng bỏ ảnh, id file Google Drive cho vào Thùng rác).
    File Drive còn được dòng KHÔNG xoá dùng chung thì giữ lại."""
    pick = [r for r in rows if (is_auto_image(r) if only_auto else safe_str(r.get("image_path")).startswith("http"))]
    ids = {r.get("id") for r in pick}
    def _fid(r):
        m = _DRIVE_ID_RE.search(safe_str(r.get("image_path")))
        return m.group(1) if m else ""
    keep = {_fid(r) for r in rows if r.get("id") not in ids and safe_str(r.get("image_path")).startswith("http")}
    files = list(dict.fromkeys(f for f in map(_fid, pick) if f and f not in keep))
    return [r.get("id") for r in pick], files

IMAGE_RESET_PAYLOAD = {"image_path": "", "image_source": "", "image_auto": ""}     # image_auto rỗng -> luồng tự tìm ảnh tìm lại theo luật mới

def trash_drive_files(file_ids):
    """Cho file Google Drive vào THÙNG RÁC (khôi phục được trong 30 ngày, không xoá vĩnh viễn). Trả số file đã xoá."""
    srv = get_drive_service()
    if not srv: return 0
    n = 0
    for fid in file_ids:
        try: srv.files().update(fileId=fid, body={"trashed": True}).execute(); n += 1
        except Exception: pass
    return n

# --- SKU(Misa) TỰ GẮN: chỉ khi mã khớp TUYỆT ĐỐI (P/N / HEV CODE / IMV CODE = mã MISA hoặc mã bí danh ở Master data) ---
# Không đoán theo tên hàng. Sau này nối API MISA thì chỉ cần thay nguồn alias_idx.
def auto_link_sku(rows, alias_idx):
    out = []
    for r in rows:
        if safe_str(r.get("sku")): continue
        codes = [safe_str(r.get(c)) for c in ("item_code", "hev_code", "imv_code") if safe_str(r.get(c))]
        sku = lookup_sku(alias_idx, codes, r.get("customer", "")) if codes else ""
        if sku: out.append((r.get("id"), sku))
    return out

# --- TỰ TÌM ẢNH CHẠY NỀN (user 23/10: dòng nào chưa có ảnh thì app tự đi kéo ảnh ĐÚNG MÃ về, không chắc chắn thì bỏ) ---
AUTO_IMG_INTERVAL = 600        # giây giữa 2 vòng
AUTO_IMG_BATCH = 30            # tối đa số dòng / vòng (máy tìm kiếm miễn phí giới hạn tốc độ)
AUTO_IMG_RETRY_DAYS = 30       # dòng chưa có ảnh khớp đúng mã: thử lại sau 30 ngày

def auto_image_candidates(rows, today=None):
    """Dòng kho CHƯA có ảnh, có mã dạng part number, chưa thử (hoặc thử đã > 30 ngày). Hàng tiêu chuẩn (motor/sensor…) trước."""
    import datetime as _dt
    today = today or _dt.date.today()
    out = []
    for r in rows:
        if safe_str(r.get("image_path")).lower().startswith("http"): continue
        mark = safe_str(r.get("image_auto"))
        if mark == "ok" or mark.startswith("bad:"): continue          # 'bad:' = người dùng đã xoá ảnh sai -> không tự gắn lại
        if mark.startswith("none:"):
            d = parse_po_date(mark[5:])
            if d and (today - d).days < AUTO_IMG_RETRY_DAYS: continue
        pns = row_part_numbers(r)
        if pns: out.append((0 if is_standard_item(r) else 1, r, pns))
    return [(r, p) for _, r, p in sorted(out, key=lambda x: x[0])]

def auto_image_cycle(rows, search, fetch, upload, update, today=None, limit=AUTO_IMG_BATCH, delay=1.5):
    """1 vòng tự tìm ảnh (tách riêng để test). search(pn)->kết quả, fetch(url)->jpeg|None, upload(jpeg, tên)->link|'', update(id, payload).
    Máy tìm kiếm lỗi / Drive lỗi -> dừng vòng này (vòng sau thử lại). Trả (số lấy được, số không có ảnh khớp)."""
    import datetime as _dt
    today = today or _dt.date.today()
    n_ok = n_none = 0
    # Cùng 1 item đã có ảnh ở dòng khác (mua/bán nhiều lần) -> dùng lại ảnh đó, không tìm / tải trùng lên Drive
    have = {kho_item_key(r): r for r in rows if safe_str(r.get("image_path")).lower().startswith("http")}
    ccodes = kho_customer_codes(rows)
    cands = [(r, p) for r, p in auto_image_candidates(rows, today) if row_part_numbers(r, ccodes)]
    for r, pns in [c for c in cands if kho_item_key(c[0]) in have]:
        src = have[kho_item_key(r)]
        update(r.get("id"), {"image_path": src["image_path"], "image_source": safe_str(src.get("image_source")), "image_auto": "ok"}); n_ok += 1
    for r, pns in [c for c in cands if kho_item_key(c[0]) not in have][:limit]:
        if kho_item_key(r) in have:                                  # dòng trước trong vòng này vừa lấy ảnh cho cùng item
            src = have[kho_item_key(r)]
            update(r.get("id"), {"image_path": src["image_path"], "image_source": safe_str(src.get("image_source")), "image_auto": "ok"}); n_ok += 1
            continue
        try: hit = find_item_image(r, search, delay, ccodes)
        except Exception: return n_ok, n_none
        jpg = None
        for u in ([hit["img"]] + list(hit.get("alts") or [])) if hit else []:
            try: jpg = fetch(u)
            except Exception: jpg = None
            if jpg: break
        if not jpg:
            update(r.get("id"), {"image_auto": f"none:{today.isoformat()}"}); n_none += 1; continue
        link = upload(jpg, item_image_name(r, hit["pn"]))
        if not link: return n_ok, n_none
        update(r.get("id"), {"image_path": link, "image_source": hit.get("page", ""), "image_auto": "ok"}); n_ok += 1
        have[kho_item_key(r)] = {"image_path": link, "image_source": hit.get("page", "")}
    return n_ok, n_none

def _auto_image_loop(client):
    while True:
        try:
            rows, a = [], 0
            while True:
                part = client.table("crm_purchases").select("*").range(a, a + 999).execute().data or []
                rows += part; a += 1000
                if len(part) < 1000: break
            def _upd(rid, pay): client.table("crm_purchases").update(pay).eq("id", rid).execute()
            n_ok, n_none = auto_image_cycle(rows, image_search, fetch_image_jpeg,
                                            lambda jpg, name: upload_to_drive_simple(io.BytesIO(jpg), "CRM_PRODUCT_IMAGES", name)[0], _upd)
            if n_ok or n_none: _bump("crm_purchases")
        except Exception as e:
            if "image_auto" in str(e): return          # DB chưa chạy SQL (thiếu cột image_auto) -> dừng, tránh tìm lại mãi
        time.sleep(AUTO_IMG_INTERVAL)

def ensure_auto_image_worker():
    """Bật luồng nền tự tìm ảnh 1 lần / tiến trình server. Tắt: secrets auto_image = false (test / demo luôn tắt)."""
    import threading, os
    try: on = bool(st.secrets.get("auto_image", True)) and not os.environ.get("CRM_DEMO")
    except Exception: on = False
    if not on: return
    sh = _shared()
    with sh["lock"]:
        t = sh.get("img_thread")
        if t is None or not t.is_alive():
            sh["img_thread"] = threading.Thread(target=_auto_image_loop, args=(_raw_supabase,), daemon=True, name="crm-auto-image")
            sh["img_thread"].start()

# =============================================================================
# THÔNG BÁO TELEGRAM (user 24/10: bản cũ báo liên tục như spam -> làm lại)
# Bản cũ lỗi: (1) dấu 'đã gửi' nằm trong phiên trình duyệt -> ai mở app trong khung giờ là gửi lại hết; (2) mỗi việc 1 tin;
# (3) bấm Lưu là gửi kể cả khi không đổi gì; (4) token ghi thẳng trong code.
# Bản mới: 1 LUỒNG NỀN / server gửi; chống trùng lưu ở DB (crm_notify_log); sự kiện GỘP thành 1 tin (gửi khi 2 phút không có
# thay đổi mới, chờ tối đa 10 phút); việc QUÁ HẠN báo 1 lần lúc mới quá hạn + nhắc trong BẢN TỔNG HỢP mỗi sáng; 21h–7h không gửi;
# lần bật đầu tiên không xả cảnh báo cũ. Cấu hình ở secrets [telegram] bot_token, chat_id (+ digest_hour, quiet).
# =============================================================================
TG_DEBOUNCE = 120          # giây: không có thay đổi mới trong 2 phút -> gửi tin gộp
TG_MAX_WAIT = 600          # giây: sửa liên tục -> chậm nhất 10 phút gửi 1 lần
TG_CHECK_EVERY = 900       # giây: quét việc MỚI quá hạn 15 phút / lần
TG_MAX_LINES = 12          # mỗi mục trong tin tối đa 12 dòng, còn lại ghi '+N việc khác'
TG_SECTIONS = [("po", "🧾 ĐƠN HÀNG"), ("project", "🛠 DỰ ÁN"), ("issue", "⚠️ ISSUE"), ("other", "📌 KHÁC")]

def vn_now():
    """Giờ Việt Nam (server Streamlit Cloud chạy giờ UTC)."""
    return datetime.utcnow() + timedelta(hours=7)

def tg_cfg():
    """(token, chat_id, digest_hour, (quiet_from, quiet_to)) hoặc None nếu chưa cấu hình. Tắt: [telegram] enabled = false."""
    try: c = dict(st.secrets.get("telegram", {}))
    except Exception: c = {}
    tok, chat = tg_clean_token(c.get("bot_token")), safe_str(c.get("chat_id"))
    if not tok or not chat or str(c.get("enabled", True)).lower() in ("false", "0", "no"): return None
    q = re.findall(r"\d+", safe_str(c.get("quiet")) or "21-7")
    return tok, chat, int(to_float(c.get("digest_hour")) or 8), (int(q[0]), int(q[1])) if len(q) >= 2 else (21, 7)

TG_TOKEN_RE = re.compile(r"\d{5,}:[A-Za-z0-9_-]{30,}")

def tg_clean_token(raw):
    """Token dán từ BotFather / link getMe: bỏ ký tự ẩn, dấu cách, '<>', chữ 'bot', ':' full-width; lấy đúng đoạn 123456:ABC…"""
    import unicodedata
    s = unicodedata.normalize("NFKC", safe_str(raw))
    m = TG_TOKEN_RE.search(re.sub(r"\s+", "", s))
    return m.group(0) if m else re.sub(r"^bot", "", re.sub(r"[^0-9A-Za-z:_-]", "", s))

def tg_token_shape(tok):
    """Dạng token đã che (để soát lỗi, không lộ token): độ dài + đầu/cuối + có đúng mẫu không."""
    if not tok: return "trống"
    a, _, b = tok.partition(":")
    look = f"{a[:3]}…{a[-1:]}:{b[:3]}…{b[-2:]}" if b else f"{tok[:3]}…{tok[-2:]}"
    bad = [] if TG_TOKEN_RE.fullmatch(tok) else (["thiếu dấu ':'"] if not b else []) + (["phần trước ':' phải toàn số"] if not a.isdigit() else []) + \
          ([f"phần sau ':' chỉ {len(b)} ký tự (đúng ~35)"] if b and len(b) < 30 else [])
    return f"{len(tok)} ký tự, dạng {look}" + (f" – SAI: {', '.join(bad)}" if bad else " – đúng mẫu")

def tg_chats(default_chat):
    """Nhóm nhận theo loại tin (bản cũ dùng 3 nhóm: PO / Dự án / Issue): secrets chat_id_po, chat_id_project, chat_id_issue; trống -> nhóm chung."""
    try: c = dict(st.secrets.get("telegram", {}))
    except Exception: c = {}
    return {k: safe_str(c.get(f"chat_id_{k}")) or default_chat for k, _ in TG_SECTIONS}

def tg_quiet(now, quiet=(21, 7)):
    a, b = quiet
    return (now.hour >= a or now.hour < b) if a > b else (a <= now.hour < b)

def tg_esc(s):
    return safe_str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def tg_send(text, cfg=None, chat=None):
    """Gửi 1 tin (tự cắt nếu > 4000 ký tự) vào nhóm chat (mặc định nhóm chung). True nếu Telegram nhận.
    Không ném lỗi (mất mạng -> False, lần sau thử lại)."""
    import httpx
    cfg = cfg or tg_cfg()
    if not cfg or not safe_str(text).strip(): return False
    chat = chat or cfg[1]
    ok, parts, cur = True, [], ""
    for line in safe_str(text).split("\n"):
        if len(cur) + len(line) > 3900: parts.append(cur); cur = ""
        cur += line + "\n"
    parts.append(cur)
    err = ""
    for k, p in enumerate(parts):
        try:
            body = {"chat_id": chat, "text": p, "parse_mode": "HTML", "disable_web_page_preview": True}
            r = httpx.post(f"https://api.telegram.org/bot{cfg[0]}/sendMessage", json=body, timeout=15)
            if r.status_code == 400:
                j = _tg_json(r); new_id = (j.get("parameters") or {}).get("migrate_to_chat_id")
                if new_id: body["chat_id"] = chat = str(new_id)                     # nhóm đã nâng cấp supergroup -> ID mới
                elif "parse" in safe_str(j.get("description")).lower():             # lỗi thẻ HTML -> gửi chữ thường
                    body.pop("parse_mode"); body["text"] = re.sub(r"</?[a-z]+>", "", p).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
                r = httpx.post(f"https://api.telegram.org/bot{cfg[0]}/sendMessage", json=body, timeout=15)
            if r.status_code != 200:
                ok = False; err = tg_err_text(r.status_code, safe_str(_tg_json(r).get("description")))
                if r.status_code in (401, 404): err += f" · token đang dùng: {tg_token_shape(cfg[0])}"
        except Exception as e: ok, err = False, f"mất kết nối tới Telegram ({str(e)[:120]})"
        if k < len(parts) - 1: time.sleep(1.1)
    if ok: _shared().pop("tg_err", None)
    else: _shared()["tg_err"] = f"{vn_now():%d/%m %H:%M} – {err}"
    return ok

def _tg_json(r):
    try: return r.json() or {}
    except Exception: return {}

def tg_err_text(code, desc):
    """Lỗi Telegram -> câu dễ hiểu + cách sửa."""
    hint = {401: "bot_token SAI hoặc đã /revoke – lấy token mới ở @BotFather rồi sửa Secrets",
            403: "bot bị xoá khỏi nhóm / bị chặn – thêm lại bot vào nhóm",
            404: "bot_token sai định dạng – copy lại nguyên token từ @BotFather"}.get(code)
    if code == 400 and "chat not found" in desc.lower(): hint = "chat_id sai hoặc bot chưa vào nhóm – thêm bot vào nhóm, lấy lại chat_id (dạng -100…)"
    return f"{hint or 'Telegram từ chối'} [{code}: {desc}]"

# --- EMAIL cảnh báo QUÁ HẠN (user 24/10: ngoài Telegram gửi Gmail cho cả danh sách) ---
# Gmail SMTP + App Password (miễn phí, ~500 thư/ngày). secrets [email] smtp_user, smtp_password (+ to = [...] tuỳ chọn).
# Danh sách người nhận sửa trong app: Người dùng › 📣 Thông báo (bảng crm_notify_recipients).
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

def email_cfg():
    try: c = dict(st.secrets.get("email", {}))
    except Exception: c = {}
    u, pw = safe_str(c.get("smtp_user")), re.sub(r"\s+", "", safe_str(c.get("smtp_password")))   # App Password copy có dấu cách
    hook, hkey = safe_str(c.get("webhook_url")), safe_str(c.get("webhook_key"))   # Google Apps Script (Streamlit Cloud chặn SMTP)
    if not ((u and pw) or hook) or str(c.get("enabled", True)).lower() in ("false", "0", "no"): return None
    extra = c.get("to") or []
    if isinstance(extra, str): extra = re.split(r"[,;\s]+", extra)
    return {"user": u, "password": pw, "host": safe_str(c.get("smtp_host")) or "smtp.gmail.com", "port": int(to_float(c.get("smtp_port")) or 465),
            "from_name": safe_str(c.get("from_name")) or "APL CRM", "to": [safe_str(x) for x in extra if safe_str(x)],
            "webhook": hook, "webhook_key": hkey}

def email_recipients(rows, extra=()):
    """Email người nhận: bảng crm_notify_recipients (active khác 'N') + secrets; bỏ trùng / sai định dạng."""
    out = [safe_str(r.get("email")).lower() for r in rows if safe_str(r.get("active")).upper() != "N"] + [safe_str(x).lower() for x in extra]
    return sorted({e for e in out if EMAIL_RE.match(e)})

def tg_to_html(text):
    return ("<div style=\"font-family:Arial,sans-serif;font-size:14px;line-height:1.55\">" + safe_str(text).replace("\n", "<br>")
            + "<br><br><span style=\"color:#888;font-size:12px\">— APL CRM · email tự động, không cần trả lời</span></div>")

def email_send(subject, text, to, cfg=None):
    """Gửi 1 email HTML tới danh sách (BCC – người nhận không thấy email của nhau). True nếu gửi được; lỗi -> ghi _shared()['mail_err']."""
    import smtplib, ssl
    from email.mime.text import MIMEText
    from email.header import Header
    from email.utils import formataddr
    cfg = cfg or email_cfg()
    if not cfg or not to: return False
    if cfg.get("webhook"): return _email_webhook(subject, text, to, cfg)
    msg = MIMEText(tg_to_html(text), "html", "utf-8")
    msg["Subject"] = Header(subject, "utf-8"); msg["From"] = formataddr((str(Header(cfg["from_name"], "utf-8")), cfg["user"])); msg["To"] = cfg["user"]
    errs = []
    for port in dict.fromkeys([cfg["port"], 465, 587]):              # cổng 465 (SSL) bị chặn / đóng kết nối -> thử 587 (STARTTLS)
        try:
            if port == 587:
                with smtplib.SMTP(cfg["host"], port, timeout=20) as s:
                    s.starttls(context=ssl.create_default_context())
                    s.login(cfg["user"], cfg["password"]); s.sendmail(cfg["user"], [cfg["user"]] + list(to), msg.as_string())
            else:
                with smtplib.SMTP_SSL(cfg["host"], port, context=ssl.create_default_context(), timeout=20) as s:
                    s.login(cfg["user"], cfg["password"]); s.sendmail(cfg["user"], [cfg["user"]] + list(to), msg.as_string())
            _shared().pop("mail_err", None)
            return True
        except Exception as e:
            errs.append(f"cổng {port}: {str(e)[:150] or type(e).__name__}")
            if isinstance(e, smtplib.SMTPAuthenticationError) or "535" in str(e) or "534" in str(e): break   # sai mật khẩu: thử cổng khác vô ích
    e = " · ".join(errs)
    hint = ("smtp_user / App Password sai – tạo lại App Password (cần bật Xác minh 2 bước), không dùng mật khẩu Gmail thường. "
            if "535" in e or "534" in e or "Username and Password" in e else
            "không kết nối được máy chủ Gmail – kiểm tra Secrets: smtp_host = \"smtp.gmail.com\" (hoặc xoá dòng smtp_host / smtp_port). "
            if "closed" in e.lower() or "timed out" in e.lower() or "refused" in e.lower() else "")
    _shared()["mail_err"] = f"{vn_now():%d/%m %H:%M} – {hint}{e}"
    return False

def _email_webhook(subject, text, to, cfg):
    """Gửi qua Google Apps Script web app (HTTPS) – dùng khi máy chủ chặn SMTP. Script trả 'ok' nếu MailApp gửi được."""
    import httpx
    try:
        r = httpx.post(cfg["webhook"], json={"key": cfg.get("webhook_key", ""), "bcc": list(to), "subject": subject,
                                             "html": tg_to_html(text), "name": cfg["from_name"]}, timeout=30, follow_redirects=True)
        body = r.text.strip()[:200]
        if r.status_code == 200 and body.startswith("ok"):
            _shared().pop("mail_err", None); return True
        err = f"Apps Script trả: {body or r.status_code}" + (" – webhook_key không khớp KEY trong script" if "key" in body.lower() else "")
    except Exception as e: err = f"không gọi được Apps Script ({str(e)[:150]})"
    _shared()["mail_err"] = f"{vn_now():%d/%m %H:%M} – {err}"
    return False

def tg_event(key, text, kind="other"):
    """Ghi 1 SỰ KIỆN vào hàng đợi chung (KHÔNG gửi ngay). Cùng key (vd 1 task sửa 5 lần) -> giữ trạng thái mới nhất.
    Luồng nền gom tất cả thành 1 tin. Chưa cấu hình Telegram -> bỏ qua."""
    if not tg_cfg(): return
    sh, now = _shared(), time.time()
    with sh["lock"]:
        q = sh.setdefault("tg_q", {})
        first = q.get(key, {}).get("t0", now)
        q[key] = {"text": text, "kind": kind if kind in dict(TG_SECTIONS) else "other", "t0": first, "t": now}

def tg_take_due(q, now, debounce=TG_DEBOUNCE, max_wait=TG_MAX_WAIT):
    """Lấy các sự kiện đến lượt gửi (cả hàng đợi yên 2 phút, hoặc sự kiện cũ nhất đã chờ 10 phút). Trả {key: sự kiện} và xoá khỏi q."""
    if not q: return {}
    if now - max(e["t"] for e in q.values()) < debounce and now - min(e["t0"] for e in q.values()) < max_wait: return {}
    out = dict(q); q.clear()
    return out

def tg_format_events(events, now=None):
    """Nhiều sự kiện -> 1 tin, chia mục Đơn hàng / Dự án / Issue."""
    if not events: return ""
    now = now or vn_now()
    lines = [f"📣 <b>CẬP NHẬT CRM</b> · {now:%H:%M %d/%m}"]
    for kind, title in TG_SECTIONS:
        ev = sorted([e for e in events if e["kind"] == kind], key=lambda e: e["t"])
        if not ev: continue
        lines += ["", f"<b>{title}</b>"] + [f"• {e['text']}" for e in ev[:TG_MAX_LINES]]
        if len(ev) > TG_MAX_LINES: lines.append(f"<i>… +{len(ev) - TG_MAX_LINES} cập nhật khác (xem trên CRM)</i>")
    return "\n".join(lines)

def _task_pct(v):
    return int(to_float(re.split(r"[%\s]", safe_str(v) or "0")[0]))

def tg_watch_items(data, today, now_utc=None):
    """Các việc cần chú ý: {key: (mục, dòng mô tả, quá_hạn?)}. data = {'tracking','payments','tasks','projects','issues'} (list dict).
    key có kèm HẠN -> đổi hạn rồi lại quá hạn thì báo lại 1 lần."""
    out = {}
    for r in data.get("tracking", []):
        otype, status = safe_str(r.get("order_type")), safe_str(r.get("status"))
        if (otype == "NCC" and status in ("Arrived", "Delivered")) or (otype == "KH" and status == "Delivered"): continue
        d = parse_date(r.get("eta"))
        if d and d < today:
            who = "giao cho khách" if otype == "KH" else "NCC giao về"
            out[f"late:trk:{otype}:{safe_str(r.get('po_no'))}:{d}"] = (
                "po", f"🔴 PO <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – {who} QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m})", True)
    for r, h in order_pending(data.get("tracking", []), now_utc):     # PO NCC quá 24h chưa xác nhận đặt hàng
        if h >= ORDER_CONFIRM_HOURS:
            out[f"late:order:{safe_str(r.get('po_no'))}"] = (
                "po", f"🛒 PO NCC <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – {int(h)} giờ CHƯA xác nhận đã đặt hàng (quên đặt?)", True)
    late_po = {}                                     # Đếm ngược PO (crm_po_follow): gộp theo PO, không mỗi dòng hàng 1 tin
    for r in data.get("follow", []):
        if safe_str(r.get("status")) == "delivered": continue
        d = parse_po_date(r.get("deadline"))
        if d and d < today:
            k = (safe_str(r.get("customer")), safe_str(r.get("po_no")))
            late_po.setdefault(k, []).append((d, r))
    for (cus, po), lst in late_po.items():
        d = min(x[0] for x in lst)
        out[f"late:follow:{cus}:{po}:{d}"] = (
            "po", f"🔴 PO <b>{tg_esc(po)}</b> · {tg_esc(cus)} – {len(lst)} mặt hàng chưa giao, QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m})", True)
    for p in data.get("payments", []):
        if is_paid_row(p): continue
        d = parse_date(p.get("eta_payment"))
        if d and d < today:
            out[f"late:pay:{safe_str(p.get('po_no'))}:{safe_str(p.get('invoice_no'))}:{d}"] = (
                "po", f"💰 Công nợ PO <b>{tg_esc(p.get('po_no'))}</b> · {tg_esc(p.get('partner'))} · HĐ {tg_esc(p.get('invoice_no')) or '-'} – "
                      f"QUÁ HẠN {(today - d).days} ngày (hạn {d:%d/%m}), kế toán CHƯA xác nhận đã nhận tiền", True)
    pname = {safe_str(p.get("project_code")): safe_str(p.get("project_name")) or safe_str(p.get("project_code")) for p in data.get("projects", [])}
    for t in data.get("tasks", []):
        if safe_str(t.get("status")) == "Done" or _task_pct(t.get("progress_pct")) >= 100: continue
        d = parse_date(t.get("end_date"))
        if d and d < today:
            out[f"late:task:{safe_str(t.get('project_code'))}:{safe_str(t.get('task_name'))}:{d}"] = (
                "project", f"🛠 <b>{tg_esc(pname.get(safe_str(t.get('project_code')), t.get('project_code')))}</b> · {tg_esc(t.get('task_name'))} "
                           f"({tg_esc(t.get('assignee')) or 'chưa giao'}) – QUÁ HẠN {(today - d).days} ngày, đang {_task_pct(t.get('progress_pct'))}%", True)
    for p in data.get("projects", []):              # Dự án: BƯỚC TIẾP THEO quá hạn (chống quên – user 24/10)
        if not prj_is_open(p): continue
        d = parse_date(p.get("next_due"))
        if d and d < today:
            out[f"late:prjnext:{safe_str(p.get('project_code'))}:{d}:{norm_key(p.get('next_action'))[:40]}"] = (
                "project", f"⏰ <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> · bước tiếp theo "
                           f"<i>{tg_esc(p.get('next_action')) or '(chưa ghi)'}</i> ({tg_esc(p.get('owner')) or 'chưa giao'}) – QUÁ HẠN {(today - d).days} ngày", True)
    for i in data.get("issues", []):
        if safe_str(i.get("status")) in ("Resolved", "Closed"): continue
        d = parse_date(safe_str(i.get("last_updated"))[:10])
        if d and (today - d).days >= 2:
            out[f"stale:issue:{i.get('id')}:{d}"] = (
                "issue", f"⚠️ Issue <b>{tg_esc(safe_str(i.get('description'))[:80])}</b> ({tg_esc(i.get('assignee')) or 'chưa giao'}) – "
                         f"{(today - d).days} ngày chưa cập nhật", True)
    return out

def tg_digest(data, today, now=None):
    """BẢN TỔNG HỢP buổi sáng: 1 tin duy nhất – việc quá hạn + việc team đang theo dõi (📌)."""
    now = now or vn_now()
    items = tg_watch_items(data, today, now - timedelta(hours=7))   # now = giờ VN, created_ts = UTC
    lines = [f"☀️ <b>TỔNG HỢP CRM</b> · {today:%d/%m/%Y}"]
    for kind, title in TG_SECTIONS[:3]:
        ls = [v[1] for v in items.values() if v[0] == kind]
        if not ls: continue
        lines += ["", f"<b>{title}</b> ({len(ls)})"] + [f"• {x}" for x in ls[:TG_MAX_LINES]]
        if len(ls) > TG_MAX_LINES: lines.append(f"<i>… +{len(ls) - TG_MAX_LINES} việc khác (xem Tracking / Dự án / Issue)</i>")
    soon = []
    for r in data.get("tracking", []):
        if safe_str(r.get("status")) in ("Arrived", "Delivered"): continue
        d = parse_date(r.get("eta"))
        if d and 0 <= (d - today).days <= 3:
            soon.append(f"🟠 PO <b>{tg_esc(r.get('po_no'))}</b> · {tg_esc(r.get('partner'))} – còn {(d - today).days} ngày (hạn {d:%d/%m})")
    fsoon = {}
    for r in data.get("follow", []):
        d = parse_po_date(r.get("deadline"))
        if safe_str(r.get("status")) != "delivered" and d and 0 <= (d - today).days <= 3:
            fsoon.setdefault((safe_str(r.get("customer")), safe_str(r.get("po_no"))), []).append(d)
    for (cus, po), ds in fsoon.items():
        soon.append(f"🟠 PO <b>{tg_esc(po)}</b> · {tg_esc(cus)} – {len(ds)} mặt hàng, còn {(min(ds) - today).days} ngày (hạn {min(ds):%d/%m})")
    for p in data.get("projects", []):
        d = parse_date(p.get("next_due"))
        if prj_is_open(p) and d and 0 <= (d - today).days <= 3:
            soon.append(f"⏰ Dự án <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> · {tg_esc(p.get('next_action'))} "
                        f"({tg_esc(p.get('owner')) or '-'}) – {'HÔM NAY' if d == today else f'còn {(d - today).days} ngày'}")
    if soon: lines += ["", f"<b>⏳ SẮP ĐẾN HẠN ≤ 3 NGÀY</b> ({len(soon)})"] + [f"• {x}" for x in soon[:TG_MAX_LINES]]
    rem = tg_pay_reminders(data, today)
    if rem: lines += ["", f"<b>💰 SẮP ĐẾN HẠN THANH TOÁN ≤ {PAY_REMIND_DAYS} NGÀY</b> ({len(rem)})"] + [f"• {x}" for x in list(rem.values())[:TG_MAX_LINES]]
    if today.day >= INVOICE_REMIND_DAY:             # cuối tháng: nhắc xuất hoá đơn các đơn đã giao
        w = invoice_waiting(data.get("payments", []))
        if w:
            lines += ["", f"<b>🧾 CUỐI THÁNG – CHỜ XUẤT HOÁ ĐƠN</b> ({sum(len(v) for v in w.values())} đơn)"]
            lines += [f"• {tg_esc(c)}: {len(v)} đơn ({tg_esc(', '.join(safe_str(p.get('po_no')) for p in v[:5]))}{'…' if len(v) > 5 else ''})"
                      for c, v in list(w.items())[:TG_MAX_LINES]]
    watched = [f"📌 Dự án <b>{tg_esc(p.get('project_name') or p.get('project_code'))}</b> – {tg_esc(prj_stage(p))}"
               + (f" · ➡️ {tg_esc(p.get('next_action'))}" if safe_str(p.get("next_action")) else "")
               for p in data.get("projects", []) if p.get("watch") in (True, "true", "TRUE", 1) and prj_is_open(p)]
    watched += [f"📌 Issue <b>{tg_esc(safe_str(i.get('description'))[:80])}</b> – {tg_esc(i.get('status'))} {_task_pct(i.get('progress_pct'))}%"
                for i in data.get("issues", []) if i.get("watch") in (True, "true", "TRUE", 1) and safe_str(i.get("status")) != "Closed"]
    if watched: lines += ["", "<b>📌 TEAM ĐANG THEO DÕI</b>"] + [f"• {x}" for x in watched[:TG_MAX_LINES]]
    if len(lines) == 1: lines.append("✅ Không có việc quá hạn. Chúc cả team một ngày tốt lành!")
    return "\n".join(lines), set(items)

PAY_REMIND_DAYS = 2        # user 24/10: trước hạn thanh toán ~2 ngày -> nhắc hẹn (1 lần)

def tg_pay_reminders(data, today):
    """Công nợ đã xuất HĐ, chưa nhận tiền, còn ≤ 2 ngày đến hạn -> {key: dòng nhắc}. Hạn = ngày HĐ + điều khoản thanh toán của khách."""
    out = {}
    for p in data.get("payments", []):
        if is_paid_row(p) or safe_str(p.get("payment_status")) == INVOICE_WAIT: continue
        d = parse_date(p.get("eta_payment"))
        if d and 0 <= (d - today).days <= PAY_REMIND_DAYS:
            out[f"remind:pay:{safe_str(p.get('po_no'))}:{safe_str(p.get('invoice_no'))}:{d}"] = (
                f"💰 PO <b>{tg_esc(p.get('po_no'))}</b> · {tg_esc(p.get('partner'))} · HĐ {tg_esc(p.get('invoice_no')) or '-'} – "
                f"{'ĐẾN HẠN HÔM NAY' if d == today else f'còn {(d - today).days} ngày'} (hạn {d:%d/%m})")
    return out

def tg_new_overdue(data, sent, today, kinds=None, now_utc=None):
    """Việc MỚI quá hạn (chưa từng báo) -> (1 tin gộp, các key). Đã báo rồi thì thôi – sáng hôm sau có trong bản tổng hợp.
    kinds: chỉ lấy các loại này (nhóm PO / Dự án / Issue riêng)."""
    new = {k: v for k, v in tg_watch_items(data, today, now_utc).items() if k not in sent and (kinds is None or v[0] in kinds)}
    if not new: return "", set()
    lines = ["🚨 <b>MỚI QUÁ HẠN</b>"]
    for kind, title in TG_SECTIONS[:3]:
        ls = [v[1] for v in new.values() if v[0] == kind]
        if ls:
            lines += [f"<b>{title}</b>"] + [f"• {x}" for x in ls[:TG_MAX_LINES]]
            if len(ls) > TG_MAX_LINES: lines.append(f"<i>… +{len(ls) - TG_MAX_LINES} việc khác</i>")
    return "\n".join(lines), set(new)

def tg_task_changes(prj_name, old_rows, new_rows):
    """So bảng công việc trước/sau khi sửa -> [(key, dòng)] chỉ những thay đổi THẬT (tiến độ, trạng thái, người làm, hạn)."""
    def k(r): return safe_str(r.get("task_name")).strip()
    old = {k(r): r for r in old_rows if k(r)}
    new = {k(r): r for r in new_rows if k(r)}
    out, P = [], tg_esc(prj_name)
    for name, r in new.items():
        o = old.get(name)
        if o is None:
            out.append((f"task:{prj_name}:{name}", f"<b>{P}</b> · ➕ việc mới <i>{tg_esc(name)}</i> ({tg_esc(r.get('assignee')) or 'chưa giao'})")); continue
        ch = []
        if _task_pct(o.get("progress_pct")) != _task_pct(r.get("progress_pct")):
            ch.append(f"{_task_pct(o.get('progress_pct'))}% → <b>{_task_pct(r.get('progress_pct'))}%</b>")
        if safe_str(o.get("status")) != safe_str(r.get("status")): ch.append(f"{tg_esc(o.get('status'))} → <b>{tg_esc(r.get('status'))}</b>")
        if safe_str(o.get("assignee")) != safe_str(r.get("assignee")): ch.append(f"giao cho <b>{tg_esc(r.get('assignee'))}</b>")
        if parse_date(o.get("end_date")) != parse_date(r.get("end_date")) and parse_date(r.get("end_date")):
            ch.append(f"hạn mới {parse_date(r.get('end_date')):%d/%m}")
        if ch: out.append((f"task:{prj_name}:{name}", f"<b>{P}</b> · {tg_esc(name)}: " + ", ".join(ch)))
    for name in old.keys() - new.keys():
        out.append((f"task:{prj_name}:{name}", f"<b>{P}</b> · 🗑 bỏ việc <i>{tg_esc(name)}</i>"))
    return out

def _tg_load(client):
    def rows(t):
        try:
            out, a = [], 0
            while True:
                part = client.table(t).select("*").range(a, a + 999).execute().data or []
                out += part; a += 1000
                if len(part) < 1000: return out
        except Exception: return []
    return {"tracking": rows("crm_tracking"), "follow": rows("crm_po_follow"), "payments": rows("crm_payments"), "tasks": rows("crm_project_tasks"),
            "projects": rows("crm_projects"), "issues": rows("crm_issues")}

def _tg_sent_keys(client, sh):
    """Key đã gửi: đọc DB (bền qua khởi động lại) + bộ nhớ (khi chưa chạy SQL tạo crm_notify_log)."""
    mem = sh.setdefault("tg_sent", set())
    try:
        out, a = set(), 0
        while True:
            part = client.table("crm_notify_log").select("key").range(a, a + 999).execute().data or []
            out |= {r["key"] for r in part}; a += 1000
            if len(part) < 1000: break
        sh["tg_db"] = True
        return out | mem
    except Exception:
        sh["tg_db"] = False
        return set(mem)

def _tg_mark(client, sh, keys):
    keys = [k for k in keys if k]
    sh.setdefault("tg_sent", set()).update(keys)
    if not keys or not sh.get("tg_db"): return
    try:
        for a in range(0, len(keys), 200):
            client.table("crm_notify_log").upsert([{"key": k, "sent_at": datetime.utcnow().isoformat()} for k in keys[a:a + 200]]).execute()
    except Exception: pass

def tg_cycle(client, now=None, send=None, mail=None):
    """1 vòng của luồng cảnh báo (tách riêng để test). Telegram: sự kiện gộp + tổng hợp + mới quá hạn + nhắc hẹn.
    Email (nếu cấu hình): mỗi đợt MỚI QUÁ HẠN + bản tổng hợp sáng khi đang có việc quá hạn. Trả list tin đã gửi."""
    tcfg, ecfg = tg_cfg(), email_cfg()
    if not tcfg and not ecfg and send is None and mail is None: return []
    cfg = tcfg or ("", "", 8, (21, 7))
    if send is None: send = (lambda t, chat=None: tg_send(t, cfg, chat)) if tcfg else (lambda t, chat=None: True)
    if mail is None:
        def mail(subject, text):
            if not ecfg: return False
            try: rows = client.table("crm_notify_recipients").select("*").execute().data or []
            except Exception: rows = []
            return email_send(subject, text, email_recipients(rows, ecfg["to"]), ecfg)
    chats = tg_chats(cfg[1])
    sh, now = _shared(), now or vn_now()
    sent_msgs = []
    if tg_quiet(now, cfg[3]): return []                              # 21h–7h: giữ nguyên hàng đợi, sáng gửi
    with sh["lock"]: due = tg_take_due(sh.setdefault("tg_q", {}), time.time())
    by_chat = {}
    for k, e in due.items(): by_chat.setdefault(chats.get(e["kind"], cfg[1]), {})[k] = e
    for chat, evs in by_chat.items():                                  # mỗi nhóm 1 tin gộp
        msg = tg_format_events(list(evs.values()), now)
        if send(msg, chat): sent_msgs.append(msg)
        else:                                                          # lỗi mạng: trả lại hàng đợi (bản mới hơn cùng key thắng)
            with sh["lock"]:
                for k, e in evs.items(): sh["tg_q"].setdefault(k, e)
    if now.hour < cfg[2]: return sent_msgs                             # trước giờ tổng hợp: việc quá hạn qua đêm vào bản tổng hợp
    if time.time() - sh.get("tg_last_check", 0) < TG_CHECK_EVERY and sh.get("tg_last_check"): return sent_msgs
    sh["tg_last_check"] = time.time()
    data, sent, today = _tg_load(client), _tg_sent_keys(client, sh), now.date()
    now_utc = now - timedelta(hours=7)                                 # created_ts PO NCC ghi giờ UTC
    if "init" not in sent:                                             # lần bật đầu tiên: KHÔNG xả cảnh báo cũ
        _tg_mark(client, sh, ["init"] + list(tg_watch_items(data, today, now_utc)))
        return sent_msgs
    dkey = f"digest:{today.isoformat()}"
    if now.hour >= cfg[2] and dkey not in sent:                       # tổng hợp: gửi nhóm chung (toàn cảnh)
        msg, keys = tg_digest(data, today, now)
        t_ok = send(msg, cfg[1])                                       # Telegram lỗi vẫn gửi email (bản cũ: Tele lỗi -> mất luôn email)
        m_ok = bool(keys) and mail(f"[CRM] Tổng hợp {today:%d/%m/%Y}: {len(keys)} việc QUÁ HẠN cần xử lý", msg)
        if t_ok: sent_msgs.append(msg)
        if t_ok or m_ok: _tg_mark(client, sh, [dkey] + list(keys))
        return sent_msgs
    mails = []
    for chat in dict.fromkeys(chats.values()):                         # việc MỚI quá hạn: mỗi nhóm nhận đúng loại của mình
        kinds = {k for k, c in chats.items() if c == chat}
        msg, keys = tg_new_overdue(data, sent, today, kinds, now_utc)
        if not msg: continue
        t_ok = send(msg, chat)
        if t_ok: sent_msgs.append(msg); _tg_mark(client, sh, keys)
        mails.append((msg, keys, t_ok))
    if mails:                                                          # email: 1 thư gộp mọi nhóm (kể cả khi Telegram lỗi)
        if mail(f"[CRM] CẢNH BÁO: {sum(len(k) for _, k, _ in mails)} việc MỚI QUÁ HẠN", "\n\n".join(m for m, _, _ in mails)):
            _tg_mark(client, sh, [x for _, k, t in mails if not t for x in k])
    rem = {k: v for k, v in tg_pay_reminders(data, today).items() if k not in sent}    # nhắc hẹn thanh toán: 1 lần / khoản
    if rem:
        msg = "⏰ <b>NHẮC HẸN THANH TOÁN</b> (kế toán theo dõi, nhận tiền thì xác nhận trên CRM)\n" + "\n".join(f"• {x}" for x in rem.values())
        if send(msg, chats.get("po", cfg[1])): sent_msgs.append(msg); _tg_mark(client, sh, list(rem))
    return sent_msgs
def _tg_loop(client):
    while True:
        try: tg_cycle(client)
        except Exception: pass
        time.sleep(60)

def ensure_telegram_worker():
    """Bật luồng nền Telegram 1 lần / tiến trình server (chỉ khi đã cấu hình secrets [telegram]; test / demo luôn tắt)."""
    import threading, os
    try: worker_on = str(dict(st.secrets.get("telegram", {})).get("worker", True)).lower() not in ("false", "0", "no")
    except Exception: worker_on = False
    if not (tg_cfg() or email_cfg()) or not worker_on or os.environ.get("CRM_DEMO"): return
    sh = _shared()
    with sh["lock"]:
        t = sh.get("tg_thread")
        if t is None or not t.is_alive():
            sh["tg_thread"] = threading.Thread(target=_tg_loop, args=(_raw_supabase,), daemon=True, name="crm-telegram")
            sh["tg_thread"].start()

# =============================================================================
# TRANG DỰ ÁN (user duyệt 24/10): hồ sơ theo GIAI ĐOẠN + bước tiếp theo/hạn (Telegram nhắc) + nhật ký + hạng mục nháp -> báo giá.
# Dự án sửa chữa / cải tiến / phần mềm thường kéo dài, chưa đủ data báo giá -> theo dõi bằng nhật ký + bước tiếp theo, không bắt vẽ Gantt.
# Task / Gantt chỉ dùng ở giai đoạn Thực hiện. Lưu TỪNG DÒNG (bản cũ xoá hết rồi ghi lại -> 2 người sửa cùng lúc mất dữ liệu).
# Quyền theo tài khoản đăng nhập (bỏ mật khẩu riêng 'admin123' của tab cũ); chi phí / lãi chỉ Giám đốc xem.
# =============================================================================
PRJ_STAGES = ["1. Yêu cầu / khảo sát", "2. Chuẩn bị data / giải pháp", "3. Gửi KH đánh giá / thử nghiệm", "4. Báo giá", "5. Có PO",
              "6. Thực hiện / giao", "7. Nghiệm thu / bảo hành", "Đóng – Thắng", "Đóng – Thua", "Đóng – Hoãn"]
PRJ_TYPES = ["Sửa chữa", "Cải tiến", "Phần mềm", "Hàng mới", "Khác"]
PRJ_LEGACY = {"Completed": "Đóng – Thắng", "Cancelled": "Đóng – Thua", "On Hold": "Đóng – Hoãn", "In Progress": "6. Thực hiện / giao"}
TASK_STATUS = ["To-do", "Doing", "Review", "Done"]
PRJ_ITEM_COLS = ["item_code", "description", "specs", "qty", "unit", "supplier_asked", "est_price", "note"]

def prj_stage(p):
    """Giai đoạn hiện tại; dự án cũ (chỉ có status In Progress / Completed…) -> quy đổi."""
    s = safe_str(p.get("stage"))
    return s if s in PRJ_STAGES else PRJ_LEGACY.get(safe_str(p.get("status")), PRJ_STAGES[0])

def prj_is_open(p):
    return not prj_stage(p).startswith("Đóng")

def prj_advance(cur, target):
    """Tự chuyển giai đoạn khi có báo giá / PO – chỉ TIẾN lên, không lùi, không mở lại dự án đã đóng. Trả giai đoạn mới hoặc None."""
    if cur.startswith("Đóng") or cur not in PRJ_STAGES or target not in PRJ_STAGES: return None
    return target if PRJ_STAGES.index(cur) < PRJ_STAGES.index(target) else None

def refs_add(s, v):
    items = [x.strip() for x in safe_str(s).split(",") if x.strip()]
    if safe_str(v) and safe_str(v) not in items: items.append(safe_str(v))
    return ", ".join(items)

def prj_quote_key(q):
    """Số báo giá bỏ đuôi bản sửa đổi, viết hoa: apl-valve-20261024-r2 -> APL-VALVE-20261024 (so khớp báo giá của dự án)."""
    return re.sub(r"-R\d+$", "", safe_str(q).strip().upper())   # viết hoa TRƯỚC rồi mới bỏ đuôi (-r2 cũng là bản sửa đổi)

def prj_next_code(existing, today):
    """Mã dự án tự động PRJ-yymm-NN chưa dùng."""
    pre = f"PRJ-{today:%y%m}-"
    nums = [int(c[len(pre):]) for c in map(safe_str, existing) if c.upper().startswith(pre) and c[len(pre):].isdigit()]
    return f"{pre}{(max(nums) + 1) if nums else 1:02d}"

def diff_rows(old_rows, new_rows, cols, id_col="id"):
    """Bảng sửa kiểu Excel -> lưu TỪNG DÒNG: (thêm mới, [(id, payload)] sửa, [id] xoá). Dòng trống bỏ qua; số 1 và 1.0 coi là như nhau."""
    def norm(v):
        if v is None or (isinstance(v, float) and v != v): return ""
        if hasattr(v, "isoformat"): return v.isoformat()[:10]
        if isinstance(v, (int, float)): return f"{float(v):g}"
        return safe_str(v)
    old = {r.get(id_col): r for r in old_rows if r.get(id_col) is not None}
    ins, upd, seen = [], [], set()
    for r in new_rows:
        rid = r.get(id_col)
        rid = None if rid is None or (isinstance(rid, float) and rid != rid) else (int(rid) if isinstance(rid, float) else rid)
        vals = {c: r.get(c) for c in cols}
        if all(norm(v) == "" for v in vals.values()): continue
        if rid is None or rid not in old: ins.append(vals); continue
        seen.add(rid)
        pay = {c: v for c, v in vals.items() if norm(v) != norm(old[rid].get(c))}
        if pay: upd.append((rid, pay))
    return ins, upd, [i for i in old if i not in seen]

def prj_items_to_quote(items):
    """Hạng mục nháp (chưa báo giá) -> dòng đưa sang trang Báo giá: code, tên, specs, SL, giá vốn ước tính."""
    out = []
    for it in items:
        if safe_str(it.get("status")) == "quoted" or not (safe_str(it.get("description")) or safe_str(it.get("item_code"))): continue
        out.append({"id": it.get("id"), "code": safe_str(it.get("item_code")), "name": safe_str(it.get("description")),
                    "specs": safe_str(it.get("specs")), "qty": to_float(it.get("qty")) or 1.0, "cost": to_float(it.get("est_price"))})
    return out

def prj_projects_for_quotes(projects, quote_nos):
    """Dự án nào đã báo giá (quote_refs) khớp các số báo giá này (bỏ qua đuôi -R1, -R2)."""
    want = {prj_quote_key(q) for q in quote_nos if safe_str(q)}
    return [p for p in projects if want & {prj_quote_key(x) for x in safe_str(p.get("quote_refs")).split(",") if x.strip()}]

def _me_name():
    u = st.session_state.get("auth_user") or {}
    return safe_str(u.get("full_name")) or safe_str(u.get("username"))

def prj_log(code, note, kind="log", files=""):
    """1 dòng nhật ký dự án (kind: log = người ghi, system = app tự ghi khi đổi giai đoạn / báo giá / PO)."""
    try: db_insert("crm_project_logs", [{"project_code": code, "ts": vn_now().strftime("%Y-%m-%d %H:%M"), "username": _me_name(),
                                         "kind": kind, "note": note, "files": files}])
    except Exception: pass                                    # chưa chạy SQL tạo bảng nhật ký: không chặn thao tác chính

def prj_link(code, field, value, target_stage, label):
    """Gắn số báo giá / PO vào dự án + tự TIẾN giai đoạn + nhật ký + Telegram."""
    p = next((x for x in fetch_all_rows("crm_projects") if safe_str(x.get("project_code")) == safe_str(code)), None)
    if not p or safe_str(value) in [x.strip() for x in safe_str(p.get(field)).split(",")]: return False
    pay = {field: refs_add(p.get(field), value), "updated_at": vn_now().strftime("%Y-%m-%d %H:%M")}
    nxt = prj_advance(prj_stage(p), target_stage)
    if nxt: pay["stage"] = nxt
    try: db_update("crm_projects", pay, "project_code", code)
    except Exception: return False
    prj_log(code, f"{label} {value}" + (f" · giai đoạn → {nxt}" if nxt else ""), "system")
    tg_event(f"prj:{field}:{code}:{value}", f"🔗 Dự án <b>{tg_esc(p.get('project_name') or code)}</b>: {label} <b>{tg_esc(value)}</b>"
             + (f" · → {tg_esc(nxt)}" if nxt else ""), "project")
    return True

def prj_drive_folder(code, sub=None):
    return ["CRM_PROJECT_DOCS", safe_fname(code)] + ([sub] if sub else [])

# =============================================================================
# GIAO HÀNG -> BẰNG CHỨNG -> XUẤT HOÁ ĐƠN (user 24/10): giao xong PHẢI có file bằng chứng (ảnh, PDF, Word, Excel… bất kỳ);
# giao xong tự tạo phiếu 'Đợi xuất hóa đơn'; thường CUỐI THÁNG mới xuất -> gom nhiều PO của 1 khách vào 1 hoá đơn.
# =============================================================================
INVOICE_WAIT = "Đợi xuất hóa đơn"
INVOICE_REMIND_DAY = 25            # từ ngày 25: tin tổng hợp Telegram nhắc xuất hoá đơn cuối tháng

def po_key(po):
    return safe_str(po).strip().upper()

def upload_proof(po_no, files):
    """Tải MỌI file bằng chứng giao hàng lên Drive CRM_PROOF/<PO>. Trả (link thư mục, link ảnh đầu tiên, tên các file đã lưu).
    Thiếu link thư mục = Drive lỗi -> KHÔNG được chốt giao (tránh 'đã giao' mà mất bằng chứng)."""
    folder, img, names = "", "", []
    for k, f in enumerate(files or []):
        data = f.getvalue()
        lk, _ = upload_to_drive_structured(io.BytesIO(data), ["CRM_PROOF", safe_fname(po_key(po_no))], f.name)
        if not lk: continue
        folder = lk; names.append(f.name)
        if not img and f.name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            img, _ = upload_to_drive_simple(io.BytesIO(data), "CRM_PROOF", f"PRF_{safe_fname(po_key(po_no))}_{int(time.time())}_{k}_{f.name}")
    return folder, img, names

def invoice_rows_needed(delivered, payments):
    """PO vừa giao (list (po, khách, ngày giao, tiền)) -> các phiếu 'Đợi xuất hóa đơn' CẦN TẠO (PO đã có phiếu thì thôi)."""
    have = {po_key(p.get("po_no")) for p in payments}
    out = {}
    for po, cus, dd, amt in delivered:
        k = po_key(po)
        if not k or k in have: continue
        r = out.setdefault(k, {"po_no": safe_str(po).strip(), "partner": safe_str(cus), "payment_status": INVOICE_WAIT, "eta_payment": "",
                               "delivered_date": dd, "amount": 0.0, "source": "giao hàng"})
        r["amount"] += to_float(amt)
        r["delivered_date"] = max(r["delivered_date"], dd)
    return list(out.values())

def invoice_waiting(payments, today=None):
    """Đơn đã giao CHỜ XUẤT HOÁ ĐƠN gom theo khách: {khách: [phiếu…]} (khách nhiều đơn lên trước)."""
    g = {}
    for p in payments:
        if safe_str(p.get("payment_status")) == INVOICE_WAIT: g.setdefault(safe_str(p.get("partner")) or "(chưa rõ khách)", []).append(p)
    return dict(sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0])))

def invoice_batch_payload(customer, inv_no, inv_date):
    """1 hoá đơn cho nhiều PO của 1 khách: số + ngày HĐ, hạn thanh toán = ngày HĐ + điều khoản thanh toán của khách."""
    return {"invoice_no": safe_str(inv_no).strip(), "payment_status": "Đợi thanh toán", "invoice_date": inv_date.strftime("%d/%m/%Y"),
            "eta_payment": payment_due_date(customer, inv_date)[0].strftime("%d/%m/%Y"), "payment_date": ""}

def prj_upload_files(code, files, sub=None):
    """Tải file lên thư mục Drive của dự án. Trả link thư mục ('' nếu Drive lỗi)."""
    link = ""
    for f in files or []:
        lk, _ = upload_to_drive_structured(io.BytesIO(f.getvalue()), prj_drive_folder(code, sub), f.name)
        link = lk or link
    return link

# =============================================================================
# HOÁ ĐƠN & CHỨNG TỪ (user 26/10): hoá đơn, biên bản nghiệm thu / giao hàng… là dữ liệu CỰC KỲ quan trọng.
# File gốc: Google Drive CRM_CHUNG_TU/<Pháp nhân>/<Năm>/<Khách>/<PO> – RIÊNG TƯ (không mở 'ai có link'), KHÔNG ghi đè file cũ.
# Bản sao: máy anh Alex chạy DONG_BO_MEGA.bat (rclone copy Drive -> Mega, 1 chiều, KHÔNG xoá bên nào).
# Thông tin tra cứu: bảng crm_documents (DB chặn lệnh DELETE). Xoá trong app = cho vào 🗑 Thùng rác (cờ deleted) -> khôi phục được;
# file Drive không bao giờ bị app xoá. Mỗi file có mã SHA-256: chặn tải trùng + kiểm file sao lưu còn nguyên vẹn.
# =============================================================================
DOC_TABLE, DOC_ROOT = "crm_documents", "CRM_CHUNG_TU"
DOC_TYPES = {"Hóa đơn GTGT": "HD", "Biên bản nghiệm thu": "BBNT", "Biên bản giao hàng": "BBGH", "Biên bản giao hàng (bản in)": "BBGH-IN", "Phiếu xuất kho": "PXK",
             "Hợp đồng": "HDONG", "PO khách hàng": "PO", "Chứng từ khác": "CT"}
DOC_MOVE_COLS = ("entity", "customer", "po_no", "doc_date")       # đổi các cột này -> chuyển file sang đúng thư mục mới

def doc_folder(entity, customer, po_no, doc_date):
    d = parse_date(doc_date)
    return [DOC_ROOT, safe_fname(entity or "CHUA_RO_PHAP_NHAN"), str(d.year if d else vn_now().year),
            safe_fname(customer or "CHUA_RO_KHACH"), safe_fname(po_key(po_no) or "KHONG_PO")]

def doc_file_name(doc_type, doc_no, doc_date, orig):
    """<yyyymmdd>_<loại>_<số CT>_<tên gốc> – nhìn tên là biết, sắp xếp theo ngày trong Drive."""
    d = parse_date(doc_date)
    parts = [d.strftime("%Y%m%d") if d else "", DOC_TYPES.get(doc_type, "CT"), safe_fname(doc_no) if safe_str(doc_no) else "", safe_fname(orig)]
    return "_".join(p for p in parts if p)

def drive_upload_private(data, path_list, file_name):
    """Tải 1 file MỚI lên Drive (không ghi đè file trùng tên, không public). Trả (file_id, folder_id); lỗi -> ('', '')."""
    srv = get_drive_service()
    if not srv: return "", ""
    try:
        folder_id = get_or_create_folder_hierarchy(srv, path_list, ROOT_FOLDER_ID, public=False)
        media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mimetypes.guess_type(file_name)[0] or "application/octet-stream", resumable=True)
        return srv.files().create(body={"name": file_name, "parents": [folder_id]}, media_body=media, fields="id").execute()["id"], folder_id
    except Exception as e:
        st.error(f"Lỗi tải lên Drive ({file_name}): {str(e)[:200]}")
        return "", ""

def doc_sha(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()

def doc_get(r):
    """Nội dung file từ Drive + kiểm SHA-256. Trả (bytes|None, 'OK' / 'SAI MÃ' / '')."""
    fh = download_from_drive(r.get("file_id")) if safe_str(r.get("file_id")) else None
    if fh is None: return None, ""
    return fh.getvalue(), "OK" if not safe_str(r.get("sha256")) or doc_sha(fh.getvalue()) == r.get("sha256") else "SAI MÃ"

def doc_save(files, meta, existing):
    """Lưu các file chứng từ: Drive trước, ghi DB sau (Drive lỗi -> không ghi DB). Trả (đã lưu, [(tên, số CT trùng)], [tên lỗi])."""
    have = {safe_str(r.get("sha256")): r for r in existing if safe_str(r.get("sha256")) and not is_true(r.get("purged"))}
    who = (st.session_state.get("auth_user") or {}).get("username", "?")
    saved, dups, errs = [], [], []
    for f in files or []:
        data = f.getvalue(); h = doc_sha(data)
        if h in have:
            o = have[h]; dups.append((f.name, f"{o.get('doc_type')} {safe_str(o.get('doc_no'))} · {o.get('customer')}" + (" (đang ở 🗑 Thùng rác)" if is_true(o.get("deleted")) else "")))
            continue
        name = doc_file_name(meta.get("doc_type"), meta.get("doc_no"), meta.get("doc_date"), f.name)
        fid, folder = drive_upload_private(data, doc_folder(meta.get("entity"), meta.get("customer"), meta.get("po_no"), meta.get("doc_date")), name)
        rec = {**meta, "file_name": name, "orig_name": f.name, "file_id": fid, "folder_id": folder, "sha256": h, "size_kb": round(len(data) / 1024, 1),
               "uploaded_by": who, "uploaded_at": vn_now().strftime("%Y-%m-%d %H:%M"), "deleted": False}
        if not fid: errs.append(f.name); continue
        db_insert(DOC_TABLE, [rec]); saved.append(rec); have[h] = rec
    if saved: audit("thêm chứng từ", DOC_TABLE, ", ".join(r["file_name"] for r in saved))
    return saved, dups, errs

def doc_trash(rows, restore=False):
    """Cho vào / lấy ra khỏi 🗑 Thùng rác (KHÔNG xoá thật – DB cũng chặn lệnh xoá)."""
    who = (st.session_state.get("auth_user") or {}).get("username", "?")
    pay = {"deleted": False, "deleted_by": "", "deleted_at": ""} if restore else \
          {"deleted": True, "deleted_by": who, "deleted_at": vn_now().strftime("%Y-%m-%d %H:%M")}
    for r in rows: db_update(DOC_TABLE, pay, "id", r["id"])
    audit("khôi phục chứng từ" if restore else "cho chứng từ vào thùng rác", DOC_TABLE, ", ".join(safe_str(r.get("file_name")) for r in rows))

def doc_purge(rows, zip_name):
    """XOÁ HẲN (chỉ Giám đốc, SAU KHI đã tải ZIP sao lưu): file Drive vào thùng rác Drive (30 ngày), dòng DB giữ lại làm lịch sử (purged)
    – DB chặn DELETE. Bản trên Mega vẫn còn (đồng bộ 1 chiều không xoá)."""
    who = (st.session_state.get("auth_user") or {}).get("username", "?")
    trash_drive_files([r["file_id"] for r in rows if safe_str(r.get("file_id"))])
    for r in rows:
        db_update(DOC_TABLE, {"purged": True, "purged_by": who, "purged_at": vn_now().strftime("%Y-%m-%d %H:%M"), "purge_backup": zip_name}, "id", r["id"])
    audit("XOÁ HẲN chứng từ (đã sao lưu)", DOC_TABLE, f"{zip_name}: " + ", ".join(safe_str(r.get("file_name")) for r in rows))

def doc_move(row):
    """Sửa pháp nhân / khách / PO / ngày -> chuyển file Drive sang thư mục đúng (file giữ nguyên id). Trả folder_id mới ('' nếu lỗi)."""
    srv = get_drive_service()
    if not srv or not safe_str(row.get("file_id")): return ""
    try:
        new = get_or_create_folder_hierarchy(srv, doc_folder(row.get("entity"), row.get("customer"), row.get("po_no"), row.get("doc_date")),
                                             ROOT_FOLDER_ID, public=False)
        if new != safe_str(row.get("folder_id")):
            srv.files().update(fileId=row["file_id"], addParents=new, removeParents=safe_str(row.get("folder_id")) or None, body={}).execute()
        return new
    except Exception: return ""

def doc_filter(rows, q="", types=(), entity="", year=""):
    """Lọc chứng từ: q tìm không dấu trong số CT / PO / khách / ghi chú / tên file; mới nhất lên đầu."""
    k = norm_key(q)
    out = [r for r in rows
           if (not types or r.get("doc_type") in types) and (not entity or r.get("entity") == entity)
           and (not year or str((parse_date(r.get("doc_date")) or datetime.min.date()).year) == str(year))
           and (not k or k in norm_key(" ".join(safe_str(r.get(c)) for c in ("doc_no", "po_no", "customer", "note", "file_name", "orig_name", "doc_type"))))]
    return sorted(out, key=lambda r: (parse_date(r.get("doc_date")) or datetime.min.date(), safe_str(r.get("uploaded_at"))), reverse=True)

def doc_zip(rows):
    """Bản sao lưu: ZIP giữ cấu trúc thư mục + DANH_MUC.xlsx (kèm kết quả kiểm SHA-256). Trả (bytes, số file lỗi / sai mã)."""
    import zipfile
    buf, bad, idx = io.BytesIO(), 0, []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for r in rows:
            data, src = doc_get(r)
            ok = src == "OK"
            if data is not None:
                z.writestr("/".join(doc_folder(r.get("entity"), r.get("customer"), r.get("po_no"), r.get("doc_date"))[1:] + [safe_str(r.get("file_name")) or f"{r.get('id')}"]), data)
            bad += not ok
            idx.append({"Loại": r.get("doc_type"), "Số CT": r.get("doc_no"), "Ngày": r.get("doc_date"), "Pháp nhân": r.get("entity"),
                        "Khách": r.get("customer"), "PO": r.get("po_no"), "Số tiền": r.get("amount"), "Ghi chú": r.get("note"), "Tên file": r.get("file_name"),
                        "Người tải": r.get("uploaded_by"), "Lúc tải": r.get("uploaded_at"), "SHA-256": r.get("sha256"),
                        "Kiểm tra": "OK" if ok else ("THIẾU FILE" if data is None else "SAI MÃ – file đã bị đổi")})
        x = io.BytesIO(); pd.DataFrame(idx).to_excel(x, index=False); z.writestr("DANH_MUC.xlsx", x.getvalue())
    return buf.getvalue(), bad

# --- NỐI LUỒNG PO (user 26/10): hàng về -> GIAO (bằng chứng = Biên bản giao hàng) -> XUẤT HOÁ ĐƠN (file HĐ) -> thu tiền.
# Mọi file của luồng tự vào kho Hóa đơn & Chứng từ, gắn PO / khách / pháp nhân – 1 hệ thống, không lưu rời rạc.
def po_entity(po_no, orders=None):
    """Pháp nhân của PO khách: tiền tố số báo giá gốc (quote_ref = '<PN>-…'). Không rõ -> ''."""
    k = po_key(po_no)
    for o in (orders if orders is not None else fetch_all_rows("db_customer_orders")):
        if po_key(o.get("po_number")) == k:
            pre = safe_str(o.get("quote_ref")).split("-")[0].strip().upper()
            if pre in ENTITIES: return pre
    return ""

def doc_pos(r):
    """Các PO của 1 chứng từ (1 hoá đơn / 1 biên bản có thể cho nhiều PO: 'PO1; PO2')."""
    return [po_key(x) for x in re.split(r"[;,]", safe_str(r.get("po_no"))) if po_key(x)]

def docs_by_po(rows=None):
    """{PO: [chứng từ đang dùng]} – để Tracking / Thanh toán hiện chứng từ của PO."""
    if rows is None:
        try: rows = _read_table(DOC_TABLE)
        except Exception: return {}
    out = {}
    for r in rows:
        if is_true(r.get("deleted")) or is_true(r.get("purged")): continue
        for k in doc_pos(r): out.setdefault(k, []).append(r)
    return out

def doc_po_summary(docs):
    """'🚚 BBGH 1 · 🧾 HĐ 0 …' cho 1 PO."""
    c = collections.Counter(d.get("doc_type") for d in docs)
    return " · ".join([f"🚚 Biên bản giao hàng {c['Biên bản giao hàng']}", f"🧾 Hoá đơn {c['Hóa đơn GTGT']}"]
                      + [f"{t} {n}" for t, n in c.items() if t not in ("Biên bản giao hàng", "Hóa đơn GTGT")])

def doc_link_po(pos, files, doc_type, customer, doc_no="", doc_date=None, amount=0.0, entity="", note=""):
    """Ghi file của luồng PO vào kho chứng từ (1 bản cho mọi PO trong pos). Trả (ok, lỗi): ok=True khi mọi file đã có trong kho."""
    pos = list(dict.fromkeys(safe_str(p).strip() for p in pos if safe_str(p).strip()))
    if not files: return True, ""
    try: existing = [dict(r) for r in _read_table(DOC_TABLE)]
    except Exception: return False, f"chưa có bảng {DOC_TABLE} – chạy CRM_DOCUMENTS.sql trong Supabase"
    ent = entity or next((e for e in (po_entity(p) for p in pos) if e), "")
    meta = {"doc_type": doc_type, "doc_no": safe_str(doc_no).strip(), "doc_date": (doc_date or vn_now().date()).strftime("%d/%m/%Y"),
            "entity": ent, "customer": safe_str(customer), "po_no": "; ".join(pos), "amount": float(amount or 0), "note": note}
    _saved, _dups, errs = doc_save(files, meta, existing)
    return (not errs), (f"chưa lưu được vào kho chứng từ: {', '.join(errs)}" if errs else "")

# --- TẠO BIÊN BẢN GIAO HÀNG (user 26/10): theo PO / khách cũ chưa có PO / khách mới. Bản in (chưa ký) lưu loại "Biên bản giao hàng (bản in)";
# bản KÝ chụp / scan lại nộp ở bước 🚚 Giao hàng (Đếm ngược / Tracking) -> loại "Biên bản giao hàng" (tab Theo PO chỉ tính bản ký).
BBGH_COLS = ["Mã hàng", "Tên hàng", "Quy cách", "ĐVT", "SL", "Ghi chú"]

def bbgh_number(entity, day, docs):
    """BBGH-<PN>-<yyyymmdd>-<NN>: NN = số bản in cùng PN + ngày + 1."""
    pre = f"BBGH-{entity or 'APL'}-{day:%Y%m%d}-"
    n = sum(1 for d in docs if safe_str(d.get("doc_no")).startswith(pre))
    return f"{pre}{n + 1:02d}"

def bbgh_lines_from_po(po_no, follow, orders):
    """Dòng hàng của PO: bảng đếm ngược (có ĐVT) trước, không có thì PO khách đã lưu."""
    k = po_key(po_no)
    rows = [r for r in follow if po_key(r.get("po_no")) == k]
    if rows:
        return [{"Mã hàng": safe_str(r.get("item_code")), "Tên hàng": safe_str(r.get("item_name")), "Quy cách": "",
                 "ĐVT": safe_str(r.get("unit")), "SL": to_float(r.get("qty")), "Ghi chú": ""} for r in rows]
    return [{"Mã hàng": safe_str(r.get("item_code")), "Tên hàng": safe_str(r.get("item_name")), "Quy cách": safe_str(r.get("specs")),
             "ĐVT": "", "SL": to_float(r.get("qty")), "Ghi chú": ""} for r in orders if po_key(r.get("po_number")) == k]

def build_bbgh_wb(info, lines):
    """Form biên bản giao hàng A4 dọc. info: no, date, entity, seller, seller_addr, customer, cust_addr, receiver, phone, place, po, note."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    wb = Workbook(); ws = wb.active; ws.title = "BBGH"
    thin = Side(style="thin", color="888888"); box = Border(top=thin, bottom=thin, left=thin, right=thin)
    wrap = Alignment(vertical="center", wrap_text=True); mid = Alignment(horizontal="center", vertical="center", wrap_text=True)
    def line(r, text, bold=False, size=11, center=False):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        c = ws.cell(r, 1, text); c.font = Font(bold=bold, size=size); c.alignment = mid if center else wrap
    line(1, "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM", True, 12, True)
    line(2, "Độc lập – Tự do – Hạnh phúc", True, 11, True)
    line(4, "BIÊN BẢN GIAO HÀNG", True, 16, True)
    line(5, f"Số: {info['no']}    Ngày: {info['date']:%d/%m/%Y}" + (f"    Theo PO: {info['po']}" if info.get("po") else ""), False, 11, True)
    r = 7
    for title, rows in (("BÊN GIAO (BÊN A)", [("Công ty", info.get("seller") or info.get("entity")), ("Địa chỉ", info.get("seller_addr"))]),
                        ("BÊN NHẬN (BÊN B)", [("Công ty", info.get("customer")), ("Địa chỉ", info.get("cust_addr")),
                                              ("Người nhận", info.get("receiver")), ("Điện thoại", info.get("phone")), ("Địa điểm giao", info.get("place"))])):
        line(r, title, True); r += 1
        for k, v in rows:
            ws.cell(r, 1, k).font = Font(bold=True)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
            ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=7)
            ws.cell(r, 3, safe_str(v)).alignment = wrap; r += 1
        r += 1
    line(r, "Hai bên cùng xác nhận Bên A đã giao, Bên B đã nhận đủ số hàng dưới đây, đúng chủng loại, số lượng và tình trạng tốt:"); r += 1
    hdr = ["STT"] + BBGH_COLS
    for j, h in enumerate(hdr, start=1):
        c = ws.cell(r, j, h); c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="EEEEEE"); c.border = box; c.alignment = mid
    for i, ln in enumerate(lines, start=1):
        r += 1
        vals = [i] + [ln.get(k) if k == "SL" else safe_str(ln.get(k)) for k in BBGH_COLS]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(r, j, v); c.border = box; c.alignment = mid if j in (1, 5, 6) else wrap
            if j == 6: c.number_format = "#,##0.##"
    r += 1
    c = ws.cell(r, 5, "Tổng SL"); c.font = Font(bold=True); c.border = box
    c = ws.cell(r, 6, sum(to_float(ln.get("SL")) for ln in lines)); c.font = Font(bold=True); c.border = box; c.number_format = "#,##0.##"
    if safe_str(info.get("note")): r += 2; line(r, f"Ghi chú: {info['note']}")
    r += 2
    line(r, "Biên bản lập thành 02 bản, mỗi bên giữ 01 bản, có giá trị như nhau."); r += 2
    for col, t in ((1, "ĐẠI DIỆN BÊN GIAO"), (5, "ĐẠI DIỆN BÊN NHẬN")):
        ws.merge_cells(start_row=r, start_column=col, end_row=r, end_column=col + 2)
        c = ws.cell(r, col, t); c.font = Font(bold=True); c.alignment = mid
        ws.merge_cells(start_row=r + 1, start_column=col, end_row=r + 1, end_column=col + 2)
        c = ws.cell(r + 1, col, "(Ký, ghi rõ họ tên)"); c.font = Font(italic=True, size=9); c.alignment = mid
    for col, w in zip("ABCDEFG", [6, 16, 34, 22, 8, 9, 18]): ws.column_dimensions[col].width = w
    ws.page_setup.paperSize = ws.PAPERSIZE_A4; ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    out = io.BytesIO(); wb.save(out); return out.getvalue()

def render_auto_images(rows):
    """Panel Kho › ⋯ › Tự tìm ảnh: hàng tiêu chuẩn CHƯA có ảnh → tìm ảnh đúng mã → xem trước → lưu Drive. Hàng khác: người dùng tự upload."""
    prov, key = image_search_cfg()
    todo = [r for r in rows if not safe_str(r.get("image_path")).startswith("http") and is_standard_item(r)]
    other = sum(1 for r in rows if not safe_str(r.get("image_path")).startswith("http")) - len(todo)
    st.caption(f"Hàng tiêu chuẩn chưa có ảnh: **{len(todo)}** · hàng khác chưa có ảnh: {other} (tự upload: tick dòng › 🖼 Ảnh). "
               "Chỉ nhận ảnh khi MÃ HÀNG khớp nguyên vẹn với tiêu đề / trang nguồn; ảnh lưu ở Google Drive, bảng chỉ giữ link. "
               + ("Tìm MIỄN PHÍ (~2 giây/mặt hàng). Hàng nghìn mặt hàng: chạy **TIM_ANH_TU_DONG.bat** trên máy tính (để qua đêm)."
                  if prov == "free" else f"Đang dùng API {prov}."))
    if not todo: return
    found = st.session_state.setdefault("_img_found", {})
    c1, c2 = st.columns([1, 3], vertical_alignment="bottom")
    n_max = c1.number_input("Số mặt hàng mỗi lần", 1, 200, min(30, len(todo)), key="img_n", help="Mỗi mặt hàng ~2 giây")
    if c2.button(f"🔎 Tìm ảnh ({min(int(n_max), len(todo))} mặt hàng)", key="btn_img_search", type="primary"):
        bar = st.progress(0.0); miss = []
        batch = [r for r in todo if r.get("id") not in found][:int(n_max)]
        for i, r in enumerate(batch):
            def _search(q):
                for attempt in range(3):          # máy tìm kiếm miễn phí giới hạn tốc độ -> chờ rồi thử lại
                    try: return image_search(q)
                    except Exception as e:
                        if attempt == 2 or "pip install" in str(e): raise
                        time.sleep(5 * (attempt + 1))
            seen_res = []
            try: hit = find_item_image(r, _search, 1.0 if prov == "free" else 0, kho_customer_codes(rows), collect=seen_res)
            except Exception as e:
                st.error(f"Lỗi tìm ảnh (đã tìm xong {i} mặt hàng – bấm lại để tìm tiếp): {str(e)[:200]}"); bar.empty(); return
            found[r.get("id")] = hit; bar.progress((i + 1) / max(len(batch), 1))
            if not hit:
                miss.append(safe_str(r.get("specs")) or safe_str(r.get("item_name")))
                sug = loose_image_candidates(r, seen_res)
                if sug: st.session_state.setdefault("_img_sug", {})[r.get("id")] = sug
        bar.empty()
        if miss: st.caption(f"Không tìm được ảnh khớp đúng mã ({len(miss)}): " + "; ".join(miss[:15]) + (" …" if len(miss) > 15 else ""))
    by_id = {r.get("id"): r for r in todo}
    hits = [(i, h) for i, h in found.items() if h and i in by_id]
    sugs = [(i, s) for i, s in st.session_state.get("_img_sug", {}).items() if i in by_id and not found.get(i)]
    if not hits and not sugs: return
    if hits:
        st.markdown(f'<span class="crm-eyebrow">TÌM THẤY {len(hits)} ẢNH KHỚP MÃ – BỎ TICK ẢNH SAI RỒI LƯU</span>', unsafe_allow_html=True)
        cols = st.columns(4)
        for k, (i, h) in enumerate(hits):
            with cols[k % 4]:
                st.image(h["img"], width="stretch")
                st.checkbox(f"{h['pn']}", value=True, key=f"img_ok_{i}", help=f"{h.get('title', '')[:120]}")
                st.caption(f"[nguồn]({h['page']})" if h.get("page") else "")
    picked = []
    if sugs:
        st.markdown(f'<span class="crm-eyebrow">GỢI Ý – CHƯA CHẮC ({len(sugs)} mặt hàng): tiêu đề trang không có mã. NHÌN ẢNH, ĐÚNG THÌ TICK</span>',
                    unsafe_allow_html=True)
        for i, s in sugs:
            r = by_id[i]
            st.caption(f"**{safe_str(r.get('item_name'))[:80]}** · {safe_str(r.get('specs'))[:80]}")
            cols = st.columns(4)
            for k, x in enumerate(s[:4]):
                with cols[k]:
                    st.image(x["img"], width="stretch")
                    if st.checkbox("Đúng hàng này", value=False, key=f"img_sug_{i}_{k}", help=x.get("title", "")[:120]):
                        picked.append((i, dict(x, pn=(row_part_numbers(r) or [""])[0], alts=[])))
                    st.caption(f"[nguồn]({x['page']})" if x.get("page") else "")
    picked = list({i: (i, h) for i, h in picked}.values())                 # 1 mặt hàng tick nhiều ảnh -> lấy ảnh tick sau cùng
    ok = [(i, h) for i, h in hits if st.session_state.get(f"img_ok_{i}", True)] + picked
    if st.button(f"💾 Lưu {len(ok)} ảnh vào Google Drive", key="btn_img_save", type="primary", disabled=not ok):
        n_ok, n_bad = 0, []
        for i, h in ok:
            jpg = None
            for u in [h["img"]] + list(h.get("alts") or []):     # trang chặn tải ảnh -> thử ảnh dự phòng (cũng khớp đúng mã)
                try: jpg = fetch_image_jpeg(u)
                except Exception: jpg = None
                if jpg: break
            if jpg and save_item_image(by_id[i], jpg, h.get("page", ""), h.get("pn", "")):
                n_ok += 1; found.pop(i, None); st.session_state.get("_img_sug", {}).pop(i, None)
            else: n_bad.append(h["pn"])
        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
        st.toast(f"Đã lưu {n_ok} ảnh lên Google Drive", icon="🖼️")
        if n_bad: st.warning(f"Không tải / lưu được {len(n_bad)} ảnh (trang chặn tải hoặc Drive lỗi): {', '.join(n_bad[:10])}")
        else: st.rerun()

def search_file_in_drive_by_name(name_contains):
    srv = get_drive_service()
    if not srv: return None, None, None
    try:
        q = f"name contains '{drive_q(name_contains)}' and trashed=false"
        results = srv.files().list(q=q, fields="files(id, name, parents)").execute().get('files', [])
        if results:
            return results[0]['id'], results[0]['name'], (results[0]['parents'][0] if 'parents' in results[0] else None)
        return None, None, None
    except: return None, None, None

def download_from_drive(file_id):
    srv = get_drive_service()
    if not srv: return None
    try:
        request = srv.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while done is False: status, done = downloader.next_chunk()
        
        # --- FIX QUAN TRỌNG: Đưa con trỏ về đầu file để pandas đọc được ---
        fh.seek(0) 
        return fh
    except: return None

_NULL_STR = frozenset(("nan", "none", "null", "nat", ""))
def xlsx_bytes(sheets):
    """{tên sheet: DataFrame} -> bytes .xlsx. Dùng làm data=lambda: ... của download_button để chỉ tạo file khi bấm tải."""
    out = io.BytesIO()
    with pd.ExcelWriter(out) as xw:
        for name, df in sheets.items(): df.to_excel(xw, sheet_name=name[:31], index=False)
    return out.getvalue()

def safe_str(val):
    if val is None: return ""
    s = (val if val.__class__ is str else str(val)).strip()
    if len(s) <= 4 and s.lower() in _NULL_STR: return ""
    return s

def parse_number(val, default=0.0):
    """Đọc số theo cách người Việt gõ: '500.000' = 500 nghìn, '1.234.567,5', '12,5' = 12.5, '1,000' = 1000,
    '500k', '1,5tr', '2 tỷ', '10 pcs', '¥1,200', '(5,000)' = -5000. Số thật (int/float) giữ nguyên."""
    if val is None: return default
    if isinstance(val, bool): return float(val)
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val); return default if (f != f or f in (float("inf"), float("-inf"))) else f
    s = str(val).strip().lower()
    if not s or s in ("nan", "none", "null", "-", "n/a"): return default
    m = re.search(r"([-(]?)\s*(\d[\d.,\s]*\d|\d)\s*(k|nghìn|ngàn|tr|triệu|trieu|tỷ|ty)?(?![a-zà-ỹ])", s)
    if not m: return default
    neg = m.group(1) in ("-", "("); ns = re.sub(r"\s", "", m.group(2)); suf = m.group(3) or ""
    if "." in ns and "," in ns:          # dấu xuất hiện sau cùng là dấu thập phân
        dec = "." if ns.rfind(".") > ns.rfind(",") else ","
        ns = ns.replace("," if dec == "." else ".", "").replace(",", ".")
    elif "," in ns:
        ns = ns.replace(",", "") if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", ns) else ns.replace(",", ".")
    elif "." in ns:
        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", ns): ns = ns.replace(".", "")   # 500.000 / 1.234.567
    try: f = float(ns)
    except ValueError:
        try: f = float(ns.replace(".", "", ns.count(".") - 1))
        except ValueError: return default
    f *= {"k": 1e3, "nghìn": 1e3, "ngàn": 1e3, "tr": 1e6, "triệu": 1e6, "trieu": 1e6, "tỷ": 1e9, "ty": 1e9}.get(suf, 1)
    return -f if neg else f

def to_float(val):
    return parse_number(val, 0.0)

def leadtime_days(val):
    """'30 days'->30, '2-3 weeks'->21, '4 tuần'->28, '1 month'/'1 tháng'->30, '7~15 days'->15, 'Ex-stock'->0.
    Khoảng thời gian lấy mốc XA NHẤT để không hứa giao sớm hơn thực tế."""
    s = safe_str(val).lower()
    if not s or any(w in s for w in ("ex-stock", "exstock", "sẵn", "san hang", "in stock", "có sẵn")): return 0
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", s)]
    if not nums: return 0
    n = max(nums)
    if re.search(r"week|wk|tuần|tuan", s): n *= 7
    elif re.search(r"month|tháng|thang", s): n *= 30
    return int(round(n))

def safe_math_eval(expr):
    """Tính biểu thức + - * / ( ) an toàn thay cho eval(): không cho lũy thừa (9**9**9 làm treo app)."""
    import ast, operator
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
    def _ev(n):
        if isinstance(n, ast.Expression): return _ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in ops: return ops[type(n.op)](_ev(n.left), _ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = _ev(n.operand); return -v if isinstance(n.op, ast.USub) else v
        raise ValueError("Biểu thức không hợp lệ")
    try:
        if len(expr) > 200: return 0.0
        return float(_ev(ast.parse(expr, mode="eval")))
    except Exception: return 0.0

def fmt_num(x):
    try:
        if x is None: return "0"
        val = float(x)
        if val != val: return "0"          # NaN -> '0' (trước đây hiện chữ 'nan')
        if val.is_integer(): return "{:,.0f}".format(val)
        else:
            s = "{:,.3f}".format(val)
            return s.rstrip('0').rstrip('.')
    except: return "0"

# --- NEW: FORMAT 2 DECIMAL PLACES (FOR QUOTE TAB) ---
def fmt_float_2(x):
    try:
        if x is None: return "0.00"
        val = float(x)
        return "{:,.2f}".format(val)
    except: return "0.00"

def clean_key(s): return safe_str(s).lower()

def is_true(v):
    """True cho True / numpy.bool_(True) / 1; False cho None/NaN. ('v is True' sai với numpy.bool_ -> lặp rerun vô tận)"""
    try:
        if v is None or (isinstance(v, float) and v != v): return False
        return bool(v)
    except Exception: return False

_NORM_KEY_MEMO = {}
def norm_key(val):
    """Khóa so khớp: bỏ dấu tiếng Việt, chữ thường, chỉ giữ a-z0-9 ('Dây quay-01' == 'day quay 01')."""
    raw = safe_str(val); out = _NORM_KEY_MEMO.get(raw)
    if out is None:
        import unicodedata
        s = raw.lower().replace("đ", "d")
        s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
        out = re.sub(r"[^a-z0-9]", "", s)
        if len(_NORM_KEY_MEMO) < 200_000: _NORM_KEY_MEMO[raw] = out
    return out

def quote_history_search(df, query):
    """Search saved values, returning every line of each matching quotation."""
    import unicodedata
    def normalize(value):
        text = safe_str(value).casefold().replace("đ", "d")
        return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    terms = normalize(query).split()
    if not terms or df.empty:
        return df
    def values(value):
        if isinstance(value, dict):
            for child in value.values(): yield from values(child)
        elif isinstance(value, (list, tuple)):
            for child in value: yield from values(child)
        else:
            yield normalize(value)
    documents = {}
    for row in df.to_dict("records"):
        config = row.get("config_data")
        if isinstance(config, str):
            try: row["config_data"] = json.loads(config)
            except (ValueError, TypeError): pass
        documents.setdefault(row["display"], set()).update(values(row))
    matches = set()
    for display, parts in documents.items():
        text = "\n".join(parts)
        if all(term in text for term in terms): matches.add(display)
    return df[df["display"].isin(matches)]


def safe_fname(s):
    """Tên file an toàn (số PO/BG có '/' như 2026030108/MRO/HEV)."""
    return re.sub(r'[\\/:*?"<>|]+', "-", safe_str(s)).strip(" .") or "NO"

# ============================== ĐỢT 1: DANH MỤC GỐC ==============================
# 2 ký tự gợi nhớ: chữ + (chữ hoặc số) – vd CHE482, CS4519 (ST4I)
PARTNER_CODE_RE = {"KH": re.compile(r"^C[A-Z][A-Z0-9]\d{3}(-\d)?$"), "NCC": re.compile(r"^S[A-Z][A-Z0-9]\d{3}(-\d)?$")}
_BANNED_3 = {f"{d}{d}{d}" for d in "0123456789"} | {"123", "234", "345", "456", "567", "678", "789", "987", "876", "765", "654", "543", "432", "321"}

def used_codes(kind):
    """Mã đã từng cấp (sổ đăng ký + đang dùng) -> không bao giờ cấp lại."""
    col, table = ("cust_code", "crm_customers") if kind == "KH" else ("supp_code", "crm_suppliers")
    s = {safe_str(r.get("code")).upper() for r in fetch_all_rows("crm_code_registry") if safe_str(r.get("kind")) == kind}
    s |= {safe_str(r.get(col)).upper() for r in fetch_all_rows(table)}
    return {x for x in s if x}

def gen_partner_code(kind, letters, taken, rng=None):
    """Quy định mã kín: KH = 'C' + 2 chữ gợi nhớ + 3 số ngẫu nhiên (CHT482); NCC = 'S' + 2 chữ + 3 số (SKM305).
    3 số bốc ngẫu nhiên 100-999, bỏ số dễ đoán (111, 123...), không trùng mã đã từng cấp."""
    import random
    rng = rng or random.SystemRandom()
    letters = norm_key(letters).upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]", letters): raise ValueError(f"'{letters}': cần đúng 2 ký tự gợi nhớ (vd HE = Hansol Electronics)")
    prefix = ("C" if kind == "KH" else "S") + letters
    pool = [f"{n}" for n in range(100, 1000) if f"{n}" not in _BANNED_3 and f"{prefix}{n}" not in taken]
    if not pool: raise ValueError(f"Hết số cho {prefix}")
    return prefix + rng.choice(pool)

def resolve_partner_code(kind, typed, taken):
    """Người dùng gõ 2 chữ ('HT') -> sinh mã đầy đủ; gõ mã đầy đủ -> kiểm tra đúng quy định. Trả (mã, lỗi)."""
    t = safe_str(typed).upper().replace(" ", "")
    if not t: return "", ""
    if re.fullmatch(r"[A-Z][A-Z0-9]", t):
        try: return gen_partner_code(kind, t, taken), ""
        except ValueError as e: return "", str(e)
    if PARTNER_CODE_RE[kind].fullmatch(t):
        if t[3:6] in _BANNED_3: return "", f"{t}: 3 số cuối dễ đoán, chỉ cần gõ 2 chữ để app tự cấp"
        return t, ""
    return "", f"'{typed}' sai quy định – gõ 2 chữ (vd HE) hoặc mã đủ dạng {'CHE482' if kind == 'KH' else 'SKM305'}"

def read_code_file(data):
    """File mã kín (Mục CRM | Tên công ty | Mã kín). Ô 'Mục CRM' có nhiều tên cách dấu phẩy (ONSEMI, OSI) -> chung mã + đuôi -1, -2.
    Mã chỉ có 3 chữ ('CHE' / 'CHE###') -> app tự cấp 3 số. Trả list {names, company, prefix, digits, raw}."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    rows = [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    wb.close()
    def find(hdr, keys): return next((i for i, h in enumerate(hdr) if any(k in norm_key(h) for k in keys)), None)
    hi, cn, cc, cm = 0, 0, 1, 2
    for i, r in enumerate(rows[:10]):
        m = find(r, ["makin", "tenquydinh", "maquydinh", "custcode", "suppcode"])
        if m is not None:
            hi, cm = i, m
            cn = find(r, ["crm", "khachhang", "nhacungcap", "shortname", "tenviettat"]); cn = 0 if cn is None else cn
            cc = find(r, ["tencongty", "engname", "company"]); break
    out = []
    for r in rows[hi + 1:]:
        cell = lambda j: safe_str(r[j]) if j is not None and j < len(r) else ""
        names = list(dict.fromkeys(n.strip() for n in cell(cn).split(",") if n.strip()))
        if not names: continue
        raw = cell(cm).upper().replace(" ", "")
        m = re.match(r"^([CS][A-Z][A-Z0-9])(\d{3}|#{3})?(?![\d#])", raw)
        out.append({"names": names, "company": cell(cc), "raw": cell(cm),
                    "prefix": m.group(1) if m else "", "digits": m.group(2) if m and m.group(2) and m.group(2).isdigit() else ""})
    return out

def plan_partner_codes(file_rows, crm_rows, kind, taken, owners, overwrite=False, create_missing=True, rng=None):
    """Lập kế hoạch cấp mã kín hàng loạt từ file. Trả (plan, errors, notes).
    plan: {id, short_name, company, old, new, action}; owners: mã -> tên chủ (sổ đăng ký + CRM) để chặn cấp mã của người khác."""
    col = "cust_code" if kind == "KH" else "supp_code"
    lead = "C" if kind == "KH" else "S"
    by = {}
    for r in sorted(crm_rows, key=lambda x: to_float(x.get("id"))):
        by.setdefault(safe_str(r.get("short_name")).upper(), []).append(r)
    taken, owners = set(taken), dict(owners); plan, errors, notes, seen = [], [], [], {}
    for fr in file_rows:
        label = ", ".join(fr["names"])
        if not fr["prefix"] or fr["prefix"][0] != lead:
            errors.append(f"{label}: mã '{fr['raw']}' sai quy định ({lead} + 2 ký tự + 3 số, vd {'CHE482' if kind == 'KH' else 'SKM305'})"); continue
        if fr["digits"] in _BANNED_3:
            errors.append(f"{label}: {fr['prefix']}{fr['digits']} – 3 số dễ đoán, để ### cho app tự cấp"); continue
        targets, missing = [], []
        for n in fr["names"]:
            hits = by.get(n.upper(), [])
            if hits: targets += [h for h in hits if h not in targets]
            else: missing.append(n)
        if missing and not create_missing: notes.append(f"Không có trong CRM (bỏ qua): {', '.join(missing)}")
        elif missing: targets += [{"id": None, "short_name": n, "_company": fr["company"]} for n in missing]
        if not targets: continue
        mine = {safe_str(t.get("short_name")).upper() for t in targets}
        foreign = lambda c: c in taken and safe_str(owners.get(c)).upper() not in mine
        base = fr["prefix"] + fr["digits"] if fr["digits"] else ""
        if not base:   # chưa có số: dùng lại số đã cấp trước đó cho chính mục này, nếu không thì bốc số mới
            prev = [safe_str(t.get(col)).upper() for t in targets if safe_str(t.get(col)).upper().startswith(fr["prefix"])]
            base = prev[0][:6] if prev else ""
        if not base:
            try:
                while True:
                    base = gen_partner_code(kind, fr["prefix"][1:], taken, rng)
                    if not any(foreign(f"{base}-{k}") for k in range(1, len(targets) + 1)): break
                    taken.add(base)
            except ValueError as e: errors.append(f"{label}: {e}"); continue
        if foreign(base): errors.append(f"{label}: mã {base} đã cấp cho {owners.get(base)} – mã đã dùng không cấp lại"); continue
        for c in [base] + [f"{base}-{k}" for k in range(1, len(targets) + 1)]:   # giữ chỗ cho các dòng sau trong file
            if c not in taken: taken.add(c); owners[c] = targets[0].get("short_name")
        for k, t in enumerate(targets, 1):
            new = base if len(targets) == 1 else f"{base}-{k}"
            if foreign(new): errors.append(f"{label}: mã {new} đã cấp cho {owners.get(new)}"); continue
            if new in seen: errors.append(f"{label}: mã {new} trùng với dòng {seen[new]} trong file"); continue
            seen[new] = label
            old = safe_str(t.get(col)).upper()
            if t.get("id") is None: action = "tạo khách mới" if kind == "KH" else "tạo NCC mới"
            elif old == new: action = "giữ nguyên"
            elif not old: action = "cấp mã"
            elif overwrite: action = f"đổi mã (cũ {old})"
            else: action = f"bỏ qua – đang có mã {old}"
            plan.append({"id": t.get("id"), "short_name": safe_str(t.get("short_name")), "company": fr["company"] or safe_str(t.get("eng_name")),
                         "old": old, "new": new, "action": action})
    in_file = {p["short_name"].upper() for p in plan}
    left = [safe_str(r.get("short_name")) for r in crm_rows if safe_str(r.get("short_name")) and safe_str(r.get("short_name")).upper() not in in_file and not safe_str(r.get(col))]
    if left: notes.append(f"{len(left)} mục trong CRM chưa có trong file và chưa có mã: {', '.join(left[:20])}{'…' if len(left) > 20 else ''}")
    return plan, errors, notes

# ============================== LỊCH SỬ GIÁ CŨ (Google Sheet / Excel) ==============================
# Giá đã báo trước đây (chỉ lưu trên Google Sheet) -> nhập vào crm_quotations_log (history_id 'IMP-...') để khi làm báo giá
# app tự nhận ra "mặt hàng này đã báo cho khách này ngày ... giá ..." và hỏi có dùng lại giá cũ không.
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

def _map_hist_header(cells):
    norm = [{norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""} for s in map(safe_str, cells)]
    m, used = {}, set()
    for f, keys in PRICE_HIST_KEYS.items():
        for k in keys:
            i = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if i is not None: m[f] = i; used.add(i); break
    return m

def _cell_date(v):
    """Ngày trong ô Excel/Sheet: datetime, chuỗi dd/mm/yyyy, hoặc số serial Excel (45356)."""
    if isinstance(v, (int, float)) and 20000 < v < 80000: return (datetime(1899, 12, 30) + timedelta(days=int(v))).date()
    return parse_date(v)

def read_price_history(data):
    """Đọc MỌI sheet: tự tìm dòng tiêu đề (cần cột giá + mã/tên hàng). Ngày / khách / số BG để trống (ô gộp) -> lấy theo dòng trên.
    Trả list {sheet, map, headers, rows:[{customer, date, quote_no, code, name, specs, qty, unit_price}]}."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    out = []
    for ws in wb.worksheets:
        raw = [list(r) for r in ws.iter_rows(values_only=True)]
        hi, m = None, {}
        for i, r in enumerate(raw[:30]):
            mm = _map_hist_header(r)
            if "unit_price" in mm and ("code" in mm or "name" in mm): hi, m = i, mm; break
        info = {"sheet": ws.title, "map": m, "rows": [],
                "headers": [safe_str(x) for x in raw[hi]] if hi is not None else [safe_str(x) for x in (raw[0] if raw else [])]}
        last = {"customer": "", "date": "", "quote_no": ""}
        for r in (raw[hi + 1:] if hi is not None else []):
            g = lambda f: r[m[f]] if f in m and m[f] < len(r) else None
            code, name, specs, price = safe_str(g("code")), safe_str(g("name")), safe_str(g("specs")), to_float(g("unit_price"))
            d = _cell_date(g("date"))
            for f, v in [("customer", safe_str(g("customer"))), ("date", d.strftime("%Y-%m-%d") if d else ""), ("quote_no", safe_str(g("quote_no")))]:
                if v: last[f] = v
            if not (code or name) or price <= 0: continue
            if norm_key(code or name) in ("total", "tongcong", "tong", "subtotal", "grandtotal", "vat", "cong"): continue
            info["rows"].append(dict(last, code=code, name=name, specs=specs, qty=to_float(g("qty")) or 1.0, unit_price=price))
        out.append(info)
    wb.close()
    return out

def match_customer_name(text, customers):
    """Tên khách trong file cũ -> short_name trong CRM: khớp đúng (tên tắt / mã kín / tên đầy đủ / mã MISA), không thì tên tắt DÀI NHẤT nằm trong tên."""
    t = norm_key(text)
    if not t: return ""
    for c in customers:
        if any(t == norm_key(c.get(f)) for f in ("short_name", "cust_code", "eng_name", "vn_name", "misa_code") if safe_str(c.get(f))):
            return safe_str(c.get("short_name"))
    import unicodedata
    def words(v):
        s = "".join(ch for ch in unicodedata.normalize("NFD", safe_str(v).lower().replace("đ", "d")) if unicodedata.category(ch) != "Mn")
        return re.findall(r"[a-z0-9]+", s)
    tw = " " + " ".join(words(text)) + " "
    best = ""
    for c in customers:   # tên tắt phải nằm trong tên dưới dạng NGUYÊN TỪ ('XYZ' không khớp 'XYZW')
        sw = " ".join(words(c.get("short_name")))
        if len(sw.replace(" ", "")) >= 3 and f" {sw} " in tw and len(sw) > len(" ".join(words(best))): best = safe_str(c.get("short_name"))
    return best

def price_history_records(sheets, cust_map, existing_logs, batch_id):
    """Dòng giá cũ -> bản ghi crm_quotations_log. cust_map: tên trong file -> short_name CRM ('' = bỏ qua).
    Bỏ dòng đã có (cùng khách + mã/tên + ngày + giá) -> nhập lại / đồng bộ lại nhiều lần không bị trùng. Trả (recs, n_dup, n_nocust)."""
    key = lambda cust, code, name, d, p: (safe_str(cust).lower(), norm_key(code) or norm_key(name), safe_str(d)[:10], round(to_float(p)))
    have = {key(r.get("customer"), r.get("item_code"), r.get("item_name"), r.get("date"), r.get("unit_price")) for r in existing_logs}
    recs, n_dup, n_nocust = [], 0, 0
    for sh in sheets:
        for r in sh["rows"]:
            cust = cust_map.get(r["customer"] or sh["sheet"], "")
            if not cust: n_nocust += 1; continue
            k = key(cust, r["code"], r["name"], r["date"], r["unit_price"])
            if k in have: n_dup += 1; continue
            have.add(k)
            recs.append({"history_id": batch_id, "date": r["date"], "quote_no": r["quote_no"] or "GIÁ CŨ", "customer": cust,
                         "item_code": r["code"], "item_name": r["name"], "specs": r["specs"], "qty": r["qty"], "unit_price": r["unit_price"],
                         "total_price_vnd": round(r["unit_price"] * r["qty"], 0),
                         "config_data": json.dumps({"source": "import", "sheet": sh["sheet"]}, ensure_ascii=False)})
    return recs, n_dup, n_nocust

def po_read_quote_history():
    """Read a fresh, deterministically paged snapshot for an explicit PO load.

    Do not reuse the shared cache: another server/session may have saved or deleted quotes.
    Let read failures stop the load instead of silently treating all items as unquoted.
    """
    rows, start, size = [], 0, 1000
    while True:
        batch = supabase.table("crm_quotations_log").select("*").order("history_id").order("item_code").order("specs").order("id").range(start, start + size - 1).execute().data or []
        rows.extend(batch)
        if len(batch) < size: return rows
        start += size


def po_customer_quote_history(rows, customer, preferred_quote=""):
    rows = [r for r in rows if norm_key(r.get("customer")) == norm_key(customer)]
    return sorted(rows, key=lambda r: (
        bool(preferred_quote and safe_str(r.get("quote_no")) == preferred_quote),
        safe_str(r.get("date"))[:10], safe_str(r.get("created_at")),
        to_float(r.get("id")), safe_str(r.get("history_id"))), reverse=True)


def clear_deleted_quote_cache(customer=None, quote_no=None):
    """Discard cached history and loaded previews only after a successful deletion."""
    state = st.session_state
    def same(cust, number):
        return customer is None or (norm_key(cust) == norm_key(customer) and safe_str(number) == safe_str(quote_no))
    _RUN_CACHE.clear()
    st.cache_data.clear()
    # The history table selection belongs to the snapshot that was just invalidated.
    for key in ("qh_sel", "_qh_sel_seen", "_qh_autoload", "qh_sum", "loaded_quote_id"):
        state.pop(key, None)
    if same(state.get("_pending_q_cust") or state.get("q_cust"), state.get("_pending_q_no") or state.get("q_no")):
        active = state.get("quote_df", pd.DataFrame())
        # Workspace copies of the loaded preview must not restore it on a mode switch.
        for key in list(state):
            cached = state[key]
            if key.startswith(("_q_workspace_", "_quote_store_")) and isinstance(cached, pd.DataFrame) and cached.equals(active):
                state.pop(key, None)
        state["quote_df"] = pd.DataFrame()
        state["show_review"] = False
        state["q_no"] = ""
        for key in ("_pending_q_no", "_pending_q_cust", "_pending_q_entity", "_pending_q_warranty", "_draft_saved_hash"):
            state.pop(key, None)
        state["editor_ver"] = state.get("editor_ver", 0) + 1
    pending = state.get("_po_from_quote") or {}
    if pending and same(pending.get("customer"), pending.get("quote_no")):
        state.pop("_po_from_quote", None)
    po = state.get("po_main_df", pd.DataFrame())
    po_customer = state.get("_pending_po_cust") or state.get("po_cust_sel")
    refs = set(po.get("_quote_no", pd.Series(dtype=str)).map(safe_str)) | set(po.get("Báo giá nguồn", pd.Series(dtype=str)).map(safe_str))
    affected = any(ref and same(po_customer, ref) for ref in refs)
    # Saved PO figures are business records; only discard the unsaved matching preview.
    if affected and not state.get("_po_edit_identity"):
        state["po_main_df"] = pd.DataFrame()
        clear_po_outputs()
        state["po_editor_ver"] = state.get("po_editor_ver", 0) + 1
        state["_po_load_msgs"] = ["Lịch sử báo giá nguồn đã bị xóa; bấm Tải PO & Load Lịch Sử để matching lại."]
    elif state.get("_po_quote_ref") and same(po_customer, state.get("_po_quote_ref")):
        state.pop("_po_quote_ref", None)


def price_history_index(logs, customer, exclude_quote=""):
    """Giá đã báo cho 1 khách: khóa (SKU / mã hàng / mã khách / tên+quy cách) -> list lần báo, MỚI NHẤT trước."""
    idx = {}
    for r in logs:
        if safe_str(r.get("customer")).lower() != safe_str(customer).lower() or to_float(r.get("unit_price")) <= 0: continue
        if exclude_quote and safe_str(r.get("quote_no")) == exclude_quote: continue
        v = {"price": to_float(r.get("unit_price")), "date": safe_str(r.get("date"))[:10], "quote_no": safe_str(r.get("quote_no")),
             "ap": to_float(r.get("ap_price_vnd")), "cat": safe_str(r.get("category"))}
        keys = {"sku:" + safe_str(r.get("sku")).upper() if safe_str(r.get("sku")) else "",
                "c:" + norm_key(r.get("item_code")) if norm_key(r.get("item_code")) else "",
                "c:" + norm_key(r.get("cust_item_code")) if norm_key(r.get("cust_item_code")) else "",
                "n:" + norm_key(r.get("item_name")) + "|" + norm_key(r.get("specs")) if norm_key(r.get("item_name")) else ""} - {""}
        if not norm_key(r.get("item_code")): keys |= {"c:" + norm_key(c) for c in lead_codes(r.get("item_name"), r.get("specs"))}
        for k in keys: idx.setdefault(k, []).append(v)
    for k in idx: idx[k].sort(key=lambda v: (v["date"], v["quote_no"]), reverse=True)
    return idx

def lead_codes(*texts):
    """Mã nằm ở ĐẦU tên / specs khi file không có cột mã (RFQ AJAX: '213510\n(Vòi phun 3510)') -> ['213510'].
    Chỉ nhận token đầu có số, >= 5 ký tự, không phải thông số (24VDC, 10MM…)."""
    out = []
    for t in texts:
        m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9\-./_]{3,}[A-Za-z0-9])(?=\s|\(|$)", safe_str(t))
        if m and re.search(r"\d", m.group(1)) and len(norm_key(m.group(1))) >= 5 and not is_spec_value(m.group(1)): out.append(m.group(1))
    return out

# --- KHỚP THEO MÃ CHÍNH + MÃ PHỤ (user 26/10) ---
# Mã chính = part number nằm ở cột mã / trong tên / specs ('sensor  2MGTCA002600' -> 2MGTCA002600). Mã phụ = loại hàng (sensor = cảm biến,
# vacuum pad = tool hút…) để kiểm tra lại. Kho hay ghi cả tên vào ô mã ('Vaccum pad  ZP3-T10UMNK6-B5') nên tra theo TỪNG mã chính trong mọi ô.
PN_STRONG = 8          # mã >= 8 ký tự: đủ đặc trưng để tra trong tên khi đã có cột mã, và để tra mã bị cắt ngắn / thêm đuôi

def pn_index(rows):
    """{mã chính chuẩn hoá: [dòng kho]} từ mã / tên / specs / HEV / IMV của mỗi dòng kho."""
    idx = {}
    for c in rows:
        for pn in {_pn_norm(t) for f in ("item_code", "item_name", "specs", "hev_code", "imv_code") for t in part_numbers(c.get(f))}:
            idx.setdefault(pn, []).append(c)
        for k in {spec_key(c.get(f)) for f in ("specs", "item_name", "hev_code")} - {""}:
            idx.setdefault(k, []).append(c)
    return idx

def spec_key(text):
    """Khoá quy cách (user 26/10: RFQ '263686 (Vòi phun 3686)' + 'Nozzle 16.0/20.0', kho chỉ có 'Nozzle 16.0/20.0' -> trước đây 'Không tìm thấy').
    Chỉ nhận quy cách đủ đặc trưng: có chữ + số, >= 6 ký tự sau khi bỏ dấu / ký tự đặc biệt."""
    k = norm_key(text)
    return "~" + k if len(k) >= 6 and re.search(r"\d", k) and re.search(r"[a-z]", k) else ""

def main_codes(codes, name, specs):
    """Mã chính của 1 dòng báo giá (dạng gốc): mã ở cột mã (cả mã ngắn), rồi mã trong tên/specs (khi đã có cột mã thì chỉ mã dài >= PN_STRONG)."""
    out = []
    for c in codes:
        out += part_numbers(c) or ([safe_str(c).strip().upper()] if len(_pn_norm(c)) >= 4 else [])
    out += [t for t in part_numbers(f"{safe_str(name)} {safe_str(specs)}") if not codes or len(_pn_norm(t)) >= PN_STRONG]
    return list(dict.fromkeys(t for t in out if _pn_norm(t)))

def pn_candidates(pidx, codes, name, specs, limit=6):
    """Ứng viên kho theo mã chính: [{'pn', 'kind' ('exact' | 'prefix'), 'hits'}], khớp đúng mã trước, rồi:
    - mã báo giá có thêm đuôi ('ZP3-08BN-Z9') -> bỏ dần đoạn cuối sau dấu - / . ('ZP3-08BN');
    - mã bị cắt ngắn / kho có thêm đuôi (mã >= PN_STRONG là đầu của mã kho: '2MGTCA002' -> …500/…501/…600) -> người dùng chọn."""
    raw = main_codes([c for c in codes if safe_str(c)], name, specs)
    mains = [_pn_norm(t) for t in raw]
    out = [{"pn": p, "kind": "exact", "hits": pidx[p]} for p in mains if pidx.get(p)]
    for t in raw:
        parts = re.split(r"[-/.]", t)
        for i in range(len(parts) - 1, 0, -1):
            p = _pn_norm("".join(parts[:i]))
            if len(p) >= 5 and re.search(r"\d", p) and re.search(r"[A-Z]", p) and pidx.get(p): out.append({"pn": p, "kind": "prefix", "hits": pidx[p]}); break
    for p in (p for p in mains if len(p) >= PN_STRONG):
        out += sorted(({"pn": k, "kind": "prefix", "hits": pidx[k]} for k in pidx
                       if k != p and (k.startswith(p) or (len(k) >= PN_STRONG and p.startswith(k)))), key=lambda o: (-sum(1 for x, y in zip(o["pn"], p) if x == y), o["pn"]))
    if not out:      # không có mã nào khớp -> cùng QUY CÁCH (specs / tên) với 1 dòng kho -> ứng viên để người làm báo giá xác nhận
        for t in (specs, name):
            k = spec_key(t)
            if k and pidx.get(k): out.append({"pn": safe_str(t).strip(), "kind": "specs", "hits": pidx[k]}); break
    seen, uniq = set(), []
    for o in out:
        if o["pn"] not in seen: seen.add(o["pn"]); uniq.append(o)
    return uniq[:limit]

def text_types(*texts):
    """Mã phụ = loại hàng nhận ra trong chữ (Việt / Anh, bỏ dấu): {'sensor', 'pad', …}."""
    return row_item_types({"item_name": " ".join(safe_str(t) for t in texts), "specs": ""})

def sub_code_check(rfq_texts, kho_row):
    """So mã phụ: ('same', loại) cùng loại · ('diff', loại báo giá, loại kho) khác loại · ('unknown', …) một bên không rõ loại."""
    a, b = text_types(*rfq_texts), text_types(kho_row.get("item_name"), kho_row.get("specs"), kho_row.get("item_code"))
    if a and b: return ("same", a & b) if a & b else ("diff", a, b)
    return ("unknown", a or b)

def find_old_price(idx, row):
    """(khóa, list lần báo) cho 1 dòng báo giá – ưu tiên SKU, mã khách, mã hàng, rồi tên+quy cách, rồi mã ở đầu tên (file không có cột mã)."""
    for k in ["sku:" + safe_str(row.get("SKU")).upper() if safe_str(row.get("SKU")) else "",
              "c:" + norm_key(row.get("Item code 2")) if norm_key(row.get("Item code 2")) else "",
              "c:" + norm_key(row.get("Item code")) if norm_key(row.get("Item code")) else "",
              "n:" + norm_key(row.get("Item name")) + "|" + norm_key(row.get("Specs")) if norm_key(row.get("Item name")) else ""] + \
             ["c:" + norm_key(c) for c in lead_codes(row.get("Item name"), row.get("Specs"))]:
        if k and k in idx: return k, idx[k]
    return "", []

def fmt_dmy(iso):
    d = parse_date(iso)
    return d.strftime("%d/%m/%Y") if d else safe_str(iso)

def gsheet_id(url):
    s = safe_str(url)
    m = re.search(r"/d/([A-Za-z0-9_-]+)", s)
    return m.group(1) if m else (s if re.fullmatch(r"[A-Za-z0-9_-]+", s) else "")

def fetch_google_sheet_xlsx(url):
    """Tải Google Sheet về dạng xlsx: qua Drive API (Sheet riêng tư); Drive lỗi thì thử link công khai. Trả (bytes, lỗi)."""
    fid = gsheet_id(url)
    if not fid: return None, "Link không đúng dạng Google Sheet (https://docs.google.com/spreadsheets/d/...)"
    errs = []
    if not drive_health():
        try:
            srv = get_drive_service()
            mime = srv.files().get(fileId=fid, fields="mimeType", supportsAllDrives=True).execute().get("mimeType", "")
            # Google Sheet thật -> export; file .xlsx tải lên Drive rồi mở bằng Sheets (vd 'TC -Part Order.xlsx') -> tải thẳng
            req = srv.files().export_media(fileId=fid, mimeType=XLSX_MIME) if mime == "application/vnd.google-apps.spreadsheet" \
                else srv.files().get_media(fileId=fid, supportsAllDrives=True)
            fh = io.BytesIO(); dl = MediaIoBaseDownload(fh, req); done = False
            while not done: _, done = dl.next_chunk()
            return fh.getvalue(), ""
        except Exception as e: errs.append(f"Drive: {str(e)[:150]}")
    else: errs.append(f"Drive mất kết nối ({drive_health()})")
    try:
        import httpx
        r = httpx.get(f"https://docs.google.com/spreadsheets/d/{fid}/export?format=xlsx", follow_redirects=True, timeout=60)
        if r.status_code == 200 and r.content[:2] == b"PK": return r.content, ""
        errs.append("link công khai: Sheet chưa chia sẻ 'Bất kỳ ai có đường liên kết – Người xem'")
    except Exception as e: errs.append(f"link công khai: {str(e)[:100]}")
    return None, "Không đọc được Google Sheet – " + "; ".join(errs) + ". Cách khác: trong Sheet chọn Tệp > Tải xuống > .xlsx rồi dùng mục 'File Excel'."

# ============================== LOẠI HÀNG & KHU VỰC (phân tích doanh số) ==============================
PRODUCT_CATS = ["Machine", "Spare part", "Service", "Solution", "Consumable", "Khác"]
CAT_COL = "Loại hàng"

def guess_category(row, is_service=False):
    """Đoán loại hàng khi chưa chọn: báo giá Sửa chữa & Dịch vụ hoặc mã MISA DV... -> Service; còn lại để trống (người bán chọn)."""
    return "Service" if is_service or safe_str(row.get("SKU")).upper().startswith("DV") else ""

# Tỉnh/thành (63 tỉnh trước sáp nhập 2025 – địa chỉ khách & tên KCN vẫn dùng tên cũ): (vĩ độ, kinh độ tỉnh lỵ, các cách viết)
PROVINCES = {
    "Hà Nội": (21.03, 105.85, ["ha noi", "hanoi"]), "TP Hồ Chí Minh": (10.78, 106.70, ["ho chi minh", "hcm", "hcmc", "sai gon", "saigon"]),
    "Hải Phòng": (20.86, 106.68, ["hai phong", "haiphong"]), "Đà Nẵng": (16.05, 108.20, ["da nang", "danang"]), "Cần Thơ": (10.03, 105.78, ["can tho"]),
    "Bắc Ninh": (21.18, 106.07, ["bac ninh"]), "Bắc Giang": (21.27, 106.19, ["bac giang"]), "Hải Dương": (20.94, 106.33, ["hai duong"]),
    "Hưng Yên": (20.65, 106.05, ["hung yen"]), "Vĩnh Phúc": (21.31, 105.60, ["vinh phuc"]), "Thái Nguyên": (21.59, 105.85, ["thai nguyen"]),
    "Phú Thọ": (21.32, 105.40, ["phu tho"]), "Hà Nam": (20.54, 105.92, ["ha nam"]), "Nam Định": (20.42, 106.17, ["nam dinh"]),
    "Thái Bình": (20.45, 106.34, ["thai binh"]), "Ninh Bình": (20.25, 105.97, ["ninh binh"]), "Quảng Ninh": (20.95, 107.08, ["quang ninh"]),
    "Lạng Sơn": (21.85, 106.76, ["lang son"]), "Bắc Kạn": (22.15, 105.83, ["bac kan", "bac can"]), "Cao Bằng": (22.67, 106.26, ["cao bang"]),
    "Hà Giang": (22.82, 104.98, ["ha giang"]), "Tuyên Quang": (21.82, 105.21, ["tuyen quang"]), "Lào Cai": (22.48, 103.97, ["lao cai"]),
    "Yên Bái": (21.72, 104.90, ["yen bai"]), "Hòa Bình": (20.82, 105.34, ["hoa binh"]), "Sơn La": (21.33, 103.91, ["son la"]),
    "Điện Biên": (21.39, 103.02, ["dien bien"]), "Lai Châu": (22.40, 103.46, ["lai chau"]), "Thanh Hóa": (19.81, 105.78, ["thanh hoa"]),
    "Nghệ An": (18.68, 105.68, ["nghe an"]), "Hà Tĩnh": (18.34, 105.91, ["ha tinh"]), "Quảng Bình": (17.47, 106.62, ["quang binh"]),
    "Quảng Trị": (16.82, 107.10, ["quang tri"]), "Thừa Thiên Huế": (16.46, 107.59, ["thua thien hue", "hue"]), "Quảng Nam": (15.57, 108.47, ["quang nam"]),
    "Quảng Ngãi": (15.12, 108.80, ["quang ngai"]), "Bình Định": (13.78, 109.22, ["binh dinh"]), "Phú Yên": (13.09, 109.31, ["phu yen"]),
    "Khánh Hòa": (12.24, 109.19, ["khanh hoa", "nha trang"]), "Ninh Thuận": (11.57, 108.99, ["ninh thuan"]), "Bình Thuận": (10.93, 108.10, ["binh thuan"]),
    "Kon Tum": (14.35, 108.00, ["kon tum"]), "Gia Lai": (13.98, 108.00, ["gia lai"]), "Đắk Lắk": (12.67, 108.04, ["dak lak", "daklak"]),
    "Đắk Nông": (12.00, 107.69, ["dak nong"]), "Lâm Đồng": (11.94, 108.44, ["lam dong"]), "Bình Phước": (11.54, 106.89, ["binh phuoc"]),
    "Bình Dương": (10.98, 106.65, ["binh duong"]), "Đồng Nai": (10.95, 106.82, ["dong nai"]), "Tây Ninh": (11.31, 106.10, ["tay ninh"]),
    "Bà Rịa - Vũng Tàu": (10.35, 107.08, ["ba ria vung tau", "ba ria", "vung tau", "brvt"]), "Long An": (10.54, 106.41, ["long an"]),
    "Tiền Giang": (10.36, 106.36, ["tien giang"]), "Bến Tre": (10.24, 106.38, ["ben tre"]), "Trà Vinh": (9.93, 106.34, ["tra vinh"]),
    "Vĩnh Long": (10.25, 105.97, ["vinh long"]), "Đồng Tháp": (10.46, 105.63, ["dong thap"]), "An Giang": (10.39, 105.44, ["an giang"]),
    "Kiên Giang": (10.01, 105.08, ["kien giang"]), "Hậu Giang": (9.78, 105.47, ["hau giang"]), "Sóc Trăng": (9.60, 105.97, ["soc trang"]),
    "Bạc Liêu": (9.29, 105.72, ["bac lieu"]), "Cà Mau": (9.18, 105.15, ["ca mau"]),
}

def _vn_words(v):
    import unicodedata
    s = "".join(ch for ch in unicodedata.normalize("NFD", safe_str(v).lower().replace("đ", "d")) if unicodedata.category(ch) != "Mn")
    return " " + " ".join(re.findall(r"[a-z0-9]+", s)) + " "

def detect_province(*texts):
    """Tỉnh/thành từ địa chỉ: lấy tên tỉnh xuất hiện CUỐI CÙNG (địa chỉ VN kết thúc bằng tỉnh/thành) -> tránh nhầm tên đường
    ('Đường Điện Biên Phủ, ..., TP Hồ Chí Minh' = TP Hồ Chí Minh). Thử lần lượt từng chuỗi (địa chỉ 1, địa chỉ 2, destination...)."""
    for t in texts:
        w, best = _vn_words(t), (-1, 0, "")          # (vị trí kết thúc, độ dài cách viết, tên tỉnh)
        for name, (_, _, aliases) in PROVINCES.items():
            for a in aliases:
                i = w.rfind(f" {a} ")
                if i >= 0 and (i + len(a), len(a)) > best[:2]: best = (i + len(a), len(a), name)
        if best[2]: return best[2]
    return ""

def autonumber(values, skip=None, keep=None):
    """Cột No kiểu Excel: kéo/chép 1 số xuống nhiều dòng (hoặc để trống) -> tự đánh tiếp prev+1.
    Giữ nguyên số hợp lệ (chưa xuất hiện ở dòng trên); dòng 'skip' (vd chưa có tên) giữ nguyên.
    keep[i] = True: dòng KHÔNG bị người dùng sửa -> giữ nguyên số (dù trùng – dữ liệu cũ), chỉ dùng làm mốc đánh tiếp cho dòng dưới.
    Trả về list chuỗi."""
    out, seen, prev = [], set(), 0
    for i, v in enumerate(values):
        s = safe_str(v).strip()
        n = int(to_float(s)) if re.fullmatch(r"\d+(\.0+)?", s) else None
        if (skip and skip[i]) or (keep and keep[i]):
            out.append(s)
            if n is not None: seen.add(n); prev = n
            continue
        if n is None or n in seen: n = prev + 1
        while n in seen: n += 1
        seen.add(n); prev = n; out.append(str(n))
    return out

def autonumber_edited(before, after, skip=None):
    """Chỉ đánh lại số ở các dòng người dùng VỪA SỬA cột No (so trước/sau). Không sửa gì -> trả nguyên 'after'.
    (Trước đây đánh lại cả bảng -> dữ liệu cũ có số trùng/trống làm bảng luôn báo 'có dòng đã sửa' dù không ai sửa.)"""
    b, a = [safe_str(x).strip() for x in before], [safe_str(x).strip() for x in after]
    if len(b) != len(a) or b == a: return list(after)
    first = next(i for i, (x, y) in enumerate(zip(b, a)) if x != y)     # dòng trên chỗ sửa đầu tiên: giữ nguyên; từ đó trở xuống: đánh tiếp
    return autonumber(a, skip=skip, keep=[i < first for i in range(len(a))])

def customer_province(c):
    """Tỉnh của khách: cột province (sửa tay ở Master Data) nếu có, không thì tự nhận từ địa chỉ."""
    p = safe_str(c.get("province"))
    if p:
        return p if p in PROVINCES else (detect_province(p) or p)
    texts = [c.get("address_1"), c.get("address_2"), c.get("destination"), c.get("vn_name"), c.get("eng_name")]
    p = detect_province(*texts)
    if not p and re.search(r" (philippines|korea|china|japan|taiwan|thailand|malaysia|singapore|indonesia|india|usa|germany|hong kong) ",
                           " ".join(_vn_words(t) for t in texts)):
        return "Nước ngoài"
    return p

def distance_km(p1, p2, road_factor=1.3):
    """Khoảng cách đường bộ ƯỚC TÍNH giữa 2 tỉnh lỵ = đường chim bay × 1,3."""
    import math
    if p1 not in PROVINCES or p2 not in PROVINCES: return None
    (a1, o1, _), (a2, o2, _) = PROVINCES[p1], PROVINCES[p2]
    r = math.radians
    h = math.sin(r(a2 - a1) / 2) ** 2 + math.cos(r(a1)) * math.cos(r(a2)) * math.sin(r(o2 - o1) / 2) ** 2
    return round(2 * 6371 * math.asin(math.sqrt(h)) * road_factor, 0)

SOUTH_PROVINCES = {"TP Hồ Chí Minh", "Bình Dương", "Đồng Nai", "Bà Rịa - Vũng Tàu", "Tây Ninh", "Bình Phước", "Long An", "Tiền Giang", "Bến Tre",
                   "Trà Vinh", "Vĩnh Long", "Đồng Tháp", "An Giang", "Kiên Giang", "Hậu Giang", "Sóc Trăng", "Bạc Liêu", "Cà Mau", "Cần Thơ"}

def region_of(province):
    if province not in PROVINCES: return "Không rõ"
    if province in SOUTH_PROVINCES: return "Miền Nam"
    return "Miền Bắc" if PROVINCES[province][0] >= 19.5 else "Miền Trung"

def fmt_short(v):
    """Số tiền gọn cho bản đồ/biểu đồ: 5,2 tỷ · 850 tr · 12 k."""
    v = to_float(v)
    for div, unit in [(1e9, "tỷ"), (1e6, "tr"), (1e3, "k")]:
        if abs(v) >= div: return f"{v / div:,.1f}".rstrip("0").rstrip(".").replace(".", ",") + f" {unit}"
    return f"{v:,.0f}"

def area_breakdown(rows, customers, office="Hà Nội"):
    """Gom doanh số theo TỈNH và LOẠI HÀNG. rows: list {customer, amount, category}.
    Trả (tỉnh: list dict sắp giảm dần, loại: list dict, tỉnh×loại: list dict)."""
    prov_of = {safe_str(c.get("short_name")).lower(): customer_province(c) or "Không rõ" for c in customers}
    P, C, PC = {}, {}, {}
    for r in rows:
        amt = to_float(r.get("amount"))
        if not amt: continue
        cust = safe_str(r.get("customer"))
        p = prov_of.get(cust.lower(), "Không rõ")
        cat = safe_str(r.get("category")) or "Chưa phân loại"
        d = P.setdefault(p, {"province": p, "amount": 0.0, "lines": 0, "customers": set(), "cats": {}})
        d["amount"] += amt; d["lines"] += 1; d["customers"].add(cust.lower()); d["cats"][cat] = d["cats"].get(cat, 0) + amt
        C[cat] = C.get(cat, 0) + amt
        PC[(p, cat)] = PC.get((p, cat), 0) + amt
    total = sum(C.values()) or 1
    prov = []
    for d in sorted(P.values(), key=lambda x: -x["amount"]):
        km = distance_km(office, d["province"])
        prov.append({"province": d["province"], "region": region_of(d["province"]), "amount": d["amount"], "share": d["amount"] / total * 100,
                     "customers": len(d["customers"]), "lines": d["lines"], "km": km, "minutes": round(km / 45 * 60) if km is not None else None,
                     "top_cat": max(d["cats"], key=d["cats"].get), "lat": PROVINCES.get(d["province"], (None, None))[0],
                     "lon": PROVINCES.get(d["province"], (None, None))[1]})
    cats = [{"category": k, "amount": v, "share": v / total * 100} for k, v in sorted(C.items(), key=lambda x: -x[1])]
    pc = [{"province": p, "category": c, "amount": v} for (p, c), v in PC.items()]
    return prov, cats, pc

# ============================== MỤC TIÊU DOANH SỐ ==============================
def month_targets(targets):
    """targets: {0: cả năm, 1..12: từng tháng (tùy chọn)}. Tháng không đặt riêng = (năm − các tháng đã đặt) chia đều các tháng còn lại."""
    annual = to_float(targets.get(0))
    fixed = {m: to_float(targets[m]) for m in range(1, 13) if m in targets and safe_str(targets[m]) != ""}
    free = [m for m in range(1, 13) if m not in fixed]
    rest = max(annual - sum(fixed.values()), 0) / len(free) if free else 0.0
    return {m: fixed.get(m, rest) for m in range(1, 13)}

def target_progress(targets, sales, year, today):
    """Tiến độ doanh số (theo PO) so với mục tiêu. sales: list (date, số tiền). today: ngày tính tiến độ.
    Trả dict cho tháng hiện tại & cả năm: mục tiêu, đã đạt, %, còn thiếu, cần TB/tháng còn lại, nhanh/chậm so với tiến độ đến hôm nay."""
    import calendar
    mt = month_targets(targets)
    annual = to_float(targets.get(0)) or sum(mt.values())
    by_m = {m: 0.0 for m in range(1, 13)}
    for d, amt in sales:
        if d and d.year == year: by_m[d.month] += to_float(amt)
    cur = today.month if year == today.year else (12 if year < today.year else 1)
    # tỷ lệ thời gian đã trôi trong tháng hiện tại (năm cũ = hết tháng, năm sau = chưa bắt đầu)
    frac = today.day / calendar.monthrange(year, cur)[1] if year == today.year else (1.0 if year < today.year else 0.0)
    ytd = sum(by_m[m] for m in range(1, cur + 1))
    pace = sum(mt[m] for m in range(1, cur)) + mt[cur] * frac          # đúng tiến độ thì đến hôm nay phải đạt
    months_left = 12 - cur + 1 if year >= today.year else 0             # gồm cả tháng hiện tại
    remain_y = max(annual - ytd, 0)
    pct = lambda a, t: a / t * 100 if t > 0 else 0.0
    return {"year": year, "month": cur, "annual": annual, "ytd": ytd, "pct_year": pct(ytd, annual), "remain_year": remain_y,
            "month_target": mt[cur], "month_actual": by_m[cur], "pct_month": pct(by_m[cur], mt[cur]), "remain_month": max(mt[cur] - by_m[cur], 0),
            "month_pace": mt[cur] * frac, "pace": pace, "pace_diff": ytd - pace, "months_left": months_left,
            "need_per_month": remain_y / months_left if months_left else 0.0,
            "rows": [{"month": m, "target": mt[m], "actual": by_m[m], "pct": pct(by_m[m], mt[m])} for m in range(1, 13)]}

def next_sku(prefix, existing):
    """Mã hàng tiếp theo theo kiểu MISA: HH + 5 số / DV + 5 số."""
    nums = [int(m.group(1)) for c in existing if (m := re.fullmatch(rf"{prefix}(\d+)", safe_str(c).upper()))]
    return f"{prefix}{(max(nums) + 1) if nums else 1:05d}"

SKU_PREFIX = {"Hàng hóa": "HH", "Dịch vụ": "DV", "Công cụ dụng cụ": "CC"}

def derive_short_name(company):
    """'CÔNG TY TNHH HANSOL ELECTRONICS VIỆT NAM' -> 'HANSOL ELECTRONICS' (gợi ý, người dùng sửa lại được)."""
    s = re.sub(r"(?i)\b(công ty|cong ty|tnhh|cổ phần|co phan|cp|trách nhiệm hữu hạn|một thành viên|mtv|thương mại|dịch vụ|"
               r"việt nam|viet nam|vietnam|vina|co\.?,?\s*ltd\.?|company|limited|jsc|hộ kinh doanh|chi nhánh|"
               # từ chung chung – không giúp nhận ra công ty
               r"phát triển|sản xuất|kỹ thuật|công nghệ|giải pháp|đầu tư|xuất nhập khẩu|thiết bị|tự động hóa|tự động hoá|"
               r"cơ điện tử|cơ điện|điện tử|công nghiệp|kinh doanh|tổng hợp|quốc tế|toàn cầu|và|tm|dv|xnk|sx)\b", " ", safe_str(company))
    words = [w for w in re.sub(r"[^\w&\s-]", " ", s).split() if w]
    if words and words[0].isascii():          # tên thương hiệu Latin -> bỏ chữ tiếng Việt phía sau (thường là địa danh: HỒ CHÍ MINH, HÀ NỘI...)
        words = [words[0]] + [w for w in words[1:] if w.isascii()]
    return " ".join(words[:2]).upper() or derive_short_fallback(company)

def derive_short_fallback(company):
    words = [w for w in re.sub(r"(?i)\b(công ty|tnhh|cổ phần|việt nam)\b", " ", safe_str(company)).split() if w]
    return " ".join(words[:3]).upper()[:30] or safe_str(company)[:20].upper()

def read_misa_partner_list(data):
    """File MISA AMIS 'Danh sách khách hàng' / 'Danh sách nhà cung cấp' -> DataFrame(misa_code, name, address, tax_code, debt)."""
    raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
    hdr = next((i for i, r in enumerate(raw[:15]) if any(norm_key(c) in ("makhachhang", "manhacungcap", "madoituong") for c in r)), None)
    if hdr is None: return pd.DataFrame()
    h = [norm_key(c) for c in raw[hdr]]
    def col(*keys): return next((i for i, x in enumerate(h) if x in keys), None)
    ci = {"misa_code": col("makhachhang", "manhacungcap", "madoituong"), "name": col("tenkhachhang", "tennhacungcap", "tendoituong"),
          "address": col("diachi"), "tax_code": col("masothuecccdchuho", "masothue", "mst"), "debt": col("congno")}
    out = []
    for r in raw[hdr + 1:]:
        g = lambda k: safe_str(r[ci[k]]) if ci[k] is not None and ci[k] < len(r) else ""
        if not g("misa_code") or g("misa_code").lower().startswith("tổng"): continue
        out.append({k: g(k) for k in ci})
    return pd.DataFrame(out)

def read_misa_stock(data):
    """File MISA AMIS 'Tổng hợp tồn kho' -> (đến ngày, DataFrame sku/name/unit/warehouse/qty/value...)."""
    raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
    as_of = ""
    for r in raw[:6]:
        m = re.search(r"đến ngày\s*(\d{1,2}/\d{1,2}/\d{4})", " ".join(map(str, r)), re.I)
        if m: as_of = m.group(1); break
    hdr = next((i for i, r in enumerate(raw[:15]) if "mahang" in [norm_key(c) for c in r]), None)
    if hdr is None: return as_of, pd.DataFrame()
    h = [norm_key(c) for c in raw[hdr]]
    i_kho, i_ma, i_ten, i_dvt = h.index("tenkho") if "tenkho" in h else None, h.index("mahang"), h.index("tenhang"), h.index("dvt") if "dvt" in h else None
    i_ck = h.index("cuoiky") if "cuoiky" in h else len(h) - 3          # 'Cuối kỳ' = 2 cột Số lượng | Giá trị
    out = []
    for r in raw[hdr + 2:]:
        if not safe_str(r[i_ma]): continue
        out.append({"warehouse": safe_str(r[i_kho]) if i_kho is not None else "", "sku": safe_str(r[i_ma]).upper(),
                    "item_name": safe_str(r[i_ten]), "unit": safe_str(r[i_dvt]) if i_dvt is not None else "",
                    "qty": to_float(r[i_ck]), "value": to_float(r[i_ck + 1])})
    return as_of, pd.DataFrame(out)

def stock_anomalies(df):
    """Các lỗi sổ kho cần kế toán xử lý trước khi chốt số dư đầu kỳ."""
    if df.empty: return {}
    svc = df["item_name"].str.lower().str.contains("dịch vụ|phí sửa|sửa chữa|dich vu|sua chua", regex=True)
    nm = df["item_name"].str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    return {
        "SL = 0 nhưng còn giá trị": df[(df.qty == 0) & (df.value != 0)],
        "Tồn âm": df[(df.qty < 0) | (df.value < 0)],
        "Dịch vụ / sửa chữa đang có giá trị tồn": df[svc & (df.value != 0)],
        "1 mã nằm ở nhiều kho": df[df.sku.duplicated(keep=False)],
        "Cùng tên nhưng khác mã": df[nm.duplicated(keep=False) & ~df.sku.duplicated(keep=False)],
    }

def build_alias_index():
    """norm(mã bí danh) -> [(sku, partner, code_type)] từ crm_item_aliases + chính mã SKU."""
    idx = {}
    for a in fetch_all_rows("crm_item_aliases"):
        if safe_str(a.get("alias_code")) and safe_str(a.get("sku")):
            idx.setdefault(norm_key(a["alias_code"]), []).append((safe_str(a["sku"]).upper(), safe_str(a.get("partner")), safe_str(a.get("code_type"))))
    for it in fetch_all_rows("crm_items"):
        if safe_str(it.get("sku")): idx.setdefault(norm_key(it["sku"]), []).append((safe_str(it["sku"]).upper(), "", "SKU"))
    return idx

def lookup_sku(alias_idx, codes, customer=""):
    """Tìm mã chuẩn từ các mã trên RFQ/PO. Ưu tiên bí danh của chính khách đó (IMV CODE của IMV), rồi bí danh chung."""
    for c in codes:
        hits = alias_idx.get(norm_key(c), [])
        mine = [h for h in hits if h[1].lower() == safe_str(customer).lower()]
        if mine: return mine[0][0]
    for c in codes:
        skus = {h[0] for h in alias_idx.get(norm_key(c), [])}
        if len(skus) == 1: return next(iter(skus))
    return ""

def learn_aliases(partner, df, code_labels, partner_type="KH"):
    """Ghi nhớ mã của khách (HEV CODE, IMV CODE...) -> SKU cho các dòng đã có SKU. Lần sau RFQ của khách đó tự khớp."""
    if df is None or df.empty or "SKU" not in df.columns or not safe_str(partner): return 0
    have = {(safe_str(a.get("partner")).lower(), norm_key(a.get("alias_code"))): safe_str(a.get("sku")).upper()
            for a in fetch_all_rows("crm_item_aliases")}
    new = []
    for r in df.to_dict("records"):
        sku = safe_str(r.get("SKU")).upper()
        if not sku: continue
        for col, lbl in [("Item code", code_labels[0] if code_labels else "Mã khách"), ("Item code 2", code_labels[1] if len(code_labels) > 1 else "Mã khách 2")]:
            code = safe_str(r.get(col))
            if not code or norm_key(code) == norm_key(sku): continue
            key = (safe_str(partner).lower(), norm_key(code))
            if key in have: continue      # đã có (kể cả đang trỏ SKU khác -> không tự ghi đè, để người dùng sửa ở Danh mục mã hàng)
            have[key] = sku
            new.append({"sku": sku, "partner_type": partner_type, "partner": partner, "code_type": lbl, "alias_code": code,
                        "alias_name": safe_str(r.get("Item name"))})
    if new: db_insert("crm_item_aliases", new)
    return len(new)

VAT_OPTS = ["0", "8", "10"]

def vat_opt(v):
    """Chuẩn hóa % VAT về 1 trong 3 lựa chọn 0 / 8 / 10."""
    n = parse_number(v, 0.0)
    return "10" if n >= 9 else "8" if n >= 4 else "0"

def customer_info(cust_name):
    for r in fetch_all_rows("crm_customers"):
        if safe_str(r.get("short_name")).lower() == safe_str(cust_name).lower(): return r
    return {}

def is_epe_customer(cust_name):
    return safe_str(customer_info(cust_name).get("is_epe")).upper() in ("Y", "YES", "TRUE", "1", "X", "CÓ", "CO")

def payment_due_date(cust_name, invoice_date, default_days=30):
    """Hạn thanh toán theo payment term của khách:
    '45' / 'NET 45' / '45 days' -> +45 ngày;  'TT at 30th of next month' / 'ngày 30 tháng sau' -> ngày 30 của tháng kế tiếp."""
    import calendar
    term = ""
    for r in fetch_all_rows("crm_customers"):
        if safe_str(r.get("short_name")).lower() == safe_str(cust_name).lower(): term = safe_str(r.get("payment_term")); break
    t = term.lower(); nums = [int(x) for x in re.findall(r"\d+", t)]
    if nums and re.search(r"next month|tháng sau|thang sau|following month", t):
        y, m = (invoice_date.year + (invoice_date.month // 12), invoice_date.month % 12 + 1)
        day = min(nums[0], calendar.monthrange(y, m)[1])
        return invoice_date.replace(year=y, month=m, day=day), term
    return invoice_date + timedelta(days=nums[0] if nums else default_days), term or f"{default_days} ngày (mặc định)"

def calc_eta(order_date_str, leadtime_val):
    try:
        if isinstance(order_date_str, datetime): dt_order = order_date_str
        else:
            try: dt_order = datetime.strptime(order_date_str, "%d/%m/%Y")
            except: dt_order = datetime.now()
        dt_exp = dt_order + timedelta(days=leadtime_days(leadtime_val))
        return dt_exp.strftime("%d/%m/%Y")
    except: return ""

def _read_table(table, page_size=1000):
    rows, start = [], 0
    while True:
        batch = supabase.table(table).select("*").range(start, start + page_size - 1).execute().data or []
        rows.extend(batch)
        if len(batch) < page_size: return rows
        start += page_size

@st.cache_data(ttl=90, show_spinner=False, max_entries=300)
def _read_table_shared(table, ver, bucket):
    """Bản đọc DÙNG CHUNG mọi người dùng, khóa theo phiên bản bảng (tăng mỗi khi có người ghi) + mốc thời gian (làm mới sau CACHE_TTL giây).
    (Không đặt tên tham số bắt đầu bằng _ : st.cache_data bỏ qua tham số đó khi tạo khóa.)"""
    return _read_table(table)

def fetch_all_rows(table, page_size=1000):
    """Supabase chỉ trả tối đa 1000 dòng/lần -> đọc theo trang để không bị mất dữ liệu.
    Cache 2 tầng: trong lần chạy (_RUN_CACHE) + dùng chung giữa người dùng (theo phiên bản bảng, TTL CACHE_TTL giây)."""
    if table in _RUN_CACHE: return [dict(r) for r in _RUN_CACHE[table]]
    try:
        if CACHE_TTL > 0:
            rows = _read_table_shared(table, _shared()["ver"][table], int(time.time() // CACHE_TTL))
        else: rows = _read_table(table, page_size)
    except Exception as e:
        # Không im lặng trả bảng rỗng: người dùng sẽ tưởng mất dữ liệu rồi import lại -> trùng dữ liệu
        if f"_err_{table}" not in _RUN_CACHE:
            _RUN_CACHE[f"_err_{table}"] = True
            st.error(f"🔌 Không đọc được bảng `{table}` từ Supabase (mất mạng / hết hạn key?). Dữ liệu KHÔNG mất – bấm ↻ Làm mới dữ liệu (Dashboard) để thử lại. Chi tiết: {str(e)[:200]}")
        return []
    _RUN_CACHE[table] = rows
    return [dict(r) for r in rows]

def table_versions(tables):
    return tuple((t, _shared()["ver"][t]) for t in tables)

@st.cache_data(ttl=30, max_entries=8, show_spinner=False)
def _alerts_snapshot(versions, bucket):
    return compute_alerts()

@st.cache_data(ttl=30, max_entries=8, show_spinner=False)
def _follow_snapshot(versions, bucket):
    return po_follow_rows()

def cached_alerts():
    if CACHE_TTL <= 0: return compute_alerts()
    return _alerts_snapshot(table_versions(("crm_tracking","crm_payments","db_supplier_orders")), int(time.time()//30))

def cached_po_follow():
    if CACHE_TTL <= 0: return po_follow_rows()
    return _follow_snapshot(table_versions(("crm_po_follow","db_customer_orders","crm_purchases","crm_tracking","crm_customers","crm_sales_assignments")), int(time.time()//30))

# --- NGÀY THÁNG ---
_PARSE_DATE_MEMO = {}
def parse_date(val):
    """Đọc ngày dạng dd/mm/YYYY hoặc YYYY-mm-dd (có/không giờ). Trả về date hoặc None."""
    s = safe_str(val)
    if not s: return None
    if s in _PARSE_DATE_MEMO: return _PARSE_DATE_MEMO[s]
    out = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try: out = datetime.strptime(s[:10], fmt).date(); break
        except ValueError: pass
    else:
        try: out = pd.to_datetime(s).date()
        except Exception: out = None
    if len(_PARSE_DATE_MEMO) < 100_000: _PARSE_DATE_MEMO[s] = out
    return out

def days_left(eta):
    d = parse_date(eta)
    return None if d is None else (d - datetime.now().date()).days

WARN_DAYS = 7  # cảnh báo khi còn <= 7 ngày

def deadline_badge(eta, done=False):
    if done: return "✅ Hoàn tất"
    n = days_left(eta)
    if n is None: return "⚪ Chưa có hạn"
    if n < 0: return f"🔴 Quá hạn {-n} ngày"
    if n <= WARN_DAYS: return f"🟠 Còn {n} ngày"
    return f"🟢 Còn {n} ngày"

# ============================== ĐẾM NGƯỢC GIAO HÀNG (PO có sẵn + PO theo quy trình) ==============================
# Chế độ 2 "PO có sẵn": PO lấy từ file theo dõi của công ty (Google Sheet 'TC -Part Order', 1 sheet / tháng), KHÔNG cần báo giá.
# Chế độ 1 "theo quy trình": XÁC NHẬN PO trong app cũng đẩy dòng vào đây -> mọi PO đếm ngược ở 1 chỗ (Tracking › Đếm ngược).
# Hạn giao = ngày PO + FOLLOW_LEAD_DAYS (user chốt 30 ngày) nếu file không có cột hạn giao; chỉ lấy PO trong FOLLOW_WINDOW_DAYS gần nhất.
FOLLOW_LEAD_DAYS = 30
FOLLOW_WINDOW_DAYS = 30
_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
# Bậc cảnh báo: càng gần hạn càng gắt (nền, chữ). Quá hạn = đỏ đậm chữ trắng.
FOLLOW_LEVELS = {"ok": ("#1B2E27", "#CDEFE0"), "mid": ("#3B3415", "#FBEAB0"), "high": ("#5A3410", "#FFE0C2"),
                 "crit": ("#7A1F1F", "#FFE3E3"), "today": ("#A4161A", "#FFFFFF"), "overdue": ("#C8102E", "#FFFFFF"),
                 "done": ("#1A222B", "#9AA6B4"), "late": ("#2E2646", "#E0D4FF"), "none": ("#1F2833", "#C2CBD5")}

def sheet_month(name):
    """'Oct- 2026' / 'Sept- 2026' / 'Jan-2026' / 'JUL-2025' -> (2026, 10). Sheet không phải tháng -> None."""
    s = safe_str(name).lower()
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*[-_ ]*\s*(20\d\d)\b", s)
    return (int(m.group(2)), _MONTHS[m.group(1)]) if m else None

def parse_po_date(v, ym=None):
    """Ngày PO trong file theo dõi: '16/9', '1/10/26', '2026-10-02', datetime. Excel hay đảo ngày/tháng ('3/9' thành 2026-03-09 ở
    sheet tháng 9) -> nếu tháng lệch với tháng của sheet mà NGÀY = tháng sheet thì đảo lại. Thiếu năm -> năm của sheet."""
    import datetime as _dt
    Y, M = ym or (datetime.now().year, None)
    if v is None or safe_str(v) == "": return None
    if isinstance(v, (_dt.datetime, _dt.date)):
        d = v.date() if isinstance(v, _dt.datetime) else v
        if M and d.month != M and d.day == M and d.month <= 12:
            try: d = _dt.date(d.year, d.day, d.month)
            except ValueError: pass
        return d
    if isinstance(v, (int, float)) and 20000 < float(v) < 80000:       # số serial Excel
        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v)))
    s = safe_str(v)
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?", s)
    if m: return parse_po_date(_dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), ym)
    m = re.fullmatch(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})(?:\s*[/.\-]\s*(\d{2,4}))?\.?", s)
    if not m: return None
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    y = (2000 + int(y) if len(y) == 2 else int(y)) if y else (Y - 1 if M and mo > M + 1 else Y)   # 'Dec' trong sheet tháng 1 = năm trước
    try: return _dt.date(y, mo, d)
    except ValueError: return None

_FOLLOW_HEAD = {"po_date": ["po date", "ngay po", "ngay dat hang", "order date"], "po_no": ["po no", "so po", "po number", "so don hang"],
                "customer": ["customer", "khach hang", "ten khach"], "item_code": ["hev code", "code", "ma hang", "part no", "part number"],
                "item_name": ["part name po", "part name", "item name", "ten hang", "description", "mo ta"],
                "qty": ["qty", "q'ty", "so luong", "quantity"], "unit": ["unit", "dvt", "don vi"],
                "unit_price": ["don gia po", "don gia", "unit price", "price vnd"], "amount": ["thanh tien", "amount", "total price"],
                "deadline": ["han giao", "ngay giao", "delivery date", "due date", "eta", "deadline"], "note": ["remark", "ghi chu", "note"]}

def _follow_map(header):
    hs = [" ".join(re.sub(r"[^a-z0-9' ]", " ", " ".join(_vn_words(h).split())).split()) for h in header]
    m = {}
    for f, keys in _FOLLOW_HEAD.items():
        for k in keys:                       # ưu tiên đúng thứ tự từ khóa, cột trùng tên lấy cột đầu tiên
            j = next((i for i, h in enumerate(hs) if h == k or h.startswith(k + " ")), None)
            if j is None and len(k) > 4: j = next((i for i, h in enumerate(hs) if k in h), None)
            if j is not None and j not in m.values(): m[f] = j; break
    return m

def follow_key(r, n=0):
    """Mã cố định của 1 dòng PO = PO + khách + ngày + mã/tên hàng (+ thứ tự n khi 1 PO có 2 dòng cùng hàng).
    KHÔNG gồm SL / giá -> sửa SL trong file thì đồng bộ CẬP NHẬT dòng cũ, không sinh dòng trùng."""
    import hashlib
    raw = "|".join([norm_key(r.get("po_no")), norm_key(r.get("customer")), safe_str(r.get("po_date")), norm_key(r.get("item_code")),
                    norm_key(r.get("item_name")), str(n)])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]

def read_po_follow(data, window_days=FOLLOW_WINDOW_DAYS, lead_days=FOLLOW_LEAD_DAYS, today=None):
    """Đọc file theo dõi PO (mọi sheet THÁNG): tự tìm dòng tiêu đề, bỏ dòng hướng dẫn ('ACC điền'), bỏ dòng không có hàng.
    Chỉ lấy PO có ngày trong window_days gần nhất. Trả (lines, info)."""
    import datetime as _dt, collections
    today = today or _dt.date.today()
    since = today - _dt.timedelta(days=window_days)
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    lines, info, seen = [], {"sheets": [], "skipped_old": 0, "no_date": 0}, collections.Counter()
    for ws in wb.worksheets:
        ym = sheet_month(ws.title)
        if not ym: continue
        y, mo = ym
        if (y, mo) < ((since.year, since.month)) or (y, mo) > (today.year, today.month): continue     # sheet ngoài khoảng ngày
        rows = list(ws.iter_rows(values_only=True))
        hi, m = None, {}
        for i, r in enumerate(rows[:15]):
            mm = _follow_map([safe_str(c) for c in r])
            if "po_date" in mm and "item_name" in mm and ("customer" in mm or "po_no" in mm): hi, m = i, mm; break
        if hi is None: continue
        n_sheet, last = 0, (None, "", "")          # (ngày, khách, số PO) của dòng trên – dòng tiếp theo của cùng PO hay để trống ngày
        for r in rows[hi + 1:]:
            g = lambda f: r[m[f]] if f in m and m[f] < len(r) else None
            name, code = safe_str(g("item_name")), safe_str(g("item_code"))
            cust, po = safe_str(g("customer")), safe_str(g("po_no"))
            if po.endswith(".0") and po[:-2].isdigit(): po = po[:-2]
            if not (name or code) or not (cust or po): continue
            if norm_key(name) in ("accdien", "saledien") or norm_key(cust) in ("accdien", "saledien"): continue
            d = parse_po_date(g("po_date"), ym)
            if not d and last[0] and (norm_key(cust) == norm_key(last[1]) or (po and po == last[2])):
                d = last[0]; cust = cust or last[1]; po = po or last[2]      # dòng tiếp theo của cùng PO: kế thừa ngày + số PO
            if d: last = (d, cust, po)
            if not d:
                info["no_date"] += 1
                if (y, mo) != (today.year, today.month): continue      # dòng không ngày ở sheet tháng cũ: không biết còn mở hay không -> bỏ
            elif d < since or d > today + _dt.timedelta(days=1): info["skipped_old"] += 1; continue
            dl = parse_po_date(g("deadline"), ym) if "deadline" in m else None
            # Không ngày PO (vd khối DRT-ASSY không ghi ngày/số PO) -> vẫn đưa vào, 'Chưa có hạn', người dùng tự nhập hạn giao
            rec = {"source": "SHEET", "sheet": ws.title, "po_no": po, "customer": cust, "po_date": d.isoformat() if d else "",
                   "deadline": (dl or d + _dt.timedelta(days=lead_days)).isoformat() if (dl or d) else "", "item_code": code, "item_name": name,
                   "qty": to_float(g("qty")), "unit": safe_str(g("unit")), "unit_price": to_float(g("unit_price")),
                   "amount": to_float(g("amount")) or to_float(g("qty")) * to_float(g("unit_price")), "note": safe_str(g("note"))[:300]}
            k0 = follow_key(rec); rec["follow_key"] = follow_key(rec, seen[k0]); seen[k0] += 1   # 2 dòng giống hệt nhau = 2 dòng
            lines.append(rec); n_sheet += 1
        info["sheets"].append((ws.title, n_sheet))
    wb.close()
    return lines, info

def follow_status(r, today=None):
    """(bậc, nhãn, số ngày còn lại / trễ). Đã giao: đúng hạn hoặc trễ n ngày. Chưa giao: bậc màu theo số ngày còn lại."""
    import datetime as _dt
    today = today or _dt.date.today()
    dl = parse_po_date(r.get("deadline"))
    if safe_str(r.get("status")) == "delivered":
        dd = parse_po_date(r.get("delivered_date")) or today
        late = (dd - dl).days if dl else 0
        return ("late", f"⚠️ Giao trễ {late} ngày ({dd:%d/%m})", late) if late > 0 else ("done", f"✅ Đã giao {dd:%d/%m}", late)
    if not dl: return "none", "⚪ Chưa có hạn", None
    n = (dl - today).days
    if n < 0: return "overdue", f"⛔ QUÁ HẠN {-n} ngày", n
    if n == 0: return "today", "🔴 HẠN GIAO HÔM NAY", n
    if n <= 3: return "crit", f"🔴 Còn {n} ngày", n
    if n <= 7: return "high", f"🟠 Còn {n} ngày", n
    if n <= 14: return "mid", f"🟡 Còn {n} ngày", n
    return "ok", f"🟢 Còn {n} ngày", n

def follow_sync(lines, existing):
    """So file mới với DB: dòng mới -> thêm; dòng đã có -> cập nhật thông tin (GIỮ trạng thái giao hàng). Không xóa dòng cũ.
    Trả (to_insert, to_update[(id, payload)])."""
    have = {safe_str(e.get("follow_key")): e for e in existing}
    ins, upd = [], []
    for l in lines:
        e = have.get(l["follow_key"])
        if not e: ins.append(dict(l, status="open")); continue
        pay = {k: l[k] for k in ("po_no", "customer", "po_date", "item_code", "item_name", "qty", "unit", "unit_price", "amount", "note", "sheet")
               if safe_str(l[k]) != safe_str(e.get(k)) and not (isinstance(l[k], float) and abs(l[k] - to_float(e.get(k))) < 1e-6)}
        if safe_str(e.get("deadline_manual")) != "Y" and l["deadline"] != safe_str(e.get("deadline")): pay["deadline"] = l["deadline"]
        if pay: upd.append((e.get("id"), pay))
    return ins, upd

PO_FOLLOW_SHEET = "https://docs.google.com/spreadsheets/d/1Qbcw6OUYijy9W-i0dyU948PYkbM1BaWg/edit"   # file 'TC -Part Order' user chỉ định 23/10

def po_follow_rows():
    """(rows, lỗi). Lỗi = chưa có bảng crm_po_follow (chưa chạy SQL) / mất mạng."""
    try: return fetch_all_rows("crm_po_follow"), ""
    except Exception as e: return [], str(e)[:200]

def follow_save_lines(lines, rows=None):
    """Ghi dòng PO vào bảng đếm ngược: thêm dòng mới, cập nhật thông tin dòng cũ (giữ trạng thái giao). Trả (số thêm, số cập nhật)."""
    rows = po_follow_rows()[0] if rows is None else rows
    ins, upd = follow_sync(lines, rows)
    if ins: db_insert("crm_po_follow", ins)
    for rid, pay in upd: db_update("crm_po_follow", pay, "id", rid)
    return len(ins), len(upd)

def follow_from_crm_po(po_no, customer, df, po_date=None):
    """Chế độ 1 (theo quy trình): XÁC NHẬN PO trong app -> các dòng PO vào bảng đếm ngược (hạn = leadtime, không có thì +30 ngày)."""
    import datetime as _dt, collections
    d0 = po_date or _dt.date.today()
    lines, seen = [], collections.Counter()
    for r in df.to_dict("records"):
        lt = leadtime_days(r.get("Leadtime"))
        rec = {"source": "CRM", "sheet": "", "po_no": safe_str(po_no), "customer": safe_str(customer), "po_date": d0.isoformat(),
               "deadline": (d0 + _dt.timedelta(days=lt or FOLLOW_LEAD_DAYS)).isoformat(), "item_code": safe_str(r.get("Item code")),
               "item_name": safe_str(r.get("Item name")), "qty": to_float(r.get("Q'ty")), "unit": "", "unit_price": to_float(r.get("Unit price(VND)")),
               "amount": to_float(r.get("Total price(VND)")), "note": ""}
        k0 = follow_key(rec); rec["follow_key"] = follow_key(rec, seen[k0]); seen[k0] += 1
        lines.append(rec)
    return follow_save_lines(lines)

# ============================== KHO HÀNG: FORM MỚI (23/10) ==============================
# No. | PO date | Customer | PO No | Supplier | P/N | Specs | HEV CODE | Q'ty | IMV CODE | PO Unit Price (VND) | PO Total Price (VND) |
# Buying Unit Price (RMB) | Exchange | New/Used | SKU(Misa) | Image (user cập nhật 23/10 tối; 24/10: cột P/N đổi tên thành Name = tên hàng). File PROFIT CALCULATION dùng tên Việt: Ngày mua = PO date, Khách hàng = Customer,
# PO KH = PO No, Nhà cung cấp = Supplier (user xác nhận). Đọc THEO TÊN CỘT (đổi thứ tự cột không sao); không có tiêu đề -> form cũ A→O.
LEADTIME_DEFAULT = "2-4WKS"   # leadtime mặc định mọi dòng báo giá – sửa tay từng dòng khi cần (user 25/10)
MISA_CODE_MAX = 25        # độ dài tối đa mã hàng (định danh item) theo MISA
KHO_FORM = [("no", "No."), ("po_date", "PO date"), ("customer", "Customer"), ("po_no", "PO No"), ("supplier_name", "Supplier"),
            ("item_name", "Name"), ("specs", "Specs"), ("hev_code", "HEV CODE"), ("qty", "Q'ty"), ("imv_code", "IMV CODE"),
            ("po_unit_price_vnd", "PO Unit Price (VND)"), ("po_total_price_vnd", "PO Total Price (VND)"),
            ("buying_price_rmb", "Buying Unit Price (RMB)"), ("exchange_rate", "Exchange"), ("nuoc", "New/Used"), ("sku", "SKU(Misa)"),
            ("image_path", "Image")]
KHO_HEAD = {"no": ["no", "stt"], "po_date": ["podate", "ngaymua", "ngaypo", "orderdate"],
            "customer": ["customer", "khachhang", "tenkhachhang", "customername"], "po_no": ["pono", "pokh", "sopo", "ponumber"],
            "supplier_name": ["supplier", "nhacungcap", "ncc", "suppliername", "supp"],
            # 'P/N' trong file PROFIT thực chất là TÊN hàng (user đổi tên cột thành Name) -> đồng nghĩa của Name
            "item_code": ["partno", "partnumber", "itemcode", "code", "mahang"], "item_name": ["name", "itemname", "tenhang", "partname", "pn"],
            "specs": ["specs", "spec", "quycach", "specification"], "hev_code": ["hevcode"], "qty": ["qty", "quantity", "soluong"],
            "imv_code": ["imvcode"], "po_unit_price_vnd": ["pounitpricevnd", "pounitprice"], "po_total_price_vnd": ["pototalpricevnd", "pototalprice"],
            "buying_price_rmb": ["buyingunitpricermb", "buyingunitprice", "buyrmb", "buyingpricermb"],
            "total_buying_price_rmb": ["buyingtotalpricermb", "totalbuyingpricermb", "totalrmb"],
            "exchange_rate": ["exchange", "tygiarmbvnd", "tygia", "exchangerate", "rate"],
            "buying_price_vnd": ["buyingunitpricevnd", "buyingpricevnd", "buyvnd"],
            "total_buying_price_vnd": ["buyingtotalpricevnd", "totalbuyingpricevnd", "totalvnd"],
            "leadtime": ["leadtime", "lead", "thoigiangiao"], "image_path": ["images", "image", "img", "hinhanh", "anh"], "type": ["type", "loai"],
            "nuoc": ["newused", "newusedauto", "nuoc"], "note": ["ghichu", "remark", "note"], "sku": ["skumisa", "sku", "mamisa", "mahangmisa"]}
KHO_NUM = ("qty", "buying_price_rmb", "total_buying_price_rmb", "exchange_rate", "buying_price_vnd", "total_buying_price_vnd",
           "po_unit_price_vnd", "po_total_price_vnd")

def _kho_map(cells):
    norm = [{norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""} for s in map(safe_str, cells)]
    m, used = {}, set()
    for f, keys in KHO_HEAD.items():
        for k in keys:
            i = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if i is not None: m[f] = i; used.add(i); break
    return m

def read_kho_file(data, default_rate=0.0):
    """File kho (sheet đầu tiên): tìm dòng tiêu đề trong 10 dòng đầu. Trả (records, info{format, header_row, map}).
    Form mới: P/N là tên hàng -> item_name = P/N; giá mua VND = RMB × tỷ giá (cột tỷ giá hoặc default_rate)."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True); ws = wb.worksheets[0]
    raw = [list(r) for r in ws.iter_rows(values_only=True)]; wb.close()
    hi, m = None, {}
    for i, r in enumerate(raw[:10]):
        mm = _kho_map(r)
        if len(mm) >= 3 and any(k in mm for k in ("item_code", "specs", "item_name", "hev_code")): hi, m = i, mm; break
    if hi is None:      # CHỈ ghép theo TÊN cột (user 23/10: tuyệt đối không theo số thứ tự cột) -> không nhận ra thì báo, không đoán
        heads = [safe_str(c) for c in (raw[0] if raw else []) if safe_str(c)]
        raise ValueError("Không nhận ra dòng tiêu đề trong 10 dòng đầu. Cần ít nhất 3 cột có tên như: " + ", ".join(h for _, h in KHO_FORM)
                         + f". Tiêu đề đang có: {', '.join(heads[:20]) or '(trống)'}")
    fmt = "new" if any(k in m for k in ("po_no", "po_date", "customer", "hev_code", "po_unit_price_vnd")) else "header"
    recs = []
    for i, r in enumerate(raw[hi + 1:], start=hi + 2):          # i = số dòng Excel (để ghép ảnh trong ô)
        d = {f: (r[j] if j < len(r) else None) for f, j in m.items()}
        for f in list(d):
            if f in KHO_NUM: d[f] = to_float(d[f])
            elif f == "po_date":
                pd_ = parse_po_date(d[f]); d[f] = pd_.isoformat() if pd_ else safe_str(d[f])
            else: d[f] = safe_str(d[f])
        if d.get("po_no", "").endswith(".0") and d["po_no"][:-2].isdigit(): d["po_no"] = d["po_no"][:-2]
        if not (d.get("item_code") or d.get("item_name") or d.get("specs") or d.get("hev_code")): continue
        if norm_key(d.get("item_code")) in ("total", "tongcong", "tong"): continue
        if not d.get("item_name"): d["item_name"] = d.get("item_code", "")
        # mã nội bộ: KHÔNG tự điền HEV CODE / tên nữa (user 25/10) – chỉ lấy từ cột Code của file, tối đa MISA_CODE_MAX ký tự
        d["item_code"] = d.get("item_code", "") if len(d.get("item_code", "")) <= MISA_CODE_MAX else ""   # luôn có khoá (bảng 'trùng' cần cột này)
        if not safe_str(d.get("image_path")).lower().startswith("http"): d["image_path"] = ""
        rate = d.get("exchange_rate") or to_float(default_rate)
        if rate and not d.get("exchange_rate") and d.get("buying_price_rmb"): d["exchange_rate"] = rate
        if not d.get("buying_price_vnd") and d.get("buying_price_rmb") and rate: d["buying_price_vnd"] = round(d["buying_price_rmb"] * rate, 0)
        q = d.get("qty") or 0
        if not d.get("po_total_price_vnd") and d.get("po_unit_price_vnd"): d["po_total_price_vnd"] = round(d["po_unit_price_vnd"] * (q or 1), 0)
        if not d.get("total_buying_price_rmb") and d.get("buying_price_rmb"): d["total_buying_price_rmb"] = round(d["buying_price_rmb"] * (q or 1), 2)
        if not d.get("total_buying_price_vnd") and d.get("buying_price_vnd"): d["total_buying_price_vnd"] = round(d["buying_price_vnd"] * (q or 1), 0)
        d["_row"] = i
        recs.append(d)
    return recs, {"format": fmt, "header_row": hi + 1, "map": m}

# Dòng kho có số PO / ngày PO = LỊCH SỬ giao dịch -> khóa các cột lịch sử (chỉ sửa No., Exchange, SKU, ảnh, ghi chú)
KHO_HISTORY_LOCK = {"po_date", "customer", "po_no", "supplier_name", "item_name", "specs", "hev_code", "qty", "imv_code",
                    "po_unit_price_vnd", "po_total_price_vnd", "buying_price_rmb", "nuoc"}

def is_kho_history(r):
    if safe_str(r.get("note")).startswith("Giá NCC mới"): return False
    return bool(safe_str(r.get("po_no")) or safe_str(r.get("po_date")))

def kho_sig(rec):
    """Khóa trùng: dòng PO (có PO/ngày/khách) = PO + khách + ngày + mã + SL + giá bán; dòng giá mua kiểu cũ = mã + tên + quy cách + N/U."""
    c = lambda v: re.sub(r"\s+", "", safe_str(v)).lower()
    if safe_str(rec.get("note")).startswith("Giá NCC mới"):
        return ("QUOTE_PRICE", c(rec.get("customer")), c(rec.get("item_code")), c(rec.get("item_name")), c(rec.get("specs")),
                to_float(rec.get("buying_price_vnd")), c(rec.get("supplier_name")), c(rec.get("po_no")), c(rec.get("po_date")))
    if c(rec.get("po_no")) or c(rec.get("po_date")) or c(rec.get("customer")):
        # + tên + quy cách: cùng PO, cùng HEV CODE / SL / giá nhưng khác Specs (Nozzle 2.0/4.5 vs 1.8/4.5) trước đây bị coi là trùng -> mất dòng (user 25/10)
        # KHÔNG xét Code nội bộ (gán sau khi import -> dòng import lại chưa có mã bị coi là mới -> 840 dòng trùng, user 25/10)
        return ("PO", c(rec.get("po_no")), c(rec.get("customer")), c(rec.get("po_date"))[:10], c(rec.get("hev_code")),
                c(rec.get("item_name")), c(rec.get("specs")), round(to_float(rec.get("qty")), 3), round(to_float(rec.get("po_unit_price_vnd"))))
    return (c(rec.get("item_code")), c(rec.get("item_name")), c(rec.get("specs")), c(rec.get("nuoc")))

# Bảng kho XEM GỌN (user 24/10): cùng 1 item bán cho cùng 1 khách nhiều lần -> chỉ hiện 3 mức giá: CAO NHẤT, THẤP THỨ 2, THẤP NHẤT;
# các lần cùng giá gộp 1 dòng (cộng tổng SL, lấy lần gần nhất). Chỉ là cách XEM – lịch sử gốc trong DB giữ nguyên, bật 'Xem toàn bộ' để thấy hết.
KHO_COMPACT_KEEP = 3

def code_import_plan(rows, data):
    """File Excel mã nội bộ -> ({id dòng kho: mã}, [lỗi]). Cột: Code (bắt buộc) + id, hoặc HEV CODE, hoặc Name + Specs.
    1 mã = 1 sản phẩm (cùng Name + Specs): mã gán cho MỌI dòng của sản phẩm đó; mã trùng sản phẩm khác / dài quá MISA_CODE_MAX -> bỏ, báo lỗi."""
    raw = pd.read_excel(io.BytesIO(data), dtype=str).fillna("")
    col = {norm_key(c).replace(" ", ""): c for c in raw.columns}
    pick = lambda *ks: next((col[k] for k in ks if k in col), None)
    c_code, c_id, c_hev = pick("code", "itemcode", "manoibo", "codenoibo", "mahang"), pick("id"), pick("hevcode")
    c_name, c_specs = pick("name", "itemname", "tenhang"), pick("specs", "spec", "quycach")
    if not c_code: return {}, ["File thiếu cột Code"]
    item = lambda r: (norm_key(r.get("item_name")), norm_key(r.get("specs")))
    by_id = {safe_str(r.get("id")): r for r in rows}
    by_hev, by_item = {}, {}
    for r in rows:
        if safe_str(r.get("hev_code")): by_hev.setdefault(norm_key(r["hev_code"]), []).append(r)
        by_item.setdefault(item(r), []).append(r)
    owner = {}                                   # mã -> sản phẩm đang giữ (mã cũ trong kho + mã trong file)
    for r in rows:
        if safe_str(r.get("item_code")): owner.setdefault(norm_key(r["item_code"]), item(r))
    plan, errs = {}, []
    for i, x in enumerate(raw.to_dict("records"), start=2):
        code = safe_str(x.get(c_code)).strip()
        if not code: continue
        if len(code) > MISA_CODE_MAX: errs.append(f"Dòng {i}: mã '{code}' dài quá {MISA_CODE_MAX} ký tự"); continue
        hit = ([by_id[safe_str(x[c_id])]] if c_id and safe_str(x.get(c_id)) in by_id else
               by_hev.get(norm_key(x.get(c_hev)), []) if c_hev and safe_str(x.get(c_hev)) else
               by_item.get((norm_key(x.get(c_name)), norm_key(x.get(c_specs))), []) if c_name else [])
        if not hit: errs.append(f"Dòng {i}: không tìm thấy item trong kho cho mã '{code}'"); continue
        its = {item(r) for r in hit}
        if len(its) > 1: errs.append(f"Dòng {i}: '{code}' khớp nhiều sản phẩm khác nhau – dùng cột id hoặc Name + Specs"); continue
        it = its.pop(); k = norm_key(code)
        if owner.get(k, it) != it: errs.append(f"Dòng {i}: mã '{code}' đã dùng cho sản phẩm khác – 1 mã chỉ cho 1 sản phẩm"); continue
        owner[k] = it
        for r in by_item[it]: plan[r.get("id")] = code
    return plan, errs

def kho_item_key(r):
    return (norm_key(r.get("item_code")), norm_key(r.get("item_name")), norm_key(r.get("specs")))

def kho_price(r):
    """Giá để so: giá bán PO (VND) nếu có, không thì giá mua VND (RMB × tỷ giá)."""
    p = to_float(r.get("po_unit_price_vnd"))
    if p > 0: return round(p)
    rmb, rate = to_float(r.get("buying_price_rmb")), to_float(r.get("exchange_rate"))
    return round(rmb * rate if rmb > 0 and rate > 0 else to_float(r.get("buying_price_vnd")))

KHO_SEARCH_SKIP = {"id", "created_at", "row_order", "po_date", "image_path", "image_source", "image_auto", "Select"}

KHO_DUP_SKIP = {"id", "created_at", "row_order", "no"}

def kho_dup_plan(rows):
    """Dòng kho trùng (cùng kho_sig) -> ({id giữ: payload điền ô trống từ dòng trùng}, [id bỏ]).
    Giữ dòng có Code nội bộ, rồi có ảnh, rồi dòng cũ nhất; ô trống / 0 của dòng giữ lấy từ dòng bị bỏ (ảnh, giá VND, SKU…)."""
    groups = {}
    for r in rows: groups.setdefault(kho_sig(r), []).append(r)
    upd, drop = {}, []
    empty = lambda v: v is None or safe_str(v) == "" or (isinstance(v, (int, float)) and not v)
    for g in groups.values():
        if len(g) < 2: continue
        g = sorted(g, key=lambda r: (not safe_str(r.get("item_code")), not safe_str(r.get("image_path")), to_float(r.get("id"))))
        keep, pay = g[0], {}
        for r in g[1:]:
            drop.append(r.get("id"))
            for k, v in r.items():
                if k not in KHO_DUP_SKIP and k not in pay and empty(keep.get(k)) and not empty(v): pay[k] = v
        if pay: upd[keep.get("id")] = pay
    return upd, drop

def kho_search_mask(df, q):
    """Tìm kho (user 25/10): bỏ dấu / ký tự đặc biệt, chỉ xét cột chữ (bỏ ngày, id, link ảnh, cột số -> '2.0' không khớp nhầm năm '2023').
    1) Có dòng chứa NGUYÊN cụm trong 1 ô ('Nozzle 2.0/4.5' == 'nozzle 2.0 / 4.5') -> chỉ hiện các dòng đó.
    2) Không có -> từng từ phải có trong dòng, khác cột / khác thứ tự đều được ('nozzle 3510')."""
    cols = [c for c in df.columns if c not in KHO_SEARCH_SKIP and c not in KHO_NUM]
    phrase, kws = norm_key(q), [k for k in map(norm_key, safe_str(q).split()) if k]
    if not phrase or df.empty or not cols: return pd.Series(True, index=df.index)
    cells = df[cols].fillna("").astype(str).map(norm_key)
    hit = cells.apply(lambda col: col.str.contains(phrase, regex=False)).any(axis=1)
    if hit.any(): return hit
    txt = cells.agg("|".join, axis=1)
    return txt.apply(lambda t: all(k in t for k in kws))

def db_insert_each(table, rows, chunk=100):
    """Insert theo lô; lô lỗi -> thử TỪNG dòng để 1 dòng hỏng không làm mất cả phần còn lại (trước: 2.900 dòng rồi dừng).
    Làm sạch ký tự NUL / số NaN-inf mà Postgres / JSON không nhận. Trả [(dòng, lỗi)]."""
    def clean(r):
        out = {}
        for k, v in r.items():
            if isinstance(v, str): v = v.replace("\x00", "")
            elif isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))): v = None
            out[k] = v
        return out
    rows, bad = [clean(r) for r in rows], []
    for k in range(0, len(rows), chunk):
        part = rows[k:k + chunk]
        try: db_insert(table, part)
        except Exception:
            for r in part:
                try: db_insert(table, [r])
                except Exception as e: bad.append((r, str(e)[:200]))
    return bad

def kho_compact(rows):
    """Trả (dòng hiển thị, số dòng gốc bị gộp/ẩn). Mỗi dòng hiển thị có _ids (các dòng gốc cùng giá), _n (số lần), _hidden (số mức giá ẩn).
    Thứ tự giữ như bảng gốc (theo dòng đầu tiên của mỗi nhóm)."""
    def when(r): return safe_str(r.get("po_date")) or safe_str(r.get("created_at"))
    groups = {}
    for pos, r in enumerate(rows):
        groups.setdefault(kho_item_key(r) + (norm_key(r.get("customer")),), []).append((pos, r))
    out = []
    for items in groups.values():
        by_price = {}
        for pos, r in items: by_price.setdefault(kho_price(r), []).append((pos, r))
        prices = sorted(by_price)
        keep = prices if len(prices) <= KHO_COMPACT_KEEP else sorted({prices[-1], prices[1], prices[0]})
        for p in keep:
            same = by_price[p]
            pos0 = min(x for x, _ in same)
            rep = dict(max((r for _, r in same), key=when))             # lần gần nhất đại diện
            if len(same) > 1:
                rep["qty"] = sum(to_float(r.get("qty")) for _, r in same)
                if to_float(rep.get("po_unit_price_vnd")) > 0: rep["po_total_price_vnd"] = round(to_float(rep["po_unit_price_vnd"]) * rep["qty"])
            if not safe_str(rep.get("image_path")).lower().startswith("http"):
                rep["image_path"] = next((r["image_path"] for _, r in items if safe_str(r.get("image_path")).lower().startswith("http")), rep.get("image_path"))
            rep["_ids"] = [r.get("id") for _, r in same]; rep["_n"] = len(same); rep["_hidden"] = len(prices) - len(keep)
            out.append((pos0, rep))
    out = [r for _, r in sorted(out, key=lambda x: x[0])]
    return out, len(rows) - len(out)

# Hàng mới trong báo giá KHÔNG khớp tuyệt đối nhưng GIỐNG hàng trong kho >= 95% (gõ sai 1 ký tự, thiếu dấu gạch, thêm chữ...)
# -> cảnh báo "có thể đã có trong kho", người bán kiểm tra rồi mới dùng giá kho. Giá NCC lưu quá lâu -> nhắc hỏi lại giá.
SIMILAR_KHO_MIN = 0.95
SIMILAR_KHO_STALE_DAYS = 90

def kho_row_date(r):
    """Ngày giá mua: ngày PO/ngày mua của dòng kho, không có thì ngày lưu vào CRM."""
    if safe_str(r.get("note")).startswith("Giá NCC mới"):
        stamp=re.search(r"\d{2}/\d{2}/\d{4}",safe_str(r.get("note")))
        return parse_date(r.get("created_at")) or (parse_date(stamp.group()) if stamp else None) or parse_date(r.get("po_date"))
    return parse_date(r.get("po_date")) or parse_date(r.get("created_at"))

def kho_buy_vnd(r):
    rmb, rate = to_float(r.get("buying_price_rmb")), to_float(r.get("exchange_rate"))
    return rmb * rate if rmb > 0 and rate > 0 else to_float(r.get("buying_price_vnd"))

def pick_latest_buy(cands):
    """Kho có nhiều giá mua cho cùng 1 hàng -> lấy giá MỚI NHẤT (user 24/10: vật tư tăng giá, NCC báo lại giá cao hơn -> giá cũ rẻ không còn đúng).
    Mới nhất = ngày PO / ngày mua, rồi ngày lưu, rồi dòng nhập sau. Dòng chưa có giá mua chỉ dùng khi không còn dòng nào có giá."""
    priced = [c for c in cands if kho_buy_vnd(c) > 0] or list(cands)
    return max(priced, key=lambda c: (kho_row_date(c) or datetime.min.date(), safe_str(c.get("created_at")), to_float(c.get("id"))))

def kho_sim_prep(rows):
    """Chuẩn hóa kho 1 lần cho so khớp gần đúng, xếp theo độ dài chuỗi (chỉ so với chuỗi dài gần bằng -> nhanh với kho vài nghìn dòng).
    code/full = [(độ dài, chuỗi, vị trí dòng)]: mã chính + HEV/IMV; mã+tên+specs."""
    code, full = [], []
    for i, r in enumerate(rows):
        for k in dict.fromkeys(k for k in (norm_key(r.get(f)) for f in ("item_code", "hev_code", "imv_code")) if len(k) >= 6): code.append((len(k), k, i))
        f = norm_key(r.get("item_code")) + norm_key(r.get("item_name")) + norm_key(r.get("specs"))
        if f: full.append((len(f), f, i))
    return {"rows": rows, "code": sorted(code), "full": sorted(full)}

def _one_edit(a, b):
    """a, b khác đúng 1 ký tự (thay / thêm / bớt)."""
    if a == b or abs(len(a) - len(b)) > 1: return False
    if len(a) > len(b): a, b = b, a
    i = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), len(a))
    return a[i + (len(a) == len(b)):] == b[i + 1:]

def similar_kho(prep, code, name, specs, min_ratio=SIMILAR_KHO_MIN, top=3):
    """Hàng trong kho giống hàng hỏi >= min_ratio (so mã với mã, và mã+tên+specs với nhau). Trả [{row, score, date}] giống nhất trước;
    cùng mã/tên/specs chỉ giữ 1 dòng (có giá mua, mới nhất). Mã ngắn (< 6 ký tự) không so riêng để tránh nhầm 'M3' với 'M4'."""
    import bisect, difflib
    if not prep: return []
    q_code, q_full = norm_key(code), norm_key(code) + norm_key(name) + norm_key(specs)
    scores = {}
    for is_code, q, lst in ((True, q_code if len(q_code) >= 6 else "", prep["code"]), (False, q_full, prep["full"])):
        if not q: continue
        sm = difflib.SequenceMatcher(autojunk=False); sm.set_seq2(q); nq = re.findall(r"\d+", q)
        lo, hi = len(q) * min_ratio / (2 - min_ratio), len(q) * (2 - min_ratio) / min_ratio     # ngoài khoảng độ dài này không thể giống >= min_ratio
        edit1 = is_code and len(q) >= 8      # mã >= 8 ký tự gõ sai đúng 1 chữ (khác số vẫn loại) -> vẫn hỏi lại dù < 95%
        if edit1: lo, hi = min(lo, len(q) - 1), max(hi, len(q) + 1)
        for _, a, i in lst[bisect.bisect_left(lst, (lo,)):bisect.bisect_right(lst, (hi, "￿"))]:
            na = re.findall(r"\d+", a)
            if len(na) == len(nq) and na != nq: continue      # cùng cấu trúc, khác SỐ = model khác (MR-J4-20A ≠ 40A, M3 ≠ M4, 6204 ≠ 6205)
            sm.set_seq1(a)
            if edit1 and na == nq and _one_edit(q, a):
                s = sm.ratio()
                if s > scores.get(i, 0): scores[i] = s
            elif sm.real_quick_ratio() >= min_ratio and sm.quick_ratio() >= min_ratio:
                s = sm.ratio()
                if s >= min_ratio and s > scores.get(i, 0): scores[i] = s

    best = {}
    for i, s in scores.items():
        r = prep["rows"][i]
        k = (norm_key(r.get("item_code")), norm_key(r.get("item_name")), norm_key(r.get("specs")))
        priced = to_float(r.get("buying_price_rmb")) > 0 or to_float(r.get("buying_price_vnd")) > 0
        cand = {"row": r, "score": round(s, 3), "date": kho_row_date(r), "_rank": (s, priced, kho_row_date(r) or datetime.min.date())}
        if k not in best or cand["_rank"] > best[k]["_rank"]: best[k] = cand
    res = sorted(best.values(), key=lambda c: c["_rank"], reverse=True)[:top]
    for c in res: c.pop("_rank")
    return res

# ============================== PHÁP NHÂN: FORM BÁO GIÁ RIÊNG (user 24/10) ==============================
# Người làm báo giá CHỌN pháp nhân ngay từ đầu (không cố định theo khách). Form Excel của từng PN lưu ở Master data › Template
# với tên QUOTE-<PN>; con dấu (ảnh PNG) tên SEAL-<PN>. Điền form THEO NHÃN Ô ("Quote No.", "Date"...) và THEO TÊN CỘT bảng hàng –
# không theo vị trí ô -> thêm/bớt/đổi chỗ cột (vd thêm cột Remark) trong file mẫu là app tự nhận, không cần sửa code.
ENTITIES = ["APL", "CSG", "OLP", "NEXGA"]
ENTITY_SHEET = {"NEXGA": ["indirect", "indrect"]}          # NEXGA: dùng sheet INDIRECT cho mọi khách (user 24/10)
UNIT_OPTS = ["EA", "PCS", "SET", "PACK", "BOX", "ROLL", "PAIR", "LOT", "M", "KG", "L", "SHEET", "CARTON", "UNIT"]
UNIT_COL = "ĐVT"

def entity_quote_no(entity, typed, today=None):
    """Số BG = <PN>-<tên người dùng đặt>-<yyyymmdd> (bản sửa đổi: app tự thêm -R1, -R2 khi lưu lại). Đã đúng dạng -> giữ nguyên."""
    import datetime as _dt
    t = re.sub(r"\s+", " ", safe_str(typed)).strip(" -")
    if not entity or not t: return t
    if t.upper().startswith(entity.upper() + "-"): return t
    m = re.match(rf"^(?:{'|'.join(ENTITIES)})-(.+-\d{{8}}(?:-R\d+)?)$", t, re.I)
    if m: return f"{entity}-{m.group(1)}"                          # đổi pháp nhân -> chỉ thay tiền tố
    return f"{entity}-{t}-{(today or _dt.date.today()):%Y%m%d}"

QF_COLS = {          # cột bảng hàng trong form báo giá (đã chuẩn hóa tên, cả bản bỏ phần trong ngoặc)
    "no": ["no", "stt", "item", "itemno", "so"],
    "code": ["itemcode", "code", "mahang"],
    "name": ["itemname", "name", "tenhang", "itemdescriptiondetailedspecifications", "description", "namedescription", "tenhanghoa"],
    "specs": ["specs", "specspartnumber", "partnumber", "quycach", "specification"],
    "qty": ["qty", "quantity", "soluong", "sl", "estqty"],
    "unit": ["unit", "uom", "donvi", "dvt", "donvitinh"],
    "price": ["unitprice", "dongia", "price"],
    "amount": ["amount", "thanhtien", "totalprice", "total"],
    "note": ["note", "remark", "remarks", "ghichu"],
    "image": ["hinhanh", "image", "picture", "photo", "anh"],
    "currency": ["currency", "tiente"], "vat": ["vat", "thuevat"], "leadtime": ["leadtime", "thoigiangiao"],
    "category": ["category", "loaihang"], "origin": ["countryoforigin", "xuatxu", "origin"],
}
QF_LABELS = {        # nhãn ô thông tin (khớp TRỌN nhãn, bỏ dấu ':'); inline = nhãn và giá trị chung 1 ô "Quotation No.: 123"
    "quote_no": (["quoteno", "quotationno", "baogiaso", "sobaogia", "quotenumber"], True),
    "date": (["date", "quotedate", "quotationdate", "ngaybaogia"], True),
    "valid_date": (["validdate", "ngayhethan", "hieulucden"], True),
    "customer": (["companyname", "kinhgui", "tenkhachhang", "customer", "khachhang"], False),
    "address": (["address", "diachi"], False),
    "contact": (["contactperson", "nguoinhan", "nguoilienhe", "attn"], False),
    "phone": (["phone", "tel", "dienthoai"], False),
    "leadtime": (["leadtime", "leadtimedays", "thoihangiaohang"], True),
    "prepared_by": (["preparedby", "nguoilap"], True),
}
WARRANTY_OPTS = ["N/A", "3 tháng", "6 tháng", "12 tháng", "24 tháng"]
WARRANTY_DEFAULT = "12 tháng"

def put_warranty(ws, warranty, skip=(0, -1)):
    """Ghi bảo hành vào file báo giá: có ô 'Warranty: …' / 'Bảo hành: …' (hoặc nhãn riêng 1 ô) -> thay giá trị; không có -> thêm 1 dòng cuối."""
    m = re.match(r"\d+", safe_str(warranty))
    na = safe_str(warranty).strip().upper() == "N/A"
    if not m and not na: return
    n = int(m.group()) if m else 0
    for row in ws.iter_rows():
        for cell in row:
            if not isinstance(cell.value, str) or skip[0] <= cell.row <= skip[1]: continue      # bỏ vùng dòng hàng (hạng mục 'Bảo hành máy…')
            mt = re.match(r"^\s*(warranty(?:\s*period)?|bảo\s*hành|bao\s*hanh|thời\s*gian\s*bảo\s*hành)\s*[:：]?\s*(.*)$", cell.value, re.I | re.S)
            if not mt: continue
            vi = not mt.group(1).lower().startswith("warranty")
            val = "N/A" if na else (f"{n} tháng" if vi else f"{n} months")
            if ":" in cell.value or "：" in cell.value or mt.group(2).strip(): cell.value = f"{mt.group(1).strip()}: {val}"
            else:
                try: ws.cell(cell.row, cell.column + 1).value = val
                except Exception: cell.value = f"{mt.group(1).strip()}: {val}"
            return
    ws.cell(ws.max_row + 2, 1).value = "Bảo hành / Warranty: N/A" if na else f"Bảo hành / Warranty: {n} tháng ({n} months)"

QF_TEXT_FIX = [(re.compile(r"VAT\s+is\s+not\s+excluded", re.I), "VAT excluded")]
SEAL_LABELS = ["authorizedsignaturecompanyseal", "authorizedsignature", "signedby", "giamdoc", "director", "daidiencongty"]

def _qf_norms(v):
    s = safe_str(v)
    return {norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""}

PO_NCC_NOTE = ("MUST write this PO No. on invoice, packing list, cartons and DHL Shipper's Reference / "
               "请务必在发票、装箱单、外箱及DHL运单参考号上注明此PO号")
PO_NCC_RELABEL = {"quotation": "PURCHASE ORDER", "baogia": "PURCHASE ORDER", "quoteno": "PO No.", "quotationno": "PO No.",
                  "quoteto": "VENDOR", "quotedetails": "ORDER DETAILS", "validfor": "Ship to", "thankyouforyourbusiness": PO_NCC_NOTE}

def template_bytes(name):
    """File mẫu (Master data › Template) theo tên, vd 'QUOTE-APL' -> bytes; chưa có / lỗi Drive -> None."""
    fid = next((safe_str(r.get("file_id")) for r in reversed(fetch_all_rows("crm_templates"))
                if safe_str(r.get("template_name")).strip().upper() == name.upper() and safe_str(r.get("file_id"))), "")
    try: fh = download_from_drive(fid) if fid else None
    except Exception: fh = None
    return fh.getvalue() if fh else None

def put_document_number(ws, number, kind="quote", header_row=None):
    """Overwrite every recognized document-number field, including inline/merged labels."""
    from openpyxl.cell.cell import MergedCell
    number = safe_str(number).strip()
    if not number: raise ValueError("Nhập số báo giá / PO trước khi xuất file.")
    keys = {"quoteno", "quotationno", "quotenumber", "quotationnumber", "sobaogia", "baogiaso"}
    if kind == "po": keys |= {"pono", "ponumber", "purchaseorderno", "purchaseordernumber", "sopo"}
    found = 0
    for row in list(ws.iter_rows(max_row=(header_row - 1) if header_row else ws.max_row)):
        for cell in row:
            if isinstance(cell, MergedCell) or not isinstance(cell.value, str): continue
            txt = cell.value.strip(); mt = re.match(r"^(.*?)\s*[:：]\s*(.*)$", txt, re.S)
            if norm_key(mt.group(1) if mt else txt) not in keys: continue
            if mt and mt.group(2).strip(): cell.value = f"{mt.group(1).strip()}: {number}"
            else:
                end = next((mr.max_col for mr in ws.merged_cells.ranges if cell.coordinate in mr), cell.column)
                ws.cell(cell.row, end + 1).value = number
            found += 1
    if not found:
        row = ws.max_row + 2
        ws.cell(row, 1).value = "PO No." if kind == "po" else "Quote No."
        ws.cell(row, 2).value = number
    return found

def fill_supplier_po(data, entity, po_no, supplier, lines, currency="CNY", ship_to="", leadtime=""):
    """PO đặt NCC theo FORM BÁO GIÁ của pháp nhân (user 26/10: lấy form QUOTE APL): điền như báo giá (NCC ở chỗ khách),
    rồi đổi nhãn QUOTATION -> PURCHASE ORDER, Quote No -> PO No, QUOTE TO -> VENDOR, Valid for -> Ship to (kho mình), tiền tệ của NCC,
    câu cảm ơn -> yêu cầu ghi số PO (Anh/Trung). Trả bytes .xlsx."""
    from openpyxl.cell.cell import MergedCell
    info = {"quote_no": po_no, "valid_days": 0, "leadtime": leadtime, "customer": supplier}
    wb = load_workbook(io.BytesIO(fill_entity_quote(data, entity, info, lines)))
    ws = wb.active
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c, MergedCell) or not isinstance(c.value, str): continue
            k = norm_key(c.value)
            if k in PO_NCC_RELABEL:
                c.value = PO_NCC_RELABEL[k]
                if k == "validfor": ws.cell(c.row, c.column + 1).value = ship_to or "Our warehouse (address above)"
            elif re.match(r"^\s*(?:Quote|Quotation)\s*(?:No\.?|Number)\s*[:：]", c.value, re.I):
                c.value = f"PO No.: {po_no}"
            elif k == "currency": ws.cell(c.row, c.column + 1).value = currency
            elif re.fullmatch(r"total\s*\((vnd|usd|cny|rmb)\)", c.value.strip(), re.I): c.value = f"TOTAL ({currency})"
    put_document_number(ws, po_no, "po")
    out = io.BytesIO(); wb.save(out); return out.getvalue()

def quote_autofit_sheet(ws, first_row, last_row, last_col):
    """Measure wrapped table content, including merged-cell widths, for Excel/PDF."""
    from copy import copy
    from openpyxl.utils import get_column_letter
    from PIL import ImageFont
    fonts = {}
    def font_for(size, bold=False):
        key = (size, bold)
        if key not in fonts:
            for name in (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]):
                try: fonts[key] = ImageFont.truetype(name, max(10, int(size * 96 / 72))); break
                except OSError: pass
            if key not in fonts: fonts[key] = ImageFont.load_default()
        return fonts[key]
    merged = {}
    for region in ws.merged_cells.ranges:
        if region.max_row < first_row or region.min_row > last_row: continue
        for r in range(region.min_row, region.max_row + 1):
            for c in range(region.min_col, region.max_col + 1): merged[(r, c)] = region
    for c in range(1, last_col + 1):
        header = safe_str(ws.cell(first_row, c).value)
        dim = ws.column_dimensions[get_column_letter(c)]
        if (first_row, c) not in merged:
            dim.width = max(dim.width or 8.43, min(42, len(header) + 3))
    for r in range(first_row, last_row + 1):
        needed = ws.row_dimensions[r].height or 18
        for c in range(1, last_col + 1):
            cell = ws.cell(r, c)
            region = merged.get((r, c))
            if region and (region.min_row != r or region.min_col != c): continue
            text = safe_str(cell.value)
            if not text or text.startswith("="): continue
            size = float(cell.font.sz or 11)
            font = font_for(size, bool(cell.font.b))
            end_col = region.max_col if region else c
            px = sum((ws.column_dimensions[get_column_letter(k)].width or 8.43) * 7 + 5 for k in range(c, end_col + 1)) - 12
            count = 0
            for paragraph in text.split('\n'):
                line = ""
                for word in re.findall(r"\S+\s*", paragraph):
                    candidate = line + word
                    width = font.getlength(candidate) if hasattr(font, "getlength") else font.getbbox(candidate)[2]
                    if line and width > max(20, px): count += 1; line = word
                    else: line = candidate
                    while line and (font.getlength(line) if hasattr(font, "getlength") else font.getbbox(line)[2]) > max(20, px):
                        cut = len(line) - 1
                        while cut > 1 and (font.getlength(line[:cut]) if hasattr(font, "getlength") else font.getbbox(line[:cut])[2]) > max(20, px): cut -= 1
                        count += 1; line = line[cut:]
                count += 1
            align = copy(cell.alignment); align.wrap_text = True; align.vertical = "top"; cell.alignment = align
            row_span = region.max_row - region.min_row + 1 if region else 1
            needed = max(needed, (count * size * 1.4 + 8) / row_span)
        ws.row_dimensions[r].height = needed

def fill_entity_quote(data, entity, info, lines, add_images=False, seal=None):
    """Điền file mẫu báo giá của pháp nhân. data = bytes .xlsx mẫu. info: quote_no, date (date), valid_days, customer {short, name, name_vn,
    address, address2, contact, phone, is_epe}, leadtime, prepared_by, known_shorts. lines: [{name, code, specs, qty, unit, price, leadtime,
    note, category, image (bytes|None)}]. Trả bytes .xlsx. Không tìm thấy dòng tiêu đề bảng hàng -> ValueError (nói rõ cần cột gì)."""
    import datetime as _dt
    from copy import copy as _copy
    from openpyxl.cell.cell import MergedCell
    from openpyxl.utils import get_column_letter as L
    wb = load_workbook(io.BytesIO(data))
    want = ENTITY_SHEET.get(entity)
    ws = next((s for s in wb.worksheets if want and any(w in norm_key(s.title) for w in want)), wb.worksheets[0])
    for s in list(wb.worksheets):                                   # chỉ giữ sheet báo giá (bỏ sheet DIRECT, hướng dẫn RFQ, sheet trống)
        if s is not ws: wb.remove(s)
    wb.active = 0
    try: wb._external_links = []                                    # bỏ liên kết tới file khác ([1]QuotationV!A17...) -> không báo lỗi link
    except Exception: pass

    def topleft(r, c):
        for mr in ws.merged_cells.ranges:
            if mr.min_row <= r <= mr.max_row and mr.min_col <= c <= mr.max_col: return mr.min_row, mr.min_col, mr.max_col
        return r, c, c
    def put(r, c, v):
        r0, c0, _ = topleft(r, c); ws.cell(r0, c0).value = v

    # 1) Dòng tiêu đề bảng hàng: dòng có >= 3 tên cột nhận ra
    hdr, cols = None, {}
    for r in range(1, min(ws.max_row, 60) + 1):
        m, used = {}, set()
        for f, keys in QF_COLS.items():
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if c in used or isinstance(v, (int, float)) or not safe_str(v) or safe_str(v).startswith("="): continue
                ns = _qf_norms(v) | ({"no"} if safe_str(v).strip() == "#" else set())
                if any(k in ns for k in keys): m[f] = c; used.add(c); break
        if len(m) >= 3 and ("name" in m or "code" in m or "specs" in m) and ("qty" in m or "price" in m): hdr, cols = r, m; break
    if hdr is None:
        raise ValueError("File mẫu báo giá không có dòng tiêu đề bảng hàng (cần các cột như: No, Item name / Tên hàng, Q'ty / SL, Unit price / Đơn giá, Amount)")
    last_col = max(max(cols.values()), max((topleft(hdr, c)[2] for c in cols.values()), default=1))
    start = hdr + 1
    if start <= ws.max_row and any(norm_key(ws.cell(start, c).value) in ("moq2", "moq") for c in range(1, last_col + 1)): start += 1
    # 2) Dòng TOTAL đầu tiên dưới bảng
    total_r = None
    for r in range(start, ws.max_row + 1):
        if any(norm_key(ws.cell(r, c).value).startswith(("total", "subtotal", "tongcong", "grandtotal", "tongtien"))
               for c in range(1, last_col + 1) if not safe_str(ws.cell(r, c).value).startswith("=")):
            total_r = r; break
    if total_r is None: total_r = start + max(len(lines), 1); ws.insert_rows(total_r, 0)
    n, slots = len(lines), total_r - start
    same = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row == mr.max_row == start]
    if n > slots:                                                   # thêm dòng hàng
        extra = n - slots
        below = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row >= total_r]
        hs = {rr: ws.row_dimensions[rr].height for rr in range(total_r, ws.max_row + 1)}
        for mr in below: ws.unmerge_cells(str(mr))
        ws.insert_rows(total_r, extra)
        for mr in below: mr.shift(row_shift=extra); ws.merge_cells(str(mr))
        for img in ws._images:                                      # ảnh dưới bảng (con dấu + chữ ký có sẵn trong form) dời xuống theo
            anc = img.anchor
            if isinstance(anc, str): continue
            if getattr(anc, "_from", None) is not None and anc._from.row >= total_r - 1:
                anc._from.row += extra
                if getattr(anc, "to", None) is not None: anc.to.row += extra
        for rr, h in sorted(hs.items(), reverse=True): ws.row_dimensions[rr + extra].height = h   # chiều cao dòng phía dưới dời theo
        total_r += extra
    elif n >= 1 and slots > n:                                      # ít hàng hơn số dòng mẫu -> xóa dòng trống thừa, phần dưới dời lên
        fewer, d0 = slots - n, start + n
        touched = [m for m in list(ws.merged_cells.ranges) if m.max_row >= d0]
        hs = {rr: ws.row_dimensions[rr].height for rr in range(total_r, ws.max_row + 1)}   # chiều cao các dòng phía dưới (kể cả mặc định)
        for mr in touched: ws.unmerge_cells(str(mr))
        ws.delete_rows(d0, fewer)
        for mr in touched:                                          # ô gộp phía dưới (dòng tổng, điều khoản) dời lên; ô gộp của dòng bị xóa bỏ đi
            if mr.min_row >= d0 + fewer: mr.shift(row_shift=-fewer); ws.merge_cells(str(mr))
        for img in ws._images:
            anc = img.anchor
            if isinstance(anc, str) or getattr(anc, "_from", None) is None: continue
            if anc._from.row >= total_r - 1:
                anc._from.row -= fewer
                if getattr(anc, "to", None) is not None: anc.to.row -= fewer
        for rr, h in sorted(hs.items()): ws.row_dimensions[rr - fewer].height = h
        total_r -= fewer
    end = start + max(n, 1) - 1
    for rr in range(start + 1, total_r):                            # mọi dòng hàng: định dạng + ô gộp + chiều cao như dòng hàng đầu
        for cc in range(1, last_col + 1):
            src, dst = ws.cell(start, cc), ws.cell(rr, cc)
            if src.has_style and not isinstance(dst, MergedCell): dst._style = _copy(src._style)
        ws.row_dimensions[rr].height = ws.row_dimensions[start].height
        for mr in same:
            if not any(m.min_row == rr and m.min_col == mr.min_col for m in ws.merged_cells.ranges):
                ws.merge_cells(start_row=rr, start_column=mr.min_col, end_row=rr, end_column=mr.max_col)
    # 3) Xóa dữ liệu mẫu trong vùng hàng + cột ngoài bảng (cột tính nội bộ J/K...) + ô rác ở xa bên phải
    for r in range(start, total_r):
        for c in range(1, ws.max_column + 1):
            if not isinstance(ws.cell(r, c), MergedCell): ws.cell(r, c).value = None
    for r in range(1, ws.max_row + 1):
        for c in range(last_col + 1, ws.max_column + 1):
            cell = ws.cell(r, c)
            if isinstance(cell, MergedCell) or cell.value is None: continue
            if r >= hdr or c > last_col + 3: cell.value = None
    for row in ws.iter_rows():
        for cell in row:
            v = cell.value
            if isinstance(v, str) and v.startswith("=") and "[" in v and not isinstance(cell, MergedCell): cell.value = None   # công thức link file khác
            elif isinstance(v, str):
                for rx, rep in QF_TEXT_FIX: v = rx.sub(rep, v)
                cell.value = v
    # 4) Ghi dòng hàng (thiếu cột Mã / Specs -> gộp sang cột có sẵn, không mất thông tin)
    C = {f: L(c) for f, c in cols.items()}
    cust = info.get("customer") or {}
    for i, ln in enumerate(lines):
        r = start + i
        name, code, specs = safe_str(ln.get("name")), safe_str(ln.get("code")), safe_str(ln.get("specs"))
        def join(*xs):
            out = []
            for x in xs:
                if x and not any(norm_key(x) in norm_key(o) for o in out): out.append(x)
            return " / ".join(out)
        if "code" not in cols:
            if "specs" in cols: specs = join(code, specs)
            else: name = join(name, code, specs)
        if "specs" not in cols and "code" in cols and specs: name = join(name, specs)
        vals = {"no": i + 1, "name": name, "code": code, "specs": specs, "qty": to_float(ln.get("qty")) or 1.0,
                "unit": safe_str(ln.get("unit")) or "EA", "price": to_float(ln.get("price")), "note": safe_str(ln.get("note")),
                "currency": "VND", "category": safe_str(ln.get("category")),
                "leadtime": (leadtime_days(ln.get("leadtime")) or safe_str(ln.get("leadtime"))) if safe_str(ln.get("leadtime")) else None,
                "vat": 0 if safe_str(cust.get("is_epe")).upper() == "Y" else None}
        for f, v in vals.items():
            if f in cols and v not in (None, ""): put(r, cols[f], v)
        if "amount" in cols and "qty" in cols and "price" in cols: put(r, cols["amount"], f"={C['qty']}{r}*{C['price']}{r}")
        elif "amount" in cols: put(r, cols["amount"], vals["qty"] * vals["price"])
    # 5) Dòng tổng: Subtotal = SUM; VAT x% = Subtotal * x%; Other giữ; Total = Subtotal + VAT + Other (công thức – sửa trong Excel tự tính)
    if "amount" in cols:
        a = C["amount"]; sub_cell, vat_cells, other_cells = None, [], []
        for r in range(total_r, min(total_r + 8, ws.max_row) + 1):
            raw = " ".join(safe_str(ws.cell(r, c).value) for c in range(1, last_col + 1)
                           if c != cols["amount"] and not safe_str(ws.cell(r, c).value).startswith("="))
            lab = norm_key(raw)
            tr0, tc0, _ = topleft(r, cols["amount"])
            if not lab or tc0 != cols["amount"] or tr0 != r: continue   # ô gộp cả dòng (đoạn ghi chú dài có chữ VAT...) -> không phải dòng tổng
            tgt = ws.cell(r, cols["amount"])
            is_tot = lab.startswith(("total", "subtotal", "tongcong", "grandtotal", "tongtien", "tongcuoi"))
            if sub_cell is None and is_tot:                         # dòng tổng đầu tiên = cộng tiền hàng (kể cả 'GRAND TOTAL (EXCL. VAT)')
                tgt.value = f"=SUM({a}{start}:{a}{end})"; sub_cell = tgt.coordinate
            elif "vat" in lab:
                pm = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
                if pm and sub_cell: tgt.value = f"={sub_cell}*{float(pm.group(1).replace(',', '.')) / 100:g}"; vat_cells.append(tgt.coordinate)
                elif isinstance(tgt.value, (int, float)) or safe_str(tgt.value).startswith("="): tgt.value = 0; vat_cells.append(tgt.coordinate)
            elif "other" in lab or "khac" in lab:
                if not isinstance(tgt.value, (int, float)): tgt.value = None
                other_cells.append(tgt.coordinate)
            elif is_tot and sub_cell:
                tgt.value = "=" + "+".join([sub_cell] + vat_cells + other_cells)
    # 6) Ô thông tin theo nhãn
    today = info.get("date") or _dt.date.today()
    vi = any(norm_key(c.value) in ("kinhgui", "diachi", "nguoinhan") for row in ws.iter_rows(max_row=hdr) for c in row if isinstance(c.value, str))
    vals = {"quote_no": safe_str(info.get("quote_no")), "date": today, "valid_date": today + _dt.timedelta(days=int(info.get("valid_days") or 30)),
            "customer": (cust.get("name_vn") if vi else cust.get("name")) or cust.get("name") or cust.get("short", ""),
            "address": cust.get("address", ""), "contact": cust.get("contact", ""), "phone": cust.get("phone", ""),
            "leadtime": safe_str(info.get("leadtime")), "prepared_by": safe_str(info.get("prepared_by"))}
    label_cells = [c for row in ws.iter_rows(max_row=hdr - 1) for c in row if not isinstance(c, MergedCell) and isinstance(c.value, str)]
    for f, (keys, inline) in QF_LABELS.items():
        v = vals.get(f)
        if v in (None, "") and f != "customer": continue
        hit = None
        for k in keys:                                              # theo THỨ TỰ ưu tiên nhãn ('Company Name' trước 'CUSTOMER')
            for cell in label_cells:
                if not isinstance(cell.value, str): continue                # ô vừa được ghi giá trị (ngày...) không còn là nhãn
                txt = cell.value.strip(); mt = re.match(r"^(.*?)\s*[:：]\s*(.*)$", txt, re.S)
                if norm_key(txt) == k: hit = (cell, None); break
                if inline and mt and norm_key(mt.group(1)) == k: hit = (cell, mt); break
            if hit: break
        if not hit: continue
        cell, mt = hit
        if mt is not None:                                          # 'Quotation No.: 123' -> thay phần sau dấu ':'
            cell.value = f"{mt.group(1).strip()}: {v.strftime('%d/%m/%Y') if isinstance(v, _dt.date) else v}"; continue
        r0, c0, c1 = topleft(cell.row, cell.column)                 # nhãn riêng 1 ô -> giá trị ở ô bên phải (sau vùng gộp của nhãn)
        vr, vcol, _ = topleft(r0, c1 + 1)
        vc = ws.cell(vr, vcol); vc.value = v
        if isinstance(v, _dt.date): vc.number_format = "dd/mm/yyyy"
        if f == "address":                                          # dòng địa chỉ thứ 2 ngay dưới (bản tiếng Việt / dòng tiếp)
            nr, ncol, _ = topleft(r0 + 1, vc.column)
            if (nr, ncol) != (vr, vcol) and r0 + 1 < hdr and safe_str(ws.cell(nr, ncol).value) and not safe_str(ws.cell(r0 + 1, c0).value):
                ws.cell(nr, ncol).value = cust.get("address2") or None
    # 'QUOTE TO' (form APL): tên khách / Attn / địa chỉ ở 3 dòng ngay dưới
    for row in ws.iter_rows(max_row=hdr - 1):
        for cell in row:
            if isinstance(cell.value, str) and norm_key(cell.value) in ("quoteto", "billto", "kinhguiden"):
                r, c = cell.row, cell.column
                put(r + 1, c, cust.get("name") or cust.get("short", ""))
                put(r + 2, c, f"Attn: {cust.get('contact')}" if cust.get("contact") else None)
                put(r + 3, c, cust.get("address") or None)
    # Tên viết tắt khách cũ trên form (vd 'DRT', 'DSGLOBAL' góc phải) -> khách hiện tại
    shorts = {safe_str(s).upper() for s in (info.get("known_shorts") or []) if safe_str(s)}
    for row in ws.iter_rows(max_row=hdr - 1):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.strip().upper() in shorts and not isinstance(cell, MergedCell):
                cell.value = cust.get("short", "")
    for row in ws.iter_rows():                                      # =TODAY() -> ngày báo giá cố định
        for cell in row:
            if isinstance(cell.value, str) and cell.value.strip().upper() == "=TODAY()":
                cell.value = today; cell.number_format = "dd/mm/yyyy"
    if info.get("warranty"): put_warranty(ws, info["warranty"], skip=(hdr, total_r - 1))
    # 7) Ảnh sản phẩm (tùy chọn): cột Hình ảnh của form; form không có cột ảnh -> thêm cột 'Image' bên phải bảng
    if add_images and any(ln.get("image") for ln in lines):
        from openpyxl.drawing.image import Image as XLImage
        from PIL import Image as _PIL
        ic = cols.get("image")
        if not ic:
            ic = last_col + 1; h = ws.cell(hdr, ic); h.value = "Image"; h._style = _copy(ws.cell(hdr, last_col)._style)
            ws.column_dimensions[L(ic)].width = 16
        for i, ln in enumerate(lines):
            if not ln.get("image"): continue
            try:
                im = _PIL.open(io.BytesIO(ln["image"])).convert("RGB"); im.thumbnail((110, 80))
                b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
                xi = XLImage(b); xi.anchor = f"{L(topleft(start + i, ic)[1])}{start + i}"; ws.add_image(xi)
                ws.row_dimensions[start + i].height = max(ws.row_dimensions[start + i].height or 15, 64)
            except Exception: pass
    # 8) Con dấu công ty dưới form (ô 'Authorized signature' / 'Signed by' / 'Giám đốc')
    if seal:
        from openpyxl.drawing.image import Image as XLImage
        from PIL import Image as _PIL
        try:
            im = _PIL.open(io.BytesIO(seal)); im.thumbnail((170, 170)); b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
            pos = None
            for row in ws.iter_rows(min_row=total_r):
                for cell in row:
                    lab = norm_key(cell.value) if isinstance(cell.value, str) else ""
                    if lab in SEAL_LABELS or lab.startswith("authorizedsignature"):
                        pos = (max(total_r + 1, cell.row - 7), cell.column) if "signature" in lab else (cell.row + 1, cell.column); break
                if pos: break
            if not pos: pos = (ws.max_row + 2, cols.get("price", last_col))
            xi = XLImage(b); xi.anchor = f"{L(pos[1])}{pos[0]}"; ws.add_image(xi)
        except Exception: pass
    # Vùng in: từ A1 tới hết bảng + phần điều khoản (form cũ đặt vùng in cố định -> thêm dòng là mất dòng TOTAL khi in)
    img_rows = [getattr(getattr(i.anchor, "to", None) or getattr(i.anchor, "_from", None), "row", 0) + 6 for i in ws._images if not isinstance(i.anchor, str)]
    pcol = max(last_col, ws.max_column if ws.max_column <= last_col + 1 else last_col)
    ws.print_area = f"A1:{L(pcol)}{max([ws.max_row] + img_rows)}"
    # Form quá rộng (in ngang vẫn phải thu nhỏ chữ < 85%) -> thu cột bảng hàng rộng thừa về vừa nội dung, chữ in to hơn
    widths = {c: (ws.column_dimensions[L(c)].width or 8.43) for c in range(1, pcol + 1)}
    if print_scale(sum(widths.values()), "landscape") < PRINT_MIN_SCALE:
        merged_multi = {(r, c) for mr in ws.merged_cells.ranges if mr.max_col > mr.min_col
                        for r in range(mr.min_row, mr.max_row + 1) for c in range(mr.min_col, mr.max_col + 1)}
        for c in range(1, pcol + 1):
            need = 4
            for r in range(hdr, min(total_r + 2, ws.max_row) + 1):
                if (r, c) in merged_multi: continue
                v = ws.cell(r, c).value
                if v is None or (isinstance(v, str) and v.startswith("=")):
                    v = 10 ** 9 if c == cols.get("amount") and r >= start else None   # cột tiền: chừa chỗ cho tổng
                if v is None: continue
                s = f"VND {v:,.0f}" if isinstance(v, (int, float)) else str(v)
                need = max(need, max(len(x) for x in s.split("\n")) * (0.9 if r == hdr else 1.0))
            for r in range(1, hdr):                                 # nhãn phần đầu ('Customer:') mà ô bên phải có chữ -> không được cắt
                v = ws.cell(r, c).value
                if isinstance(v, str) and (r, c) not in merged_multi and ws.cell(r, c + 1).value not in (None, ""):
                    need = max(need, len(v.strip()) + 1)
            ws.column_dimensions[L(c)].width = round(max(6, min(widths[c], need + 3)), 1)
    quote_autofit_sheet(ws, hdr, total_r - 1, pcol)
    put_document_number(ws, info.get("quote_no"), header_row=hdr)
    excel_print_setup(ws, header_row=hdr, last_col=pcol)
    out = io.BytesIO(); wb.save(out); return out.getvalue()

# In / PDF chuẩn (user 24/10: PDF chữ phải to rõ, vừa trang, đẹp): A4, vừa 1 trang NGANG (không bao giờ ép cả trang dọc
# vào 1 tờ -> chữ lí nhí), form rộng tự in ngang, lề gọn, căn giữa, dòng tiêu đề bảng lặp lại ở mỗi trang.
PRINT_MIN_SCALE = 0.85         # in DỌC chỉ khi chữ còn >= 85% cỡ gốc; nhỏ hơn -> in NGANG cho chữ to
_CHAR_IN = 0.0729               # 1 đơn vị độ rộng cột Excel ≈ 0.073 inch

def print_scale(width_chars, orientation):
    usable = (8.27 if orientation == "portrait" else 11.69) - 0.8   # A4 trừ lề 0.4" mỗi bên
    return min(1.0, usable / max(width_chars * _CHAR_IN, 0.01))

def excel_print_setup(ws, header_row=None, last_col=None):
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.properties import PageSetupProperties
    lc = last_col or ws.max_column
    width = sum((ws.column_dimensions[L(c)].width or 8.43) for c in range(1, lc + 1) if not ws.column_dimensions[L(c)].hidden)
    ps = ws.page_setup
    ps.paperSize = ws.PAPERSIZE_A4
    ps.orientation = "portrait" if print_scale(width, "portrait") >= PRINT_MIN_SCALE else "landscape"
    ps.fitToWidth, ps.fitToHeight = 1, 0                             # vừa ngang 1 trang, dài thì sang trang (không thu nhỏ cả trang)
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top, ws.page_margins.bottom = 0.5, 0.5
    ws.page_margins.header = ws.page_margins.footer = 0.25
    ws.print_options.horizontalCentered = True
    if header_row: ws.print_title_rows = f"{header_row}:{header_row}"
    return ps.orientation

def find_soffice():
    """LibreOffice để đổi Excel -> PDF: Windows (cài sẵn) hoặc Linux/Streamlit Cloud (packages.txt: libreoffice-calc-nogui)."""
    import shutil, os as _os
    for c in [shutil.which("soffice"), shutil.which("libreoffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        if c and _os.path.exists(c): return c
    return None

def xlsx_to_pdf(data, timeout=90):
    """bytes .xlsx -> bytes .pdf (giữ đúng form, khổ giấy, vùng in đã đặt). Không có LibreOffice / lỗi -> None."""
    import subprocess, tempfile, os as _os
    exe = None if _os.environ.get("CRM_NO_PDF") else find_soffice()   # CRM_NO_PDF: bộ test tắt cho nhanh
    if not exe: return None
    with tempfile.TemporaryDirectory() as d:
        src = _os.path.join(d, "quote.xlsx"); open(src, "wb").write(data)
        try:
            subprocess.run([exe, "--headless", "--norestore", f"-env:UserInstallation=file:///{d.replace(_os.sep, '/')}/lo",
                            "--convert-to", "pdf", "--outdir", d, src], capture_output=True, timeout=timeout)
        except Exception: return None
        out = _os.path.join(d, "quote.pdf")
        return open(out, "rb").read() if _os.path.exists(out) else None

def quote_line_images(qdf):
    """{vị trí dòng: bytes ảnh} – ảnh sản phẩm trong Kho (Google Drive) của hàng cùng mã / cùng tên+specs. Dùng khi khách cần ảnh trên báo giá."""
    by_code, by_ns = {}, {}
    for k in fetch_all_rows("crm_purchases"):
        if not safe_str(k.get("image_path")).lower().startswith("http"): continue
        for c in (k.get("item_code"), k.get("hev_code"), k.get("imv_code")):
            if norm_key(c): by_code.setdefault(norm_key(c), k["image_path"])
        by_ns.setdefault(norm_key(k.get("item_name")) + "|" + norm_key(k.get("specs")), k["image_path"])
    out, cache = {}, {}
    for i, r in enumerate(qdf.to_dict("records")):
        link = next((by_code[norm_key(c)] for c in (r.get("Item code"), r.get("Item code 2"), r.get("Specs")) if norm_key(c) in by_code), None) \
               or by_ns.get(norm_key(r.get("Item name")) + "|" + norm_key(r.get("Specs")))
        m = _DRIVE_ID_RE.search(safe_str(link)) if link else None
        if not m: continue
        if m.group(1) not in cache:
            fh = download_from_drive(m.group(1)); cache[m.group(1)] = fh.getvalue() if fh else None
        if cache[m.group(1)]: out[i] = cache[m.group(1)]
    return out

# Form PO CHUẨN của mình (user 24/10): PO khách mỗi công ty 1 kiểu -> app đọc file / ảnh / PDF của khách rồi ghi vào 1 form cố định
# (giống form báo giá APL). File PO gốc (PDF / Excel / ảnh) vẫn lưu nguyên trên Drive.
PO_STD_COLS = ["No", "Item name", "Item code", "Specs (Part number)", "Q'ty", "Unit price", "Amount", "Note"]

def build_po_standard_wb(customer, po_no, po_date, lines):
    """customer: {short, name, address}; lines: [{name, code, specs, qty, price, note}]. Trả bytes .xlsx."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    wb = Workbook(); ws = wb.active; ws.title = "PO"
    thin = Side(style="thin", color="BBBBBB"); box = Border(top=thin, bottom=thin, left=thin, right=thin)
    ws["A1"] = "PURCHASE ORDER (CUSTOMER)"; ws["A1"].font = Font(bold=True, size=15)
    info = [("Customer", customer.get("name") or customer.get("short", "")), ("Short name", customer.get("short", "")),
            ("Address", customer.get("address", "")), ("PO No.", po_no), ("PO date", po_date)]
    for i, (k, v) in enumerate(info, start=3):
        ws.cell(i, 1, k).font = Font(bold=True); ws.cell(i, 3, v)
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=2); ws.merge_cells(start_row=i, start_column=3, end_row=i, end_column=8)
    h = 9
    for j, c in enumerate(PO_STD_COLS, start=1):
        cell = ws.cell(h, j, c); cell.font = Font(bold=True); cell.fill = PatternFill("solid", fgColor="F2F2F2"); cell.border = box
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, ln in enumerate(lines):
        r = h + 1 + i
        row = [i + 1, safe_str(ln.get("name")), safe_str(ln.get("code")), safe_str(ln.get("specs")), to_float(ln.get("qty")),
               to_float(ln.get("price")), f"=E{r}*F{r}", safe_str(ln.get("note"))]
        for j, v in enumerate(row, start=1):
            c = ws.cell(r, j, v); c.border = box; c.alignment = Alignment(vertical="center", wrap_text=True)
            if j in (6, 7): c.number_format = "#,##0"
    tr = h + 1 + len(lines)
    ws.cell(tr, 5, "TOTAL").font = Font(bold=True)
    t = ws.cell(tr, 7, f"=SUM(G{h + 1}:G{tr - 1})" if lines else 0); t.font = Font(bold=True); t.number_format = "#,##0"
    for col, w in zip("ABCDEFGH", [6, 34, 20, 26, 8, 16, 18, 24]): ws.column_dimensions[col].width = w
    out = io.BytesIO(); wb.save(out); return out.getvalue()

# ============================== DANH SÁCH KHÁCH HÀNG / NCC: FORM MỚI (23/10) ==============================
# Khách: No | cust_code | short_name | eng_name | vn_name | Address | contact_person | director | phone | fax | tax_code | Province |
# payment_term | misa_code | is_epe. NCC: như trên với supp_code, không Province / is_epe. Ghép THEO TÊN CỘT (không theo số cột).
PARTNER_FORM_KH = [("no", "No"), ("cust_code", "cust_code"), ("short_name", "short_name"), ("eng_name", "eng_name"), ("vn_name", "vn_name"),
                   ("address_1", "Address"), ("contact_person", "contact_person"), ("director", "director"), ("phone", "phone"), ("fax", "fax"),
                   ("tax_code", "tax_code"), ("province", "Province"), ("payment_term", "payment_term"), ("misa_code", "misa_code"), ("is_epe", "is_epe")]
PARTNER_FORM_NCC = [(("supp_code" if f == "cust_code" else f), (("supp_code" if f == "cust_code" else h))) for f, h in PARTNER_FORM_KH
                    if f not in ("province", "is_epe")]
PARTNER_HEAD = {"no": ["no", "stt"], "cust_code": ["custcode", "customercode", "makin", "makinkhachhang"],
                "supp_code": ["suppcode", "suppliercode", "makin", "makinncc"], "short_name": ["shortname", "tenviettat", "tenvt", "viettat"],
                "eng_name": ["engname", "tentienganh", "englishname", "companyname", "tenvietthuong"], "vn_name": ["vnname", "tentiengviet", "tencongty"],
                "address_1": ["address", "address1", "diachi", "diachi1"],
                "address_2": ["address2", "diachi2", "diachitiengviet", "diachitiengtrung"],
                "contact_person": ["contactperson", "nguoilienhe", "contact"], "director": ["director", "giamdoc"],
                "phone": ["phone", "dienthoai", "sdt", "tel", "sodienthoai"], "fax": ["fax"], "tax_code": ["taxcode", "mst", "masothue"],
                "province": ["province", "tinhthanh", "tinhthanhpho", "tinh"], "payment_term": ["paymentterm", "thanhtoan", "dieukhoanthanhtoan"],
                "misa_code": ["misacode", "mamisa"], "is_epe": ["isepe", "chexuat", "dnchexuat"], "destination": ["destination", "noigiao"]}

def read_partner_file(data, kind="KH"):
    """Đọc danh sách khách / NCC THEO TÊN CỘT (sheet đầu, tiêu đề trong 10 dòng đầu). Bắt buộc có cột short_name.
    Trả (records, info). Thiếu tiêu đề -> ValueError nói rõ cần cột gì."""
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True); ws = wb.worksheets[0]
    raw = [list(r) for r in ws.iter_rows(values_only=True)]; wb.close()
    fields = [f for f in PARTNER_HEAD if not (kind == "KH" and f == "supp_code") and not (kind != "KH" and f in ("cust_code", "province", "is_epe"))]
    hi, m = None, {}
    for i, r in enumerate(raw[:10]):
        norm = [{norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""} for s in map(safe_str, r)]
        mm, used = {}, set()
        for f in fields:          # khớp đúng tên trước, rồi tiêu đề BẮT ĐẦU bằng tên ('Tên viết tắt của đối tác (1)')
            j = next((j for k in PARTNER_HEAD[f] for j, hs in enumerate(norm) if k in hs and j not in used), None)
            if j is None:
                j = next((j for k in PARTNER_HEAD[f] if len(k) >= 5 for j, hs in enumerate(norm)
                          if j not in used and any(h.startswith(k) for h in hs)), None)
            if j is not None: mm[f] = j; used.add(j)
        if "short_name" in mm and len(mm) >= 2: hi, m = i, mm; break
    if hi is None:
        form = PARTNER_FORM_KH if kind == "KH" else PARTNER_FORM_NCC
        raise ValueError("Không thấy cột 'short_name' (Tên viết tắt) trong 10 dòng đầu. Form chuẩn: " + ", ".join(h for _, h in form))
    recs = []
    for r in raw[hi + 1:]:
        d = {f: safe_str(r[j]) if j < len(r) else "" for f, j in m.items()}
        if not d.get("short_name"): continue
        if "no" in d and re.fullmatch(r"\d+\.0", d["no"]): d["no"] = d["no"][:-2]
        for f in ("tax_code", "misa_code", "phone", "payment_term"):
            if re.fullmatch(r"\d+\.0", d.get(f, "")): d[f] = d[f][:-2]
        if "is_epe" in d: d["is_epe"] = "Y" if d["is_epe"].strip().upper() in ("Y", "YES", "TRUE", "1", "X", "CÓ", "CO") else ""
        if d.get("province"): d["province"] = detect_province(d["province"]) or d["province"]     # 'Bac Ninh, Vietnam' -> 'Bắc Ninh'
        if "cust_code" in d: d["cust_code"] = d["cust_code"].upper().replace(" ", "")
        if "supp_code" in d: d["supp_code"] = d["supp_code"].upper().replace(" ", "")
        recs.append(d)
    return recs, {"header_row": hi + 1, "map": m}

# ============================== BÁO GIÁ: BẢN SỬA ĐỔI (Rev) + KẾT QUẢ TRÚNG / TRƯỢT ==============================
# Lịch sử KHÔNG sửa (quy tắc user): lưu lại 1 báo giá đã có mà nội dung đổi -> bản mới ABC-R1, ABC-R2…; bản cũ giữ nguyên.
# Kết quả từng item của báo giá (crm_quote_outcomes): won (có PO khách – ghi số PO, SL) / lost (trượt + lý do); không có dòng = chờ PO.
LOST_REASONS = ["Giá cao", "Giao hàng chậm", "Khách hủy / đổi nhu cầu", "Đối thủ khác", "Hàng không đạt / không đúng", "Khác"]

class _QuoteNoTaken(Exception): pass

class _QuoteUnchanged(Exception):
    pass

def quote_base(q):
    return re.sub(r"-R\d+$", "", safe_str(q).strip(), flags=re.I)

def quote_rev_num(q):
    m = re.search(r"-R(\d+)$", safe_str(q).strip(), flags=re.I)
    return int(m.group(1)) if m else 0

def quote_item_key(code, name="", specs=""):
    return norm_key(code) or (norm_key(name) + "|" + norm_key(specs))

def quote_content_sig(recs):
    """Chữ ký nội dung 1 bản báo giá (để biết có thay đổi không trước khi tạo bản sửa đổi).
    Chỉ so dữ liệu người dùng nhập (hàng, SL, giá bán, AP, giá vốn); KHÔNG so lãi – lãi tính ra theo công thức, bản lưu bằng công thức cũ
    mở ra lưu lại không đổi gì vẫn lệch lãi -> tạo nhầm -R1 (lỗi sau PR #42)."""
    cache = {}
    def costs(record):
        raw = safe_str(record.get("config_data"))
        if raw not in cache:
            try: cfg = json.loads(raw or "{}")
            except (ValueError, TypeError): cfg = {}
            p = cfg.get("params") or {}
            forms = [(norm_key(r.get("Item code")), r.get("__formulas") or {}) for r in cfg.get("full_data", [])]
            cache[raw] = (p, json.dumps({"params": {k: parse_number(p.get(k), CIT_DEFAULT if k == "cit" else 0)
                              for k in ("end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit", "round_step")},
                              "nondeduct": sorted(cfg.get("nondeduct", NONDEDUCT_DEFAULT)), "formulas": forms}, sort_keys=True))
        p, signature = cache[raw]
        rates = tuple(parse_number(record.get(field), p.get(key, 0)) for field, key in
                      [("end_user_pct", "end"), ("buyer_pct", "buy"), ("import_tax_pct", "tax"),
                       ("vat_in_pct", "vat"), ("management_fee_pct", "mgmt"), ("payback_pct", "pay")])
        return signature, rates, parse_number(record.get("transportation"), p.get("trans", 0))
    return sorted((norm_key(r.get("item_code")), norm_key(r.get("item_name")), norm_key(r.get("specs")), round(to_float(r.get("qty")), 8),
                   round(to_float(r.get("unit_price")), 8), round(to_float(r.get("ap_price_vnd")), 8), round(to_float(r.get("buying_price_vnd")), 8), costs(r))
                  for r in recs)

def plan_quote_save(quote_no, customer, new_recs, logs):
    """-> (số BG sẽ lưu, lý do). Chưa có -> số gõ; đã có và nội dung khác bản mới nhất -> base-R(n+1); giống hệt -> (None, 'same')."""
    q = safe_str(quote_no).strip(); base = quote_base(q)
    mine = [h for h in logs if safe_str(h.get("customer")) == safe_str(customer) and quote_base(h.get("quote_no")) == base
            and not safe_str(h.get("history_id")).startswith("IMP-")]
    if not mine: return q, "new"
    revs = sorted({safe_str(h.get("quote_no")) for h in mine}, key=quote_rev_num)
    latest = revs[-1]
    if quote_content_sig([h for h in mine if safe_str(h.get("quote_no")) == latest]) == quote_content_sig(new_recs): return None, latest
    return f"{base}-R{quote_rev_num(latest) + 1}", latest

def quote_outcomes_index(rows):
    return {(safe_str(r.get("customer")).lower(), quote_base(r.get("quote_no")), safe_str(r.get("item_key"))): r for r in rows}

def outcome_label(o):
    if not o: return "⏳ Chưa có PO"
    if safe_str(o.get("status")) == "won":
        return f"✅ Trúng · PO {safe_str(o.get('po_no'))}" + (f" (SL {to_float(o.get('qty')):g})" if to_float(o.get("qty")) else "")
    return "❌ Trượt" + (f" · {safe_str(o.get('reason'))}" if safe_str(o.get("reason")) else "")

def record_quote_wins(customer, po_no, df, user=""):
    """Lưu PO khách: dòng nào đến từ báo giá (cột _quote_no) -> item đó TRÚNG (cộng dồn số PO + SL khi khách ra PO nhiều đợt)."""
    if df is None or df.empty or "_quote_no" not in df.columns: return 0
    try: have = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
    except Exception: return 0
    n = 0
    for r in df.to_dict("records"):
        qn = safe_str(r.get("_quote_no"))
        if not qn: continue
        key = quote_item_key(r.get("Item code"), r.get("Item name"), r.get("SPECS"))
        old = have.get((safe_str(customer).lower(), quote_base(qn), key))
        rec = {"quote_no": quote_base(qn), "quote_rev": qn, "customer": customer, "item_key": key, "item_code": safe_str(r.get("Item code")),
               "item_name": safe_str(r.get("Item name")), "status": "won", "reason": "", "updated_by": user,
               "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
        if old is not None:
            pos = [p for p in re.split(r"\s*,\s*", safe_str(old.get("po_no"))) if p]
            same_po = po_no in pos
            rec["po_no"] = ", ".join(pos if same_po else pos + [po_no]) if safe_str(old.get("status")) == "won" else po_no
            rec["qty"] = (to_float(old.get("qty")) if safe_str(old.get("status")) == "won" and not same_po else 0) + to_float(r.get("Q'ty"))
            if same_po: rec["qty"] = to_float(r.get("Q'ty"))
            db_update("crm_quote_outcomes", rec, "id", old.get("id"))
        else:
            rec.update(po_no=po_no, qty=to_float(r.get("Q'ty"))); db_insert("crm_quote_outcomes", [rec])
        n += 1
    return n

def winrate_config(row):
    cfg = row.get("config_data") or {}
    for _ in range(2):
        if not isinstance(cfg, str): break
        try: cfg = json.loads(cfg)
        except (ValueError, TypeError): return {}
    return cfg if isinstance(cfg, dict) else {}

def winrate_unique_logs(logs, outcomes):
    oi = quote_outcomes_index(outcomes)
    unique, duplicates, excluded, seen = [], [], [], {}
    for row in logs:
        if is_true(row.get("winrate_excluded")) or winrate_config(row).get("_winrate_excluded"):
            excluded.append(row); continue
        customer, quote = safe_str(row.get("customer")).lower(), safe_str(row.get("quote_no"))
        item = quote_item_key(row.get("item_code"), row.get("item_name"), row.get("specs"))
        outcome = oi.get((customer, quote_base(quote), item), {})
        signature = (customer, quote, item, norm_key(row.get("specs")),
                     round(to_float(row.get("qty")), 8), round(to_float(row.get("unit_price")), 8),
                     round(to_float(row.get("total_price_vnd")), 8), safe_str(outcome.get("po_no")))
        if quote and signature in seen:
            duplicates.append(dict(row, _kept_id=seen[signature].get("winrate_row_id") or seen[signature].get("id"), _po_no=outcome.get("po_no")))
        else:
            seen[signature] = row; unique.append(row)
    return unique, duplicates, excluded

def render_winrate_cleanup(logs, outcomes):
    _, duplicates, excluded = winrate_unique_logs(logs, outcomes)
    with st.expander(f"🧹 Dọn lượt trùng tỷ lệ trúng ({len(duplicates)})", expanded=False):
        st.caption("Cùng khách, báo giá, PO, mặt hàng, số lượng và giá trị chỉ tính một lượt. Loại khỏi thống kê giữ nguyên lịch sử báo giá, PO và doanh số. Các item khác nhau vẫn được tính riêng.")
        candidates = [dict(r, id=r.get("winrate_row_id") or r.get("id")) for r in duplicates if r.get("winrate_row_id") is not None or r.get("id") is not None]
        if candidates:
            st.dataframe(pd.DataFrame([{"ID":r["id"], "Khách":r.get("customer"), "Báo giá":r.get("quote_no"), "PO":r.get("_po_no"), "Mã hàng":r.get("item_code"), "Giá trị":r.get("total_price_vnd"), "Giữ ID":r.get("_kept_id")} for r in candidates]), hide_index=True, width="stretch")
            all_rows = st.checkbox("Chọn tất cả lượt trùng", key="wr_cleanup_all")
            ids = [r["id"] for r in candidates]
            picked = st.multiselect("Lượt trùng cần loại", ids, key="wr_cleanup_ids")
            selected = ids if all_rows else picked
            confirmed = st.checkbox("Xác nhận loại các lượt trùng đã chọn khỏi thống kê", key="wr_cleanup_confirm")
            if st.button("🗑 Loại lượt trùng", disabled=not selected, key="wr_cleanup_save"):
                if not confirmed: st.error("Cần xác nhận trước khi loại lượt trùng.")
                else:
                    try:
                        _raw_supabase.rpc("crm_set_winrate_excluded", dict(p_ids=selected,p_excluded=True,p_actor=CURRENT_USER["username"])).execute()
                        _bump("crm_quotations_log"); _RUN_CACHE.clear(); st.toast("Đã loại lượt trùng, giữ nguyên lịch sử."); st.rerun()
                    except Exception as error: st.error(f"Chưa dọn lượt trùng: {error}")
        else: st.info("Không có lượt trùng cần dọn.")
        old_ids = [r.get("winrate_row_id") or r.get("id") for r in excluded if r.get("winrate_row_id") is not None or r.get("id") is not None]
        restore = st.multiselect("Khôi phục lượt đã loại", old_ids, key="wr_cleanup_restore_ids") if old_ids else []
        if restore and st.button("↩ Khôi phục lượt thống kê", key="wr_cleanup_restore"):
            try:
                _raw_supabase.rpc("crm_set_winrate_excluded",dict(p_ids=restore,p_excluded=False,p_actor=CURRENT_USER["username"])).execute()
                _bump("crm_quotations_log"); _RUN_CACHE.clear(); st.rerun()
            except Exception as error: st.error(f"Chưa khôi phục: {error}")

def win_rate_table(logs, outcomes, by="customer"):
    """Tỷ lệ trúng báo giá: mỗi item của bản MỚI NHẤT mỗi báo giá = 1 lượt. by = customer | category | created_by."""
    oi = quote_outcomes_index(outcomes)
    logs, _, _ = winrate_unique_logs(logs, outcomes)
    q = [h for h in logs if not safe_str(h.get("history_id")).startswith("IMP-") and safe_str(h.get("quote_no"))]
    latest = {}
    for h in q:
        k = (safe_str(h.get("customer")).lower(), quote_base(h.get("quote_no")))
        latest[k] = max(latest.get(k, 0), quote_rev_num(h.get("quote_no")))
    agg = {}
    for h in q:
        k = (safe_str(h.get("customer")).lower(), quote_base(h.get("quote_no")))
        if quote_rev_num(h.get("quote_no")) != latest[k]: continue
        o = oi.get(k + (quote_item_key(h.get("item_code"), h.get("item_name"), h.get("specs")),))
        g = safe_str(h.get(by)) or "(không rõ)"
        a = agg.setdefault(g, {"Báo": 0, "Trúng": 0, "Trượt": 0, "Chờ PO": 0, "Giá trị trúng": 0.0})
        a["Báo"] += 1
        st_ = safe_str((o or {}).get("status"))
        if st_ == "won": a["Trúng"] += 1; a["Giá trị trúng"] += to_float(h.get("total_price_vnd"))
        elif st_ == "lost": a["Trượt"] += 1
        else: a["Chờ PO"] += 1
    out = []
    for g, a in agg.items():
        done = a["Trúng"] + a["Trượt"]
        out.append(dict({by: g}, **a, **{"Tỷ lệ trúng": round(a["Trúng"] / done * 100, 1) if done else None}))
    return sorted(out, key=lambda x: -x["Báo"])

# ============================== SALES PHỤ TRÁCH KHÁCH (user 24/10) ==============================
# Mỗi Sales phụ trách nhiều khách; mỗi khách 1 Sales tại 1 thời điểm. Đổi Sales -> GHI THÊM 1 giai đoạn (bảng crm_sales_assignments:
# customer, sales_user, from_date, to_date) – giai đoạn cũ được đóng (to_date), không xóa. Doanh số 1 PO thuộc Sales phụ trách khách
# VÀO NGÀY ĐẶT PO. Sales xem được mọi khách; chuông / Tracking có thêm mục "Khách của tôi".
SALES_ROLES = ("Sales", "Giám đốc")
SALES_START = "2000-01-01"          # lần gán ĐẦU TIÊN của 1 khách áp cho cả doanh số cũ

def sales_periods(assigns):
    """{norm_key(khách): [{user, from, to(None = đang phụ trách), id}] theo thứ tự thời gian}."""
    out = {}
    for a in assigns:
        f = parse_date(a.get("from_date"))
        if not f or not safe_str(a.get("sales_user")): continue
        out.setdefault(norm_key(a.get("customer")), []).append(
            {"user": safe_str(a.get("sales_user")), "from": f, "to": parse_date(a.get("to_date")), "id": a.get("id"),
             "customer": safe_str(a.get("customer"))})
    for v in out.values(): v.sort(key=lambda p: (p["from"], p["to"] is None))
    return out

def sales_of(periods, customer, d):
    """Sales phụ trách khách vào ngày d ('' = chưa gán)."""
    d = parse_date(d) if not hasattr(d, "year") else d
    for p in reversed(periods.get(norm_key(customer), [])):
        if d and p["from"] <= d and (p["to"] is None or d <= p["to"]): return p["user"]
    return ""

def plan_reassign(assigns, customers, new_user, eff, by=""):
    """Gán / đổi Sales cho nhiều khách từ ngày eff. Trả (closes [(id, to_date)], inserts [dòng mới]). Khách chưa từng gán -> từ SALES_START."""
    import datetime as _dt
    per = sales_periods(assigns); closes, ins = [], []
    for c in customers:
        ps = per.get(norm_key(c), []); cur = next((p for p in reversed(ps) if p["to"] is None), None)
        if cur and cur["user"] == new_user: continue
        start = eff if ps else parse_date(SALES_START)
        if cur: closes.append((cur["id"], (eff - _dt.timedelta(days=1)).isoformat()))
        ins.append({"customer": c, "sales_user": new_user, "from_date": start.isoformat(), "to_date": None, "changed_by": by,
                    "note": f"đổi từ {cur['user']}" if cur else "gán lần đầu"})
    return closes, ins

def customer_match(short, text):
    """Tên viết tắt khách ('HANSOL') khớp tên khách trong PO / file theo dõi ('HANSOL', 'Hansol Electronics')."""
    a, b = norm_key(short), norm_key(text)
    return bool(a) and (a == b or (len(a) >= 3 and a in b))

def my_customers(periods, user, today=None):
    import datetime as _dt
    today = today or _dt.date.today()
    return sorted({p["customer"] for v in periods.values() for p in v if p["user"] == user and p["from"] <= today and (p["to"] is None or today <= p["to"])})

HEV_CODE_RE = re.compile(r"\d{5}-[A-Z0-9]{5}-\d{3}")     # mã HEV thật của Hansol (vd 02006-NOZZL-002); cột HEV CODE của khách khác hay chứa tên hàng

def kho_sales_customers(r, customers):
    """Luật phân doanh số cho dòng Kho (PO KHÔNG qua quy trình báo giá, user 25/10) -> (pháp nhân, [(khách, tỷ lệ)]):
    1) có mã HEV, không IMV CODE -> HANSOL · 2) có mã HEV + IMV CODE -> IMARKET
    3) DRT -> chia đều cho các công ty Dreamtech trong Master data
    4) 'OLP-DRT', 'CSG-DRT', 'NEXGA-AJAX' = pháp nhân OLP/CSG/NEXGA + khách; khách có nhiều xưởng trong Master -> chia đều."""
    names = [safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))]
    def find(*keys):
        return next((n for n in names if norm_key(n) in keys), None) or next(
            (safe_str(c.get("short_name")) for c in customers if any(k in norm_key(c.get("eng_name")) + norm_key(c.get("vn_name")) for k in keys if len(k) > 4)), None)
    raw = safe_str(r.get("customer"))
    m = re.match(r"^\s*(" + "|".join(ENTITIES) + r")\s*-\s*(.+)$", raw, re.I)
    ent, rest = (m.group(1).upper(), m.group(2).strip()) if m else ("APL", raw)
    hev = HEV_CODE_RE.search(safe_str(r.get("hev_code")).upper()) or HEV_CODE_RE.search(safe_str(r.get("item_code")).upper())
    if hev:
        return ent, [((find("imarket", "imv") or "IMARKET") if safe_str(r.get("imv_code")) else (find("hansol") or "HANSOL"), 1.0)]
    first = norm_key(re.split(r"[\s\-_>/(]+", rest)[0]) if rest else ""
    if first in ("imv", "imarket"): return ent, [(find("imarket", "imv") or "IMARKET", 1.0)]    # IMV-SEMV, IMV-HSL, IMV-HS... (user 25/10)
    if first in ("hsl", "hansol"): return ent, [(find("hansol") or "HANSOL", 1.0)]              # HSL-IMV, HSL...
    is_drt = first in ("drt", "dreamtech")
    group = [c for c in customers if safe_str(c.get("short_name")) and (
             norm_key(re.split(r"[\s\-_>/(]+", safe_str(c.get("short_name")))[0]) in ({first} | ({"drt", "dreamtech"} if is_drt else set()))
             or (is_drt and "dreamtech" in norm_key(c.get("eng_name")) + norm_key(c.get("vn_name"))))]
    gnames = list(dict.fromkeys(safe_str(c.get("short_name")) for c in group))
    exact = next((n for n in names if norm_key(n) == norm_key(rest)), None)
    if exact and not is_drt: return ent, [(exact, 1.0)]
    if gnames: return ent, [(n, 1.0 / len(gnames)) for n in gnames]
    return ent, [(rest or raw, 1.0)]

def link_cust_info(lines, customer, kho_rows, aliases=(), customers=()):
    """Chọn khách là đủ (user 26/10, không cần pháp nhân): dòng báo giá tự điền MÃ NỘI BỘ của khách (HEV CODE / IMV CODE / bí danh đã học)
    vào 'Item code 2', SKU và NCC – lấy từ Kho của chính khách đó; chỉ điền ô đang TRỐNG. Dùng cho Import RFQ, Nhập tay, đổi khách. Trả số dòng đã điền."""
    if not safe_str(customer) or not lines: return 0
    cn = norm_key(customer)
    first, other = ("imv_code", "hev_code") if cn.startswith(("imv", "imarket")) else ("hev_code", "imv_code")
    by_sku, by_code = {}, {}
    for r in kho_rows:
        if safe_str(r.get("sku")): by_sku.setdefault(safe_str(r["sku"]).upper(), []).append(r)
        for f in ("item_code", "hev_code", "imv_code"):
            k = norm_key(r.get(f))
            if k: by_code.setdefault(k, []).append(r)
    al = {}
    for a in aliases:       # mã của khách đã học khi lưu báo giá (crm_item_aliases): (khách, SKU) -> mã
        if safe_str(a.get("alias_code")) and safe_str(a.get("sku")) and norm_key(a.get("partner")) == cn:
            al.setdefault(safe_str(a["sku"]).upper(), safe_str(a["alias_code"]))
    mine_cache = {}
    def mine(r):
        if id(r) not in mine_cache:
            mine_cache[id(r)] = customer_match(customer, r.get("customer")) or any(
                norm_key(n) == cn for n, _ in (kho_sales_customers(r, customers)[1] if customers else []))
        return mine_cache[id(r)]
    n = 0
    for ln in lines:
        codes = [safe_str(ln.get("Item code")), safe_str(ln.get("Item code 2"))]
        sku = safe_str(ln.get("SKU")).upper()
        cands = list(by_sku.get(sku, [])) if sku else []
        for c in codes:
            for r in by_code.get(norm_key(c), []) if norm_key(c) else []:
                if not any(r is x for x in cands): cands.append(r)
        if not cands and not (sku and sku in al): continue
        done = False
        if not sku:
            skus = {safe_str(r.get("sku")).upper() for r in cands if safe_str(r.get("sku"))}
            if len(skus) == 1: sku = ln["SKU"] = skus.pop(); done = True
        if not safe_str(ln.get("Supplier")):
            sup = [r for r in cands if safe_str(r.get("supplier_name"))]
            if sup: ln["Supplier"] = safe_str(pick_latest_buy([r for r in sup if mine(r)] or sup).get("supplier_name")); done = True
        if not safe_str(ln.get("Item code 2")):
            have = {norm_key(c) for c in codes if c}
            opts = [al.get(sku, "")] + [safe_str(r.get(f)) for r in sorted((r for r in cands if mine(r)), key=lambda r: kho_row_date(r) or datetime.min.date(),
                                                                          reverse=True) for f in (first, other)]
            code = next((c for c in opts if c and norm_key(c) not in have and len(c) <= 40 and not re.search(r"\s", c.strip())), "")   # ô HEV CODE có khi chứa tên hàng
            if code:
                if not safe_str(ln.get("Item code")): ln["Item code"] = code
                else: ln["Item code 2"] = code
                done = True
        n += done
    return n

def kho_sales_orders(kho_rows, cust_orders=(), customers=(), archives=()):
    """Doanh số từ Kho hàng (user 25/10): dòng Kho có Khách + PO date + giá bán PO -> dạng db_customer_orders (source KHO).
    CHỐNG TRÙNG (user 25/10): PO đã lưu đúng quy trình trong app thì dòng Kho của PO đó KHÔNG cộng nữa:
    cùng khách + số PO trùng (bỏ dấu/ký tự, '2026030108' ~ '2026030108/MRO/HEV'); dòng Kho thiếu số PO -> trùng ngày + thành tiền."""
    # Archived PO stock rows retain purchase history, but must never become fallback revenue.
    # Use stable stock IDs: archive clears po_no, so matching by the live PO number is insufficient.
    removed_stock_ids = set()
    for archive in archives:
        if archive.get("restored_at"): continue
        snapshot = archive.get("snapshot") or {}
        if isinstance(snapshot, str):
            snapshot = json.loads(snapshot)
        removed_stock_ids.update(str(r["id"]) for r in snapshot.get("crm_purchases", []) if r.get("id") is not None)
    kho_rows = [r for r in kho_rows if r.get("id") is None or str(r["id"]) not in removed_stock_ids]
    pos, day_amt = {}, set()
    for o in cust_orders:
        c = norm_key(o.get("customer")); pos.setdefault(c, set()).add(norm_key(o.get("po_number")))
        d0 = parse_date(o.get("order_date"))
        if d0: day_amt.add((c, d0.isoformat(), round(to_float(o.get("total_price")))))
    def in_app(c, p):
        return any(p == q or (min(len(p), len(q)) >= 6 and (p.startswith(q) or q.startswith(p))) for q in pos.get(c, ()) if q)
    out, seen, near = [], set(), {}
    kho_sales_orders.dups = 0
    # File nguồn ghi 1 giao dịch iMarket 2 lần: dòng khách cuối (SEMV / HANSOL..., có số PO) + dòng 'IMV-xxx' hoặc trống khách
    # (số PO nằm ở cột HEV CODE). Giữ dòng đầy đủ nhất trước, dòng còn lại coi là trùng.
    pref = lambda r: (not safe_str(r.get("customer")), norm_key(r.get("customer")).startswith("imv"), not safe_str(r.get("po_no")))
    via_imv = lambda c: not norm_key(c) or "imv" in norm_key(c)       # dòng trung gian iMarket: 'IMV-HSL', 'HSL-IMV', trống khách
    end_idx = {}                                                      # dòng khách cuối: (mã HEV, SL, thành tiền) -> ngày
    for r in kho_rows:
        hv, dd = norm_key(r.get("hev_code")), parse_po_date(r.get("po_date"))
        if hv and dd and not via_imv(r.get("customer")):
            _t = to_float(r.get("po_total_price_vnd")) or round(to_float(r.get("po_unit_price_vnd")) * (to_float(r.get("qty")) or 1), 0)
            end_idx.setdefault((hv, round(to_float(r.get("qty")), 3), round(_t)), []).append(dd)
    for ix, r in sorted(enumerate(kho_rows), key=lambda t: pref(t[1])):
        cust, po = safe_str(r.get("customer")), safe_str(r.get("po_no"))
        d = parse_po_date(r.get("po_date"))
        qty = to_float(r.get("qty")); price = to_float(r.get("po_unit_price_vnd"))
        total = to_float(r.get("po_total_price_vnd")) or round(price * (qty or 1), 0)
        if not (d and total > 0): continue
        # 1 dòng PO chỉ tính 1 lần dù Kho có nhiều dòng giống hệt (import lại / gộp): PO + ngày + khách + mã HEV/mã + Specs + SL + thành tiền
        k = (norm_key(po), d.isoformat(), norm_key(cust), norm_key(r.get("hev_code")),     # không dùng item_code: dòng cũ có mã nội bộ, dòng import lại thì không
             norm_key(r.get("specs")), norm_key(r.get("item_name")), norm_key(r.get("imv_code")), round(qty, 3), round(total))
        if k in seen: kho_sales_orders.dups += 1; continue
        seen.add(k)
        # trùng gần đúng: cùng SL + thành tiền + tên hàng (20 ký tự đầu), cách nhau ≤ 7 ngày, khác khách hoặc 1 dòng thiếu số PO
        hk = (norm_key(r.get("hev_code")), round(qty, 3), round(total))
        if via_imv(cust) and hk[0] and any(abs((d - d2).days) <= 60 for d2 in end_idx.get(hk, ())):   # cùng mã + SL + tiền với dòng khách cuối
            kho_sales_orders.dups += 1; continue
        nk2 = (round(qty, 3), round(total), norm_key(r.get("item_name"))[:20])
        if any(abs((d - d2).days) <= 7 and (c2 != norm_key(cust) or not p2 or not norm_key(po)) for d2, c2, p2 in near.get(nk2, ())):
            kho_sales_orders.dups += 1; continue
        near.setdefault(nk2, []).append((d, norm_key(cust), norm_key(po)))
        ent, split = kho_sales_customers(r, customers)
        if not all(n for n, _ in split): continue          # không khách, không mã HEV -> không biết của ai
        cands = {norm_key(cust)} | {norm_key(n) for n, _ in split}
        if any(in_app(c, norm_key(po)) if norm_key(po) else (c, d.isoformat(), round(total)) in day_amt for c in cands): continue
        left = total
        for i, (name, share) in enumerate(split):
            part = left if i == len(split) - 1 else round(total * share, 0); left -= part   # dòng cuối nhận phần lẻ -> tổng không lệch
            out.append({"po_number": po, "customer": name, "order_date": d.strftime("%d/%m/%Y"), "item_code": safe_str(r.get("item_code")) or safe_str(r.get("hev_code")),
                        "item_name": safe_str(r.get("item_name")), "qty": qty * share, "unit_price": price or (total / qty if qty else total),
                        "total_price": part, "category": "", "source": "KHO", "entity": ent, "kho_customer": cust, "_stock_id": r.get("id"), "_ix": ix})
    out.sort(key=lambda o: o["_ix"])                    # giữ thứ tự Kho
    for o in out: o.pop("_ix")
    return out

def sales_report(orders, periods, year=None, names=None):
    """Doanh số theo Sales (theo người phụ trách VÀO NGÀY PO): doanh số, số PO, khách lớn nhất, item bán nhiều nhất + ghi chú giai đoạn phụ trách."""
    import collections
    names = names or {}
    agg = {}
    for o in orders:
        d = parse_date(o.get("order_date"))
        if year and (not d or str(d.year) != str(year)): continue
        u = sales_of(periods, o.get("customer"), d) if d else ""
        a = agg.setdefault(u, {"rev": 0.0, "po": set(), "cust": collections.Counter(), "item": collections.Counter(), "qty": collections.Counter()})
        v = to_float(o.get("total_price")); a["rev"] += v; a["po"].add((safe_str(o.get("customer")).upper(), safe_str(o.get("po_number"))))
        a["cust"][safe_str(o.get("customer"))] += v
        it = safe_str(o.get("item_name")) or safe_str(o.get("item_code"))
        if it: a["item"][it] += v; a["qty"][it] += to_float(o.get("qty"))
    out = []
    for u, a in agg.items():
        notes = [f"{p['customer']}: {p['from']:%d/%m/%Y} → " + (f"{p['to']:%d/%m/%Y}" if p["to"] else "nay")
                 for v in periods.values() for p in v if p["user"] == u and u and not (p["to"] and p["to"] < p["from"])]
        tc = a["cust"].most_common(1); ti = a["item"].most_common(1)
        out.append({"Sales": names.get(u, u) if u else "(chưa gán Sales)", "user": u, "Doanh số": a["rev"], "Số PO": len(a["po"]),
                    "Khách lớn nhất": f"{tc[0][0]} ({tc[0][1]:,.0f})" if tc else "",
                    "Item bán nhiều nhất": f"{ti[0][0]} (SL {a['qty'][ti[0][0]]:g}, {ti[0][1]:,.0f})" if ti else "",
                    "Giai đoạn phụ trách": "; ".join(notes)})
    return sorted(out, key=lambda r: -r["Doanh số"])

def load_sales_assignments():
    """(dòng giai đoạn phụ trách, lỗi). Lỗi = chưa chạy SQL (thiếu bảng crm_sales_assignments)."""
    try: return fetch_all_rows("crm_sales_assignments"), ""
    except Exception as e: return [], str(e)[:200]

def sales_user_names():
    """{username: 'Họ tên'} của tài khoản Sales / Giám đốc đang hoạt động."""
    return {safe_str(u.get("username")): safe_str(u.get("full_name")) or safe_str(u.get("username")) for u in (load_users() or [])
            if safe_str(u.get("role")) in SALES_ROLES and safe_str(u.get("active") or "Y").upper() != "N"}

def parse_sales_assignment_file(upload, customers, names, default_date):
    name = upload.name.lower()
    if name.endswith((".xlsx", ".xls")):
        frame = pd.read_excel(io.BytesIO(upload.getvalue()), dtype=str).fillna("")
    else:
        frame = pd.read_csv(io.BytesIO(upload.getvalue()), dtype=str, sep=None, engine="python", encoding="utf-8-sig").fillna("")
    columns = {norm_key(c): c for c in frame.columns}
    def column(aliases): return next((columns[norm_key(a)] for a in aliases if norm_key(a) in columns), None)
    customer_col = column(["Customer","Khách hàng","Khách","Mã khách hàng","cust_code","short_name"])
    sales_col = column(["Sales","Sales phụ trách","sales_user","username","Người phụ trách"])
    date_col = column(["Effective date","Áp dụng từ ngày","from_date","Ngày áp dụng"])
    if not customer_col or not sales_col: return [], ["File cần cột Customer (Khách hàng) và Sales (username hoặc tên Sales)."]
    customer_map, sales_map = {}, {}
    for customer in customers:
        for value in (customer.get("short_name"), customer.get("cust_code")):
            if norm_key(value): customer_map.setdefault(norm_key(value), set()).add(safe_str(customer.get("short_name")))
    for user, full_name in names.items():
        for value in (user, full_name):
            if norm_key(value): sales_map.setdefault(norm_key(value), set()).add(user)
    rows, errors, seen = [], [], {}
    for index, row in frame.iterrows():
        raw_customer, raw_sales = safe_str(row.get(customer_col)), safe_str(row.get(sales_col))
        if not raw_sales: continue  # Blank Sales means leave this customer unchanged.
        line = index + 2
        choices = customer_map.get(norm_key(raw_customer), set())
        users = {raw_sales} if raw_sales in names else sales_map.get(norm_key(raw_sales), set())
        raw_date = safe_str(row.get(date_col)) if date_col else ""
        effective = parse_date(raw_date) if raw_date else default_date
        if len(choices) != 1: errors.append(f"Dòng {line}: khách không có hoặc không duy nhất: {raw_customer}"); continue
        if len(users) != 1: errors.append(f"Dòng {line}: Sales không có hoặc không duy nhất: {raw_sales}"); continue
        if not effective: errors.append(f"Dòng {line}: ngày không hợp lệ: {raw_date}"); continue
        customer, user = next(iter(choices)), next(iter(users))
        record = dict(customer=customer, sales_user=user, effective_date=effective.isoformat())
        if customer in seen:
            if seen[customer] != record: errors.append(f"Dòng {line}: khách {customer} bị gán nhiều Sales/ngày khác nhau trong cùng file.")
            continue
        seen[customer] = record; rows.append(record)
    if not rows and not errors: errors.append("File không có dòng gán Sales.")
    return rows, errors

def save_sales_assignments(rows):
    result = _raw_supabase.rpc("crm_assign_sales_batch",dict(p_rows=rows,p_actor=CURRENT_USER["username"])).execute()
    for table in ("crm_sales_assignments","crm_customers"): _bump(table)
    _RUN_CACHE.clear()
    return result.data

def render_sales_assignment_import(cust_rows, names, periods, today):
    with st.expander("📥 Import gán Sales hàng loạt (Excel / CSV)", expanded=False):
        template = pd.DataFrame([{"Customer":safe_str(c.get("short_name")), "Sales":sales_of(periods,c.get("short_name"),today), "Effective date":today.strftime("%d/%m/%Y")} for c in cust_rows if safe_str(c.get("short_name"))])
        st.download_button("📄 Tải file mẫu danh sách khách", template.to_csv(index=False).encode("utf-8-sig"), "gan_sales_khach_hang.csv", "text/csv", key="sa_import_template")
        st.caption("Điền username Sales hoặc tên đầy đủ; Customer dùng tên viết tắt hoặc mã khách. Mỗi khách một dòng; để trống Sales để bỏ qua khách đó. Khách đã gán sẽ giữ lịch sử; khách gán lần đầu áp dụng cả doanh số cũ như nhập tay.")
        st.caption("Sales hợp lệ: " + " · ".join(f"{user}: {name}" for user,name in names.items()))
        default_date = st.date_input("Ngày áp dụng nếu file để trống", value=today, format="DD/MM/YYYY", key="sa_import_date")
        upload = st.file_uploader("File gán Sales",type=["xlsx","xls","csv"],key="sa_import_file")
        if upload is None: return
        try: rows, errors = parse_sales_assignment_file(upload,cust_rows,names,default_date)
        except Exception as error: st.error(f"Không đọc được file: {error}"); return
        if rows: st.dataframe(pd.DataFrame(rows).rename(columns={"customer":"Khách","sales_user":"Sales","effective_date":"Áp dụng từ"}), hide_index=True, width="stretch")
        for error in errors[:30]: st.error(error)
        if len(errors)>30: st.error(f"Còn {len(errors)-30} lỗi khác trong file.")
        confirmed = st.checkbox(f"Xác nhận gán Sales cho {len(rows)} khách theo danh sách trên",key="sa_import_confirm")
        if st.button("💾 Lưu toàn bộ danh sách gán Sales", key="sa_import_save", disabled=bool(errors) or not rows or not confirmed):
            try:
                count = save_sales_assignments(rows)
                audit("import gán sales","crm_sales_assignments",f"{len(rows)} khách; {count} thay đổi")
                st.toast(f"Đã xử lý {len(rows)} khách, {count} thay đổi; giữ nguyên lịch sử."); st.rerun()
            except Exception as error: st.error(f"Chưa lưu danh sách; không ghi dở một phần: {error}")

def render_sales_assign(cust_rows):
    """Master data › Khách hàng › ⋯ › 👤 Gán Sales: chọn nhiều khách + Sales + ngày áp dụng -> đóng giai đoạn cũ, mở giai đoạn mới."""
    import datetime as _dt
    assigns, err = load_sales_assignments()
    if err:
        st.warning("Chưa bật chức năng Sales phụ trách: chạy lại file **SUPABASE_MIGRATION.sql** trong Supabase (tạo bảng crm_sales_assignments)."); return
    names = sales_user_names()
    if not names: st.info("Chưa có tài khoản vai trò Sales – tạo ở trang Người dùng."); return
    per = sales_periods(assigns)
    shorts = sorted({safe_str(r.get("short_name")) for r in cust_rows if safe_str(r.get("short_name"))})
    today = _dt.date.today()
    render_sales_assignment_import(cust_rows, names, per, today)
    a1, a2, a3 = st.columns([3, 2, 1.4], vertical_alignment="bottom")
    pick = a1.multiselect("Khách hàng (chọn nhiều)", shorts, key="sa_cust",
                          help="Gõ tên để lọc. Khách đang của Sales khác sẽ chuyển sang Sales mới từ ngày áp dụng")
    who = a2.selectbox("Sales phụ trách", list(names), format_func=lambda u: f"{names[u]} ({u})", key="sa_user")
    eff = a3.date_input("Áp dụng từ ngày", value=today, key="sa_date", format="DD/MM/YYYY")
    if pick:
        now_own = [(c, sales_of(per, c, today)) for c in pick]
        st.caption(" · ".join(f"{c}: {names.get(o, o) or 'chưa gán'}" + ("" if per.get(norm_key(c)) else " (lần đầu: áp cho cả doanh số cũ)")
                              for c, o in now_own))
    if st.button(f"✅ Gán {len(pick)} khách cho {names.get(who, who)}", key="btn_sa_save", type="primary", disabled=not pick):
        try:
            count = save_sales_assignments([dict(customer=c,sales_user=who,effective_date=eff.isoformat()) for c in pick])
            audit("gán sales", "crm_sales_assignments", f"{who}: {', '.join(pick)} từ {eff:%d/%m/%Y}")
            st.toast(f"Đã xử lý {len(pick)} khách, {count} thay đổi.", icon="👤"); st.rerun()
        except Exception as error: st.error(f"Chưa gán Sales: {error}")
    hist = [{"Khách": p["customer"], "Sales": names.get(p["user"], p["user"]), "Từ ngày": p["from"].strftime("%d/%m/%Y") if p["from"] > _dt.date(2001, 1, 1) else "(từ đầu)",
             "Đến ngày": p["to"].strftime("%d/%m/%Y") if p["to"] else "nay", "Ghi chú": safe_str(next((a.get("note") for a in assigns if a.get("id") == p["id"]), "")),
             "Người đổi": safe_str(next((a.get("changed_by") for a in assigns if a.get("id") == p["id"]), ""))}
            for v in per.values() for p in v if not (p["to"] and p["to"] < p["from"])]
    with st.expander(f"📜 Lịch sử phụ trách ({len(hist)} giai đoạn)", expanded=False):
        st.dataframe(pd.DataFrame(hist).sort_values("Khách", kind="stable") if hist else pd.DataFrame(), hide_index=True, width="stretch")

def render_sales_dashboard(orders, year=None):
    """Dashboard › 06 · DOANH SỐ THEO SALES: doanh số / số PO / khách lớn nhất / item bán nhiều nhất + giai đoạn phụ trách từng khách."""
    sec("06 · DOANH SỐ THEO SALES", "Ai bán được bao nhiêu" + (f" · {year}" if year else ""),
        help="Doanh số mỗi PO tính cho Sales phụ trách khách VÀO NGÀY ĐẶT PO (đổi Sales giữa năm thì mỗi người nhận đúng phần giai đoạn của mình). "
             "Gán / đổi Sales: Master data › Khách hàng › ⋯ Công cụ › 👤 Gán Sales phụ trách.")
    assigns, err = load_sales_assignments()
    if err: st.caption("Chưa bật chức năng Sales phụ trách – chạy lại file SUPABASE_MIGRATION.sql trong Supabase."); return
    names = sales_user_names()
    rep = sales_report(orders, sales_periods(assigns), year, names)
    if not rep: st.caption("Chưa có PO khách" + (f" năm {year}" if year else "") + "."); return
    me = CURRENT_USER.get("username") if "CURRENT_USER" in globals() else ""
    mine = next((r for r in rep if r["user"] == me), None)
    if mine:
        st.markdown(f'<div class="crm-kpi"><span class="lbl">Doanh số của bạn{f" năm {year}" if year else ""}</span>'
                    f'<span class="val">{mine["Doanh số"]:,.0f}</span><span class="note good">{mine["Số PO"]} PO · khách lớn nhất: {_esc(mine["Khách lớn nhất"]) or "–"}</span></div>',
                    unsafe_allow_html=True)
    df = pd.DataFrame(rep).drop(columns=["user"])
    total = df["Doanh số"].sum()
    df.insert(2, "Tỷ trọng", [round(v / total * 100, 1) if total else 0 for v in df["Doanh số"]])
    df["Doanh số"] = df["Doanh số"].apply(lambda v: f"{v:,.0f}")
    st.dataframe(df, hide_index=True, width="stretch", height=min(460, 38 + 35 * (len(df) + 1)),
                 column_config={"Doanh số": st.column_config.TextColumn("Doanh số (VND)"),
                                "Tỷ trọng": st.column_config.ProgressColumn("Tỷ trọng", min_value=0, max_value=100, format="%.1f%%"),
                                "Giai đoạn phụ trách": st.column_config.TextColumn("Giai đoạn phụ trách (từ → đến)", width="large")})
    if any(r["user"] == "" for r in rep):
        st.caption("⚠️ Có doanh số '(chưa gán Sales)': khách chưa được gán Sales cho giai đoạn đó.")

def payment_term_days(cust_name, default=30):
    """Số ngày thanh toán theo payment_term của khách (vd '30 days', 'NET 45'), mặc định 30."""
    df_c = pd.DataFrame(fetch_all_rows("crm_customers"))
    if not df_c.empty and "short_name" in df_c.columns and "payment_term" in df_c.columns:
        m = df_c[df_c["short_name"].astype(str).str.lower() == str(cust_name).lower()]
        if not m.empty:
            nums = re.findall(r"\d+", safe_str(m.iloc[0]["payment_term"]))
            if nums: return int(nums[0])
    return default

def load_data(table, order_by="id", ascending=True):
    try:
        df = pd.DataFrame(fetch_all_rows(table))
        
        if not df.empty:
            # Drop cột 'id' nếu không cần thiết
            if table != "crm_tracking" and table != "crm_payments" and 'id' in df.columns: 
                df = df.drop(columns=['id'])
            
            # Sort bằng Pandas nếu có cột order_by
            if order_by in df.columns:
                df = df.sort_values(by=order_by, ascending=ascending)
            
        return df
    except Exception as e:
        # st.error(f"Lỗi load data {table}: {e}") # Có thể uncomment để debug
        return pd.DataFrame()

def extract_excel_images(file_bytes, sheet_index=0):
    """Trả về {số_dòng_excel: bytes_ảnh} cho sheet. Hỗ trợ 3 kiểu chèn ảnh:
    1) Ảnh nổi (Insert Picture)  2) WPS 'ảnh trong ô' =DISPIMG("ID",1)  3) Excel 365 'Place in Cell' (richData).
    Kiểu 2 & 3 openpyxl không đọc được -> đây là lý do ảnh không hiện trên phần mềm."""
    import zipfile, posixpath
    import xml.etree.ElementTree as ET
    out = {}
    try:
        zf = zipfile.ZipFile(io.BytesIO(file_bytes))
    except Exception:
        return out
    names = set(zf.namelist())
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    def rels_of(part):
        d, b = posixpath.split(part)
        rp = posixpath.join(d, "_rels", b + ".rels")
        res = {}
        if rp in names:
            for rel in ET.fromstring(zf.read(rp)):
                tgt = rel.get("Target", "")
                res[rel.get("Id")] = tgt.lstrip("/") if tgt.startswith("/") else posixpath.normpath(posixpath.join(d, tgt))
        return res

    def col_row(ref):
        m = re.match(r"([A-Z]+)(\d+)", ref or "")
        return int(m.group(2)) if m else None

    # Tìm file xml của sheet
    sheet_part = None
    try:
        wbx = ET.fromstring(zf.read("xl/workbook.xml"))
        sheets = [s for s in wbx.iter() if s.tag.endswith("}sheet")]
        rid = sheets[sheet_index].get(f"{{{R_NS}}}id")
        sheet_part = rels_of("xl/workbook.xml").get(rid)
    except Exception:
        pass
    if not sheet_part or sheet_part not in names: return out
    sheet_xml = ET.fromstring(zf.read(sheet_part))
    cells = [c for c in sheet_xml.iter() if c.tag.endswith("}c")]

    # 1) Ảnh nổi: drawing -> twoCellAnchor/oneCellAnchor from.row
    try:
        srels = rels_of(sheet_part)
        for d in sheet_xml.iter():
            if d.tag.endswith("}drawing"):
                dpart = srels.get(d.get(f"{{{R_NS}}}id"))
                if not dpart or dpart not in names: continue
                drels = rels_of(dpart)
                for anc in ET.fromstring(zf.read(dpart)):
                    frm = next((e for e in anc if e.tag.endswith("}from")), None)
                    row_el = next((e for e in (frm if frm is not None else []) if e.tag.endswith("}row")), None)
                    blip = next((e for e in anc.iter() if e.tag.endswith("}blip")), None)
                    if row_el is None or blip is None: continue
                    media = drels.get(blip.get(f"{{{R_NS}}}embed"))
                    if media in names: out.setdefault(int(row_el.text) + 1, zf.read(media))
    except Exception:
        pass

    # 2) WPS DISPIMG
    try:
        if "xl/cellimages.xml" in names:
            crels = rels_of("xl/cellimages.xml"); id2media = {}
            for ci in ET.fromstring(zf.read("xl/cellimages.xml")).iter():
                if ci.tag.endswith("}cellImage"):
                    nv = next((e for e in ci.iter() if e.tag.endswith("}cNvPr")), None)
                    blip = next((e for e in ci.iter() if e.tag.endswith("}blip")), None)
                    if nv is not None and blip is not None:
                        id2media[nv.get("name")] = crels.get(blip.get(f"{{{R_NS}}}embed"))
            for c in cells:
                f = next((e for e in c if e.tag.endswith("}f")), None)
                m = re.search(r'DISPIMG\(\s*"([^"]+)"', (f.text or "") if f is not None else "")
                if m and id2media.get(m.group(1)) in names:
                    out.setdefault(col_row(c.get("r")), zf.read(id2media[m.group(1)]))
    except Exception:
        pass

    # 3) Excel 365 Place in Cell (vm -> metadata -> rich value -> richValueRel -> media)
    try:
        if "xl/richData/rdrichvalue.xml" in names and "xl/richData/richValueRel.xml" in names:
            rv_list = [e for e in ET.fromstring(zf.read("xl/richData/rdrichvalue.xml")) if e.tag.endswith("}rv")]
            rel_ids = [e.get(f"{{{R_NS}}}id") for e in ET.fromstring(zf.read("xl/richData/richValueRel.xml")) if e.tag.endswith("}rel")]
            rrels = rels_of("xl/richData/richValueRel.xml")
            vm_to_rv = {}
            if "xl/metadata.xml" in names:
                md = ET.fromstring(zf.read("xl/metadata.xml"))
                fut = [b for f in md if f.tag.endswith("}futureMetadata") for b in f if b.tag.endswith("}bk")]
                vals = [b for v in md if v.tag.endswith("}valueMetadata") for b in v if b.tag.endswith("}bk")]
                for i, bk in enumerate(vals, start=1):
                    rc = next((e for e in bk if e.tag.endswith("}rc")), None)
                    if rc is None: continue
                    fb = fut[int(rc.get("v"))] if int(rc.get("v")) < len(fut) else None
                    rvb = next((e for e in fb.iter() if e.tag.endswith("}rvb")), None) if fb is not None else None
                    if rvb is not None: vm_to_rv[i] = int(rvb.get("i"))
            for c in cells:
                vm = c.get("vm")
                if not vm: continue
                rv_idx = vm_to_rv.get(int(vm), int(vm) - 1)
                if rv_idx >= len(rv_list): continue
                v = next((e for e in rv_list[rv_idx] if e.tag.endswith("}v")), None)
                if v is None: continue
                rel_idx = int(v.text)
                media = rrels.get(rel_ids[rel_idx]) if rel_idx < len(rel_ids) else None
                if media in names: out.setdefault(col_row(c.get("r")), zf.read(media))
    except Exception:
        pass
    return out

# --- ĐỌC FILE PO / RFQ: tự tìm dòng tiêu đề, chuẩn hóa tên cột, bỏ dòng tổng/dòng trống ---
# Tên cột đã chuẩn hóa (bỏ dấu, bỏ ký tự đặc biệt, bỏ phần trong ngoặc). Thứ tự = độ ưu tiên.
PO_FIELD_KEYS = {
    "code": ["itemcode", "partnumber", "partno", "partnum", "materialcode", "mahang", "masp", "mavattu", "code", "sku", "part", "itemno"],
    "name": ["itemname", "productname", "itemdescription", "description", "tenhang", "tensanpham", "tenvattu", "diengiai", "desc", "name"],
    "specs": ["specs", "spec", "specification", "quycach", "thongso", "model", "specspartnumber", "specpartnumber"],
    "qty": ["qty", "quantity", "soluong", "sl", "qtypcs", "estqty", "estimatedqty", "orderqty", "requestqty", "rfqqty"],
    "unit_price": ["unitprice", "unitpricevnd", "dongia", "dongiavnd", "uprice", "unitcost", "price", "pricevnd"],
    "amount": ["amount", "amountvnd", "amt", "amtvnd", "thanhtien", "thanhtienvnd", "totalprice", "totalamount", "totalvnd", "total"],
    "po_no": ["pono", "ponumber", "sopo", "purchaseorderno", "orderno", "po"],
    "customer": ["customer", "khachhang", "buyer"],
    "leadtime": ["leadtime", "deliverydate", "ngaygiao", "delivery"],
    "po_date": ["podate", "orderdate", "ngaypo", "ngaydathang", "ngaydat", "issuedate"],
}
# File lịch sử giá cũ (Google Sheet / Excel) – xem read_price_history
PRICE_HIST_KEYS = {
    "customer": ["khachhang", "tenkhachhang", "customer", "customername", "client", "kh"],
    "date": ["ngaybaogia", "quotedate", "quotationdate", "ngay", "date", "thoigian", "ngaymua", "podate", "ngaypo", "orderdate"],
    "quote_no": ["sobaogia", "quoteno", "quotationno", "quotationnumber", "sobg", "quoteref", "refno", "quotation", "baogia",
                 "pokh", "pono", "sopo", "ponumber"],
    # File PROFIT CALCULATION (user 23/10): 'PO Unit Price (VND)' = giá bán thật cho khách; 'HEV CODE' = mã hàng; 'P/N' = tên hàng
    "unit_price": ["pounitprice", "pounitpricevnd", "giaban", "giabao", "dongiaban", "giabaokhach", "sellingprice", "salesprice",
                   "quoteprice"] + PO_FIELD_KEYS["unit_price"],
    "code": PO_FIELD_KEYS["code"] + ["hevcode", "pn", "imvcode"], "name": PO_FIELD_KEYS["name"] + ["pn", "partname", "partnamepo"],
    "specs": PO_FIELD_KEYS["specs"], "qty": PO_FIELD_KEYS["qty"],
}

def _norm_header(v):
    return norm_key(v)

def _map_header_row(cells):
    """Map cột theo ĐỘ ƯU TIÊN tên cột (vd có cả 'Item code' và 'Item No.' thì lấy 'Item code' làm mã)."""
    norm = []
    for c in cells:
        s = safe_str(c)
        norm.append({norm_key(s), norm_key(re.sub(r"\(.*?\)", "", s))} - {""})
    m, used = {}, set()
    for field, keys in PO_FIELD_KEYS.items():
        for k in keys:
            idx = next((i for i, hs in enumerate(norm) if k in hs and i not in used), None)
            if idx is not None: m[field] = idx; used.add(idx); break
    # Tên cột dài (form RFQ/báo giá NEXGA: 'Item Description & Detailed Specifications', 'Est. Qty', 'Specs/Part number') -> khớp đầu/cuối tên
    for field, test in (("name", lambda h: h.startswith(("itemdescription", "description", "itemname"))),
                        ("specs", lambda h: h.startswith(("specs", "specification"))), ("qty", lambda h: h.endswith("qty"))):
        if field in m: continue
        idx = next((i for i, hs in enumerate(norm) if i not in used and any(test(h) for h in hs)), None)
        if idx is not None: m[field] = idx; used.add(idx)
    return m

# Dòng ĐIỀU KIỆN THƯƠNG MẠI nằm lẫn dưới bảng hàng ('Bảo hành: 12 tháng', 'Giao hàng tại: …', 'Thời hạn thanh toán: …') – không phải hàng (user 25/10)
TERMS_RE = re.compile(r"^\W*(bảo hành|bao hanh|warranty|guarantee|giao hàng|địa điểm giao|nơi giao|thời gian giao|delivery|"
                      r"thời hạn thanh toán|hình thức thanh toán|điều khoản thanh toán|thanh toán|payment|hiệu lực|validity|valid|"
                      r"điều kiện|xuất xứ|origin|ghi chú|lưu ý|note|remark|giá trên|giá chưa|price (?:is|are|excl|incl))\b[^:：]{0,40}[:：]", re.I)

def is_terms_line(code, name, specs=""):
    """'Bảo hành: 12 tháng', 'Giao hàng tại: Giao hàng tận nơi'… -> True (điều kiện đi kèm, không đưa vào bảng báo giá)."""
    text = " ".join(safe_str(v) for v in (code,name,specs)).strip()
    if not text: return False
    plain = norm_key(text)
    primary=norm_key(safe_str(code) or safe_str(name) or safe_str(specs))
    if primary in {"vat","leadtime","deliverytime","warranty","baohanh","giaohang","payment","paymentterms","dap","ddp","exw","fob","cif","fca","cpt","cip","dpu"}:return True
    if plain in {"dap","ddp","exw","fob","cif","fca","cpt","cip","dpu"}: return True
    if re.match(r"^vat\s+(?:not|incl|excl|exclud|includ)",text,re.I):return True
    if re.match(r"^(?:vat|lead\s*time|delivery\s*time|warranty|bảo hành|thời gian giao hàng)\s*(?:[:：]|\d|$)",text,re.I):return True
    if re.match(r"^(within\s+\d+\s+(?:working\s+)?days?\s+from\b|payment\s*(?:terms?|:)|terms\s*(?:&|and)\s*conditions|authorized\s+signature|thank\s+you\s+for\s+your\s+business)",text,re.I): return True
    return not safe_str(code) and bool(TERMS_RE.match(safe_str(name) or safe_str(specs)))

HDR_WORDS = {k for ks in PO_FIELD_KEYS.values() for k in ks} | {"no", "stt", "item", "partname"}

def table_to_po_lines(raw_rows):
    """raw_rows: list các dòng (list ô). Trả về (DataFrame chuẩn, thông tin header)."""
    def code_cols(row, used):
        """Mọi cột mã khác: 'HEV CODE', 'IMV CODE', 'Customer P/N', 'Mã KH'... (giữ nguyên tên cột làm nhãn)."""
        out = []
        for i, c in enumerate(row):
            k = norm_key(c)
            if i in used or not k: continue
            if k.endswith("code") or k.endswith("pn") or k.endswith("partno") or safe_str(c).strip().lower().startswith("mã"):   # không bắt 'Maker', 'Material'
                out.append((i, safe_str(c).replace("\n", " ").strip()))
        return out
    hdr_idx, hmap, extra = None, {}, []
    for i, row in enumerate(raw_rows[:40]):
        m = _map_header_row(row)
        ex = code_cols(row, set(m.values()))
        if "code" not in m and ex: m["code"] = ex[0][0]                 # không có cột 'Item code' -> lấy cột mã đầu tiên (vd HEV CODE)
        if ("code" in m or "name" in m or "specs" in m) and "qty" in m:
            hdr_idx, hmap = i, m
            main_lbl = safe_str(row[m["code"]]).replace("\n", " ").strip() if "code" in m else ""
            extra = [(j, lbl) for j, lbl in code_cols(row, set(m.values()))]
            if main_lbl: extra = [(m["code"], main_lbl)] + extra
            break
    if hdr_idx is None: return pd.DataFrame(), {}
    # Specs = Part number (user 24/10): cột Part No / P/N chưa dùng làm Specs -> đưa vào Specs (vẫn giữ làm mã nếu không có cột mã khác)
    PN_KEYS = ("partnumber", "partno", "partnum", "pn")
    hrow = raw_rows[hdr_idx]
    pn_col = None if "specs" in hmap else next((j for j, c in enumerate(hrow) if norm_key(c) in PN_KEYS or norm_key(re.sub(r"\(.*?\)", "", safe_str(c))) in PN_KEYS), None)
    out = []
    for row in raw_rows[hdr_idx + 1:]:
        get = lambda f: safe_str(row[hmap[f]]) if f in hmap and hmap[f] < len(row) else ""
        code, name, specs = get("code"), get("name"), get("specs")
        if pn_col is not None and pn_col < len(row) and not specs: specs = safe_str(row[pn_col])
        codes = {lbl: safe_str(row[j]) for j, lbl in extra if j < len(row) and safe_str(row[j])}
        if any(norm_key(x).startswith(("total", "grandtotal", "tongcong")) for x in row) and not to_float(get("qty")) and not specs: break   # dòng TOTAL -> hết bảng hàng
        if not (code or name or specs or codes): continue          # dòng tổng / dòng trống / chữ ký
        if all(norm_key(x) in HDR_WORDS for x in (code, name, specs) if x): continue      # tiêu đề bảng lặp lại (sang trang)
        if any(_norm_header(x) in ("total", "tongcong", "tong", "subtotal", "grandtotal", "vat", "cong")
               or _norm_header(x).startswith(("grandtotal", "subtotal", "tongcong")) for x in (code, name, specs)): continue
        qty, price, amt = to_float(get("qty")), to_float(get("unit_price")), to_float(get("amount"))
        if is_terms_line(code, name, specs): continue
        if price == 0 and amt > 0 and qty > 0: price = round(amt / qty, 2)     # PO chỉ ghi Thành tiền
        out.append({"code": code, "name": name, "specs": specs, "qty": qty,
                    "unit_price": price, "po_no": re.sub(r"^(số|so|no)\s*[:.]\s*", "", get("po_no"), flags=re.I).strip(),
                    "customer": get("customer"), "leadtime": get("leadtime"), "po_date": get("po_date"), "codes": codes})
    return pd.DataFrame(out), hmap

def read_entity_quote_file(data, fname=""):
    """File báo giá ĐÃ LÀM của pháp nhân (form QUOTE-<PN>, vd QT-NOZZLE... của NEXGA) -> [{sheet, quote_no, date, customer, entity, lines}].
    Bảng hàng đọc như RFQ (table_to_po_lines); số BG / ngày / khách lấy theo NHÃN ô phía trên ('Quotation No.: 123', 'Customer:' | giá trị).
    Pháp nhân: tiền tố số BG -> tên PN trong phần đầu form (vd 'Supplier name: Nexga Co.,ltd') -> tên file."""
    wb = load_workbook(io.BytesIO(data), data_only=True)
    keys = {f: QF_LABELS[f][0] for f in ("quote_no", "date", "customer")}
    out = []
    for ws in wb.worksheets:
        raw = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
        df, _ = table_to_po_lines([[safe_str(v) for v in r] for r in raw])
        if df.empty: continue
        df = df[(df["qty"] > 0) | (df["unit_price"] > 0)]
        if df.empty: continue
        info, top = {}, []
        for i, r in enumerate(raw[:40]):
            for j, v in enumerate(r):
                t = safe_str(v).strip()
                if not t or isinstance(v, (int, float, datetime)): continue
                top.append(t)
                mt = re.match(r"^(.*?)\s*[:：]\s*(.*)$", t, re.S)
                lab, val = (mt.group(1), mt.group(2).strip()) if mt else (t, "")
                if not val:                                         # nhãn riêng 1 ô -> ô có giá trị kế bên phải (bỏ ô trống / ô gộp)
                    val = next((x for x in r[j + 1:] if safe_str(x).strip()), "")
                if norm_key(lab) in ("quoteto", "billto", "kinhguiden") and i + 1 < len(raw):
                    info.setdefault("customer", next((safe_str(x) for x in raw[i + 1] if safe_str(x).strip()), "")); continue
                for f, ks in keys.items():
                    if f not in info and norm_key(lab) in ks and safe_str(val).strip(): info[f] = val
        d = _cell_date(info.get("date")) if info.get("date") is not None else None
        q = safe_str(info.get("quote_no")).strip()
        ent = next((e for e in ENTITIES if q.upper().startswith(e + "-")), "") or \
              next((e for e in ENTITIES if any(re.search(rf"\b{e}\b", t, re.I) for t in top)), "") or \
              next((e for e in ENTITIES if re.search(rf"(?<![A-Z]){e}(?![A-Z])", safe_str(fname).upper())), "")
        out.append({"sheet": ws.title, "quote_no": q, "date": d.strftime("%Y-%m-%d") if d else "", "customer": safe_str(info.get("customer")).strip(),
                    "entity": ent, "lines": df.to_dict("records")})
    wb.close()
    return out

def entity_quote_records(q, entity, customer, quote_no, batch_id, user=""):
    """1 báo giá đọc từ file -> bản ghi crm_quotations_log (giá bán; không có giá mua). Pháp nhân lưu trong config_data.entity."""
    cfg = json.dumps({"source": "import_entity", "entity": entity, "sheet": q.get("sheet"), "quote_type": "new"}, ensure_ascii=False)
    d = q.get("date") or datetime.now().strftime("%Y-%m-%d")
    return [{"history_id": batch_id, "date": d, "quote_no": quote_no, "customer": customer,
             "item_code": safe_str(ln.get("code")), "item_name": safe_str(ln.get("name")), "specs": safe_str(ln.get("specs")),
             "qty": to_float(ln.get("qty")) or 1.0, "unit_price": to_float(ln.get("unit_price")),
             "total_price_vnd": round(to_float(ln.get("unit_price")) * (to_float(ln.get("qty")) or 1.0), 0),
             "leadtime": safe_str(ln.get("leadtime")), "created_by": user, "config_data": cfg} for ln in q.get("lines", [])]

def rfq_auto_header(fobj, customers, cust_name="", quote_no="", entity=""):
    """Form RFQ/báo giá khách gửi -> {customer (short_name CRM), quote_no} để điền khi người dùng CHƯA chọn/gõ (chỉ upload + chọn PN)."""
    out = {}
    name = safe_str(getattr(fobj, "name", ""))
    if not safe_str(cust_name) and name.lower().endswith((".xlsx", ".xlsm")):
        try:
            for q in read_entity_quote_file(fobj.getvalue(), name):
                c = match_customer_name(q.get("customer"), customers) if q.get("customer") else ""
                if c: out["customer"] = c; break
        except Exception: pass
    if not safe_str(quote_no).strip() and entity:
        stem = re.sub(r"\.(xlsx|xlsm|xls|csv|pdf)$", "", name, flags=re.I)
        stem = re.sub(r"^(QT|RFQ|QUOTE|QUOTATION|BG)[-_ ]+", "", stem, flags=re.I)
        stem = re.sub(r"[-_ ]*\d{6,}$", "", stem).strip(" -_") or "BG"
        out["quote_no"] = entity_quote_no(entity, stem[:40])
    return out

def po_file_date(vals):
    """Ngày PO đầu tiên đọc được trong cột 'PO date' của file (chuỗi / serial Excel) -> date, không có -> None."""
    for v in vals:
        s = safe_str(v)
        d = parse_po_date(s) or (parse_po_date(to_float(s)) if re.fullmatch(r"\d{5}(\.0+)?", s) else None)
        if d: return d
    return None

def wrap_join(a, b):
    """Nối 2 mảnh chữ bị xuống dòng trong 1 ô: mã/specs bị cắt giữa chừng ('N5100548' + '43AA=VQ') nối liền, chữ thường cách 1 dấu cách."""
    a, b = safe_str(a).strip(), safe_str(b).strip()
    if not a or not b: return a or b
    ta, tb = a.split()[-1], b.split()[0]
    glue = ta[-1] in "-=/_.+:#" or tb[0] in "-=/_.+:#" or (re.search(r"\d", ta) and re.search(r"\d", tb) and len(ta) >= 4)
    return a + ("" if glue else " ") + b

def wrap_cell(v):
    """Ô bảng PDF/Word có xuống dòng ('\n') -> 1 dòng (mã bị cắt giữa chừng nối liền)."""
    out = ""
    for part in safe_str(v).splitlines(): out = wrap_join(out, part)
    return out

PO_TOTAL_RE = re.compile(r"^(?:(?:sub\s*|grand\s*)?total\b|vat\s*(?:[(:%\d]|$|not\b|incl|excl)|tổng|cộng\b|amount\s+in\s+words|bằng chữ)", re.I)

def _pdf_words_rows(page, gap=5.0):
    """Bảng PDF không kẻ khung: gom chữ thành dòng, gom chữ sát nhau thành ô, rồi xếp ô vào cột theo tọa độ dòng tiêu đề.
    1 dòng hàng có ô xuống nhiều dòng (mã/specs dài) -> gộp lại 1 dòng (user 30/10): dòng mới bắt đầu ở dòng có STT
    (không có cột STT thì dòng có Q'ty) hoặc sau đường kẻ ngang; gặp dòng Tổng/VAT/điều khoản -> hết bảng."""
    words = sorted(page.extract_words() or [], key=lambda w: (w["top"], w["x0"]))
    lines = []
    for w in words:                                            # gom theo khoảng cách dọc (không cắt cứng theo top/3)
        if lines and abs(w["top"] - lines[-1]["top"]) <= 3:
            lines[-1]["ws"].append(w); lines[-1]["bottom"] = max(lines[-1]["bottom"], w["bottom"])
        else: lines.append({"top": w["top"], "bottom": w["bottom"], "ws": [w]})
    try: rules = sorted(e["top"] for e in page.edges if e.get("orientation") == "h" and e["x1"] - e["x0"] > 60)
    except Exception: rules = []
    rows, col_x, hmap, stt, cur, nums = [], None, {}, None, None, set()
    for ln in lines:
        cells = []
        for w in sorted(ln["ws"], key=lambda w: w["x0"]):
            if cells and w["x0"] - cells[-1]["x1"] < gap:
                cells[-1]["text"] += " " + w["text"]; cells[-1]["x1"] = w["x1"]
            else: cells.append({"x0": w["x0"], "x1": w["x1"], "text": w["text"]})
        if col_x is None:
            m = _map_header_row([c["text"] for c in cells])
            if ("code" in m or "name" in m) and "qty" in m:
                col_x = [c["x0"] for c in cells]; rows.append([c["text"] for c in cells]); hmap = m
                stt = next((i for i, c in enumerate(cells) if norm_key(c["text"]) in ("", "no", "stt", "sn", "nr") and i not in m.values()), None)
                if stt is not None and norm_key(cells[stt]["text"]) == "" and cells[stt]["text"].strip() != "#": stt = None
                nums = {m[f] for f in ("qty", "unit_price", "amount") if f in m}
            continue
        row = [""] * len(col_x)
        for c in cells:   # cột = cột tiêu đề chồng lấn nhiều nhất (số canh phải dài hơn tiêu đề không bị lệch sang cột trái)
            ov = [min(c["x1"], col_x[i + 1] if i + 1 < len(col_x) else 1e9) - max(c["x0"], x) for i, x in enumerate(col_x)]
            idx = max(range(len(col_x)), key=lambda i: ov[i]) if max(ov) > 0 else max([i for i, x in enumerate(col_x) if x <= c["x0"] + 3] or [0])
            row[idx] = (row[idx] + " " + c["text"]).strip()
        txt = " ".join(x for x in row if x)
        if PO_TOTAL_RE.match(txt) or is_terms_line("", txt): break     # hết bảng hàng (Tổng / VAT / điều khoản)
        anchor = bool(row[stt]) if stt is not None else bool(row[hmap["qty"]])
        ruled = cur is not None and any(cur["bottom"] - 1 <= y <= ln["top"] + 1 for y in rules)
        if cur is None or ruled or (anchor and cur["anchor"]):
            cur = {"row": row, "anchor": anchor, "bottom": ln["bottom"]}; rows.append(row)
        else:                                                  # dòng chữ xuống dòng của dòng hàng phía trên -> nối vào
            for i, v in enumerate(row):     # ô số (STT, SL, giá, tiền) đã có thì giữ, không nối chữ số
                cur["row"][i] = cur["row"][i] if cur["row"][i] and (i == stt or i in nums) else wrap_join(cur["row"][i], v)
            cur["anchor"] = cur["anchor"] or anchor; cur["bottom"] = ln["bottom"]
    return rows

# --- OCR CHO PO DẠNG SCAN / ẢNH CHỤP (Tesseract) ---
OCR_UNITS = r"EA|PCS|PC|SET|SETS|UNIT|UNITS|CÁI|CAI|BỘ|BO|CHIẾC|CHIEC|M|MET|MÉT|KG|ROLL|BOX|HỘP|HOP|CUỘN|CUON|PAIR|LOT|TẤM|TAM|CÂY|CAY"
OCR_NUM = r"\d{1,3}(?:[.,]\d{3})+|\d+"
OCR_ROW_RE = re.compile(rf"(?P<qty>\d+(?:[.,]\d+)?)\s*[|\]\[!l}}{{)(:;'\"]{{0,2}}\s*(?P<unit>{OCR_UNITS})\b[^\d]{{0,6}}(?P<price>{OCR_NUM})\s*[^\d]{{0,6}}(?P<amt>{OCR_NUM})\s*\S{{0,3}}$", re.I)
OCR_CODE_RE = re.compile(r"(?<![\w_])([A-Za-z0-9>]{3,}(?:-[A-Za-z0-9ịỊ]{2,}){1,3})(?![\w_])")

def find_tesseract():
    """Tìm tesseract: secrets 'tesseract_cmd' -> thư mục cài mặc định Windows -> PATH (Linux/Streamlit Cloud)."""
    import shutil, os as _os
    cands = []
    try: cands.append(str(st.secrets.get("tesseract_cmd", "")))
    except Exception: pass
    cands += [r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe", shutil.which("tesseract") or ""]
    return next((c for c in cands if c and _os.path.exists(c)), None)

def _ocr_num(s): return float(re.sub(r"[.,](?=\d{3}\b)", "", s).replace(",", "."))

def _ocr_variants(pil_img):
    """Các cách xử lý ảnh khác nhau (mỗi cách đọc tốt dòng khác nhau) -> dùng để 'bỏ phiếu'."""
    import numpy as _np
    from PIL import Image as _Image
    rgb = _np.asarray(pil_img.convert("RGB"))
    gray = _np.asarray(pil_img.convert("L"))
    def otsu(a):
        hist = _np.bincount(a.ravel(), minlength=256).astype(float); tot = a.size
        w = _np.cumsum(hist); mu = _np.cumsum(hist * _np.arange(256)); mt = mu[-1]
        with _np.errstate(divide="ignore", invalid="ignore"):
            sb = (mt * w / tot - mu) ** 2 / (w * (tot - w))
        th = int(_np.nanargmax(sb)); return _Image.fromarray(((a > th) * 255).astype(_np.uint8))
    yield otsu(gray)                                  # nhị phân: bỏ nền xám
    yield otsu(rgb.max(axis=2).astype(_np.uint8))     # bỏ màu con dấu đỏ/xanh
    yield _Image.fromarray(gray)

def _code_shape(c): return re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", c))

def _snap_code_to_shape(c, shape):
    """Sửa lỗi OCR theo 'dạng mã' chung: O->0, I->1, S->5... ở vị trí số và ngược lại; thêm lại dấu '-'."""
    raw = re.sub(r"[^A-Z0-9]", "", c.upper()); flat = shape.replace("-", "")
    if len(raw) != len(flat): return None
    to_d = {"O": "0", "D": "0", "Q": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6", "T": "7"}
    to_a = {v: k for k, v in {"O": "0", "I": "1", "S": "5", "B": "8", "Z": "2", "G": "6"}.items()}
    out = []
    for ch, s in zip(raw, flat):
        if s == "9": ch = to_d.get(ch, ch)
        else: ch = to_a.get(ch, ch)
        if (s == "9") != ch.isdigit(): return None
        out.append(ch)
    res, k = "", 0
    for s in shape:
        if s == "-": res += "-"
        else: res += out[k]; k += 1
    return res

def ocr_po_images(images, known_codes=None, lang=None):
    """OCR ảnh PO -> (DataFrame dòng hàng, thông báo). Nhận dòng hàng theo cụm SL-ĐVT-Đơn giá-Thành tiền,
    chỉ giữ dòng có SL x Đơn giá = Thành tiền; nhiều cách xử lý ảnh bỏ phiếu chọn mã hàng; đối chiếu dòng TOTAL."""
    import difflib
    try: import pytesseract
    except ImportError: return pd.DataFrame(), "⚠️ Chưa cài pytesseract (pip install pytesseract) nên chưa OCR được."
    cmd = find_tesseract()
    if not cmd: return pd.DataFrame(), "⚠️ Chưa cài Tesseract OCR trên máy chủ (Windows: C:\\Program Files\\Tesseract-OCR; Streamlit Cloud: thêm 'tesseract-ocr' và 'tesseract-ocr-vie' vào packages.txt)."
    pytesseract.pytesseract.tesseract_cmd = cmd
    if lang is None:
        try: lang = "vie+eng" if "vie" in pytesseract.get_languages(config="") else "eng"
        except Exception: lang = "eng"
    rows, order, total, first_text = {}, [], None, ""
    def _all_variants(img):
        yield from _ocr_variants(img)
        # Vòng 2 (chỉ khi chưa khớp TOTAL): phóng to ảnh -> đọc được thêm dòng chữ nhỏ/bị dấu đè
        from PIL import Image as _Image
        big = img.resize((int(img.width * 1.35), int(img.height * 1.35)), _Image.LANCZOS)
        yield from _ocr_variants(big)
    for page_no, img in enumerate(images):
        for vi, vimg in enumerate(_all_variants(img)):
            txt = pytesseract.image_to_string(vimg, lang=lang, config="--psm 6")
            if page_no == 0 and vi == 0: first_text = txt
            for line in txt.splitlines():
                line = line.strip()
                mt = re.search(rf"^(?:SUB\s*)?TOTAL\s*[:]?\s*({OCR_NUM})\s*$", line, re.I)
                if mt and total is None: total = _ocr_num(mt.group(1))
                m = OCR_ROW_RE.search(line)
                if not m: continue
                q, p, a = _ocr_num(m["qty"]), _ocr_num(m["price"]), _ocr_num(m["amt"])
                if q <= 0 or abs(q * p - a) > max(1.0, a * 0.0005): continue     # kiểm tra chéo
                key = (page_no, q, p, a)
                head = line[:m.start()]
                codes = [c.upper() for c in OCR_CODE_RE.findall(head) if "_" not in c]
                if key not in rows:
                    rows[key] = {"codes": [], "head": head, "unit": m["unit"]}; order.append(key)
                rows[key]["codes"] += codes
            got = sum(k[3] for k in rows)
            all_shapes = [_code_shape(c) for r in rows.values() for c in r["codes"] if re.search(r"\d", c)]
            dom = max(set(all_shapes), key=all_shapes.count) if all_shapes else None
            codes_ok = (not dom) or all(any(_code_shape(c) == dom for c in r["codes"]) or
                                        any(_snap_code_to_shape(c, dom) for c in r["codes"]) for r in rows.values())
            if total and abs(got - total) < 1 and codes_ok and vi >= 0 and page_no == len(images) - 1:
                break   # đủ dòng, tổng khớp, mã hợp lệ -> dừng sớm cho nhanh
    if not rows:
        return pd.DataFrame(), "⚠️ OCR không nhận ra dòng hàng nào (ảnh mờ/nghiêng?). Hãy dùng file Excel của PO."
    all_shapes = [_code_shape(c) for r in rows.values() for c in r["codes"] if re.search(r"\d", c)]
    dom = max(set(all_shapes), key=all_shapes.count) if all_shapes else None
    # known_codes: list mã hoặc list (mã, đơn giá đã báo) -> {mã_phẳng: (mã, {giá})}
    known = {}
    for k in (known_codes or []):
        code_k, price_k = (k if isinstance(k, (tuple, list)) else (k, None))
        if not safe_str(code_k): continue
        ent = known.setdefault(re.sub(r"[^A-Z0-9]", "", str(code_k).upper()), (str(code_k), set()))
        if price_k: ent[1].add(round(float(price_k)))
    out = []
    for key in order:
        r = rows[key]; votes = {}
        for c in r["codes"]:
            if dom and _code_shape(c) == dom: votes[c] = votes.get(c, 0) + 2        # đọc đúng nguyên dạng: 2 phiếu
            elif dom:
                fixed = _snap_code_to_shape(c, dom)
                if fixed: votes[fixed] = votes.get(fixed, 0) + 1                    # phải sửa lỗi OCR: 1 phiếu
        if not votes:
            for c in r["codes"]:
                if re.search(r"\d", c): votes[c] = votes.get(c, 0) + 1
        code = max(votes, key=votes.get) if votes else ""
        # Khớp gần đúng với mã đã có trong Kho/Lịch sử báo giá – THẬN TRỌNG vì mã 'anh em' (…-003 / …-004) rất giống nhau
        if code and known:
            flat = re.sub(r"[^A-Z0-9]", "", code)
            if flat in known: code = known[flat][0]
            else:
                sims = sorted(((difflib.SequenceMatcher(None, flat, kf).ratio(), kf) for kf in known), reverse=True)
                same_price = [kf for s, kf in sims if s >= 0.8 and round(key[2]) in known[kf][1]]
                exact_votes = sum(1 for c in r["codes"] if dom and _code_shape(c) == dom and c == code)
                if same_price: code = known[same_price[0]][0]                         # giống mã + trùng đơn giá đã báo
                elif sims and sims[0][0] >= 0.9 and exact_votes == 0 and (len(sims) == 1 or sims[1][0] < sims[0][0] - 0.05):
                    code = known[sims[0][1]][0]                                        # mã OCR yếu, chỉ 1 ứng viên rõ ràng
        name = r["head"]
        for c in r["codes"]: name = name.replace(c, " ").replace(c.lower(), " ")
        name = re.sub(r"\b[A-Z]{2,}\d{6,}_?\w*", " ", name)            # bỏ Req.No (SMD1061524118_D001...)
        name = re.sub(r"[|\[\]{}_()]+", " ", name)
        keep = []
        for tok in name.split():
            t_up = tok.upper()
            if re.fullmatch(r"D\d{3}", t_up): continue                    # đuôi Req.No bị xuống dòng (D001)
            if len(re.sub(r"\W", "", tok)) <= 1 and not keep: continue    # rác 1 ký tự ở đầu
            if re.fullmatch(r"\d{1,3}", tok) and not keep: continue       # số thứ tự dòng
            if code and re.search(r"\d", tok) and "-" in tok and difflib.SequenceMatcher(None, t_up, code).ratio() >= 0.45: continue  # mảnh mã đọc lỗi
            keep.append(tok)
        name = re.sub(r"\s{2,}", " ", " ".join(keep)).strip(" -—:;,.?")
        out.append({"code": code, "name": name, "specs": "", "qty": key[1], "unit_price": key[2], "po_no": "",
                    "customer": "", "leadtime": "", "amount": key[3], "ocr": True})
    df = pd.DataFrame(out)
    # Số PO & bên mua từ phần đầu trang
    m = re.search(r"P\.?\s*O\.?\s*(?:No|Number|số)\.?\s*[:#]?\s*([A-Z0-9][A-Z0-9/\-_.]{3,})", first_text, re.I)
    if m: df["po_no"] = m.group(1).strip(" .")
    mb = re.search(r"(?:Buyer|Bên mua|Purchaser)\s*[:]?\s*(.+)", first_text, re.I)
    if mb: df["customer"] = mb.group(1).strip()
    got = df["amount"].sum()
    if total:
        msg = (f"🔎 OCR đọc {len(df)} dòng – tổng {fmt_num(got)} KHỚP dòng TOTAL trên PO. Vẫn nên rà lại mã/tên hàng."
               if abs(got - total) < 1 else
               f"⚠️ OCR đọc {len(df)} dòng – tổng {fmt_num(got)} ≠ TOTAL trên PO {fmt_num(total)} → có dòng bị sót, hãy kiểm tra & bổ sung tay.")
    else:
        msg = f"🔎 OCR đọc {len(df)} dòng (tổng {fmt_num(got)}; không thấy dòng TOTAL để đối chiếu) – hãy rà lại."
    return df.drop(columns=["amount"]), msg

def pdf_to_images(data, dpi=300, max_pages=5):
    import pdfplumber
    imgs = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for pg in pdf.pages[:max_pages]:
            imgs.append(pg.to_image(resolution=dpi).original.convert("RGB"))
    return imgs

def office_po_pdf(data,extension):
    import subprocess,tempfile
    from pathlib import Path
    if extension not in (".doc",".docx",".odt",".rtf"):return None
    exe=find_soffice()
    if not exe:return None
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);src=root/('po'+extension);src.write_bytes(data)
        result=subprocess.run([exe,"--headless","--norestore","-env:UserInstallation="+(root/'profile').as_uri(),"--convert-to","pdf","--outdir",folder,str(src)],capture_output=True,timeout=90)
        return (root/'po.pdf').read_bytes() if result.returncode==0 and (root/'po.pdf').exists() else None

def read_po_file(fobj, known_codes=None):
    """Đọc Excel/CSV/PDF(có chữ). Trả về (DataFrame dòng hàng, thông báo)."""
    name = fobj.name.lower(); data = fobj.getvalue()
    try:
        if name.endswith((".xlsx", ".xls")):
            raw = pd.read_excel(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
        elif name.endswith(".csv"):
            raw = pd.read_csv(io.BytesIO(data), header=None, dtype=str).fillna("").values.tolist()
        elif name.endswith((".docx",".doc",".odt",".rtf")):
            if name.endswith('.docx'):
                import zipfile,xml.etree.ElementTree as ET
                with zipfile.ZipFile(io.BytesIO(data)) as doc:
                    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    tree=ET.fromstring(doc.read('word/document.xml'))
                    tables=[]
                    for table in tree.findall('.//w:tbl',ns):
                        raw=[[" ".join(x for x in ("".join(t.text or '' for t in para.findall('.//w:t',ns)).strip() for para in cell.findall('.//w:p',ns)) if x) for cell in row.findall('w:tc',ns)] for row in table.findall('w:tr',ns)]
                        found,_=table_to_po_lines(raw)
                        if not found.empty:tables.append(found)
                    if tables:return pd.concat(tables,ignore_index=True),""
            converted=office_po_pdf(data,'.'+name.rsplit('.',1)[1])
            if not converted:return pd.DataFrame(),"⚠️ Chưa đọc được Word này. Có thể tải PDF/ảnh tương ứng; file gốc vẫn được giữ đính kèm."
            proxy=io.BytesIO(converted);proxy.name='po.pdf'
            return read_po_file(proxy,known_codes)
        elif name.endswith((".png", ".jpg", ".jpeg",".webp",".bmp",".tif",".tiff")):   # ảnh chụp PO -> OCR
            from PIL import Image as _Image
            try: return ocr_po_images([_Image.open(io.BytesIO(data)).convert("RGB")], known_codes)
            except Exception as e: return pd.DataFrame(), f"⚠️ Lỗi OCR ảnh {fobj.name}: {e}"
        elif name.endswith(".pdf"):
            try: import pdfplumber
            except ImportError: return pd.DataFrame(), "⚠️ Chưa cài pdfplumber (pip install pdfplumber) nên chưa đọc được PDF."
            raw, raw_words, has_text = [], [], False
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                for pg in pdf.pages:
                    has_text = has_text or bool((pg.extract_text() or "").strip())
                    for t in pg.extract_tables(): raw.extend([[wrap_cell(c) for c in r] for r in t])
                    raw_words.extend(_pdf_words_rows(pg))     # bảng không kẻ khung
            if not has_text:   # PDF scan -> OCR
                try: return ocr_po_images(pdf_to_images(data), known_codes)
                except Exception as e: return pd.DataFrame(), f"⚠️ Lỗi OCR file {fobj.name}: {e}"
            df, _ = table_to_po_lines(raw)
            if df.empty: raw = raw_words
        else:
            return pd.DataFrame(), ""
    except Exception as e:
        return pd.DataFrame(), f"⚠️ Lỗi đọc file {fobj.name}: {e}"
    df, hmap = table_to_po_lines(raw)
    if df.empty and name.endswith((".xlsx", ".xls")):                 # sheet đầu không có bảng (vd sheet DIRECT ẩn của form NEXGA) -> thử sheet khác, sheet đang hiện trước
        try:
            sheets = pd.read_excel(io.BytesIO(data), header=None, dtype=str, sheet_name=None)
            order = list(sheets)
            try:
                wb = load_workbook(io.BytesIO(data), read_only=True)
                vis = {ws.title for ws in wb.worksheets if ws.sheet_state == "visible"}; act = wb.active.title if wb.active else ""; wb.close()
                order.sort(key=lambda t: (t != act, t not in vis))
            except Exception: pass
            for t in order[:12]:
                df, hmap = table_to_po_lines(sheets[t].fillna("").values.tolist())
                if not df.empty: break
        except Exception: pass
    if df.empty: return df, f"⚠️ {fobj.name}: không tìm thấy bảng hàng (cần cột Item code/Item name và Q'ty)."
    return df, ""

# ĐẶT HÀNG NCC (user 24/10): xuất PO NCC xong -> trong 24h người phụ trách phải XÁC NHẬN đã đặt hàng với NCC, quá hạn -> cảnh báo 'quên đặt hàng'
ORDER_WAIT = "Chờ đặt hàng"
ORDER_CONFIRM_HOURS = 24
ORDER_SOON_HOURS = 4          # còn ≤ 4h tới hạn xác nhận -> cảnh báo sớm (chip cam)

def upsert_tracking(po_no, partner, order_type, status, eta):
    """Tạo dòng tracking nếu chưa có; nếu đã có thì chỉ cập nhật ETA (giữ nguyên trạng thái đang theo dõi)."""
    exists = [r for r in fetch_all_rows("crm_tracking") if safe_str(r.get("po_no")).upper() == safe_str(po_no).upper()]
    if exists:
        db_update("crm_tracking", {"eta": eta, "partner": partner}, "po_no", exists[0]["po_no"])
    else:
        db_insert("crm_tracking", [{"po_no": po_no, "partner": partner, "status": status, "order_type": order_type,
                                    "last_update": datetime.now().strftime("%d/%m/%Y"), "eta": eta,
                                    "created_ts": datetime.utcnow().isoformat(timespec="seconds")}])

def order_pending(trk, now_utc=None):
    """PO NCC còn 'Chờ đặt hàng': [(dòng, số giờ đã chờ)]. Mốc = created_ts (app ghi) hoặc created_at (Supabase tự ghi)."""
    now_utc = now_utc or datetime.utcnow()
    out = []
    for r in trk:
        if safe_str(r.get("order_type")) != "NCC" or safe_str(r.get("status")) != ORDER_WAIT: continue
        s = safe_str(r.get("created_ts")) or safe_str(r.get("created_at"))
        try: t0 = datetime.fromisoformat(s.replace("Z", "+00:00")[:19])
        except ValueError: t0 = None
        out.append((r, (now_utc - t0).total_seconds() / 3600 if t0 else 0.0))
    return out

# SỐ PO NCC KÍN (user 26/10): duy nhất, không lộ khách / NCC / PO khách. NCC ghi số này trên kiện, packing list, hóa đơn
# -> nhận hàng gõ số là ra PO khách. Dạng P26-K7M3X-Q: năm + 5 ký tự ngẫu nhiên + 1 ký tự kiểm tra (sai 1 ký tự / đảo 2 ký tự -> báo).
PN_ALPHA = "23456789ABCDEFGHJKLMNPQRSTUVWXY"   # 31 ký tự (số nguyên tố): bỏ 0/O/1/I/Z dễ nhầm

def pn_check(body):
    return PN_ALPHA[sum((i + 1) * PN_ALPHA.index(c) for i, c in enumerate(body)) % len(PN_ALPHA)]

def pn_new(taken=(), yy=None):
    import secrets as _sec
    yy = yy or datetime.now().strftime("%y"); taken = {safe_str(t).upper() for t in taken}
    while True:
        body = "".join(_sec.choice(PN_ALPHA) for _ in range(5))
        pn = f"P{yy}-{body}-{pn_check(yy + body)}"
        if pn not in taken: return pn

PN_SEQ_RE = re.compile(r"([A-Z][A-Z0-9]{1,7})-([A-Z2-9]{5})-(\d{1,2})-(\d{1,2})")   # SKM482-K7M3X-1-3

def pn_seq(code, core, i, n):
    """Số PO NCC theo thứ tự (user 26/10): <mã NCC>-<mã đơn chung của PO khách>-<thứ tự>-<tổng số PO NCC>, vd SKM482-K7M3X-1-3."""
    return f"{code}-{core}-{i}-{n}"

def pn_core_new(taken_cores):
    import secrets as _sec
    while True:
        c = "".join(_sec.choice(PN_ALPHA) for _ in range(5))
        if c not in taken_cores: return c

def pn_parse(s):
    """Số PO NCC hợp lệ -> dạng chuẩn, sai -> ''. Dạng thứ tự SKM482-K7M3X-1-3, hoặc số kín P26-XXXXX-C
    (chấp nhận thiếu gạch / khoảng trắng / chữ thường)."""
    t = re.sub(r"\s", "", safe_str(s).upper())
    if PN_SEQ_RE.fullmatch(t): return t
    m = re.fullmatch(r"P(\d{2})([A-Z0-9]{5})([A-Z0-9])", re.sub(r"[\s\-_.]", "", safe_str(s).upper()))
    if not m or any(c not in PN_ALPHA for c in m[2] + m[3]) or pn_check(m[1] + m[2]) != m[3]: return ""
    return f"P{m[1]}-{m[2]}-{m[3]}"

def ncc_links(supp_rows):
    """{PO NCC: (PO khách, khách)} từ db_supplier_orders – nối PO NCC <-> PO khách bằng cột, không dựa vào tiền tố số PO."""
    return {safe_str(r.get("po_number")).upper(): (safe_str(r.get("customer_po")).upper(), safe_str(r.get("customer")))
            for r in supp_rows if safe_str(r.get("po_number"))}

TRACK_STATUS_VI = {"Ordered": "Đã đặt hàng", "Shipping": "Đang vận chuyển", "Arrived": "Hàng đã về kho", "Delivered": "Đã giao",
                   "Waiting": "Chờ hàng về"}
def track_status_vi(status, otype=""):
    """Nhãn tiếng Việt cho trạng thái Tracking (DB giữ mã tiếng Anh). PO NCC: Waiting = Chờ đặt hàng (gộp 1)."""
    s_ = safe_str(status)
    if otype == "NCC" and s_ in ("", "Waiting", ORDER_WAIT): return ORDER_WAIT
    return TRACK_STATUS_VI.get(s_, s_)

NCC_STATE_OPTS = ["Chờ đặt hàng", "Đã đặt hàng", "Đang vận chuyển", "Đã về kho", "Đã giao khách", "Chưa có tracking"]
def ncc_state_label(tr):
    """Trạng thái PO NCC theo Tracking (Ordered/Shipping/…) -> nhãn tiếng Việt dùng cho lọc & bảng."""
    st_ = safe_str((tr or {}).get("status"))
    if not tr: return "Chưa có tracking"
    return {"Ordered": "Đã đặt hàng", "Shipping": "Đang vận chuyển", "Arrived": "Đã về kho", "Delivered": "Đã giao khách"}.get(
        st_, "Chờ đặt hàng" if st_ in ("", ORDER_WAIT, "Waiting") else st_)

def ncc_children(trk, links):
    """{PO khách (HOA): [dòng tracking NCC con]} – cùng luật is_ncc_of nhưng 1 lượt (không quét chéo)."""
    out = {}
    for k in trk:
        if safe_str(k.get("order_type")) != "NCC": continue
        n = safe_str(k.get("po_no")).upper()
        parents = {n[:i] for i, ch in enumerate(n) if ch == "-"}
        if n in links: parents.add(links[n][0])
        for p in parents: out.setdefault(p, []).append(k)
    return out

def is_ncc_of(po_kh, ncc_no, links):
    po, n = safe_str(po_kh).upper(), safe_str(ncc_no).upper()
    return (n in links and links[n][0] == po) or n.startswith(po + "-")   # PO NCC cũ dạng {PO khách}-{NCC}

def po_filter(d, kw="", cust="Tất cả", year="Tất cả", month="Tất cả"):
    """Lọc bảng PO (khách / NCC): từ khóa (mọi cột: số PO, mã, tên, specs, HEV code…) + khách + năm + tháng theo order_date."""
    if kw: d = d[d.astype(str).apply(lambda c: c.str.contains(kw, case=False, na=False, regex=False)).any(axis=1)]
    if cust != "Tất cả" and "customer" in d.columns: d = d[d["customer"].astype(str).str.lower() == cust.lower()]
    if (year != "Tất cả" or month != "Tất cả") and "order_date" in d.columns:
        dt = d["order_date"].apply(parse_date)
        ok = dt.apply(lambda x: x is not None and (year == "Tất cả" or str(x.year) == year) and (month == "Tất cả" or f"{x.month:02d}" == month))
        d = d[ok]
    return d

def po_ncc_matching(po_khs, supp_rows, trk):
    """Bảng matching: mỗi PO khách -> các PO NCC (số, NCC, SL đặt, SL đã nhận, còn thiếu, trạng thái, bill) + dòng tổng 'đủ x/n'."""
    st_of = {safe_str(r.get("po_no")).upper(): r for r in trk if safe_str(r.get("order_type")) == "NCC"}
    out = []
    for po in sorted({safe_str(p).upper() for p in po_khs if safe_str(p)}):
        grp = collections.OrderedDict()
        for r in supp_rows:
            if safe_str(r.get("customer_po")).upper() == po: grp.setdefault(safe_str(r.get("po_number")), []).append(r)
        for n in st_of:                                              # PO NCC cũ dạng {PO khách}-{NCC} chưa có trong db_supplier_orders
            if n.startswith(po + "-") and not any(k.upper() == n for k in grp): grp[st_of[n]["po_no"]] = []
        if not grp: continue
        done = 0
        for ncc, rows in grp.items():
            t = st_of.get(ncc.upper(), {}); status = safe_str(t.get("status"))
            arrived = status in ("Arrived", "Delivered")
            q = sum(to_float(r.get("qty")) for r in rows)
            rec = sum(to_float(r.get("qty")) if arrived and safe_str(r.get("qty_received")) == "" else to_float(r.get("qty_received")) for r in rows)
            short = max(q - rec, 0); done += bool(rows) and short <= 0
            out.append({"PO khách": po, "Khách hàng": safe_str((rows or [{}])[0].get("customer")), "PO NCC": ncc,
                        "Nhà cung cấp": safe_str((rows or [t])[0].get("supplier") or t.get("partner")), "SL đặt": q, "SL đã nhận": rec,
                        "Còn thiếu": short, "Trạng thái": status, "Bill": safe_str(t.get("awb")),
                        "Kết quả": "✅ Đủ" if rows and short <= 0 else ("🟡 Thiếu" if rec > 0 else "⏳ Chưa về")})
        out.append({"PO khách": po, "PO NCC": f"Σ {len(grp)} PO NCC", "Kết quả": f"{'✅' if done == len(grp) else '⚠️'} Đủ {done}/{len(grp)} PO NCC"})
    return pd.DataFrame(out).fillna("")

# BILL / VẬN ĐƠN NCC (user 26/10): 2 đường vào, cùng 1 hàm gán bill_apply:
#  (1) Apps Script đọc email DHL "THONG BAO HANG VE" -> bảng crm_bill_inbox -> bill_inbox_sync tự khớp PO NCC
#      (số PO kín trong invoice PDF; không có thì theo tên NCC nếu NCC chỉ có 1 PO đang chờ hàng) – còn lại chờ chọn tay
#  (2) Tracking: nhập tay / chụp bill -> OCR gợi ý số PO + AWB -> bấm gán
BILL_INBOX = "crm_bill_inbox"
BILL_OPEN = (ORDER_WAIT, "Ordered", "Shipping", "Waiting", "")   # PO NCC còn chờ hàng

def pn_find(text):
    """Mọi số PO NCC kín HỢP LỆ trong 1 đoạn chữ (email / invoice OCR); ký tự kiểm tra loại số giả."""
    out = []
    t = safe_str(text).upper()
    for m in list(PN_SEQ_RE.finditer(t)) + list(re.finditer(r"P\s?\d{2}[\s\-_.]?[A-Z0-9]{5}[\s\-_.]?[A-Z0-9]", t)):
        p = pn_parse(m.group(0))
        if p and p not in out: out.append(p)
    return out

def awb_find(text):
    """Số vận đơn: ưu tiên sau chữ AWB / Waybill / Tracking, không có thì dãy 10 số đầu tiên (DHL)."""
    t = safe_str(text)
    m = re.search(r"(?:AWB|WAYBILL|TRACKING|BILL)\s*(?:NO\.?|#|:)?\s*[:#]?\s*([A-Z0-9]{8,14})\b", t, re.I) or re.search(r"(?<!\d)(\d{10})(?!\d)", t)
    return m.group(1).upper() if m else ""

def bill_sender(subject):
    m = re.search(r"Ng(?:ư|u)(?:ờ|o)i g(?:ử|u)i\s*:\s*(.+)$", safe_str(subject), re.I)
    return m.group(1).strip() if m else ""

def file_text(data, name):
    """Chữ trong file bill / invoice: PDF có chữ -> đọc thẳng; PDF scan / ảnh -> OCR. Lỗi -> ''."""
    try:
        imgs = []
        if safe_str(name).lower().endswith(".pdf"):
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf: txt = "\n".join(pg.extract_text() or "" for pg in pdf.pages[:5])
            if txt.strip(): return txt
            imgs = pdf_to_images(data, dpi=200, max_pages=3)
        else:
            from PIL import Image as _Image
            imgs = [_Image.open(io.BytesIO(data)).convert("RGB")]
        import pytesseract
        cmd = find_tesseract()
        if not cmd: return ""
        pytesseract.pytesseract.tesseract_cmd = cmd
        return "\n".join(pytesseract.image_to_string(im, lang="eng", config="--psm 6") for im in imgs)
    except Exception:
        return ""

def bill_candidates(pns, sender, trk, suppliers=()):
    """PO NCC khớp bill: số PO kín tìm thấy (đúng tuyệt đối) -> nếu không có: PO NCC còn chờ hàng của NCC trùng tên người gửi."""
    ncc = [r for r in trk if safe_str(r.get("order_type")) == "NCC"]
    hit = [safe_str(r.get("po_no")) for r in ncc if safe_str(r.get("po_no")).upper() in pns]
    if hit or not safe_str(sender): return hit
    s = norm_key(sender)
    names = {norm_key(r.get("short_name")): {norm_key(r.get("short_name")), norm_key(r.get("eng_name"))} for r in suppliers}
    def same(partner):
        p = norm_key(partner)
        return bool(p) and any(len(k) >= 3 and (k in s or s in k) for k in names.get(p, set()) | {p} if k)
    return [safe_str(r.get("po_no")) for r in ncc if safe_str(r.get("status")) in BILL_OPEN and same(r.get("partner"))]

def bill_apply(po_no, awb, carrier="DHL", note="", by=""):
    """Gán bill vào PO NCC -> 'Shipping' (giữ nguyên nếu đã Arrived/Delivered)."""
    r = next((x for x in fetch_all_rows("crm_tracking") if safe_str(x.get("po_no")).upper() == safe_str(po_no).upper()), None)
    if not r: return False
    load = {"awb": safe_str(awb).upper(), "carrier": carrier, "bill_note": note, "bill_at": vn_now().strftime("%Y-%m-%d %H:%M"),
            "last_update": datetime.now().strftime("%d/%m/%Y")}
    if safe_str(r.get("status")) in BILL_OPEN: load["status"] = "Shipping"
    db_update("crm_tracking", load, "po_no", r["po_no"])
    if by == "email" and safe_str(r.get("status")) == ORDER_WAIT:   # có bill = NCC đã giao vận -> chắc chắn đã đặt
        db_update("crm_tracking", {"ordered_at": load["bill_at"], "ordered_by": "auto:bill"}, "po_no", r["po_no"])
    tg_event(f"bill:{po_no}:{awb}", f"🚚 Bill <b>{tg_esc(awb)}</b> ({tg_esc(carrier)}) → PO NCC <b>{tg_esc(po_no)}</b> · {tg_esc(r.get('partner'))}"
             + (f" · {tg_esc(note)}" if note else ""), "po")
    return True

def bill_inbox_rows():
    try: return _read_table(BILL_INBOX)   # đọc thẳng, im lặng: chưa chạy SQL (chưa có bảng) thì coi như hộp thư trống
    except Exception: return []

def bill_inbox_sync():
    """Xử lý email bill mới (Apps Script ghi vào crm_bill_inbox): khớp 1 PO -> tự gán; 0 / nhiều -> 'pending' chờ chọn tay."""
    inbox = [r for r in bill_inbox_rows() if safe_str(r.get("status")) in ("", "new")]
    if not inbox: return 0
    import base64
    trk, sups, n = fetch_all_rows("crm_tracking"), fetch_all_rows("crm_suppliers"), 0
    for r in inbox:
        try: files = json.loads(safe_str(r.get("files")) or "[]")
        except ValueError: files = []
        txt = "\n".join([safe_str(r.get("subject")), safe_str(r.get("body"))] +
                        [file_text(base64.b64decode(f.get("b64", "")), f.get("name", "")) for f in files if f.get("b64")])
        awb = safe_str(r.get("awb")) or awb_find(r.get("subject")) or awb_find(txt)
        sender = safe_str(r.get("sender")) or bill_sender(r.get("subject"))
        cands = bill_candidates(pn_find(txt), sender, trk, sups)
        upd = {"awb": awb, "sender": sender, "note": ", ".join(cands)}
        if len(cands) == 1 and awb:
            bill_apply(cands[0], awb, safe_str(r.get("carrier")) or "DHL", "Email DHL: hàng đã về VN, chờ thông quan", "email")
            upd.update(status="matched", po_no=cands[0], files=""); n += 1   # khớp xong bỏ file cho nhẹ DB
        else: upd["status"] = "pending"
        db_update(BILL_INBOX, upd, "id", r["id"])
    return n

def order_left_txt(h):
    """Thời gian còn lại tới hạn xác nhận đặt hàng: '3 giờ 20 phút'."""
    m = max(0, int(round((ORDER_CONFIRM_HOURS - h) * 60)))
    return f"{m // 60} giờ {m % 60:02d} phút" if m >= 60 else f"{m} phút"

def max_eta(leadtimes):
    ds = [parse_date(calc_eta(datetime.now(), lt)) for lt in leadtimes]
    ds = [d for d in ds if d]
    return max(ds).strftime("%d/%m/%Y") if ds else datetime.now().strftime("%d/%m/%Y")

PAID_STATUS = "Đã nhận thanh toán"

def is_paid_row(r):
    return safe_str(r.get("payment_status")) == PAID_STATUS and parse_date(r.get("payment_date")) is not None

def compute_alerts():
    """Cảnh báo theo workflow: giao hàng quá hạn/sắp đến hạn, hàng đã về cần giao, công nợ quá hạn."""
    trk = fetch_all_rows("crm_tracking"); pays = fetch_all_rows("crm_payments"); links = ncc_links(fetch_all_rows("db_supplier_orders"))
    al = {"overdue": [], "due_soon": [], "ready": [], "pay_overdue": [], "pay_soon": [], "need_invoice": [], "not_ordered": [], "order_soon": [], "late_ncc": []}
    for r, h in order_pending(trk):               # PO NCC quá 24h chưa xác nhận đã đặt hàng -> quên đặt hàng?
        if h >= ORDER_CONFIRM_HOURS:
            al["not_ordered"].append({"PO": r.get("po_no"), "Loại": "NCC", "Đối tác": r.get("partner"), "Trạng thái": ORDER_WAIT,
                                      "ETA": r.get("eta"), "Hạn": f"🔴 Chưa đặt hàng {int(h)} giờ"})
        elif h >= ORDER_CONFIRM_HOURS - ORDER_SOON_HOURS:     # sắp hết 24h -> nhắc trước
            al["order_soon"].append({"PO": r.get("po_no"), "Loại": "NCC", "Đối tác": r.get("partner"), "Trạng thái": ORDER_WAIT,
                                     "ETA": r.get("eta"), "Hạn": f"🟠 Còn {order_left_txt(h)} để xác nhận đặt hàng"})
    for r in trk:
        otype, status = safe_str(r.get("order_type")), safe_str(r.get("status"))
        done = (otype == "NCC" and status in ("Arrived", "Delivered")) or (otype == "KH" and status == "Delivered")
        if done: continue
        n = days_left(r.get("eta"))
        row = {"PO": r.get("po_no"), "Loại": otype, "Đối tác": r.get("partner"), "Trạng thái": status,
               "ETA": r.get("eta"), "Hạn": deadline_badge(r.get("eta"))}
        if n is not None and n < 0: al["late_ncc" if otype == "NCC" else "overdue"].append(row)   # NCC giao trễ tách riêng giao khách trễ
        elif n is not None and n <= WARN_DAYS: al["due_soon"].append(row)
    # Hàng đã về đủ -> cần giao cho khách
    kids_of = ncc_children(trk, links)
    for r in trk:
        if safe_str(r.get("order_type")) != "KH" or safe_str(r.get("status")) == "Delivered": continue
        po = safe_str(r.get("po_no")).upper()
        kids = kids_of.get(po, [])
        all_arrived = kids and all(safe_str(k.get("status")) in ("Arrived", "Delivered") for k in kids)
        if all_arrived or safe_str(r.get("status")) == "Arrived":
            al["ready"].append({"PO": r.get("po_no"), "Khách hàng": r.get("partner"), "ETA giao": r.get("eta"),
                                "Hạn": deadline_badge(r.get("eta")), "Ghi chú": "📦 Hàng đã về kho → chụp ảnh & giao hàng"})
    for p in pays:
        if is_paid_row(p): continue
        row = {"PO": p.get("po_no"), "Khách hàng": p.get("partner"), "Trạng thái": p.get("payment_status"),
               "Hóa đơn": p.get("invoice_no"), "Hạn TT": p.get("eta_payment"), "Hạn": deadline_badge(p.get("eta_payment"))}
        if safe_str(p.get("payment_status")) == "Đợi xuất hóa đơn": al["need_invoice"].append(row)
        n = days_left(p.get("eta_payment"))
        if n is not None and n < 0: al["pay_overdue"].append(row)
        elif n is not None and n <= WARN_DAYS: al["pay_soon"].append(row)
    by_key = {}
    for name, rows in (("pay", pays), ("trk", trk)):
        for r in rows: by_key.setdefault((name, safe_str(r.get("po_no")), safe_str(r.get("partner"))), []).append(r)
    for group,items in al.items():
        payment=group in ("pay_overdue","pay_soon","need_invoice")
        for item in items:
            who=safe_str(item.get("Đối tác") or item.get("Khách hàng"))
            row=next((r for r in by_key.get(("pay" if payment else "trk", safe_str(item.get("PO")), who), [])
                if payment or not item.get("Loại") or r.get("order_type")==item["Loại"]),None)
            if row:item.update(__target_kind="payment" if payment else "tracking",__target_id=row.get("id"))
    return al

def render_alerts(al, key_prefix):
    """Cảnh báo dạng CHIP nhỏ trên 1 hàng + 1 khung 'Chi tiết' (thay các banner màu to chiếm màn hình)."""
    labels = [("not_ordered", f"🔴 PO NCC CHƯA ĐẶT HÀNG (> {ORDER_CONFIRM_HOURS}h)", "bad"),
              ("order_soon", f"🟠 Sắp hết hạn đặt hàng NCC (≤ {ORDER_SOON_HOURS}h)", "warn"), ("late_ncc", "🔴 NCC giao về TRỄ", "bad"),
              ("overdue", "🔴 Giao khách QUÁ HẠN", "bad"), ("due_soon", f"🟠 Sắp đến hạn giao (≤{WARN_DAYS} ngày)", "warn"),
              ("ready", "📦 Hàng đã về – CẦN GIAO", "warn"), ("need_invoice", "🧾 Đã giao – CHỜ XUẤT HÓA ĐƠN", "info"),
              ("pay_overdue", "🔴 Công nợ QUÁ HẠN thanh toán", "bad"), ("pay_soon", f"🟠 Công nợ sắp đến hạn (≤{WARN_DAYS} ngày)", "warn")]
    hit = [(k, t, lv) for k, t, lv in labels if al[k]]
    if not hit:
        st.markdown('<div class="crm-chips"><span class="crm-chip ok">✅ Không có đơn hàng/công nợ nào cần cảnh báo.</span></div>', unsafe_allow_html=True)
        return
    st.markdown('<div class="crm-chips">' + "".join(f'<span class="crm-chip {lv}">{t}: {len(al[k])} đơn</span>' for k, t, lv in hit) + "</div>",
                unsafe_allow_html=True)
    with st.expander(f"Chi tiết {sum(len(al[k]) for k, _, _ in hit)} cảnh báo"):
        for k, t, _ in hit:
            st.markdown(f"**{t}: {len(al[k])} đơn**")
            _adf = pd.DataFrame(al[k])
            if "Trạng thái" in _adf.columns: _adf["Trạng thái"] = [track_status_vi(v, t) for v, t in zip(_adf["Trạng thái"], _adf.get("Loại", [""] * len(_adf)))]
            st.dataframe(_adf, width="stretch", hide_index=True,column_config={"__target_kind":None,"__target_id":None})
            choices=[r for r in al[k] if r.get("__target_id") is not None]
            if choices:
                chosen=st.selectbox("Cảnh báo cần cập nhật",range(len(choices)),key=f"{key_prefix}_progress_pick_{k}",
                    format_func=lambda i, rows=choices:f"{rows[i].get('PO')} · {rows[i].get('Đối tác') or rows[i].get('Khách hàng')}")
                if st.button("✏️ Cập nhật tiến độ",key=f"{key_prefix}_progress_open_{k}"):
                    st.session_state["_progress_target"]=(choices[chosen]["__target_kind"],choices[chosen]["__target_id"])
                    st.session_state.pop("_progress_base",None);st.rerun()

def update_progress(kind,row,action,day,note="",proof=""):
    if kind=="tracking" and row.get("order_type")=="NCC" and action=="received" and shipment_order_managed(row.get("po_no")):
        raise ValueError("PO đã chia kiện: nhận từng item tại Kiện hàng / Invoice(HQ) để giữ đúng số lượng.")
    if "Tracking" not in ROLE_PAGES.get((st.session_state.get("auth_user") or {}).get("role"),[]):raise ValueError("Không có quyền cập nhật tiến độ.")
    if not day:raise ValueError("Chọn ngày thực tế.")
    result=_raw_supabase.rpc("crm_update_progress",dict(p_kind=kind,p_id=int(row["id"]),p_action=action,p_date=day.isoformat(),
        p_note=note.strip(),p_actor=CURRENT_USER["username"],p_proof=proof,p_expected=safe_str(row.get("payment_status") if kind=="payment" else row.get("status")))).execute().data
    for table in ("crm_tracking","crm_payments","crm_po_follow","db_supplier_orders","crm_progress_events"):_bump(table)
    _RUN_CACHE.clear()
    return result

def render_progress_update():
    if "Tracking" not in ROLE_PAGES.get((st.session_state.get("auth_user") or {}).get("role"),[]):return
    target=st.session_state.get("_progress_target")
    group=st.session_state.get("_progress_group")
    if not target and group:
        choices=[]
        if group=="mine":
            choices=[dict(__target_kind="follow",__target_id=r.get("id"),PO=r.get("po_no"),partner=r.get("customer")) for r in cached_po_follow()[0]
                if r.get("id") is not None and follow_status(r)[0] in ("overdue","today","crit","high") and
                any(customer_match(c,r.get("customer")) for c in MY_CUSTOMERS)]
        else:choices=[r for r in cached_alerts().get(group,[]) if r.get("__target_id") is not None]
        with st.expander("🔔 Chọn cảnh báo để cập nhật tiến độ",expanded=True):
            if choices:
                i=st.selectbox("PO cần cập nhật",range(len(choices)),format_func=lambda i:f"{choices[i].get('PO')} · {choices[i].get('Đối tác') or choices[i].get('Khách hàng') or choices[i].get('partner')}",key="progress_group_pick_"+group)
                if st.button("Mở cập nhật",key="progress_group_open"):
                    st.session_state["_progress_target"]=(choices[i]["__target_kind"],choices[i]["__target_id"])
                    st.session_state.pop("_progress_base",None);st.session_state.pop("_progress_group",None);st.rerun()
            else:st.success("Nhóm cảnh báo này đã được xử lý.")
            if st.button("Đóng cảnh báo",key="progress_group_close"):st.session_state.pop("_progress_group",None);st.rerun()
    if not target:return
    kind,rid=target;table={"tracking":"crm_tracking","payment":"crm_payments","follow":"crm_po_follow"}.get(kind)
    if not table:return
    if st.session_state.get("_progress_base_ref")!=target or "_progress_base" not in st.session_state:
        st.session_state["_progress_base"]=next((r for r in fetch_all_rows(table) if r.get("id")==rid),None)
        st.session_state["_progress_base_ref"]=target
    row=st.session_state.get("_progress_base")
    if not row:st.warning("Cảnh báo đã thay đổi hoặc dòng đã bị xóa.");return
    po=safe_str(row.get("po_no"));who=safe_str(row.get("partner") or row.get("customer"));prefix=f"progress_{kind}_{rid}"
    with st.expander(f"✏️ Cập nhật tiến độ · {po} · {who}",expanded=True):
        a,b=st.columns(2)
        if a.button("↻ Tải lại tiến độ",key=prefix+"_reload"):st.session_state.pop("_progress_base",None);st.rerun()
        if b.button("Đóng cập nhật",key=prefix+"_close"):st.session_state.pop("_progress_target",None);st.rerun()
        actions={"paid":"Đã nhận thanh toán"} if kind=="payment" else ({"ordered":"Đã đặt hàng NCC","received":"Đã nhận đủ hàng"} if kind=="tracking" and row.get("order_type")=="NCC" else {"delivered":"Đã giao hàng cho khách"})
        actions["reschedule"]="Hẹn lại / cập nhật hạn mới"
        action=st.selectbox("Tiến độ mới",list(actions),format_func=actions.get,key=prefix+"_action")
        with st.form(prefix+"_form_"+action):
            existing=row.get("payment_date") if kind=="payment" else row.get("received_on" if action=="received" else "delivered_on" if kind=="tracking" else "delivered_date")
            day=st.date_input("Hạn mới" if action=="reschedule" else "Ngày thực tế",value=vn_now().date() if action=="reschedule" else parse_date(existing) or vn_now().date(),format="DD/MM/YYYY")
            note=st.text_area("Ghi chú / lý do hẹn lại")
            files=st.file_uploader("Bằng chứng giao / nhận hàng",accept_multiple_files=True,key=prefix+"_files_"+action) if action in ("delivered","received") else []
            confirmed=st.checkbox("Xác nhận tiến độ và ngày đã nhập chính xác")
            save=st.form_submit_button("💾 Lưu tiến độ mới",type="primary")
        st.caption(f"Ngày nhận: {fmt_dmy(row.get('received_on')) or '—'} · Ngày giao: {fmt_dmy(row.get('delivered_on') or row.get('delivered_date')) or '—'} · Ngày thanh toán: {fmt_dmy(row.get('payment_date')) or '—'}")
        if save:
            try:
                if not confirmed:raise ValueError("Cần xác nhận trước khi lưu.")
                proof=""
                if files:
                    proof,_,_=upload_proof(po,files)
                    if not proof:raise ValueError("Chưa lưu được bằng chứng, tiến độ chưa thay đổi.")
                update_progress(kind,row,action,day,note,proof)
                if files and action=="delivered":doc_link_po([po],files,"Biên bản giao hàng",who,doc_date=day)
                st.session_state.pop("_progress_base",None);st.session_state.pop("_progress_target",None)
                st.toast("Đã ghi tiến độ và ngày thực tế; cảnh báo đã cập nhật.");st.rerun()
            except Exception as e:st.error(f"Chưa lưu tiến độ: {e}")
        try:
            events=_raw_supabase.table("crm_progress_events").select("action,effective_date,new_status,note,actor,created_at").eq("target_kind",kind).eq("target_id",rid).order("created_at",desc=True).limit(20).execute().data
            if events:st.dataframe(pd.DataFrame(events),hide_index=True,width="stretch")
        except Exception:st.caption("Chưa đọc được lịch sử tiến độ.")


# =============================================================================
# 3. LOGIC TÍNH TOÁN CORE (UPDATED: MANUAL OVERRIDE SUPPORT & NEW PROFIT FORMULA)
# =============================================================================
# Công thức lợi nhuận (báo giá: recalculate_quote_logic trong tab 3; PO: recalculate_po_logic_final):
#   Profit = Total − (Buy + GAP + End user%×AP + Buyer%×Total + Thuế NK%×Buy + VAT%×Buy + Vận chuyển + Quản lý%×Total) + Payback%×GAP
# Buyer/Quản lý tính trên giá bán vì buyer không biết GAP; Payback = phần GAP quay về mình.
CIT_DEFAULT = 20.0                        # thuế TNDN (%)
NONDEDUCT_OPTS = {"GAP": "GAP", "End user": "End user(%)", "Buyer": "Buyer(%)", "Quản lý": "Management fee(%)", "Vận chuyển": "Transportation"}
NONDEDUCT_DEFAULT = ["GAP", "End user", "Buyer"]
AP_OVER_TAG = "🔴 AP > GIÁ BÁN"
TAX_PCT_COL = "Thuế NK %"                 # % thuế nhập khẩu TỪNG DÒNG (ô chung = áp cho tất cả, sửa tay từng dòng được)
# Biến số TỪNG DÒNG như Excel: ô trống -> theo ô chung ở Cấu hình chi phí; sửa tay / gõ công thức / kéo xuống từng dòng được
LINE_PARAM_COLS = {"end": "End user %", "buy": "Buyer %", "mgmt": "Quản lý %", "pay": "Payback %", "trans": "Ship/dòng"}
LINE_PARAM_EDIT = {k: c for k, c in LINE_PARAM_COLS.items() if k != "trans"}   # cột sửa từng dòng; Ship/dòng bỏ khỏi bảng (user 26/10) – vận chuyển chỉ còn ô chung
LP_FKEY = {"end": "END", "buy": "BUYER", "mgmt": "MGMT", "pay": "PAY", "trans": "SHIP"}   # tên dùng trong công thức ô (=BUYER*2)

# One working table, ordered like PROFIT FORMULAR.xlsx. Storage keys remain stable
# for old quotations, PO, reporting and exports; only presentation labels change.
QUOTE_SHEET_LABELS = {
    "No": "No", "Mã khách hàng": "Mã khách hàng", "Item code": "Part number/ code",
    "Item name": "Tên hạng mục", "Specs": "Specs", "Loại hàng": "Loại hàng", "Q'ty": "Q'ty", "ĐVT": "ĐVT",
    "Exchange rate": "Exchange rate", "Buying price(RMB)": "Buying price (RMB)",
    "Total buying price(rmb)": "Total buying price (RMB)", "Buying price(VND)": "Buying price (VND)",
    "Total buying price(VND)": "Total buying price (VND)", "AP price(VND)": "AP price (VND)",
    "AP total price(VND)": "AP total price (VND)", "Unit price(VND)": "Unit price (VND)",
    "Total price(VND)": "Total price (VND)", "GAP": "GAP", "End user(%)": "End user (VND)",
    "Buyer(%)": "Buyer (VND)", "Import tax(%)": "Import tax (VND)", "VAT": "VAT (VND)",
    "Transportation": "Transportation (VND)", "Management fee(%)": "Management fee (VND)",
    "Payback(%)": "Payback (VND)", "Profit(VND)": "Profit (VND)", "Profit(%)": "Profit (%)",
    "Supplier": "NCC", "Leadtime": "Leadtime"}
QUOTE_PRICE_VARS = {"Q'ty": "QTY", "Buying price(RMB)": "RMB", "Exchange rate": "RATE",
                    "Buying price(VND)": "BUY", "AP price(VND)": "AP", "Unit price(VND)": "UNIT"}
QUOTE_EDIT_FIELDS = ["Item code", "Item name", "Specs", "Loại hàng", "ĐVT", "Supplier", "Leadtime", *QUOTE_PRICE_VARS]

def quote_row_active(row):
    if any(safe_str(row.get(c)) for c in ("Item code", "Item name", "Specs", "SKU", "Supplier")): return True
    return any(is_cell_formula(row.get(c)) or parse_number(row.get(c), 0) != 0
               for c in QUOTE_PRICE_VARS if c != "Q'ty")

def quote_formula_deps(text):
    s = norm_words_upper(safe_str(text).lstrip("="))
    for name in sorted(CELL_FORMULA_NAMES, key=len, reverse=True):
        s = re.sub(rf"(?<![A-Z0-9_]){re.escape(name)}(?![A-Z0-9_])", CELL_FORMULA_NAMES[name], s)
    return {key for key in QUOTE_PRICE_VARS.values() if re.search(rf"\b{key}\b", s)}

def quote_formula_values(row, params):
    out = {key: parse_number(row.get(col), 0) for col, key in QUOTE_PRICE_VARS.items()}
    out.update({LP_FKEY[k]: line_param(row, k, params) for k in LINE_PARAM_COLS})
    for col, key, default in [(TAX_PCT_COL, "TAX", "tax"), ("VAT %", "VAT", "vat")]:
        out[key] = parse_number(row.get(col), params.get(default, 0)) if safe_str(row.get(col)) else params.get(default, 0)
    return out

def quote_restore_costs(config):
    """Restore the applied cost profile and its controls together."""
    params = config.get("params") or {}
    for key in ("end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit"):
        if key not in params: continue
        value = vat_opt(params[key]) if key == "vat" else str(params[key])
        st.session_state[f"pct_{key}"] = value
        st.session_state[f"input_{key}"] = value
    rounding = {0: "Không làm tròn", 100: "Làm tròn lên 100", 1000: "Làm tròn lên 1.000", 10000: "Làm tròn lên 10.000"}
    st.session_state["q_round"] = rounding.get(parse_number(params.get("round_step"), 0), "Không làm tròn")
    if config.get("nondeduct") is not None: st.session_state["q_nondeduct"] = list(config["nondeduct"])
    if config.get("input_source") in ("✍️ Nhập tay", "📥 Import Excel/CSV"):
        st.session_state["q_input_source"] = config["input_source"]
    st.session_state["_q_restore_costs"] = True
    st.session_state["_q_loaded_workspace"] = True

def quote_draft_slot(mode):
    return f"_draft_key_{mode}_{st.session_state.get('q_input_source', '✍️ Nhập tay')}"

def quote_purchase_context(row, customer, orders, aliases=()):
    """Actual latest PO for this customer/item; never substitute quotation date."""
    codes = {norm_key(row.get(k)) for k in ("Item code", "Item code 2", "SKU")} - {""}
    sku = norm_key(row.get("SKU"))
    for alias in aliases:
        if sku and norm_key(alias.get("sku")) == sku and norm_key(alias.get("partner")) in ("", norm_key(customer)):
            codes.add(norm_key(alias.get("alias_code")))
    hits = []
    for order in orders:
        if not customer_match(customer, order.get("customer")): continue
        if not safe_str(order.get("po_number") or order.get("po_no")): continue
        same_code = bool(codes & {norm_key(order.get(k)) for k in ("item_code", "cust_item_code", "sku", "hev_code", "imv_code")})
        same_name = bool(safe_str(row.get("Item name"))) and norm_key(row.get("Item name")) == norm_key(order.get("item_name")) and norm_key(row.get("Specs")) == norm_key(order.get("specs"))
        if same_code or same_name: hits.append(order)
    if not hits: return {"customer": customer, "po_no": "", "po_date": None}
    latest = max(hits, key=lambda r: ((parse_date(r.get("order_date") or r.get("po_date")) or datetime.min.date()), to_float(r.get("id"))))
    date = parse_date(latest.get("order_date") or latest.get("po_date"))
    return {"customer": customer, "po_no": safe_str(latest.get("po_number") or latest.get("po_no")), "po_date": date.isoformat() if date else None}

def quote_buy_for_stock(row, configured_rate=0):
    rate=parse_number(configured_rate,0) or parse_number(row.get("Exchange rate"),0) or 4000.0
    if rate<=0:rate=4000.0
    rmb=parse_number(row.get("Buying price(RMB)"),0)
    vnd=parse_number(row.get("Buying price(VND)"),0)
    if rmb<=0 and vnd>0:return vnd/rate,rate,vnd
    return rmb,rate,(rmb*rate if rmb>0 else vnd)

def quote_low_margin_rows(df,target):
    return [safe_str(r.get("No")) for r in df.to_dict("records") if parse_number(r.get("Total price(VND)"),0)>0
            and parse_number(r.get("Profit(VND)"),0)/parse_number(r.get("Total price(VND)"),0)*100 < target-0.005]

def quote_sales_history_text(row, orders, aliases=()):
    """Actual customer PO history across customers, never quotation-only price records."""
    codes = {norm_key(row.get(k)) for k in ("Item code","Item code 2","SKU")} - {""}
    stock = (row.get("__stock_ref") or {}).get("stock",{}) if isinstance(row.get("__stock_ref"),dict) else {}
    codes |= {norm_key(stock.get(k)) for k in ("item_code","hev_code","imv_code","sku")} - {""}
    skus = {norm_key(row.get("SKU")),norm_key(stock.get("sku"))} - {""}
    for a in aliases:
        if norm_key(a.get("sku")) in skus: codes.add(norm_key(a.get("alias_code")))
    hits = {}
    for o in orders:
        po = safe_str(o.get("po_number") or o.get("po_no")); customer = safe_str(o.get("customer"))
        if not po or not customer or safe_str(o.get("note")).startswith("Giá NCC mới"): continue
        same = bool(codes & {norm_key(o.get(k)) for k in ("item_code","cust_item_code","sku","hev_code","imv_code")})
        same |= bool(safe_str(row.get("Item name"))) and norm_key(row.get("Item name"))==norm_key(o.get("item_name")) and norm_key(row.get("Specs"))==norm_key(o.get("specs"))
        if same:
            date = parse_date(o.get("order_date") or o.get("po_date"))
            key = (customer,po)
            if key not in hits or (date or datetime.min.date()) > (hits[key] or datetime.min.date()): hits[key]=date
    return "\n".join(f"{c} · PO {p}"+(f" · {d:%d/%m/%Y}" if d else "") for (c,p),d in sorted(hits.items(),key=lambda x:x[1] or datetime.min.date(),reverse=True)) or "Chưa có lịch sử PO"

def quote_stock_identity(row):
    return tuple(norm_key(row.get(c)) for c in ("Item code", "Item name", "Specs"))

def quote_stock_reference(row, stock):
    """Remember an explicit match even when quotation text differs from stock text."""
    fields = ("id", "item_code", "item_name", "specs", "sku", "hev_code", "imv_code", "supplier_name",
              "buying_price_rmb", "exchange_rate", "buying_price_vnd", "po_date", "created_at", "leadtime")
    clean = {}
    for key in fields:
        value = stock.get(key)
        if isinstance(value, np.generic): value = value.item()
        if isinstance(value, float) and not np.isfinite(value): value = None
        if hasattr(value, "isoformat"): value = value.isoformat()
        clean[key] = value
    return {"query": list(quote_stock_identity(row)), "stock": clean}

def quote_set_stock(df, index, stock):
    if "__stock_ref" not in df: df["__stock_ref"] = pd.Series([None] * len(df), index=df.index, dtype=object)
    df.at[index, "__stock_ref"] = quote_stock_reference(df.loc[index].to_dict(), stock)

def quote_buy_comparison(row, purchases):
    """Read-only comparison. Never starts matching or changes confirmation state."""
    ref = row.get("__stock_ref")
    chosen = (ref.get("stock") if isinstance(ref, dict) and tuple(ref.get("query", ())) == quote_stock_identity(row) else None)
    codes = {norm_key(row.get(c)) for c in ("Item code", "Item code 2", "SKU")} - {""}
    matches = []
    for stock in purchases:
        code_match = bool(codes & {norm_key(stock.get(c)) for c in ("item_code", "hev_code", "imv_code", "sku")})
        text_match = bool(safe_str(row.get("Item name"))) and norm_key(row.get("Item name")) == norm_key(stock.get("item_name")) and norm_key(row.get("Specs")) == norm_key(stock.get("specs"))
        if code_match or text_match: matches.append(stock)
    if chosen:
        current = [s for s in purchases if (safe_str(s.get("id")) and safe_str(s.get("id")) == safe_str(chosen.get("id"))) or
                   (all(norm_key(s.get(k)) == norm_key(chosen.get(k)) for k in ("item_code", "item_name", "specs", "supplier_name")) and safe_str(chosen.get("item_name")))]
        chosen = pick_latest_buy(current) if current else None
        matches.extend(current)
    priced = [s for s in matches if kho_buy_vnd(s) > 0]
    reference = chosen or (pick_latest_buy(priced) if priced else None)
    buy = kho_buy_vnd({"buying_price_rmb": row.get("Buying price(RMB)"), "exchange_rate": row.get("Exchange rate"), "buying_price_vnd": row.get("Buying price(VND)")})
    supplier = norm_key(row.get("Supplier"))
    exists = any(round(kho_buy_vnd(s)) == round(buy) and (not supplier or not safe_str(s.get("supplier_name")) or norm_key(s.get("supplier_name")) == supplier) for s in priced)
    return reference, kho_buy_vnd(reference) if reference else 0.0, exists

def quote_calculate(df, params):
    """Profit workbook equations, with live price formulas and full precision.

    Currency formatting rounds only for display. An explicit selling-price
    rounding option remains a business rule. Rates are never stored as money.
    """
    if df is None or df.empty: return df
    result = []
    for original in df.to_dict("records"):
        row = dict(original)
        for k, col in LINE_PARAM_COLS.items(): row[col] = line_param(row, k, params)
        for col, key in [(TAX_PCT_COL, "tax"), ("VAT %", "vat")]:
            if not safe_str(row.get(col)): row[col] = float(params.get(key, 0))
        values = quote_formula_values(row, params)
        if not safe_str(row.get("Q'ty")): values["QTY"] = 1.0
        if params.get("rate", 0) > 0 and values["RATE"] <= 0:
            values["RATE"] = float(params["rate"])
        raw = row.get("__formulas")
        formulas = dict(raw) if isinstance(raw, dict) else {}
        # Retire the old implicit manual-entry '=AP' link; explicit user/import
        # formulas carry provenance and remain supported by the pricing tool.
        if re.sub(r"\s+", "", str(formulas.get("Unit price(VND)", ""))).upper() == "=AP" and not is_true(row.get("__explicit_unit_formula")):
            formulas.pop("Unit price(VND)", None)
        visiting, done, errors = set(), set(), []
        by_var = {v: k for k, v in QUOTE_PRICE_VARS.items()}
        def evaluate(key):
            if key in done: return values[key]
            if key in visiting: raise ValueError("Công thức vòng: " + by_var[key])
            visiting.add(key)
            col = by_var[key]
            formula = formulas.get(col)
            if formula:
                for dep in quote_formula_deps(formula): evaluate(dep)
                value = eval_cell_formula(formula if str(formula).startswith("=") else "=" + str(formula), values)
                if value is None or not np.isfinite(value): raise ValueError("Công thức không hợp lệ: " + col)
                values[key] = float(value)
            elif key == "BUY":
                evaluate("RMB"); evaluate("RATE")
                if values["RMB"] > 0 and values["RATE"] > 0:
                    values[key] = values["RMB"] * values["RATE"]
                elif values["RMB"] > 0:
                    values[key] = 0.0; errors.append("Thiếu tỷ giá RMB")
            visiting.remove(key); done.add(key)
            return values[key]
        before = dict(values)
        try:
            for key in by_var: evaluate(key)
        except ValueError as exc:
            values = before; errors.append(str(exc))
        step = parse_number(params.get("round_step"), 0)
        if step > 0 and formulas.get("Unit price(VND)") and values["UNIT"] > 0:
            import math
            values["UNIT"] = math.ceil(values["UNIT"] / step - 1e-9) * step
        for col, key in QUOTE_PRICE_VARS.items(): row[col] = values[key]
        qty, buy, ap, unit = (values[k] for k in ("QTY", "BUY", "AP", "UNIT"))
        btotal, aptotal, total = buy * qty, ap * qty, unit * qty
        gap = total - aptotal
        end = aptotal * row[LINE_PARAM_COLS["end"]] / 100.0
        buyer = total * row[LINE_PARAM_COLS["buy"]] / 100.0
        tax = btotal * parse_number(row.get(TAX_PCT_COL), 0) / 100.0
        vat = btotal * parse_number(row.get("VAT %"), 0) / 100.0
        management = total * row[LINE_PARAM_COLS["mgmt"]] / 100.0
        shipping = row[LINE_PARAM_COLS["trans"]]
        payback = gap * row[LINE_PARAM_COLS["pay"]] / 100.0
        profit = total - (btotal + gap + end + buyer + tax + vat + shipping + management) + payback
        row.update({"Total buying price(rmb)": values["RMB"] * qty, "Total buying price(VND)": btotal,
                    "AP total price(VND)": aptotal, "Total price(VND)": total, "GAP": gap,
                    "End user(%)": end, "Buyer(%)": buyer, "Import tax(%)": tax, "VAT": vat,
                    "Management fee(%)": management, "Transportation": shipping, "Payback(%)": payback,
                    "Profit(VND)": profit, "Profit(%)": f"{profit / total * 100 if total else 0:.2f}%"})
        warnings = [w.strip() for w in safe_str(row.get("Cảnh báo")).split("|") if w.strip() and
                    not any(t in w for t in [AP_OVER_TAG, "🔴 LỖ", "⚠️ (<10%)", "⚠️ Chưa có giá bán", "⚠️ Công thức", "⚠️ Số lượng"])]
        if errors: warnings.extend("⚠️ " + e for e in errors)
        if qty <= 0: warnings.append("⚠️ Số lượng phải lớn hơn 0")
        elif total <= 0: warnings.append("⚠️ Chưa có giá bán")
        elif gap < 0: warnings.append(AP_OVER_TAG)
        elif profit < 0: warnings.append("🔴 LỖ")
        elif profit / total < .1: warnings.append("⚠️ (<10%)")
        row["Cảnh báo"] = " | ".join(dict.fromkeys(warnings))
        row["__formulas"] = formulas
        row["__formula_error"] = bool(errors)
        result.append(row)
    return pd.DataFrame(result)

def quote_sync_editor(edited, current, params, customer_code="", default_category="Spare part"):
    """Merge one dynamic editor into canonical rows without replaying row deltas."""
    import uuid
    old = {safe_str(r.get("__row_id")): r for r in current.to_dict("records") if safe_str(r.get("__row_id"))}
    rows = []
    for incoming in edited.to_dict("records"):
        if safe_str(incoming.get("No")) == "TOTAL" or not quote_row_active(incoming): continue
        rid = safe_str(incoming.get("__row_id"))
        previous = old.get(rid, {})
        row = dict(previous)
        row.update({"__row_id": rid or uuid.uuid4().hex, "No": len(rows) + 1,
                    "Mã khách hàng": customer_code, "SKU": safe_str(previous.get("SKU") or incoming.get("SKU")), "Select": is_true(incoming.get("Select"))})
        formulas = dict(previous.get("__formulas")) if isinstance(previous.get("__formulas"), dict) else {}
        for col in QUOTE_EDIT_FIELDS:
            value = incoming.get(col)
            if col not in QUOTE_PRICE_VARS:
                row[col] = safe_str(value)
                continue
            if is_cell_formula(value):
                formulas[col] = value.strip()
                if col == "Unit price(VND)": row["__explicit_unit_formula"] = True
                row.setdefault(col, parse_number(previous.get(col), 0))
                continue
            numeric = parse_number(value, 0)
            if col == "Q'ty" and not safe_str(value): numeric = 1.0
            # Match formatted display values, preserving the underlying precision.
            precision = 2 if col in ("Buying price(RMB)", "Exchange rate") else 0
            was = parse_number(previous.get(col), 0)
            unchanged = bool(previous) and abs(numeric - (was if col == "Q'ty" else round(was, precision))) < 1e-8
            if unchanged:
                row[col] = was
            else:
                row[col] = numeric
                formulas.pop(col, None)
                if col == "Buying price(VND)" and safe_str(value):
                    row["Buying price(RMB)"] = 0.0; formulas.pop("Buying price(RMB)", None)
                    row["__manual_buy"] = True
                if col == "AP price(VND)" and safe_str(value): row["__ap_zero"] = numeric == 0
        row["__formulas"] = formulas
        row["Loại hàng"] = row.get("Loại hàng") or default_category
        row["ĐVT"] = row.get("ĐVT") or "EA"
        row["Leadtime"] = row.get("Leadtime") or LEADTIME_DEFAULT
        rows.append(row)
    return quote_calculate(pd.DataFrame(rows), params) if rows else pd.DataFrame(columns=current.columns)

def quote_table_geometry(df, labels, compact=False):
    """Fit complete headers and wrap body text instead of clipping it."""
    import math, unicodedata
    units = lambda text: sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)
    widths, height = {}, 36
    for col in df.columns:
        label = labels.get(col, col)
        header = units(label) * 7 + 38
        samples = [safe_str(v) for v in df[col].tolist() if safe_str(v)]
        body = max([units(t) for t in samples] + [0]) * 7 + 24
        width = max(header, min(body, 330 if compact else 560), 80)
        if col in ("Item name", "Specs"): width = max(header, min(max(body, 230), 330 if compact else 560))
        if col == "Select": width = 48
        if col == "No": width = 60
        if compact:
            width = {"Select": 44, "No": 44, "Item code": 155, "Item name": 220, "Q'ty": 64,
                     "Buying price(VND)": 106, "AP price(VND)": 106, "Unit price(VND)": 106,
                     "Total price(VND)": 122, "Profit(VND)": 106}.get(col, width)
            if col != "Select": width = max(width, header)
        widths[col] = int(width)
        if col in ("Select", "No"): continue
        capacity = max(1, (width - 24) // 7)
        lines = max([sum(max(1, math.ceil(units(part) / capacity)) for part in t.splitlines()) for t in samples] + [1])
        height = max(height, 14 + 20 * lines)
    return widths, height

def quote_read_file(fobj):
    """Read Profit-style inputs by header; retain supported same-row formulas.

    Other customer RFQ formats still use the existing alias-aware importer.
    Computed cost columns in uploaded workbooks are deliberately recalculated.
    """
    name, data = fobj.name.lower(), fobj.getvalue()
    aliases = {norm_key(label): col for col, label in QUOTE_SHEET_LABELS.items()}
    aliases.update({norm_key(col): col for col in QUOTE_SHEET_LABELS})
    aliases.update({"partnumbercode": "Item code", "tenhangmuc": "Item name", "itemname": "Item name",
                    "itemcode": "Item code", "quantity": "Q'ty", "qty": "Q'ty", "supplier": "Supplier"})
    if not name.endswith(".xlsx"): return read_po_file(fobj)
    wb = load_workbook(io.BytesIO(data), data_only=False, read_only=True)
    cache = load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    try:
        for ws in wb:
            if ws.sheet_state != "visible": continue
            header, mapping = None, {}
            for cells in ws.iter_rows(max_row=min(ws.max_row, 40)):
                found = {c.column: aliases[norm_key(c.value)] for c in cells if norm_key(c.value) in aliases}
                profit_headers = len(found) >= 8 or any(norm_key(c.value) in ("partnumbercode", "tenhangmuc") for c in cells)
                if profit_headers and "Q'ty" in found.values() and ("Item code" in found.values() or "Item name" in found.values()):
                    header, mapping = cells[0].row, found; break
            if header is None: continue
            records = []
            for cells in ws.iter_rows(min_row=header + 1):
                raw, forms = {}, {}
                for cell in cells:
                    col = mapping.get(cell.column)
                    if col not in QUOTE_EDIT_FIELDS: continue
                    value = cell.value
                    if isinstance(value, str) and value.startswith("=") and col in QUOTE_PRICE_VARS:
                        good = [True]
                        def translate(match):
                            from openpyxl.utils.cell import column_index_from_string
                            refcol = mapping.get(column_index_from_string(match[1]))
                            if int(match[2]) != cell.row or refcol not in QUOTE_PRICE_VARS:
                                good[0] = False; return match[0]
                            return QUOTE_PRICE_VARS[refcol]
                        formula = re.sub(r"(?<![A-Za-z0-9_])\$?([A-Z]{1,3})\$?(\d+)(?![A-Za-z0-9_])", translate, value)
                        if good[0] and "!" not in formula and "[" not in formula: forms[col] = formula
                        value = cache[ws.title].cell(cell.row, cell.column).value
                    if value is not None: raw[col] = value
                if not quote_row_active(raw): continue
                if norm_key(raw.get("Item code")) in ("total", "subtotal", "tongcong") or norm_key(raw.get("Item name")) in ("total", "subtotal", "tongcong"): continue
                raw["__formulas"] = forms
                if "Unit price(VND)" in forms: raw["__explicit_unit_formula"] = True
                records.append({"code": safe_str(raw.get("Item code")), "name": safe_str(raw.get("Item name")),
                                "specs": safe_str(raw.get("Specs")), "qty": parse_number(raw.get("Q'ty"), 1),
                                "unit_price": parse_number(raw.get("Unit price(VND)"), 0), "codes": {}, "__quote_inputs": raw})
            if records: return pd.DataFrame(records), ""
    finally:
        wb.close(); cache.close()
    return read_po_file(fobj)

def line_param(row, k, params):
    """Biến số k của dòng (% hoặc VND với 'trans'); ô trống -> giá trị chung trong params."""
    v = row.get(LINE_PARAM_COLS[k])
    return to_float(params.get(k, 0)) if safe_str(v) == "" else to_float(v)

def ap_over_rows(df):
    """Các dòng AP > giá bán (GAP âm) -> lãi bị thổi phồng. Trả list số thứ tự (No)."""
    if df is None or df.empty or "AP price(VND)" not in df.columns: return []
    return [safe_str(r.get("No")) or str(i + 1) for i, r in enumerate(df.to_dict("records"))
            if safe_str(r.get("No")) != "TOTAL" and to_float(r.get("Unit price(VND)")) > 0
            and to_float(r.get("AP price(VND)")) > to_float(r.get("Unit price(VND)"))]

def estimate_after_tax(rows, cit_pct=CIT_DEFAULT, nondeduct=NONDEDUCT_DEFAULT):
    """Lãi ước tính SAU thuế TNDN cho cả báo giá/PO.
    Lãi trên sổ (chịu thuế) = Lãi trước thuế + các khoản chi KHÔNG có hóa đơn (không được trừ thuế);
    nếu GAP chi ngoài sổ thì Payback (phần GAP quay về) cũng ngoài sổ -> trừ ra. Thuế tính trên tổng (lỗ dòng này bù lãi dòng khác)."""
    num = lambda r, c: to_float(r.get(c))
    pre = sum(num(r, "Profit(VND)") for r in rows)
    off = sum(num(r, NONDEDUCT_OPTS[k]) for r in rows for k in nondeduct if k in NONDEDUCT_OPTS)
    if "GAP" in nondeduct: off -= sum(num(r, "Payback(%)") for r in rows)
    taxable = pre + off
    cit = round(max(taxable, 0) * to_float(cit_pct) / 100.0, 0)
    sales = sum(num(r, "Total price(VND)") for r in rows)
    return {"pre": pre, "taxable": taxable, "cit": cit, "after": pre - cit, "after_pct": (pre - cit) / sales * 100 if sales else 0.0}

# --- IMPROVED FORMULA PARSER ---
# --- CÔNG THỨC TRONG Ô (kiểu Excel): gõ '=BUY*1.2' vào 1 ô, kéo xuống nhiều dòng -> MỖI DÒNG tính theo số của chính dòng đó ---
CELL_FORMULA_NAMES = {          # tên dài trước (thay theo thứ tự) – tên gõ không phân biệt hoa thường, có thể có dấu cách
    "BUYING PRICE RMB": "RMB", "BUYING PRICE VND": "BUY", "BUYING PRICE": "BUY", "AP PRICE": "AP", "UNIT PRICE": "UNIT",
    "EXCHANGE RATE": "RATE", "EXCHANGE": "RATE", "TY GIA": "RATE", "PRICE": "UNIT", "GIA BAN": "UNIT", "GIA MUA": "BUY",
    "Q'TY": "QTY", "QUANTITY": "QTY", "SO LUONG": "QTY", "SL": "QTY", "VND": "BUY", "TAX": "TAX", "VAT": "VAT",
    "BUY": "BUY", "RMB": "RMB", "RATE": "RATE", "AP": "AP", "UNIT": "UNIT", "QTY": "QTY",
    "END USER": "END", "END": "END", "BUYER": "BUYER", "QUAN LY": "MGMT", "MGMT": "MGMT", "PAYBACK": "PAY", "PAY": "PAY", "SHIP": "SHIP"}

def is_cell_formula(v):
    return isinstance(v, str) and v.strip().startswith("=")

def eval_cell_formula(text, vars):
    """'=BUY*1.2', '=RMB*RATE', '=AP/0.8', '= unit price + 50.000', '=1,5*buy' -> số. vars: {'BUY': .., 'AP': .., 'UNIT': .., 'RMB': ..,
    'RATE': .., 'QTY': .., 'TAX': .., 'VAT': ..}. Không phải công thức / lỗi / thiếu biến -> None (ô giữ nguyên, không ghi số sai)."""
    if not is_cell_formula(text): return None
    s = " " + norm_words_upper(text.strip()[1:]) + " "
    # Normalize typed thousands separators BEFORE substituting variables.
    # Otherwise a genuine computed value such as 3526117.835 becomes 3526117835.
    s = re.sub(r"(?<![\d.])(\d{1,3}(?:\.\d{3}){2,}|\d{2,3}\.\d{3})(?![\d.])",
               lambda m: m[0].replace(".", ""), s)
    for name in sorted(CELL_FORMULA_NAMES, key=len, reverse=True):
        key = CELL_FORMULA_NAMES[name]
        if re.search(rf"(?<![A-Z0-9_]){re.escape(name)}(?![A-Z0-9_])", s):
            if key not in vars: return None
            s = re.sub(rf"(?<![A-Z0-9_]){re.escape(name)}(?![A-Z0-9_])", f"({float(to_float(vars[key]))!r})", s)
    s = s.replace(",", ".").replace("%", "/100").replace("×", "*").replace("X", "*").replace(":", "/")
    if re.search(r"[A-Z]", s): return None                    # còn chữ lạ (gõ sai tên) -> không tính
    s = re.sub(r"[^0-9.+\-*/() ]", "", s).replace(" ", "")
    if not s: return None
    try:
        import ast as _ast
        _ast.parse(s, mode="eval")                 # gõ dở ('=1000+', '=BUY*') -> sai cú pháp -> None, KHÔNG thành 0
        return float(safe_math_eval(s))
    except Exception: return None

def norm_words_upper(v):
    import unicodedata
    t = safe_str(v).replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in unicodedata.normalize("NFD", t) if unicodedata.category(ch) != "Mn").upper()

def parse_formula(formula, buying_price, ap_price):
    if not formula: return 0.0
    
    # 1. Normalize: Uppercase and Strip
    s = str(formula).strip().upper()
    
    # 2. Handle '='
    if s.startswith("="): s = s[1:]
    
    # 3. Replace Keywords (Longer first to avoid substrings issue)
    # Handle 'AP PRICE' explicitly before 'AP'
    s = s.replace("AP PRICE", str(ap_price))
    s = s.replace("BUYING PRICE", str(buying_price))
    
    # Handle shorthands
    s = s.replace("AP", str(ap_price))
    s = s.replace("BUY", str(buying_price))
    
    # 4. Cleanup Syntax
    s = s.replace(",", ".").replace("%", "/100").replace("X", "*")
    
    # 5. Filter Unsafe Characters (Only digits, dots, math ops)
    s = re.sub(r'[^0-9.+\-*/()]', '', s)
    
    try: 
        if not s: return 0.0
        return safe_math_eval(s)
    except: return 0.0

# =============================================================================
# 4. GIAO DIỆN CHÍNH
# =============================================================================
# =============================================================================
# ĐĂNG NHẬP & PHÂN QUYỀN (nhiều người dùng)
# Vai trò: Giám đốc & Sales thấy hết · Kế toán KHÔNG thấy giá vốn (và lãi – suy ra được giá vốn)
#          · Admin KHÔNG thấy giá bán (và doanh số/lãi/GAP – suy ra được giá bán), quản trị hệ thống & người dùng
# =============================================================================
ROLES = ["Giám đốc", "Sales", "Kế toán", "Admin"]
SHIPMENT_PHASES={'In transit':'Đang vận chuyển','Customs pending':'Đợi khai báo hải quan','Customs clearance':'Đang thông quan'}
SHIPMENT_STATUS={**SHIPMENT_PHASES,'Partial':'Đã nhận một phần','Received':'Đã nhận đủ'}

def shipment_available(orders,lines):
    pending={}
    for line in lines:pending[line['supplier_order_id']]=pending.get(line['supplier_order_id'],0)+to_float(line.get('qty'))-to_float(line.get('received_qty'))
    return {r['id']:max(0,to_float(r.get('qty'))-to_float(r.get('qty_received'))-pending.get(r['id'],0)) for r in orders if r.get('id') is not None}

def shipment_order_managed(po):
    ids={r.get('id') for r in fetch_all_rows('db_supplier_orders') if safe_str(r.get('po_number')).upper()==safe_str(po).upper()}
    return any(r.get('supplier_order_id') in ids for r in fetch_all_rows('crm_shipment_lines'))

def shipment_save(sid,version,meta,lines=(),receipts=()):
    role=(st.session_state.get('auth_user') or {}).get('role')
    if 'Tracking' not in ROLE_PAGES.get(role,[]):raise ValueError('Không có quyền cập nhật kiện hàng.')
    result=_raw_supabase.rpc('crm_save_shipment',dict(p_id=sid,p_version=version,p_meta=meta,p_lines=list(lines),p_receipts=list(receipts),p_actor=CURRENT_USER['username'])).execute().data
    for table in ('crm_shipments','crm_shipment_lines','db_supplier_orders','crm_tracking','crm_progress_events'):_bump(table)
    _RUN_CACHE.clear()
    return result

def shipment_party(label,options,key,current=''):
    choices=list(options)
    pick=st.selectbox(label,choices,index=choices.index(current) if current in choices else len(choices)-1,key=key)
    return st.text_input(label+' – tên thực tế',value=current if current not in choices else '',key=key+'_other').strip() if pick=='Other' else pick

def render_shipments(customs=False):
    prefix='hq' if customs else 'ship'
    st.subheader('Invoice(HQ)' if customs else '📦 Kiện hàng & nhận hàng')
    st.caption('Dùng chung mã kiện và số lượng nhận với Tracking; chọn mã kiện mới mở danh sách item.')
    if st.button('↻ Tải lại kiện hàng',key=prefix+'_refresh'):
        for t in ('crm_shipments','crm_shipment_lines','db_supplier_orders'):_bump(t)
        st.rerun()
    try:
        packages=fetch_all_rows('crm_shipments');lines=fetch_all_rows('crm_shipment_lines');orders=fetch_all_rows('db_supplier_orders')
    except Exception as e:
        st.error('Chưa đọc được dữ liệu kiện hàng: '+str(e));return
    by_order={o['id']:o for o in orders if o.get('id') is not None}
    by_package={p['id']:p for p in packages}
    summary=[]
    for package in packages:
        related=[by_order[l['supplier_order_id']] for l in lines if l.get('shipment_id')==package['id'] and l.get('supplier_order_id') in by_order]
        join=lambda key:'\n'.join(sorted({safe_str(r.get(key)) for r in related if safe_str(r.get(key))}))
        summary.append({'Mã kiện / Bill':package['bill_no'],'Kênh vận chuyển':package['carrier'],'PO khách':join('customer_po'),'Khách':join('customer'),'PO NCC':join('po_number'),'NCC':join('supplier'),
                        'Ngày gửi':package.get('dispatched_on'),'Dự kiến nhận':package.get('eta'),'Tiến độ':SHIPMENT_STATUS.get(package.get('status'),package.get('status')),
                        'Phần chưa nhận':SHIPMENT_PHASES.get(package.get('phase'),''),'Đơn vị khai báo':package.get('customs_provider'),'Số hóa đơn HQ':package.get('invoice_no'),'Ngày hóa đơn':package.get('invoice_date')})
    if summary:st.dataframe(pd.DataFrame(summary),hide_index=True,width='stretch')
    else:st.info('Chưa có kiện hàng. Tạo kiện từ PO NCC đã đặt trong Tracking.')
    with st.expander('Đối chiếu PO khách → PO NCC → Bill',expanded=False):
        mapping={}
        for order in orders:
            key=(safe_str(order.get('customer')),safe_str(order.get('customer_po')),safe_str(order.get('supplier')),safe_str(order.get('po_number')))
            related=[by_package.get(l.get('shipment_id')) for l in lines if l.get('supplier_order_id')==order.get('id')]
            for package in related or [None]:
                bill=package['bill_no'] if package else 'Chưa chia kiện'
                mapping[key+(bill,)]=dict(zip(('Khách','PO khách','NCC','PO NCC','Mã kiện / Bill'),key+(bill,)),**{'Tiến độ':SHIPMENT_STATUS.get(package.get('status'),package.get('status')) if package else 'Chờ gửi hàng'})
        if mapping:st.dataframe(pd.DataFrame(mapping.values()),hide_index=True,width='stretch')
    if not customs:
        with st.expander('＋ Tạo kiện từ PO NCC',expanded=False):
            po_opts=sorted({safe_str(o.get('po_number')) for o in orders if safe_str(o.get('po_number'))})
            selected=st.multiselect('PO NCC có hàng trong kiện',po_opts,key='ship_new_pos')
            available=shipment_available(orders,lines)
            candidates=[o for o in orders if safe_str(o.get('po_number')) in selected and available.get(o['id'],0)>0]
            if candidates:
                create_df=pd.DataFrame([{'Chọn':True,'id':o['id'],'PO NCC':o['po_number'],'PO khách':o.get('customer_po'),'Item code':o.get('item_code'),'Item name':o.get('item_name'),'Specs':o.get('specs'),'Còn chưa chia kiện':available[o['id']],'SL trong kiện':available[o['id']]} for o in candidates])
                edited=st.data_editor(create_df,hide_index=True,width='stretch',disabled=[c for c in create_df if c not in ('Chọn','SL trong kiện')],column_config={'id':None},key='ship_create_items')
                carrier=shipment_party('Kênh vận chuyển',['DHL','TT/AA','OZ','SH','Barom','Other'],'ship_new_carrier','DHL')
                with st.form('ship_create_form'):
                    bill=st.text_input('Mã kiện / Bill',key='ship_new_bill').strip()
                    day=st.date_input('Ngày gửi thực tế',max_value=vn_now().date(),key='ship_new_date')
                    eta=st.date_input('Dự kiến nhận',value=None,key='ship_new_eta')
                    confirmed=st.checkbox('Đã đặt hàng NCC và đã kiểm tra đúng item, số lượng trong kiện',key='ship_new_confirm')
                    create=st.form_submit_button('💾 Tạo kiện & theo dõi',type='primary')
                if create:
                    try:
                        if not confirmed:raise ValueError('Cần xác nhận PO NCC và item trước khi tạo kiện.')
                        payload=[{'supplier_order_id':int(r['id']),'qty':to_float(r['SL trong kiện'])} for r in edited.to_dict('records') if is_true(r['Chọn'])]
                        shipment_save(None,None,dict(carrier=carrier,bill_no=bill,dispatched_on=day.isoformat(),eta=eta.isoformat() if eta else None),payload)
                        st.toast('Đã tạo kiện, PO NCC chuyển sang đang vận chuyển.');st.rerun()
                    except Exception as e:st.error(str(e))
            elif selected:st.info('Các PO này đã nhận đủ hoặc đã chia hết vào kiện khác.')
    selected_id=st.selectbox('Chọn mã kiện để xem chi tiết',list(by_package),index=None,format_func=lambda sid:f"{by_package[sid]['bill_no']} · {by_package[sid]['carrier']}",key=prefix+'_selected')
    if selected_id is None:return
    package=by_package[selected_id]
    current=[l for l in lines if l['shipment_id']==selected_id]
    detail=[]
    for line in current:
        o=by_order.get(line['supplier_order_id'],{})
        detail.append({'Chọn nhận':False,'id':line['id'],'PO khách':o.get('customer_po'),'PO NCC':o.get('po_number'),'Item code':o.get('item_code'),'Item name':o.get('item_name'),'Specs':o.get('specs'),"Q'ty":line['qty'],'Đã nhận':line['received_qty'],'Tổng nhận sau cập nhật':line['received_qty'],'Ngày nhận gần nhất':line.get('received_on')})
    all_received=st.checkbox('Nhận đủ tất cả item trong kiện',key=prefix+'_all_received')
    df=pd.DataFrame(detail)
    if all_received:
        df['Chọn nhận']=True;df['Tổng nhận sau cập nhật']=df["Q'ty"]
    updated=st.data_editor(df,hide_index=True,width='stretch',disabled=[c for c in df if c not in ('Chọn nhận','Tổng nhận sau cập nhật')],column_config={'id':None},key=f'{prefix}_receive_{selected_id}_{package["version"]}_{all_received}')
    st.caption('Tick item để nhận đủ item đó; nếu nhận một phần, nhập tổng SL đã nhận sau cập nhật. Không tick thì giữ pending. Không giảm lịch sử đã nhận.')
    provider=shipment_party('Đơn vị khai báo',['','DHL','OZ','SH','HABA','HANKYU','Other'],f'{prefix}_customs_{selected_id}',safe_str(package.get('customs_provider')))
    with st.form(f'{prefix}_update_{selected_id}_{package["version"]}'):
        phase=st.selectbox('Tiến độ phần chưa nhận',list(SHIPMENT_PHASES),index=list(SHIPMENT_PHASES).index(package.get('phase')) if package.get('phase') in SHIPMENT_PHASES else 0,format_func=SHIPMENT_PHASES.get)
        received_on=st.date_input('Ngày nhận thực tế',max_value=vn_now().date())
        invoice=st.text_input('Số hóa đơn HQ',value=safe_str(package.get('invoice_no')))
        invoice_date=st.date_input('Ngày hóa đơn HQ',value=parse_date(package.get('invoice_date')))
        note=st.text_area('Ghi chú',value=safe_str(package.get('note')))
        confirmed=st.checkbox('Xác nhận cập nhật đúng kiện, số lượng và ngày thực tế')
        save=st.form_submit_button('💾 Lưu tiến độ / nhận hàng / hóa đơn',type='primary')
    if save:
        try:
            if not confirmed:raise ValueError('Cần xác nhận trước khi lưu.')
            receipts=[]
            for r in updated.to_dict('records'):
                if not is_true(r['Chọn nhận']):continue
                qty=to_float(r['Tổng nhận sau cập nhật'])
                if qty==to_float(r['Đã nhận']):qty=to_float(r["Q'ty"])
                receipts.append({'id':int(r['id']),'received_qty':qty,'received_on':received_on.isoformat()})
            shipment_save(selected_id,package['version'],dict(status=phase,customs_provider=provider,invoice_no=invoice,invoice_date=invoice_date.isoformat() if invoice_date else None,note=note),receipts=receipts)
            st.toast('Đã đồng bộ kiện, số lượng nhận, PO NCC và Invoice(HQ).');st.rerun()
        except Exception as e:st.error(str(e))
    with st.expander('Lịch sử cập nhật kiện',expanded=False):
        events=[r for r in fetch_all_rows('crm_progress_events') if r.get('target_kind')=='shipment' and r.get('target_id')==selected_id]
        if events:st.dataframe(pd.DataFrame([{k:r.get(k) for k in ('created_at','action','new_status','actor','note')} for r in events]),hide_index=True,width='stretch')

# ============================== VIỆC HÔM NAY + HỒ SƠ 1 PO (Đợt 2, 30/10) ==============================
QUOTE_FOLLOW_DAYS = 7      # báo giá gửi quá N ngày chưa có kết quả trúng/trượt -> nhắc sale hỏi lại khách
QUOTE_FOLLOW_MAX_DAYS = 60

def quote_followups(logs, outcomes, today, customers=None):
    """Báo giá (khách + số BG gốc) đã gửi ≥ QUOTE_FOLLOW_DAYS ngày, chưa ghi trúng/trượt cho item nào."""
    done = {(safe_str(o.get("customer")).lower(), quote_base(o.get("quote_no"))) for o in outcomes}
    last = {}
    for h in logs:
        if safe_str(h.get("history_id")).startswith("IMP-"): continue
        cust = safe_str(h.get("customer"))
        if customers is not None and not any(customer_match(c, cust) for c in customers): continue
        k = (cust.lower(), quote_base(h.get("quote_no"))); d = parse_date(h.get("date"))
        if not k[1] or not d or k in done: continue
        cur = last.get(k)
        if not cur or d > cur["d"]: last[k] = {"d": d, "Khách hàng": cust, "Số BG": safe_str(h.get("quote_no")), "n": 0}
        last[k]["n"] += 1
    out = []
    for v in last.values():
        age = (today - v["d"]).days
        if QUOTE_FOLLOW_DAYS <= age <= QUOTE_FOLLOW_MAX_DAYS:
            out.append({"Khách hàng": v["Khách hàng"], "Số BG": v["Số BG"], "Ngày gửi": v["d"].strftime("%d/%m/%Y"), "Số ngày": age, "Số dòng": v["n"]})
    return sorted(out, key=lambda r: -r["Số ngày"])

def _po_groups_compute():
    orders = fetch_all_rows("db_customer_orders"); archives = fetch_all_rows("crm_po_archive"); customers = fetch_all_rows("crm_customers")
    stock = kho_sales_orders(fetch_all_rows("crm_purchases"), orders, customers, archives)
    return po_register_groups(orders, fetch_all_rows("db_supplier_orders"), fetch_all_rows("crm_tracking"), fetch_all_rows("crm_po_follow"),
                              fetch_all_rows("crm_payments"), fetch_all_rows("crm_shared_history"), stock, sales_periods(load_sales_assignments()[0]))

@st.cache_data(ttl=60, max_entries=8, show_spinner=False)
def _po_groups_snapshot(versions, bucket):
    return _po_groups_compute()

def cached_po_groups():
    tabs = ("db_customer_orders", "crm_po_archive", "crm_customers", "crm_purchases", "db_supplier_orders", "crm_tracking",
            "crm_po_follow", "crm_payments", "crm_shared_history", "crm_sales_assignments")
    return _po_groups_snapshot(table_versions(tabs), int(time.time() // 60)) if CACHE_TTL > 0 else _po_groups_compute()

def placing_level(text):
    m = re.match(r"Đã xác nhận (\d+)/(\d+)", text)
    if text == "Không theo dõi NCC": return "na"
    if not m: return "todo"
    return "done" if m[1] == m[2] and "chưa phủ" not in text else "doing"

def po_timeline(g, outcomes, docs):
    """8 bước 1 PO khách -> [(bước, trạng thái chữ, mức: done/doing/todo/na, trang để xử lý)]."""
    num = safe_str(g["number"]).upper()
    qs = sorted({safe_str(o.get("quote_no")) for o in outcomes if safe_str(o.get("status")) == "won"
                 and num in [p.strip().upper() for p in safe_str(o.get("po_no")).split(",")] and customer_match(g["customer"], o.get("customer"))})
    ds = docs.get(po_key(g["number"]), [])
    n_bb = sum(d.get("doc_type") == "Biên bản giao hàng" for d in ds); n_hd = sum(d.get("doc_type") == "Hóa đơn GTGT" for d in ds)
    inv = sorted({safe_str(p.get("invoice_no")) for p in g["payments"] if safe_str(p.get("invoice_no"))})
    lv = lambda t, done, doing=(): "done" if t.startswith(done) else "doing" if t.startswith(tuple(doing)) else "todo"
    return [
        ("Báo giá", "Từ BG " + ", ".join(qs) if qs else "Không gắn báo giá", "done" if qs else "na", "Báo giá"),
        ("PO khách", (f"{g['date']:%d/%m/%Y} · " if g.get("date") else "") + f"{to_float(g['value']):,.0f} VND", "done", "Quản lý PO"),
        ("Đặt NCC", g["placing"], placing_level(g["placing"]), "Quản lý PO"),
        ("Nhận hàng", g["receiving"], lv(g["receiving"], ("Đã nhận đủ",), ("Nhận một phần",)) if g["receiving"] != "Chưa có dữ liệu" else "na", "Tracking"),
        ("Giao khách", g["delivery"], lv(g["delivery"], ("Đã giao đủ",), ("Giao một phần", "Cần đối chiếu")), "Tracking"),
        ("Biên bản", f"{n_bb} biên bản giao hàng" if n_bb else "Chưa có biên bản", "done" if n_bb else "todo", "Hóa đơn & Chứng từ"),
        ("Hóa đơn", ("HĐ " + ", ".join(inv) + ("" if n_hd else " · thiếu file")) if inv else "Chưa xuất hóa đơn",
            ("done" if n_hd else "doing") if inv else "todo", "Hóa đơn & Chứng từ"),
        ("Thanh toán", g["payment"], lv(g["payment"], ("Đã thu đủ",), ("Thu một phần", "Đã thu theo phiếu", "Chưa thu")), "Hóa đơn & Chứng từ"),
    ]

def render_po_profile(groups):
    sec("HỒ SƠ 1 PO", "Đơn hàng đang ở bước nào", help="Gõ số PO hoặc tên khách. 8 bước từ báo giá đến thu tiền; bấm nút của bước còn thiếu để mở đúng trang xử lý.")
    mine = st.toggle("Chỉ khách của tôi", key="today_po_mine", value=bool(MY_CUSTOMERS), disabled=not MY_CUSTOMERS)
    pool = [g for g in groups if g["source"] != "Kho cũ" and (not mine or any(customer_match(c, g["customer"]) for c in MY_CUSTOMERS))]
    pool.sort(key=lambda g: (g["stage"] == "Closed", -(g["date"].toordinal() if g.get("date") else 0)))
    pick = st.selectbox("PO khách", range(len(pool)), index=None, key="today_po_pick", placeholder="Chọn / gõ số PO hoặc tên khách…",
                        format_func=lambda i: f"{pool[i]['number']} · {pool[i]['customer']} · {pool[i]['stage']}")
    if pick is None: return
    g = pool[pick]
    try: outcomes = fetch_all_rows("crm_quote_outcomes")
    except Exception: outcomes = []
    steps = po_timeline(g, outcomes, docs_by_po())
    color = {"done": UI["accent"], "doing": "#f59e0b", "todo": "#ef4444", "na": "#6b7280"}
    icon = {"done": "✓", "doing": "◐", "todo": "○", "na": "–"}
    html = "".join(f'<div style="flex:1;min-width:120px;border-top:3px solid {color[l]};padding:6px 8px">'
                   f'<div style="font-size:12px;opacity:.75">{i}. {_esc(n)}</div><div style="font-weight:600;color:{color[l]}">{icon[l]} {_esc(t)}</div></div>'
                   for i, (n, t, l, _) in enumerate(steps, 1))
    st.markdown(f'<div style="display:flex;flex-wrap:wrap;gap:6px">{html}</div>', unsafe_allow_html=True)
    if g["alerts"]: st.caption("⚠️ " + " · ".join(g["alerts"]))
    nxt = next((s for s in steps if s[2] in ("todo", "doing")), None)
    if nxt and nxt[3] in NAV_PAGES and st.button(f"➡️ Xử lý bước tiếp theo: {nxt[0]} (mở {nxt[3]})", key="today_po_go", type="primary"):
        st.session_state["_pending_nav"] = nxt[3]; st.rerun()

def render_today():
    sec("TỔNG QUAN · VIỆC HÔM NAY", "Việc cần làm hôm nay", f"{vn_now():%d/%m/%Y} · {CURRENT_USER['full_name']}",
        help="Gom mọi cảnh báo của chuông thành danh sách việc theo vai trò. Bấm 'Cập nhật tiến độ' ngay tại đây, không phải mở nhiều trang.")
    al = cached_alerts() if "Tracking" in NAV_PAGES else {}
    n = lambda *ks: sum(len(al.get(k, [])) for k in ks)
    follow = []
    if "Báo giá" in NAV_PAGES:
        try: follow = quote_followups(fetch_all_rows("crm_quotations_log"), fetch_all_rows("crm_quote_outcomes"), vn_now().date(),
                                      MY_CUSTOMERS if CURRENT_USER["role"] == "Sales" and MY_CUSTOMERS else None)
        except Exception as e: st.caption(f"Chưa đọc được lịch sử báo giá: {str(e)[:120]}")
    tiles = [("🛒 Đặt hàng NCC", n("not_ordered", "order_soon"), "chưa xác nhận đặt"), ("🚚 Giao khách", n("overdue", "ready"), "quá hạn / hàng đã về"),
             ("📅 Sắp đến hạn", n("due_soon", "late_ncc"), "giao ≤ hạn / NCC trễ"), ("🧾 Hóa đơn", n("need_invoice"), "chờ xuất HĐ"),
             ("💰 Công nợ", n("pay_overdue", "pay_soon"), "quá hạn / sắp hạn"), ("📨 Báo giá", len(follow), f"chờ phản hồi ≥ {QUOTE_FOLLOW_DAYS} ngày")]
    cols = st.columns(len(tiles))
    for c, (t, v, sub) in zip(cols, tiles): c.metric(t, v, help=sub, border=True)
    if al: render_alerts(al, "today")
    if follow:
        with st.expander(f"📨 {len(follow)} báo giá chờ khách phản hồi – gọi / email hỏi lại", expanded=CURRENT_USER["role"] == "Sales"):
            st.dataframe(pd.DataFrame(follow), hide_index=True, width="stretch")
            st.caption("Có kết quả thì ghi Trúng / Trượt ở Báo giá › Lịch sử để danh sách tự gọn và winrate đúng.")
    if "Quản lý PO" in NAV_PAGES or "Tracking" in NAV_PAGES:
        try: render_po_profile(cached_po_groups())
        except Exception as e: st.caption(f"Chưa dựng được hồ sơ PO: {str(e)[:160]}")

ALL_PAGES = ["Việc hôm nay", "Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Giao nhận & sửa chữa", "Tracking", "Invoice(HQ)", "Hóa đơn & Chứng từ", "Dự án", "Issue", "Master data", "Người dùng"]
NAV_GROUPS = {"Việc hôm nay": "Tổng quan", "Dashboard": "Tổng quan", "Báo giá": "Bán hàng", "Quản lý PO": "Bán hàng", "Dự án": "Bán hàng",
              "Tracking": "Hàng về & giao", "Invoice(HQ)": "Hàng về & giao", "Giao nhận & sửa chữa": "Hàng về & giao",
              "Hóa đơn & Chứng từ": "Tài chính", "Kho hàng": "Dữ liệu", "Master data": "Dữ liệu", "Issue": "Quản trị", "Người dùng": "Quản trị"}
NAV_ORDER = ["Việc hôm nay", "Dashboard", "Báo giá", "Quản lý PO", "Dự án", "Tracking", "Invoice(HQ)", "Giao nhận & sửa chữa",
             "Hóa đơn & Chứng từ", "Kho hàng", "Master data", "Issue", "Người dùng"]
ROLE_PAGES = {
    "Giám đốc": ALL_PAGES,
    "Sales": ["Việc hôm nay", "Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Giao nhận & sửa chữa", "Tracking", "Invoice(HQ)", "Hóa đơn & Chứng từ", "Dự án", "Issue", "Master data"],
    "Kế toán": ["Việc hôm nay", "Dashboard", "Giao nhận & sửa chữa", "Tracking", "Invoice(HQ)", "Hóa đơn & Chứng từ", "Issue", "Master data"],
    "Admin": ["Kho hàng", "Giao nhận & sửa chữa", "Issue", "Master data", "Người dùng"],
}
PERMS = {"see_cost": {"Giám đốc", "Sales", "Admin"}, "see_price": {"Giám đốc", "Sales", "Kế toán"},
         "manage_users": {"Giám đốc", "Admin"}, "danger": {"Giám đốc", "Admin"}}
SESSION_HOURS = 12

def norm_role(r):
    """Vai trò gõ tay trong DB (giam doc / GIÁM ĐỐC / dấu tổ hợp) -> đúng tên trong ROLES; lệch là mất trang Người dùng."""
    return next((x for x in ROLES if norm_key(x) == norm_key(r)), safe_str(r))

def can(perm, role=None):
    role = role or (st.session_state.get("auth_user") or {}).get("role", "")
    return role in PERMS.get(perm, set())

def hash_pw(pw, salt=None, it=200_000):
    import hashlib, secrets as _sec
    salt = salt or _sec.token_hex(16)
    return f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', safe_str(pw).encode(), salt.encode(), it).hex()}"

def check_pw(pw, stored):
    import hmac
    try:
        _, it, salt, _h = safe_str(stored).split("$")
        return hmac.compare_digest(hash_pw(pw, salt, int(it)), stored)
    except Exception: return False

def _sha(s):
    import hashlib
    return hashlib.sha256(safe_str(s).encode()).hexdigest()

def load_users():
    """Danh sách tài khoản; None nếu chưa có bảng crm_users (chưa chạy SUPABASE_MIGRATION.sql)."""
    try: return supabase.table("crm_users").select("*").execute().data or []
    except Exception: return None

def _start_session(u):
    import secrets as _sec
    tok = _sec.token_urlsafe(24)
    try:
        db_insert("crm_sessions", [{"token_hash": _sha(tok), "username": u["username"],
                                    "expires_at": (datetime.now() + timedelta(hours=SESSION_HOURS)).strftime("%Y-%m-%d %H:%M:%S")}])
        st.query_params["s"] = tok           # giữ đăng nhập khi tải lại trang (F5) trong 12 giờ
    except Exception: pass
    st.session_state["auth_user"] = {"username": u["username"], "full_name": safe_str(u.get("full_name")) or u["username"], "role": norm_role(u["role"])}
    try: db_update("crm_users", {"last_login": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}, "username", u["username"])
    except Exception: pass

def _resume_session(users):
    tok = st.query_params.get("s")
    if not tok or users is None: return None
    try: rows = supabase.table("crm_sessions").select("*").eq("token_hash", _sha(tok)).execute().data or []
    except Exception: return None
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    s = next((r for r in rows if safe_str(r.get("expires_at")) > now), None)
    u = next((x for x in users if s and x.get("username") == s.get("username") and safe_str(x.get("active")) != "N"), None)
    if u: st.session_state["auth_user"] = {"username": u["username"], "full_name": safe_str(u.get("full_name")) or u["username"], "role": norm_role(u["role"])}
    return u

def logout():
    tok = st.query_params.get("s")
    if tok:
        try: supabase.table("crm_sessions").delete().eq("token_hash", _sha(tok)).execute()
        except Exception: pass
    audit("đăng xuất")
    st.session_state.pop("auth_user", None)
    try: del st.query_params["s"]
    except Exception: pass

def require_login():
    """Chặn mọi nội dung cho tới khi đăng nhập. Trả về user {username, full_name, role}."""
    if st.session_state.get("auth_user"): return st.session_state["auth_user"]
    auto = safe_str(st.secrets.get("insecure_auto_login_role", ""))           # CHỈ cho bộ test tự động – không đặt trên máy thật
    if auto in ROLES:
        st.session_state["auth_user"] = {"username": "tester", "full_name": "Tester", "role": auto}; return st.session_state["auth_user"]
    users = load_users()
    if _resume_session(users): return st.session_state["auth_user"]
    _boot.empty()
    _l, mid, _r = st.columns([1, 1.15, 1])
    with mid:
        st.markdown(f'<div class="crm-brand" style="justify-content:center;height:auto;margin:6vh 0 4px;font-size:22px">APL CRM</div>'
                    f'<div class="crm-sub" style="text-align:center;margin-bottom:14px">Đăng nhập để tiếp tục</div>', unsafe_allow_html=True)
        if users is None:   # chưa có bảng tài khoản -> vào tạm bằng mật khẩu admin để còn chạy SQL
            st.warning("Chưa có bảng tài khoản: chạy **SUPABASE_MIGRATION.sql** trong Supabase. Trong lúc chờ có thể vào tạm bằng mật khẩu admin (quyền Giám đốc).")
            with st.form("f_tmp_login"):
                pw = st.text_input("Mật khẩu admin", type="password")
                if st.form_submit_button("Vào tạm", type="primary"):
                    if pw.strip() == ADMIN_PASS.strip():
                        st.session_state["auth_user"] = {"username": "admin-tam", "full_name": "Admin (tạm)", "role": "Giám đốc"}; st.rerun()
                    st.error("Sai mật khẩu – dùng dòng **admin_password** trong secrets.toml (không phải project_admin_password).")
            st.stop()
        if not users:       # lần đầu: tạo tài khoản Giám đốc (cần mật khẩu admin trong secrets để người lạ không tự tạo được)
            st.info("Chưa có tài khoản nào. Tạo tài khoản **Giám đốc** đầu tiên (cần mật khẩu admin trong secrets.toml).")
            with st.form("f_first_user"):
                un = st.text_input("Tên đăng nhập").strip().lower(); fn = st.text_input("Họ tên")
                p1 = st.text_input("Mật khẩu (≥ 8 ký tự)", type="password"); ap = st.text_input("Mật khẩu admin (secrets)", type="password")
                if st.form_submit_button("Tạo tài khoản & đăng nhập", type="primary"):
                    if ap.strip() != ADMIN_PASS.strip():
                        st.error("Sai mật khẩu admin. Lấy giá trị dòng **admin_password** trong mục [google_oauth] của secrets.toml "
                                 "(KHÔNG phải dòng project_admin_password).")
                    elif not re.fullmatch(r"[a-z0-9._-]{3,30}", un): st.error("Tên đăng nhập 3–30 ký tự: chữ thường không dấu, số, . _ -")
                    elif len(p1) < 8: st.error("Mật khẩu cần ít nhất 8 ký tự.")
                    else:
                        u = {"username": un, "full_name": fn or un, "role": "Giám đốc", "pw_hash": hash_pw(p1), "active": "Y"}
                        db_insert("crm_users", [u]); _start_session(u); audit("tạo tài khoản đầu tiên", "crm_users", un); st.rerun()
            st.stop()
        fails = st.session_state.get("_login_fails", [])
        fails = [t for t in fails if time.time() - t < 60]
        with st.form("f_login"):
            un = st.text_input("Tên đăng nhập", key="login_user").strip().lower()
            pw = st.text_input("Mật khẩu", type="password", key="login_pw")
            if st.form_submit_button("Đăng nhập", type="primary", width="stretch"):
                u = next((x for x in users if safe_str(x.get("username")).lower() == un), None)
                if len(fails) >= 5: st.error("Sai quá 5 lần – thử lại sau 1 phút.")
                elif u and safe_str(u.get("active")) != "N" and check_pw(pw, u.get("pw_hash")):
                    st.session_state.pop("_login_fails", None); _start_session(u); audit("đăng nhập"); st.rerun()
                else:
                    st.session_state["_login_fails"] = fails + [time.time()]
                    st.error("Sai tên đăng nhập / mật khẩu, hoặc tài khoản đã bị khóa.")
        st.caption("Quên mật khẩu: nhờ Giám đốc / Admin đặt lại ở trang Người dùng.")
    st.stop()

def clean_po_items(df):
    if df is None or df.empty: return df
    def keep(r):
        code, name, specs = r.get("Item code",r.get("code")), r.get("Item name",r.get("name")), r.get("SPECS",r.get("Specs",r.get("specs")))
        if norm_key(code) in {"total","subtotal","grandtotal","tongcong"}: return False
        return not is_terms_line(code,name,specs)
    out = df[df.apply(keep,axis=1)].reset_index(drop=True).copy()
    if "No" in out: out["No"] = range(1,len(out)+1)
    return out

def repair_warranty(row, today=None):
    import calendar
    today = today or vn_now().date()
    start = parse_date(row.get("returned_on"))
    if not is_true(row.get("warranty_required")) or not is_true(row.get("repair_success")) or not start:
        return {"start":None,"end":None,"days":None}
    months = int(to_float(row.get("warranty_months")))
    if months <= 0: return {"start":None,"end":None,"days":None}
    month_index = start.year*12 + start.month-1 + months
    year, month = divmod(month_index,12); month += 1
    end = start.replace(year=year,month=month,day=min(start.day,calendar.monthrange(year,month)[1]))
    return {"start":start,"end":end,"days":(end-today).days}

def repair_stage(row):
    if parse_date(row.get("delivered_on")): return "Đã trả khách"
    if parse_date(row.get("returned_on")): return "Đã nhận về"
    if parse_date(row.get("sent_on")): return "Đang sửa tại NCC"
    return "Đã nhận từ khách"

def validate_repair(row, today=None):
    today = today or vn_now().date(); errors=[]
    if not safe_str(row.get("item_name")) or not safe_str(row.get("customer")): errors.append("Điền tên hàng và khách hàng.")
    if to_float(row.get("qty")) <= 0: errors.append("Số lượng phải lớn hơn 0.")
    if to_float(row.get("repair_cost")) < 0: errors.append("Giá sửa không được âm.")
    dates = {k:parse_date(row.get(k)) for k in ("received_on","sent_on","expected_return_on","returned_on","delivered_on","warranty_claim_on")}
    if not dates["received_on"]: errors.append("Chọn ngày nhận hàng từ khách.")
    if dates["sent_on"] and not safe_str(row.get("supplier")): errors.append("Chọn NCC trước khi ghi ngày gửi sửa.")
    for later,earlier in (("sent_on","received_on"),("expected_return_on","sent_on"),("returned_on","sent_on"),("returned_on","received_on"),("delivered_on","returned_on")):
        if dates[later] and dates[earlier] and dates[later] < dates[earlier]: errors.append(f"Ngày {later} không được trước {earlier}.")
    if dates["delivered_on"] and not dates["returned_on"]: errors.append("Ghi ngày nhận về trước khi trả khách.")
    if dates["delivered_on"] and not safe_str(row.get("delivery_method")): errors.append("Chọn phương thức gửi trả khách.")
    for key in ("received_on","sent_on","returned_on","delivered_on","warranty_claim_on"):
        if dates[key] and dates[key] > today: errors.append("Ngày thực tế không được ở tương lai; dùng ngày dự kiến nhận về để lập kế hoạch.")
    if is_true(row.get("warranty_required")) and int(to_float(row.get("warranty_months"))) <= 0: errors.append("Nhập số tháng bảo hành lớn hơn 0.")
    return list(dict.fromkeys(errors))

def save_repair_job(payload, original=None):
    errors = validate_repair(payload)
    if errors: raise ValueError(" ".join(errors))
    payload = dict(payload,updated_at=datetime.utcnow().isoformat()+"Z")
    if original:
        query = supabase.table("crm_repair_jobs").update(payload).eq("job_key",payload["job_key"]).eq("updated_at",original["updated_at"])
        result = query.execute()
        if not result.data: raise ValueError("Phiếu đã được người khác sửa. Tải lại phiếu trước khi lưu để không ghi đè.")
    else: db_insert("crm_repair_jobs",[payload])

@st.cache_data(ttl=300,max_entries=12,show_spinner=False)
def repair_image_bytes(file_id):
    from PIL import Image
    data = download_from_drive(file_id)
    if data is None: return None
    image = Image.open(data).convert("RGB"); image.thumbnail((1400,1400))
    output=io.BytesIO(); image.save(output,format="JPEG",quality=85)
    return output.getvalue()

def render_repair_jobs():
    import uuid
    sec("GIAO NHẬN · SỬA CHỮA", "Quản lý giao nhận & bảo hành")
    rows = [r for r in fetch_all_rows("crm_repair_jobs") if not r.get("archived")]
    search = st.text_input("Tìm phiếu / hàng / serial / khách / NCC",key="repair_search")
    show = [r for r in rows if not search or norm_key(search) in norm_key(" ".join(safe_str(r.get(c)) for c in ("job_key","item_name","specs","serial_no","customer","supplier")))]
    labels = {"job_key":"Phiếu","item_name":"Name","specs":"Specs","serial_no":"Serial No","qty":"SL","unit":"ĐVT","customer":"Khách hàng","supplier":"NCC",
              "received_on":"Nhận từ khách","sent_on":"Gửi sửa","expected_return_on":"Hẹn nhận về","returned_on":"Nhận về","repair_cost":"Giá sửa","delivered_on":"Trả khách","delivery_method":"Cách trả"}
    display=[]
    for r in show:
        record={label:r.get(c) for c,label in labels.items() if c != "repair_cost" or can("see_cost")}
        warranty=repair_warranty(r)
        record.update({"Trạng thái":repair_stage(r),"Kết quả":"Chưa có" if r.get("repair_success") is None else ("Thành công" if is_true(r.get("repair_success")) else "Không sửa được"),
                       "BH đến":warranty["end"].isoformat() if warranty["end"] else "", "BH còn ngày":warranty["days"],"Yêu cầu BH":r.get("warranty_claim_on")})
        display.append(record)
    if display: st.dataframe(pd.DataFrame(display),hide_index=True,width="stretch")
    else: st.info("Chưa có phiếu phù hợp. Chọn Nhận hàng mới để bắt đầu.")
    choices=[""]+[r["job_key"] for r in show]
    lookup={r["job_key"]:r for r in show}
    pending=st.session_state.pop("_repair_pending_pick",None)
    if pending in choices: st.session_state["repair_pick"]=pending
    if st.session_state.get("repair_pick") not in choices: st.session_state["repair_pick"]=""
    selected=st.selectbox("Mở phiếu",choices,key="repair_pick",format_func=lambda k:"＋ Nhận hàng mới" if not k else f"{k} · {safe_str(lookup[k].get('item_name'))} · {safe_str(lookup[k].get('customer'))}")
    edit_slot="_repair_edit_base"
    if st.session_state.get("_repair_edit_selected") != selected or edit_slot not in st.session_state:
        st.session_state[edit_slot]=dict(lookup.get(selected,{})); st.session_state["_repair_edit_selected"]=selected
        st.session_state["_repair_new_key"]="SC-"+vn_now().strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:6].upper()
    original=st.session_state[edit_slot]; key=selected or st.session_state["_repair_new_key"]
    if selected and st.button("↻ Tải lại phiếu",key="repair_reload"):
        st.session_state.pop(edit_slot,None); st.rerun()
    warranty=repair_warranty(original)
    if warranty["end"]:
        (st.success if warranty["days"]>=0 else st.warning)(f"Bảo hành từ {warranty['start']:%d/%m/%Y} đến {warranty['end']:%d/%m/%Y} · " + (f"còn {warranty['days']} ngày" if warranty["days"]>=0 else f"đã hết {-warranty['days']} ngày"))
    elif original.get("warranty_required"): st.caption("Bảo hành bắt đầu từ ngày thực tế nhận hàng sửa về, sau khi xác nhận sửa thành công.")
    if original.get("expected_return_on") and not original.get("returned_on") and days_left(original["expected_return_on"]) < 0:
        st.warning("Phiếu đã quá ngày dự kiến nhận về; cần kiểm tra với NCC.")
    editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
    if not editable: st.caption("Tài khoản này xem thông tin; Sales/Admin/Giám đốc cập nhật phiếu.")
    with st.form("repair_form_"+key):
        a,b,c=st.columns(3)
        name=a.text_input("Name",value=safe_str(original.get("item_name")))
        specs=b.text_input("Specs",value=safe_str(original.get("specs")))
        serial=c.text_input("Serial No",value=safe_str(original.get("serial_no")))
        a,b,c,d=st.columns(4)
        qty=a.number_input("Số lượng",min_value=0.001,value=to_float(original.get("qty")) or 1.0,step=1.0)
        unit=b.text_input("Đơn vị tính",value=safe_str(original.get("unit")) or "EA")
        customers=[""]+sorted(({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers")} | {safe_str(original.get("customer"))}) - {""})
        suppliers=[""]+sorted(({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_suppliers")} | {safe_str(original.get("supplier"))}) - {""})
        customer=c.selectbox("Khách hàng",customers,index=customers.index(safe_str(original.get("customer"))))
        supplier=d.selectbox("Nhà cung cấp sửa",suppliers,index=suppliers.index(safe_str(original.get("supplier"))))
        a,b,c=st.columns(3)
        received=a.date_input("Ngày nhận từ khách",value=parse_date(original.get("received_on")) or vn_now().date(),format="DD/MM/YYYY")
        sent=b.date_input("Ngày gửi đi sửa",value=parse_date(original.get("sent_on")),format="DD/MM/YYYY")
        expected=c.date_input("Ngày dự kiến nhận về",value=parse_date(original.get("expected_return_on")),format="DD/MM/YYYY")
        a,b,c=st.columns(3)
        returned=a.date_input("Ngày thực tế nhận về",value=parse_date(original.get("returned_on")),format="DD/MM/YYYY")
        result_opts=["Chưa có kết quả","Sửa thành công","Không sửa được"]
        result=b.selectbox("Kết quả sửa",result_opts,index=0 if original.get("repair_success") is None else (1 if is_true(original.get("repair_success")) else 2))
        cost=to_float(original.get("repair_cost"))
        if can("see_cost"): cost=c.number_input("Giá sửa (VND)",min_value=0.0,value=cost,step=1000.0)
        else: c.caption("🔒 Giá sửa chỉ hiển thị cho người có quyền xem chi phí.")
        a,b,c=st.columns(3)
        required=a.checkbox("Có bảo hành",value=is_true(original.get("warranty_required")))
        months=b.number_input("Bảo hành (tháng)",min_value=0,max_value=120,value=int(to_float(original.get("warranty_months"))),step=1)
        claim=c.date_input("Ngày yêu cầu bảo hành",value=parse_date(original.get("warranty_claim_on")),format="DD/MM/YYYY")
        a,b=st.columns(2)
        delivered=a.date_input("Ngày gửi trả khách",value=parse_date(original.get("delivered_on")),format="DD/MM/YYYY")
        methods=["","Taxi","Xe ghép","CPN","Giao tận nơi","Lái xe công ty","Khác"]
        method=b.selectbox("Phương thức gửi khách",methods,index=methods.index(safe_str(original.get("delivery_method"))) if original.get("delivery_method") in methods else 0)
        note=st.text_area("Ghi chú",value=safe_str(original.get("note")))
        photos=st.file_uploader("Ảnh hàng (tối đa 4 ảnh mỗi lần, 5 MB/ảnh)",type=["png","jpg","jpeg","webp"],accept_multiple_files=True,key="repair_photos_"+key)
        saved=st.form_submit_button("💾 Lưu phiếu giao nhận",disabled=not editable,type="primary")
    images=original.get("images") or []
    if isinstance(images,str):
        try: images=json.loads(images)
        except Exception: images=[]
    if saved:
        payload=dict(job_key=key,item_name=name.strip(),specs=specs.strip(),serial_no=serial.strip(),qty=qty,unit=unit.strip(),customer=customer,supplier=supplier,
                     received_on=received,sent_on=sent,expected_return_on=expected,returned_on=returned,repair_success=None if result==result_opts[0] else result==result_opts[1],
                     repair_cost=cost,warranty_required=required,warranty_months=int(months),warranty_claim_on=claim,delivered_on=delivered,delivery_method=method,note=note)
        errors=validate_repair(payload)
        if len(photos or [])>4 or any(getattr(p,"size",len(p.getvalue()))>5*1024*1024 for p in photos or []): errors.append("Mỗi lần tối đa 4 ảnh, mỗi ảnh không quá 5 MB.")
        if errors: st.error(" ".join(errors))
        else:
            try:
                import hashlib
                from PIL import Image
                images=list(images)
                for photo in photos or []:
                    data=photo.getvalue(); digest=hashlib.sha256(data).hexdigest()
                    if any(i.get("sha256")==digest for i in images): continue
                    image=Image.open(io.BytesIO(data)).convert("RGB"); image.thumbnail((1600,1600))
                    out=io.BytesIO(); image.save(out,format="JPEG",quality=88); out.seek(0)
                    filename=digest[:12]+".jpg"
                    folder,fid=upload_to_drive_structured(out,["GIAO_NHAN",str(received.year),safe_fname(customer),key],filename,public=False)
                    if not fid: raise ValueError("Ảnh chưa lưu được lên Drive; phiếu chưa được cập nhật.")
                    images.append(dict(file_id=fid,file_name=photo.name,sha256=digest))
                for c,v in list(payload.items()):
                    if hasattr(v,"isoformat"): payload[c]=v.isoformat()
                payload["images"]=images
                if not original: payload["created_by"]=CURRENT_USER["username"]
                save_repair_job(payload,original or None)
                st.session_state.pop(edit_slot,None); st.session_state["_repair_pending_pick"]=key
                st.toast("Đã lưu phiếu giao nhận."); st.rerun()
            except Exception as e: st.error(f"Chưa lưu phiếu: {e}")
    if images and st.toggle(f"Xem ảnh hàng ({len(images)})",key="repair_show_photos_"+key):
        for photo in images:
            try:
                data=repair_image_bytes(photo["file_id"])
                if data: st.image(data,caption=photo.get("file_name",""),width=240)
            except Exception: st.caption("Chưa tải được ảnh. Kiểm tra kết nối Google Drive.")

def supplier_po_path(supplier, customer_po, today=None):
    today = today or vn_now().date()
    return ["PO_NCC",str(today.year),safe_fname(supplier),f"{today.month:02d}",safe_fname(customer_po)]

def clear_po_outputs():
    for key in ("_ncc_out", "_ncc_form_err", "_ncc_drive_err", "_ncc_renum", "_po_std_file", "_po_doc_err", "_po_quote_ref", "_follow_err"):
        st.session_state.pop(key, None)

def reset_po_workspace():
    clear_po_outputs()
    st.session_state.pop("_po_edit_identity",None)
    for key in list(st.session_state):
        if key.startswith(("_pending_po_", "_po_load_")) or key in ("po_no_input", "po_no_input_val", "po_cust_sel", "po_date_val", "po_overwrite", "_po_from_quote", "_po_action_panel"):
            st.session_state.pop(key, None)
    st.session_state["po_main_df"] = pd.DataFrame()
    st.session_state["po_upload_ver"] = st.session_state.get("po_upload_ver", 0) + 1

def supplier_po_text(rows, rmb=False):
    price_col = "Buying price(RMB)" if rmb else "Buying price(VND)"
    def num(v): return f"{to_float(v):,.2f}".rstrip("0").rstrip(".")
    cells = [[str(i), " ".join(safe_str(r.get("Item name")).split())," ".join(safe_str(r.get("SPECS") or r.get("Specs") or r.get("Item code")).split()), num(r.get("Q'ty")), num(r.get(price_col)), num(to_float(r.get("Q'ty"))*to_float(r.get(price_col)))] for i,r in enumerate(rows,1)]
    heads = ["No", "Item Name", "Specs/Part Number", "Q'ty", "Unit Price", "Amount"]
    widths = [max(len(heads[i]), max((len(r[i]) for r in cells), default=0)) for i in range(6)]
    lines = [" | ".join(h.ljust(widths[i]) for i,h in enumerate(heads))]
    lines += [" | ".join(v.ljust(widths[i]) if i<3 else v.rjust(widths[i]) for i,v in enumerate(row)) for row in cells]
    lines += ["-"*len(lines[0]), "Total Amount: " + num(sum(to_float(r.get("Q'ty"))*to_float(r.get(price_col)) for r in rows))]
    return "\n".join(lines)+"\n"

def po_stock_match(rows, code, name, specs, aliases=None, customer=""):
    """Resolve exact SKU/partner aliases, then canonical codes; never fuzzy-match an item."""
    key = norm_key(code)
    sku = lookup_sku(aliases or {}, [code], customer) if aliases else ""
    candidates = [r for r in rows if (sku and safe_str(r.get("sku")).upper()==sku.upper()) or
                  (key and key in {norm_key(r.get(f)) for f in ("item_code","hev_code","imv_code","specs")}) or
                  (norm_key(name) and norm_key(name)==norm_key(r.get("item_name")) and norm_key(specs)==norm_key(r.get("specs")))]
    return max(candidates,key=lambda r:(safe_str(r.get("po_date")),safe_str(r.get("created_at")),to_float(r.get("id")))) if candidates else None

def store_supplier_po_file(supplier_po, supplier, customer_po, customer, filename, data):
    path = supplier_po_path(supplier,customer_po)
    folder, fid = upload_to_drive_structured(io.BytesIO(data),path,filename,public=False)
    if not fid: raise RuntimeError("Chưa lưu được file lên Google Drive; có thể tải bản Excel về máy và thử lưu lại.")
    payload = dict(supplier_po=supplier_po,supplier=supplier,customer_po=customer_po,customer=customer,
                   file_name=filename,file_id=fid,folder_link=folder,file_link=f"https://drive.google.com/file/d/{fid}/view",stored_path=" / ".join(path+[filename]))
    supabase.table("crm_po_files").upsert(payload,on_conflict="supplier_po").execute()
    return payload["file_link"]

def confirm_supplier_order(po_no):
    """Xác nhận đã đặt hàng NCC – dùng chung cho Quản lý PO và Tracking."""
    tracking = next((r for r in fetch_all_rows("crm_tracking") if r.get("po_no")==po_no and r.get("order_type")=="NCC"),None)
    if tracking and safe_str(tracking.get("ordered_at")): return False
    orders = [] if tracking else [r for r in fetch_all_rows("db_supplier_orders") if safe_str(r.get("po_number")) == po_no]
    if not tracking:
        if not orders: raise ValueError("Không tìm thấy PO nhà cung cấp.")
        upsert_tracking(po_no,orders[0].get("supplier"),"NCC",ORDER_WAIT,orders[0].get("eta",""))
    payload = dict(ordered_at=vn_now().strftime("%Y-%m-%d %H:%M"),ordered_by=CURRENT_USER["username"],last_update=vn_now().strftime("%d/%m/%Y"))
    if not tracking or safe_str(tracking.get("status")) in ("",ORDER_WAIT,"Waiting"): payload["status"]="Ordered"
    supabase.table("crm_tracking").update(payload).eq("po_no",po_no).eq("order_type","NCC").execute()
    _partner = (tracking or {}).get("partner") or (orders[0].get("supplier") if orders else "")
    tg_event(f"ordered:{po_no}", f"🛒 Đã đặt hàng NCC: PO <b>{tg_esc(po_no)}</b> · {tg_esc(_partner)} · {tg_esc(CURRENT_USER['full_name'])}", "po")
    return True

def rename_customer_po(customer, old, new):
    customer, old, new = (safe_str(v).strip() for v in (customer,old,new))
    if not customer or not old or not new: raise ValueError("Điền đủ khách hàng, số PO cũ và số PO final.")
    if new == old: return {"changed":0}
    result = _raw_supabase.rpc("crm_rename_customer_po",dict(p_customer=customer,p_old=old,p_new=new)).execute().data
    for table in ("db_customer_orders","db_supplier_orders","crm_tracking","crm_payments","crm_po_follow","crm_shared_history","crm_quote_outcomes","crm_purchases","crm_documents","crm_po_files","crm_projects"):
        _bump(table)
    _RUN_CACHE.clear(); audit("đổi số PO khách","db_customer_orders",f"{customer}: {old} -> {new}")
    return result

def render_po_workflow_actions(context=None, supplier_po=""):
    if context:
        identity = (context["customer"], context["number"], supplier_po)
        if st.session_state.get("_po_tools_identity") != identity:
            st.session_state["_po_tools_identity"] = identity
            if context["source"] == "PO đã lưu":
                st.session_state["po_manage_customer"] = context["customer"]
                st.session_state["po_manage_numbers"] = [context["number"]]
                st.session_state["po_manage_all"] = False
            pairs = {(safe_str(r.get("customer")), safe_str(r.get("po_number"))) for r in fetch_all_rows("db_customer_orders")}
            if identity[:2] in pairs: st.session_state["po_rename_pick"] = identity[:2]
            numbers = sorted({safe_str(r.get("po_number")) for r in context["suppliers"]})
            if numbers: st.session_state["po_supplier_pick"] = supplier_po or numbers[0]
    elif supplier_po:
        st.session_state["po_supplier_pick"] = supplier_po
    with st.expander("⋯ Chức năng PO",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
        if context:
            edit, track, left, right, manage = st.columns(5)
            if edit.button("📥 Mở sửa PO", key="po_register_edit", disabled=context["source"] != "PO đã lưu"):
                po_open_saved(context["customer"], context["number"])
            if track.button("📦 Tracking", key="po_register_tracking"):
                st.session_state["_pending_nav"] = "Tracking"
                st.session_state["_po_tracking_customer"] = context["customer"]
                st.session_state["_po_tracking_number"] = context["number"]
                st.rerun()
        else:
            left, right, manage = st.columns(3)
    if left.button("🏭 PO NCC · xác nhận đã đặt hàng",key="po_supplier_actions",width="stretch",disabled=bool(context and not context["suppliers"])):
        st.session_state["_po_action_panel"] = "" if st.session_state.get("_po_action_panel")=="supplier" else "supplier"
    if right.button("✏️ Cập nhật số PO khách",key="po_rename_actions",width="stretch",disabled=bool(context and context["source"] != "PO đã lưu")):
        st.session_state["_po_action_panel"] = "" if st.session_state.get("_po_action_panel")=="rename" else "rename"
    if manage.button("🗂 Sửa / xóa PO đã lưu",key="po_manage_actions",width="stretch",disabled=bool(context and context["source"] != "PO đã lưu")):
        st.session_state["_po_action_panel"] = "manage"
    mode = st.session_state.get("_po_action_panel")
    if mode == "supplier":
        orders = fetch_all_rows("db_supplier_orders")
        unique = {safe_str(r.get("po_number")):r for r in orders if safe_str(r.get("po_number"))}
        if not unique: st.info("Chưa có PO NCC. Tải PO khách rồi bấm Đặt hàng NCC để tạo."); return
        po = st.selectbox("PO NCC",sorted(unique),key="po_supplier_pick",format_func=lambda p:f"{p} · {safe_str(unique[p].get('supplier'))} · KH {safe_str(unique[p].get('customer_po'))}")
        tr = next((r for r in fetch_all_rows("crm_tracking") if r.get("po_no")==po and r.get("order_type")=="NCC"),{})
        if tr.get("ordered_at"): st.success(f"Đã đặt hàng: {tr['ordered_at']} · {safe_str(tr.get('ordered_by'))}")
        elif st.button("✅ Xác nhận đã đặt hàng với NCC",key="po_confirm_supplier",type="primary"):
            try:
                confirm_supplier_order(po); st.toast("Đã xác nhận đặt hàng với NCC."); st.rerun()
            except Exception as e: st.error(f"Chưa xác nhận được: {e}")
        stored = next((r for r in fetch_all_rows("crm_po_files") if r.get("supplier_po")==po),None)
        if stored:
            st.caption(stored.get("stored_path","")); st.link_button("📂 Mở file PO NCC",stored["file_link"])
            if stored.get("folder_link"): st.link_button("📁 Mở thư mục PO NCC",stored["folder_link"])
        else: st.caption("PO cũ chưa có liên kết lưu bền vững. Tạo/xuất lại PO NCC để lưu file và đường dẫn.")
    elif mode == "rename":
        pairs = sorted({(safe_str(r.get("customer")),safe_str(r.get("po_number"))) for r in fetch_all_rows("db_customer_orders") if r.get("po_number")})
        if not pairs: st.info("Chưa có PO khách đã lưu."); return
        customer, old = st.selectbox("PO khách cần cập nhật",pairs,key="po_rename_pick",format_func=lambda p:f"{p[0]} · {p[1]}")
        new = st.text_input("Số PO final",key="po_final_number")
        pw = st.text_input("Mật khẩu xác nhận",type="password",key="po_rename_password")
        confirmed = st.checkbox("Xác nhận đổi số PO và đồng bộ toàn bộ liên kết",key="po_rename_confirm")
        st.caption("Đổi số đồng thời ở PO khách, liên kết NCC, Tracking, chi phí và chứng từ. File đã lưu giữ nguyên liên kết.")
        if st.button("Lưu số PO final",key="po_rename_save",type="primary"):
            try:
                if not confirmed or not verify_password(pw): raise ValueError("Cần xác nhận và mật khẩu đúng.")
                rename_customer_po(customer,old,new)
                if st.session_state.get("_po_edit_identity")== (customer,old): st.session_state["_po_edit_identity"]=(customer,new.strip())
                if safe_str(st.session_state.get("po_no_input")) == old: st.session_state["_pending_po_no"]=new.strip()
                st.session_state["_po_action_panel"]=""; st.toast("Đã cập nhật số PO và các liên kết."); st.rerun()
            except Exception as e: st.error(f"Chưa đổi số PO: {e}")
    elif mode == "manage":
        render_po_manager()

def dashboard_po_groups(rows):
    groups = {}
    for row in rows:
        customer, number = safe_str(row.get("customer")), safe_str(row.get("po_number"))
        if not customer or not number: continue
        group = groups.setdefault((customer, number), dict(customer=customer, po_number=number, rows=[], seen=set(), duplicates=0))
        signature = (norm_key(row.get("item_code")), norm_key(row.get("item_name")), to_float(row.get("qty")), to_float(row.get("unit_price")), to_float(row.get("total_price")))
        if signature in group["seen"]: group["duplicates"] += 1
        group["seen"].add(signature); group["rows"].append(row)
    return groups

def render_dashboard_po_manager(rows, stock_rows):
    with st.expander("🔎 Kiểm tra / xóa PO trên Dashboard", expanded=False):
        groups = dashboard_po_groups(rows)
        customers = sorted({customer for customer, _ in groups})
        customer = st.selectbox("Lọc khách hàng", [""] + customers, key="dash_po_customer")
        search = st.text_input("Lọc số PO", key="dash_po_search").strip().casefold()
        duplicates_only = st.checkbox("Chỉ hiện PO có dòng nghi trùng", key="dash_po_duplicates")
        visible = {key: value for key, value in groups.items() if (not customer or key[0] == customer) and (not search or search in key[1].casefold()) and (not duplicates_only or value["duplicates"])}
        st.caption("Nghi trùng = cùng PO, mã/tên hàng, số lượng và giá. Kiểm tra trước khi xóa toàn bộ PO; lịch sử giá mua trong Kho được giữ lại.")
        if not visible:
            st.info("Không có PO phù hợp bộ lọc."); return
        st.dataframe(pd.DataFrame([{"Khách hàng": c, "Số PO": n, "Số dòng": len(g["rows"]), "Dòng nghi trùng": g["duplicates"], "Doanh số": sum(to_float(r.get("total_price")) for r in g["rows"])} for (c,n),g in visible.items()]), hide_index=True, width="stretch")
        selected = st.selectbox("PO cần kiểm tra / xóa", list(visible), index=None, format_func=lambda key: f"{key[0]} · {key[1]}", key="dash_po_selected")
        if selected is None: return
        st.dataframe(pd.DataFrame(visible[selected]["rows"]), hide_index=True, width="stretch")
        password = st.text_input("Mật khẩu xác nhận xóa PO", type="password", key="dash_po_password")
        confirmed = st.checkbox("Xóa toàn bộ PO đã chọn khỏi dữ liệu giao dịch và Dashboard (có thể khôi phục)", key="dash_po_confirm")
        if st.button("🗑 Xóa PO này khỏi Dashboard & dữ liệu", key="dash_po_delete"):
            try:
                if not confirmed or not verify_password(password): raise ValueError("Cần xác nhận và mật khẩu đúng.")
                customer, number = selected
                active = [r for r in fetch_all_rows("db_customer_orders") if safe_str(r.get("customer")) == customer and safe_str(r.get("po_number")) == number]
                if active:
                    _raw_supabase.rpc("crm_archive_po", dict(p_customer=customer, p_numbers=[number], p_actor=CURRENT_USER["username"])).execute()
                else:
                    # Legacy warehouse-only PO: archive sale identities, retain stock and purchase prices.
                    ids = {str(r.get("_stock_id")) for r in visible[selected]["rows"] if r.get("_stock_id") is not None}
                    stock = [r for r in stock_rows if (str(r.get("id")) in ids) or (safe_str(r.get("po_no")) == number and safe_str(r.get("customer")) == customer)]
                    if not stock: raise ValueError("Không xác định được dòng Kho nguồn; hãy kiểm tra PO trước khi xóa.")
                    _raw_supabase.table("crm_po_archive").insert(dict(created_by=CURRENT_USER["username"], customer=customer, po_numbers=[number], snapshot={"crm_purchases":stock,"_dashboard_only":True})).execute()
                po_invalidate_all(); st.toast("Đã loại PO khỏi Dashboard; bản khôi phục nằm trong Quản lý PO."); st.rerun()
            except Exception as error: st.error(f"Chưa xóa PO: {error}")

def po_invalidate_all():
    for tb in ("db_customer_orders","db_supplier_orders","crm_tracking","crm_payments","crm_po_follow","crm_shared_history","crm_quote_outcomes","crm_po_files","crm_purchases","crm_documents","crm_po_archive"):
        _bump(tb)
    _RUN_CACHE.clear()

def po_register_key(customer, number):
    # Preserve punctuation: P-1 and P1 are different orders.
    return (safe_str(customer).strip().casefold(), safe_str(number).strip().casefold())


def po_register_groups(orders, suppliers=(), tracking=(), follows=(), payments=(), costs=(), stock=(), periods=None, today=None):
    """Read-only order register. Money is aggregated before joining one-to-many data."""
    today = today or vn_now().date()
    groups = {}
    for source, rows in (("PO đã lưu", orders), ("Kho cũ", stock)):
        for row in rows:
            key = po_register_key(row.get("customer"), row.get("po_number"))
            if not all(key): continue
            if source == "Kho cũ" and key in groups and groups[key]["source"] == "PO đã lưu": continue
            g = groups.setdefault(key, dict(key=key, customer=safe_str(row.get("customer")), number=safe_str(row.get("po_number")),
                                           source=source, rows=[], suppliers=[], follows=[], payments=[], costs=[], tracking=[]))
            g["rows"].append(row)
    for row in suppliers:
        key = po_register_key(row.get("customer"), row.get("customer_po"))
        if not all(key):
            # Supplier-only rows with no customer identity remain visible in the supplier list.
            continue
        g = groups.setdefault(key, dict(key=key, customer=safe_str(row.get("customer")), number=safe_str(row.get("customer_po")),
                                       source="Chỉ PO NCC", rows=[], suppliers=[], follows=[], payments=[], costs=[], tracking=[]))
        g["suppliers"].append(row)
    for rows, field, customer_col, number_col in ((tracking, "tracking", "partner", "po_no"),
            (follows, "follows", "customer", "po_no"), (payments, "payments", "partner", "po_no"),
            (costs, "costs", "customer", "quote_no")):
        for row in rows:
            if field == "tracking" and safe_str(row.get("order_type")) != "KH": continue
            g = groups.get(po_register_key(row.get(customer_col), row.get(number_col)))
            if g is not None: g[field].append(row)
    supp_tracking = {}
    for row in tracking:
        if safe_str(row.get("order_type")) == "NCC":
            supp_tracking[po_register_key(row.get("partner"), row.get("po_no"))] = row
    result = []
    item_key = lambda r: tuple(safe_str(r.get(c)).strip().casefold() for c in ("item_code", "item_name", "specs"))
    for g in groups.values():
        rows, sr, fr, pr = g["rows"], g["suppliers"], g["follows"], g["payments"]
        operational = bool(sr or fr or g["tracking"])
        by_ncc = {}
        for r in sr: by_ncc.setdefault((safe_str(r.get("supplier")), safe_str(r.get("po_number"))), []).append(r)
        confirmed, received, placed = 0, 0.0, sum(max(0, to_float(r.get("qty"))) for r in sr)
        for (supplier, no), lines in by_ncc.items():
            tr = supp_tracking.get(po_register_key(supplier, no), {})
            confirmed += bool(tr.get("ordered_at"))
            for r in lines:
                q = max(0, to_float(r.get("qty")))
                rec = q if safe_str(r.get("qty_received")) == "" and tr.get("status") in ("Arrived", "Delivered") else to_float(r.get("qty_received"))
                received += min(q, max(0, rec))
        demand, supply = {}, {}
        for r in rows: demand[item_key(r)] = demand.get(item_key(r), 0) + max(0, to_float(r.get("qty")))
        for r in sr: supply[item_key(r)] = supply.get(item_key(r), 0) + max(0, to_float(r.get("qty")))
        covered = bool(demand) and all(supply.get(k, 0) >= q for k, q in demand.items())
        g["placing"] = (f"Đã xác nhận {confirmed}/{len(by_ncc)} PO NCC" if by_ncc else
                         "Chưa tạo PO NCC" if operational else "Không theo dõi NCC")
        if by_ncc and rows and not covered: g["placing"] += " · chưa phủ đủ hàng"
        g["receiving"] = "Đã nhận đủ" if placed > 0 and received >= placed else "Nhận một phần" if received > 0 else "Chưa nhận" if sr else "Chưa có dữ liệu"
        delivered = sum(safe_str(r.get("status")) == "delivered" for r in fr)
        # Follow rows can be incomplete after a failed sync. Do not claim full delivery without coverage.
        follow_demand = {}
        for r in fr: follow_demand[item_key(r)] = follow_demand.get(item_key(r), 0) + max(0, to_float(r.get("qty")))
        follow_covers = bool(demand) and all(follow_demand.get(k, 0) >= q for k, q in demand.items())
        tr_delivered = any(r.get("status") == "Delivered" for r in g["tracking"])
        full_delivery = bool(fr) and delivered == len(fr) and follow_covers
        if fr:
            g["delivery"] = "Đã giao đủ" if full_delivery else "Giao một phần" if delivered else "Chưa giao"
            if delivered == len(fr) and not follow_covers: g["delivery"] = "Cần đối chiếu giao hàng"
        else:
            full_delivery = tr_delivered
            g["delivery"] = "Đã giao đủ" if tr_delivered else "Chưa giao" if g["tracking"] else "Chưa có dữ liệu"
        paid = sum(is_paid_row(r) for r in pr)
        g["payment"] = "Đã thu theo phiếu" if pr and paid == len(pr) else "Thu một phần" if paid else "Chưa thu" if pr else "Chưa có phiếu"
        # Payment rows may represent only one partial invoice; their completion cannot close the whole PO.
        g["stage"] = "Ongoing" if (sr or delivered or tr_delivered or paid) else "Open" if operational else "Chỉ doanh số / chưa theo dõi"
        dates = [parse_date(r.get("order_date")) for r in rows or sr]
        g["date"] = min((d for d in dates if d), default=None)
        g["sales"] = sales_of(periods or {}, g["customer"], today)
        g["value"] = sum(to_float(r.get("total_price")) for r in rows)
        payment_covers = g["value"] > 0 and sum(to_float(r.get("amount")) for r in pr if is_paid_row(r)) >= g["value"] - 0.01
        if pr and paid == len(pr) and payment_covers:
            g["payment"] = "Đã thu đủ"
            if full_delivery and (not sr or placed > 0 and received >= placed): g["stage"] = "Closed"
        pending = [r for r in fr if safe_str(r.get("status")) != "delivered"]
        deadlines = [parse_po_date(r.get("deadline")) for r in pending]
        if not fr and not tr_delivered:
            deadlines += [parse_date(r.get("eta")) for r in g["tracking"]]
        g["deadline"] = min((d for d in deadlines if d), default=None)
        alerts = []
        if g["number"].upper().startswith("TAM-"): alerts.append("PO số tạm")
        if g["source"] == "Chỉ PO NCC": alerts.append("Chưa lưu PO khách")
        if operational and not sr and rows: alerts.append("Chưa tạo PO NCC")
        if by_ncc and rows and not covered: alerts.append("Đặt NCC chưa đủ hàng")
        if by_ncc and confirmed < len(by_ncc): alerts.append("Chưa xác nhận đặt NCC")
        if sr and any(not safe_str(r.get("supplier")).strip() for r in sr): alerts.append("Thiếu NCC")
        if sr and any(to_float(r.get("buying_price_vnd")) <= 0 and to_float(r.get("buying_price_rmb")) <= 0 for r in sr): alerts.append("Thiếu giá mua")
        saved_lines = []
        for cost in g["costs"]:
            try:
                cfg = cost.get("config_data") or {}
                if isinstance(cfg, str): cfg = json.loads(cfg)
                if isinstance(cfg, dict) and isinstance(cfg.get("full_data"), list): saved_lines = cfg["full_data"] or saved_lines
            except (ValueError, TypeError): pass
        if operational and saved_lines:
            if any(isinstance(r, dict) and not safe_str(r.get("Supplier")).strip() for r in saved_lines) and "Thiếu NCC" not in alerts: alerts.append("Thiếu NCC")
            if any(isinstance(r, dict) and any(c in r for c in ("Buying price(VND)", "Buying price(RMB)")) and to_float(r.get("Buying price(VND)")) <= 0 and to_float(r.get("Buying price(RMB)")) <= 0 for r in saved_lines) and "Thiếu giá mua" not in alerts: alerts.append("Thiếu giá mua")
        if sr and not g["costs"]: alerts.append("Chưa có bản chi phí")
        if operational and not full_delivery and (any(not parse_po_date(r.get("deadline")) for r in pending) or not fr and not g["deadline"]): alerts.append("Thiếu hạn giao")
        if g["deadline"]:
            days = (g["deadline"] - today).days
            if days < 0: alerts.append("Quá hạn giao")
            elif days <= 7: alerts.append("Sắp đến hạn giao")
        if full_delivery and pr and paid < len(pr): alerts.append("Đã giao, còn phiếu chưa thu")
        if full_delivery and not pr: alerts.append("Đã giao, chưa có phiếu thu")
        g["alerts"] = alerts
        g["search"] = norm_key(" ".join(safe_str(v) for r in rows + sr + g["costs"] for v in r.values()) + " " + g["customer"] + " " + g["number"])
        result.append(g)
    return sorted(result, key=lambda g: (g["date"] or datetime.min.date(), g["number"]), reverse=True)


def po_register_filter(groups, keyword="", customer="Tất cả", year="Tất cả", month="Tất cả", sources=(), sales=(), stages=(), alerts=()):
    words = [norm_key(w) for w in keyword.split() if norm_key(w)]
    return [g for g in groups if (not words or all(w in g["search"] for w in words))
            and (customer == "Tất cả" or po_register_key(customer, "")[0] == g["key"][0])
            and (year == "Tất cả" or g["date"] and str(g["date"].year) == year)
            and (month == "Tất cả" or g["date"] and f'{g["date"].month:02d}' == month)
            and (not sources or g["source"] in sources) and (not sales or (g["sales"] or "Chưa gán sale") in sales)
            and (not stages or g["stage"] in stages) and (not alerts or any(a in g["alerts"] for a in alerts))]


def po_open_saved(customer, number):
    chosen = [r for r in fetch_all_rows("db_customer_orders") if po_register_key(r.get("customer"), r.get("po_number")) == po_register_key(customer, number)]
    if not chosen:
        st.info("PO này chưa có trong PO khách đã lưu. Xem dữ liệu nguồn trước khi nhập PO mới."); return
    saved = []
    for r in fetch_all_rows("crm_shared_history"):
        if po_register_key(r.get("customer"), r.get("quote_no")) != po_register_key(customer, number): continue
        try:
            cfg = r.get("config_data") or {}
            if isinstance(cfg, str): cfg = json.loads(cfg)
            saved = cfg.get("full_data", []) or saved
        except (ValueError, TypeError, AttributeError): pass
    reset_po_workspace()
    st.session_state.update(_pending_po_no=number, _pending_po_cust=customer,
                            _pending_po_date=parse_date(chosen[0].get("order_date")) or vn_now().date())
    st.session_state["_po_from_quote"] = dict(customer=customer, po_no=number, quote_no="", saved_full=saved,
        lines=[dict(code=r.get("item_code"), name=r.get("item_name"), specs=r.get("specs"), qty=r.get("qty"),
                    unit_price=r.get("unit_price"), leadtime="", po_no=number, po_date=r.get("order_date"), customer=customer) for r in chosen])
    st.rerun()


def render_po_register(keyword="", customer="Tất cả", year="Tất cả", month="Tất cả"):
    orders = fetch_all_rows("db_customer_orders")
    suppliers = fetch_all_rows("db_supplier_orders")
    tracking = fetch_all_rows("crm_tracking")
    archives = fetch_all_rows("crm_po_archive")
    customers = fetch_all_rows("crm_customers")
    stock = kho_sales_orders(fetch_all_rows("crm_purchases"), orders, customers, archives)
    groups = po_register_groups(orders, suppliers, tracking, fetch_all_rows("crm_po_follow"),
        fetch_all_rows("crm_payments"), fetch_all_rows("crm_shared_history"), stock,
        sales_periods(load_sales_assignments()[0]))
    st.markdown("**Tất cả PO**")
    mode = st.radio("Danh sách PO", ["PO khách", "PO NCC", "Lưu trữ"], horizontal=True, key="po_register_mode", label_visibility="collapsed")
    if mode == "Lưu trữ":
        st.caption("Bản đã xóa được tách khỏi danh sách và tổng tiền. Khôi phục sử dụng mật khẩu và luồng hiện có.")
        render_po_manager(); return
    with st.popover("⏷ Lọc danh sách PO"):
        st.session_state.setdefault("po_reg_sources", ["PO đã lưu"])     # không truyền default: tránh cảnh báo "created with a default value…"
        sources, stages, ncc_states = st.session_state["po_reg_sources"], [], []
        if mode == "PO khách":
            sources = st.multiselect("Nguồn PO", ["PO đã lưu", "Kho cũ", "Chỉ PO NCC"], key="po_reg_sources")
        sales = st.multiselect("Sale hiện phụ trách", sorted({g["sales"] or "Chưa gán sale" for g in groups}), key="po_reg_sales")
        if mode == "PO khách":
            stages = st.multiselect("Tình trạng xử lý", ["Open", "Ongoing", "Closed", "Chỉ doanh số / chưa theo dõi"], key="po_reg_stages",
                                    help="Open = chưa đặt/nhận/giao gì · Ongoing = đang đặt NCC / nhận / giao / thu tiền · Closed = giao đủ + thu đủ")
        else:   # PO NCC: lọc theo trạng thái thật của PO NCC (Tracking), không dùng Open/Ongoing của PO khách
            ncc_states = st.multiselect("Trạng thái PO NCC", NCC_STATE_OPTS, key="po_reg_ncc_states")
        alerts = st.multiselect("Việc cần xử lý", sorted({a for g in groups for a in g["alerts"]}), key="po_reg_alerts")
        st.caption("Bỏ chọn nguồn để xem tất cả nguồn. Các phiếu đã thu chưa đủ căn cứ tự đóng toàn bộ PO.")
        def clear_filters():
            for key in ("po_reg_sales", "po_reg_stages", "po_reg_alerts", "po_reg_ncc_states"): st.session_state[key] = []
            st.session_state.update(po_reg_sources=["PO đã lưu"], po_search_kw="", po_f_cust="Tất cả", po_f_year="Tất cả", po_f_mon="Tất cả")
        st.button("Xóa bộ lọc PO", key="po_register_clear", on_click=clear_filters)
    visible = po_register_filter(groups, keyword, customer, year, month, sources if mode == "PO khách" else (), sales, stages, alerts)
    table, identities = [], []
    if mode == "PO khách":
        for g in visible:
            table.append({"Số PO": g["number"], "Khách hàng": g["customer"], "Ngày PO": g["date"],
                "Sale": g["sales"] or "Chưa gán sale", "Số dòng": len(g["rows"]), "Giá trị PO (VND)": g["value"],
                "Đặt NCC": g["placing"], "Nhận từ NCC": g["receiving"], "Giao khách": g["delivery"],
                "Thanh toán": g["payment"], "Hạn giao gần nhất": g["deadline"], "Cảnh báo": " · ".join(g["alerts"]), "Nguồn": g["source"]})
            identities.append((g["key"], ""))
        st.caption(f"{len(table)} PO · Tổng giá trị theo bộ lọc: {local_fmt_vnd(sum(g['value'] for g in visible))} VND · Chọn dòng để xem chi tiết.")
    else:
        allowed = {g["key"] for g in visible}
        sg = {}
        for r in suppliers:
            parent = po_register_key(r.get("customer"), r.get("customer_po"))
            # Legacy supplier orders may lack a parent. Search/date filters still use their own data.
            if parent not in allowed:
                if all(parent) or sales or stages or alerts: continue
                if customer != "Tất cả" and po_register_key(r.get("customer"), "")[0] != po_register_key(customer, "")[0]: continue
                d = parse_date(r.get("order_date"))
                if year != "Tất cả" and (not d or str(d.year) != year): continue
                if month != "Tất cả" and (not d or f"{d.month:02d}" != month): continue
                haystack = norm_key(" ".join(safe_str(v) for v in r.values()))
                if any(norm_key(w) not in haystack for w in keyword.split() if norm_key(w)): continue
            key = (parent, safe_str(r.get("supplier")), safe_str(r.get("po_number")))
            sg.setdefault(key, []).append(r)
        for (parent, supplier, number), rows in sorted(sg.items()):
            tr = next((r for r in tracking if r.get("order_type") == "NCC" and po_register_key(r.get("partner"), r.get("po_no")) == po_register_key(supplier, number)), {})
            if ncc_states and ncc_state_label(tr) not in ncc_states: continue
            table.append({"PO NCC": number, "Nhà cung cấp": supplier, "PO khách": rows[0].get("customer_po", ""),
                "Khách hàng": rows[0].get("customer", ""), "Số dòng": len(rows), "Giá mua (VND)": sum(to_float(r.get("total_vnd")) for r in rows),
                "Giá mua (RMB)": sum(to_float(r.get("total_rmb")) for r in rows), "Đặt hàng": "Đã xác nhận" if tr.get("ordered_at") else "Chưa xác nhận", "Trạng thái nhận": ncc_state_label(tr)})
            identities.append((parent, number))
        st.caption(f"{len(table)} PO NCC · Tiền mua VND/RMB tách riêng; không cộng vào doanh số PO khách.")
    signature = repr((mode, keyword, customer, year, month, sources, sales, stages, ncc_states, alerts, identities))
    if st.session_state.get("_po_reg_signature") != signature:
        st.session_state["_po_reg_signature"] = signature
        st.session_state["_po_reg_version"] = st.session_state.get("_po_reg_version", 0) + 1
        st.session_state.pop("_po_reg_selected", None)
        st.session_state.pop("_po_tools_identity", None)
        st.session_state["_po_action_panel"] = ""
    if not table:
        st.info("Không có PO phù hợp bộ lọc.")
        render_po_workflow_actions(); return
    widget_key = f"po_register_table_{st.session_state.get('_po_reg_version', 0)}"
    def choose_po():
        event = st.session_state.get(widget_key, {})
        selected = event.get("selection", {}).get("rows", [])
        st.session_state["_po_reg_selected"] = identities[selected[0]] if selected and 0 <= selected[0] < len(identities) else None
        st.session_state.pop("_po_tools_identity", None)
        st.session_state["_po_action_panel"] = ""
    st.dataframe(pd.DataFrame(table), key=widget_key, on_select=choose_po, selection_mode="single-row", hide_index=True,
                 width="stretch", height=min(430, max(190, 35 * (len(table) + 1) + 3)))
    selected = st.session_state.get("_po_reg_selected")
    chosen = next((g for g in visible if selected and g["key"] == selected[0]), None)
    if chosen:
        st.markdown(f"**PO {_esc(chosen['number'])} · {_esc(chosen['customer'])}**")
        if chosen["alerts"]: st.caption("Cần xử lý: " + " · ".join(chosen["alerts"]))
        if chosen["rows"]:
            st.dataframe(pd.DataFrame(chosen["rows"]).reindex(columns=["item_code", "item_name", "specs", "qty", "unit_price", "total_price", "eta"]), hide_index=True, width="stretch")
        linked = chosen["suppliers"]
        if selected[1]: linked = [r for r in linked if safe_str(r.get("po_number")) == selected[1]]
        if linked:
            st.markdown("**PO NCC liên kết**")
            st.dataframe(pd.DataFrame(linked).reindex(columns=["po_number", "supplier", "item_code", "item_name", "qty", "qty_received", "eta"]), hide_index=True, width="stretch")
        with st.expander("📎 File PO và chứng từ", expanded=False):
            found = False
            for f in fetch_all_rows("crm_po_files"):
                if po_register_key(f.get("customer"), f.get("customer_po")) == chosen["key"] and f.get("file_link"):
                    st.link_button(safe_str(f.get("file_name")) or safe_str(f.get("supplier_po")), f["file_link"]); found = True
            for d in fetch_all_rows("crm_documents"):
                if po_register_key(d.get("customer"), "")[0] != chosen["key"][0] or is_true(d.get("deleted")) or is_true(d.get("purged")): continue
                if any(po_register_key("", n)[1] == chosen["key"][1] for n in re.split(r"[;,]", safe_str(d.get("po_no")))):
                    st.caption(f"{safe_str(d.get('doc_type'))} · {safe_str(d.get('doc_no'))}")
                    if d.get("file_id"):
                        st.link_button(safe_str(d.get("file_name")) or "Mở file", f"https://drive.google.com/file/d/{d['file_id']}/view"); found = True
            if not found: st.caption("Chưa có liên kết file khả dụng. Xem thêm tại Hóa đơn & Chứng từ.")
    elif selected and mode == "PO NCC":
        st.dataframe(pd.DataFrame([r for r in suppliers if safe_str(r.get("po_number")) == selected[1] and po_register_key(r.get("customer"), r.get("customer_po")) == selected[0]]), hide_index=True, width="stretch")
    render_po_workflow_actions(chosen, selected[1] if selected else "")


def render_po_manager():
    rows = fetch_all_rows("db_customer_orders")
    customers = sorted({safe_str(r.get("customer")) for r in rows})
    customer = st.selectbox("Khách hàng quản lý PO",[""]+customers,key="po_manage_customer")
    numbers = sorted({safe_str(r.get("po_number")) for r in rows if safe_str(r.get("customer"))==customer})
    all_po = st.checkbox("Chọn tất cả PO của khách này",key="po_manage_all")
    selected = st.multiselect("PO cần sửa / xóa",numbers,default=numbers if all_po else [],key="po_manage_numbers")
    selected = numbers if all_po else selected
    if len(selected)==1 and st.button("📥 Mở PO để sửa toàn bộ",key="po_manage_edit"):
        po_open_saved(customer, selected[0])
    pw=st.text_input("Mật khẩu để xóa / khôi phục",type="password",key="po_manage_pw")
    confirm=st.checkbox("Xác nhận xóa các PO đã chọn cùng tracking, NCC và chi phí; lưu bản khôi phục",key="po_manage_confirm")
    if st.button("🗑 Xóa PO đã chọn",key="po_manage_delete",disabled=not selected):
        try:
            if not confirm or not verify_password(pw): raise ValueError("Cần xác nhận và mật khẩu đúng.")
            _raw_supabase.rpc("crm_archive_po",dict(p_customer=customer,p_numbers=selected,p_actor=CURRENT_USER["username"])).execute()
            po_invalidate_all(); reset_po_workspace(); st.toast("Đã xóa PO, có thể import lại hoặc khôi phục."); st.rerun()
        except Exception as e: st.error(f"Chưa xóa PO: {e}")
    archived=[r for r in fetch_all_rows("crm_po_archive") if not r.get("restored_at")]
    if archived:
        aid=st.selectbox("Bản PO đã xóa",[r["id"] for r in archived],format_func=lambda i:next(f"{r['customer']} · {', '.join(r['po_numbers'])}" for r in archived if r['id']==i))
        if st.button("↩ Khôi phục PO",key="po_manage_restore"):
            try:
                if not verify_password(pw): raise ValueError("Mật khẩu chưa đúng.")
                saved_archive = next(r for r in archived if r["id"] == aid)
                snapshot = saved_archive.get("snapshot") or {}
                if isinstance(snapshot, str): snapshot = json.loads(snapshot)
                if snapshot.get("_dashboard_only"):
                    _raw_supabase.table("crm_po_archive").update({"restored_at": datetime.now().isoformat()}).eq("id", aid).execute()
                else:
                    _raw_supabase.rpc("crm_restore_po",dict(p_id=aid)).execute()
                po_invalidate_all(); st.toast("Đã khôi phục PO."); st.rerun()
            except Exception as e: st.error(f"Chưa khôi phục: {e}")

# MENU CHÍNH: chỉ chạy trang đang mở (st.tabs chạy & render cả 7 tab mỗi lần bấm -> chậm, đọc DB thừa)
CURRENT_USER = st.session_state.get("auth_user") or require_login()
ensure_auto_image_worker()        # tự tìm ảnh đúng mã cho dòng kho chưa có ảnh (chạy nền, 1 luồng / server)
ensure_telegram_worker()          # Telegram: gộp tin, chống trùng, tổng hợp mỗi sáng (chạy nền, 1 luồng / server)
NAV_PAGES = [p for p in NAV_ORDER if p in ROLE_PAGES.get(st.session_state["auth_user"]["role"], [])]
_boot.empty()
st.session_state["_crm_initialized"] = True
_drive_err = drive_health()
# Thanh đầu trang (theo mẫu): logo + menu dạng pill + trạng thái kết nối
# --- Thông báo hệ thống -> CHUÔNG (không chiếm diện tích màn hình) ---
if _drive_err:
    notify(f"Google Drive mất kết nối ({_drive_err}). File Excel / ảnh giao hàng / template không lưu-đọc được trên Drive "
           "(vẫn tải file về máy được). Cách sửa: chạy TAO_KET_NOI_GOOGLE.bat.", "bad", key="drive")
else: st.session_state.get("_notices", {}).pop("drive", None)
if CURRENT_USER["username"] == "admin-tam":
    notify("Đang vào TẠM bằng mật khẩu admin: chưa có bảng tài khoản. Chạy SUPABASE_MIGRATION.sql rồi tạo tài khoản ở trang Người dùng.", "warn", key="tmp")
if "Tracking" in NAV_PAGES:      # việc cần xử lý (quá hạn giao / công nợ) – ai được xem Tracking thì thấy
    _al = cached_alerts()
    for _k, _lv, _t in [("not_ordered", "bad", f"PO nhà cung cấp quá {ORDER_CONFIRM_HOURS}h CHƯA xác nhận đã đặt hàng (quên đặt?)"),
                        ("order_soon", "warn", f"PO nhà cung cấp sắp hết {ORDER_CONFIRM_HOURS}h chưa xác nhận đặt hàng"),
                        ("late_ncc", "bad", "PO nhà cung cấp giao về TRỄ hạn"), ("overdue", "bad", "đơn giao khách QUÁ HẠN"), ("pay_overdue", "bad", "khoản công nợ QUÁ HẠN"),
                        ("ready", "warn", "đơn hàng đã về – cần giao"), ("need_invoice", "info", "đơn đã giao – chờ xuất hóa đơn"),
                        ("due_soon", "info", f"đơn sắp đến hạn giao (≤{WARN_DAYS} ngày)"), ("pay_soon", "info", f"khoản công nợ sắp đến hạn (≤{WARN_DAYS} ngày)")]:
        if _al[_k]: notify(f"{len(_al[_k])} {_t} → xem ở Tracking / Dashboard", _lv, key=f"al:{_k}")
        else: st.session_state.get("_notices", {}).pop(f"al:{_k}", None)
# Khách của tôi: PO của khách mình phụ trách sắp đến hạn / quá hạn giao -> chuông riêng (Sales nắm ngay để xử lý)
def my_po_alerts(username):
    """(khách mình phụ trách, PO quá hạn, PO sắp đến hạn) của 1 Sales."""
    _sa, _sa_err = load_sales_assignments()
    mine = [] if _sa_err else my_customers(sales_periods(_sa), username)
    late, soon = set(), set()
    if mine:
        for r in cached_po_follow()[0]:
            if not any(customer_match(c, r.get("customer")) for c in mine): continue
            lv = follow_status(r)[0]
            if lv == "overdue": late.add((safe_str(r.get("customer")), safe_str(r.get("po_no"))))
            elif lv in ("today", "crit", "high"): soon.add((safe_str(r.get("customer")), safe_str(r.get("po_no"))))
    return mine, late, soon

@st.cache_data(ttl=30, max_entries=32, show_spinner=False)
def _my_po_alerts_snapshot(username, versions, bucket):
    return my_po_alerts(username)

MY_CUSTOMERS, _late, _soon = [], set(), set()
try:
    MY_CUSTOMERS, _late, _soon = (_my_po_alerts_snapshot(CURRENT_USER["username"], table_versions(("crm_sales_assignments", "crm_po_follow",
        "db_customer_orders", "crm_purchases", "crm_tracking", "crm_customers")), int(time.time()//30)) if CACHE_TTL > 0 else my_po_alerts(CURRENT_USER["username"]))
    st.session_state.get("_notices", {}).pop("mine_err", None)
except Exception as e: notify(f"Không tính được cảnh báo 'Khách của tôi': {str(e)[:120]}", "warn", key="mine_err")
if MY_CUSTOMERS:
    if _late or _soon:
        notify(f"👤 Khách của bạn: {len(_late)} PO QUÁ HẠN giao, {len(_soon)} PO sắp đến hạn (≤ 7 ngày) → Tracking › Đếm ngược (bật 'Khách của tôi')",
               "bad" if _late else "warn", key="mine")
    else: st.session_state.get("_notices", {}).pop("mine", None)
_notices = [dict(v,_key=k) for k,v in st.session_state.get("_notices", {}).items()]
_n_alarm = sum(1 for n in _notices if n["level"] in ("bad", "warn"))

# Thanh đầu trang 1 DÒNG GỌN (user 24/10: menu xuống 2 dòng, nút to, chật): logo · ☰ <trang> ▾ (bấm mới xổ danh sách trang) · 🔔 · 👤
with st.container(key="crm_header", horizontal=True, vertical_alignment="center", gap="small"):
    st.markdown(f'<div class="crm-brand"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 28 28" fill="none" stroke="{UI["accent"]}" '
                'stroke-width="1.6"><rect x="7" y="7" width="14" height="14" rx="2"></rect><rect x="11" y="11" width="6" height="6"></rect>'
                '<path d="M10 3v4M14 3v4M18 3v4M10 21v4M14 21v4M18 21v4M3 10h4M3 14h4M3 18h4M21 10h4M21 14h4M21 18h4"></path></svg>APL CRM</div>',
                unsafe_allow_html=True, width="content")
    if st.session_state.get("_pending_nav") in NAV_PAGES: st.session_state["main_nav"] = st.session_state.pop("_pending_nav")
    # ô chọn có mũi tên ▾: bấm mới xổ danh sách trang, chọn xong TỰ ĐÓNG (popover không tự đóng được)
    _nav = st.selectbox("Trang", NAV_PAGES, key="main_nav", label_visibility="collapsed", format_func=lambda p: f"☰  {NAV_GROUPS.get(p, '')} › {p}", width=280)
    st.space("stretch")
    with st.popover(f"🔔 {_n_alarm}" if _n_alarm else "🔔", help="Thông báo & cảnh báo"):
        if not _notices: st.caption("Không có thông báo.")
        for _n in sorted(_notices, key=lambda n: {"bad": 0, "warn": 1, "info": 2}.get(n["level"], 3)):
            if _n["_key"].startswith("al:") or _n["_key"]=="mine":
                if st.button("✏️ "+_n["text"],key="notice_progress_"+_n["_key"],width="stretch"):
                    st.session_state["_progress_group"]=_n["_key"].removeprefix("al:")
                    st.session_state.pop("_progress_target",None);st.rerun()
            else:st.markdown(f'<div class="crm-notice"><span class="crm-ndot {_n["level"]}"></span><span>{_esc(_n["text"])}</span></div>', unsafe_allow_html=True)
    _short = (safe_str(CURRENT_USER['full_name']).split() or [CURRENT_USER['username']])[-1]
    with st.popover(f"👤 {_short}", help=f"{CURRENT_USER['full_name']} · {CURRENT_USER['role']}"):
        st.markdown(f'<div class="crm-status" style="justify-content:flex-start;height:auto"><span class="crm-dot{" warn" if _drive_err else ""}"></span>'
                    f'Supabase online · Drive {"lỗi" if _drive_err else "online"} · {datetime.now():%d/%m/%Y}</div>', unsafe_allow_html=True)
        st.caption(f"**{CURRENT_USER['full_name']}** · đăng nhập **{CURRENT_USER['username']}** · vai trò **{CURRENT_USER['role']}**")
        with st.form("f_chpw", clear_on_submit=True):
            o, n1, n2 = (st.text_input(x, type="password") for x in ("Mật khẩu hiện tại", "Mật khẩu mới (≥ 8 ký tự)", "Nhập lại mật khẩu mới"))
            if st.form_submit_button("Đổi mật khẩu"):
                me = next((x for x in (load_users() or []) if x.get("username") == CURRENT_USER["username"]), None)
                if not me or not check_pw(o, me.get("pw_hash")): st.error("Mật khẩu hiện tại không đúng.")
                elif len(n1) < 8 or n1 != n2: st.error("Mật khẩu mới cần ≥ 8 ký tự và nhập lại phải giống.")
                else: db_update("crm_users", {"pw_hash": hash_pw(n1)}, "username", me["username"]); audit("đổi mật khẩu"); st.success("Đã đổi mật khẩu.")
        if "Người dùng" in NAV_PAGES and _nav != "Người dùng" and st.button("👥 Người dùng & thông báo", key="btn_go_users"):
            st.session_state["_pending_nav"] = "Người dùng"; st.rerun()
        if st.button("Đăng xuất", key="btn_logout"): logout(); st.rerun()
# Mỗi trang chỉ chạy khi đang mở VÀ vai trò được phép vào
t1, t2, t3, t4, t5, t7, t6 = [_nav == p for p in ["Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Tracking", "Dự án", "Master data"]]
t_issue = _nav == "Issue"
t_users = _nav == "Người dùng"
t_docs = _nav == "Hóa đơn & Chứng từ"
render_progress_update()
if _nav == "Giao nhận & sửa chữa": render_repair_jobs()
if _nav == "Invoice(HQ)": render_shipments(customs=True)
if _nav == "Việc hôm nay": render_today()
# --- TAB 1: DASHBOARD (UPDATED - FIX METRICS LOGIC) ---
# =============================================================================
if t1:
    # --- 1. HEADER & ADMIN RESET ---
    c_h1, c_h2 = st.columns([3, 1.2], vertical_alignment="bottom")
    _q = (datetime.now().month - 1) // 3 + 1
    c_h1.markdown(f'<div class="crm-sec"><span class="crm-eyebrow" style="color:{UI["dim"]}">Q{_q} · {datetime.now().year} · TỔNG QUAN</span>'
                  '<h1 style="margin:0;padding:0">Tổng quan kinh doanh</h1></div>', unsafe_allow_html=True)
    with c_h2.container(horizontal=True, horizontal_alignment="right", gap="small"):
        if st.button("↻ Làm mới dữ liệu", help="Đọc lại dữ liệu mới nhất từ Supabase"): st.cache_data.clear(); _RUN_CACHE.clear(); st.rerun()
        with st.popover("⋯ Quản trị", help="Chức năng admin (xóa dữ liệu giao dịch)"):
            st.markdown("**Xóa dữ liệu giao dịch (Giữ lại Khách/NCC/Kho/Lịch sử báo giá)**")
            adm_pass_reset = st.text_input("Mật khẩu Admin", type="password", key="pass_reset_db")
            if st.button("🔴 XÓA SẠCH LỊCH SỬ"):
                if adm_pass_reset == ADMIN_PASS:
                    try:
                        for tb in ["crm_shared_history", "db_customer_orders", "db_supplier_orders", "crm_tracking", "crm_payments"]:
                            supabase.table(tb).delete().neq("id", 0).execute()
                        po_invalidate_all()
                        st.toast("✅ Đã reset toàn bộ hệ thống về trạng thái ban đầu!", icon="🗑️")
                        time.sleep(1.5)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Lỗi khi xóa: {e}")
                else:
                    st.error("Sai mật khẩu!")

    # --- 2. LOAD DATA ---
    # Doanh thu = PO khách hàng (tự cập nhật ngay khi lưu PO), Chi phí mua = PO nhà cung cấp,
    # Lợi nhuận = bảng chi phí PO (crm_shared_history, có đủ các loại phí)
    db_cust_po = load_data("db_customer_orders")
    db_supp_po = load_data("db_supplier_orders")
    db_hist = load_data("crm_shared_history")
    db_items = load_data("crm_purchases")
    USE_KHO = st.session_state.get("dash_kho", True)   # + doanh số từ Kho hàng (PO KH chưa lưu trong app)
    _cust_rows = db_cust_po.to_dict("records") if not db_cust_po.empty else []
    kho_rev = kho_sales_orders(db_items.to_dict("records"), _cust_rows, fetch_all_rows("crm_customers"), fetch_all_rows("crm_po_archive")) if USE_KHO and not db_items.empty else []
    sales_rows = _cust_rows + kho_rev
    render_dashboard_po_manager(sales_rows, db_items.to_dict("records") if not db_items.empty else [])
    if kho_rev: db_cust_po = pd.DataFrame(sales_rows)

    def _prep(df, date_col, amount_col, who_col):
        if df.empty: return pd.DataFrame(columns=["date", "Year", "Month", "Amount", "Who", "item_code"])
        out = pd.DataFrame({
            "date": df[date_col].apply(parse_date) if date_col in df.columns else None,
            "Amount": df[amount_col].apply(to_float) if amount_col in df.columns else 0.0,
            "Who": df[who_col].apply(safe_str) if who_col in df.columns else "",
            "item_code": df["item_code"].apply(safe_str) if "item_code" in df.columns else "",
        })
        out["date"] = out["date"].apply(lambda d: d or datetime.now().date())
        out["Year"] = out["date"].apply(lambda d: str(d.year))
        out["Month"] = out["date"].apply(lambda d: d.strftime("%Y-%m"))
        return out

    rev = _prep(db_cust_po, "order_date", "total_price", "customer")
    cost = _prep(db_supp_po, "order_date", "total_vnd", "supplier")
    prof = _prep(db_hist, "date", "profit_vnd", "customer")

    rev_all = rev.copy()      # doanh số theo PO mọi năm (cho phần mục tiêu doanh số)
    years = sorted(set(rev["Year"]) | set(cost["Year"]) | set(prof["Year"]), reverse=True)
    _yc = st.columns([1, 6], vertical_alignment="bottom")
    sel_year = _yc[0].selectbox("Năm", ["Tất cả"] + years, key="dash_year")
    _yc[1].checkbox("Tính cả doanh số từ Kho hàng", value=True, key="dash_kho",
                    help="Cộng các dòng Kho có Khách + PO date + giá bán PO (PO cũ / PO chưa nhập vào app). PO đã lưu trong app không tính 2 lần."
                         + (f" Đang cộng {len(kho_rev)} dòng từ Kho." if kho_rev else "")
                         + (f" Bỏ {kho_sales_orders.dups} dòng Kho trùng." if USE_KHO and getattr(kho_sales_orders, "dups", 0) else ""))
    if sel_year != "Tất cả":
        rev, cost, prof = rev[rev["Year"] == sel_year], cost[cost["Year"] == sel_year], prof[prof["Year"] == sel_year]

    revenue_total = rev["Amount"].sum()
    cost_total = cost["Amount"].sum()
    profit_total = prof["Amount"].sum() if not prof.empty else revenue_total - cost_total

    # --- 3. KPI CARDS ---
    def kpi(col, label, value, note, tone=""):
        col.markdown(f'<div class="crm-kpi"><span class="lbl">{label}</span><span class="val">{value}</span>'
                     f'<span class="note {tone}">{note}</span></div>', unsafe_allow_html=True)
    margin_pct = profit_total / revenue_total * 100 if revenue_total else 0
    SEE_COST, SEE_PRICE = can("see_cost"), can("see_price")      # Kế toán: không giá vốn/lãi · Admin: không giá bán/lãi
    LOCK = "🔒"
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, "Doanh thu (PO khách)", fmt_num(revenue_total) if SEE_PRICE else LOCK, f"{len(rev)} dòng hàng" if SEE_PRICE else "Không có quyền xem giá bán")
    kpi(c2, "Chi phí mua hàng (PO NCC)", fmt_num(cost_total) if SEE_COST else LOCK, f"{len(cost)} dòng hàng" if SEE_COST else "Không có quyền xem giá vốn")
    if SEE_COST and SEE_PRICE:
        kpi(c3, "Lợi nhuận sau phí", fmt_num(profit_total), "Theo bảng chi phí PO", "good" if profit_total > 0 else "bad" if profit_total < 0 else "")
        kpi(c4, "Biên lợi nhuận", f"{margin_pct:.1f}%", "Lợi nhuận / doanh thu",
            "good" if margin_pct >= 15 else "warn" if margin_pct >= 10 else "bad" if revenue_total else "")
    else:
        kpi(c3, "Lợi nhuận sau phí", LOCK, "Không có quyền xem"); kpi(c4, "Biên lợi nhuận", LOCK, "Không có quyền xem")

    _kr = [o for o in kho_rev if sel_year == "Tất cả" or (parse_date(o["order_date"]) and str(parse_date(o["order_date"]).year) == sel_year)]
    if _kr and SEE_PRICE:
        with st.expander(f"🏢 Doanh số từ Kho theo pháp nhân & khách ({len(_kr)} dòng)", expanded=False):
            st.caption("Luật (PO không qua quy trình báo giá): mã HEV không IMV CODE → HANSOL · HEV + IMV CODE → IMARKET · DRT chia đều các công ty "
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
        try: rows = supabase.table("crm_sales_targets").select("*").eq("year", int(year)).execute().data or []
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
                    supabase.table("crm_sales_targets").delete().eq("year", ty).execute()
                    now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    db_insert("crm_sales_targets", [{"year": ty, "month": 0, "target_vnd": ann_v or sum(plan.values()), "updated_at": now_s}] +
                              [{"year": ty, "month": m, "target_vnd": v, "updated_at": now_s} for m, v in fixed.items()])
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
        with st.container(key="card_target"): render_sales_targets()

    # --- 4. CẢNH BÁO ---
    with st.container(key="card_alerts"):
        sec("02 · CẢNH BÁO", "Việc cần xử lý")
        render_alerts(cached_alerts(), "dash")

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
                name = base.mark_text(align="left", dx=16, dy=-7, fontSize=12.5, fontWeight=600, color=UI["text"], font="IBM Plex Sans").encode(x=X, y=Y, text="label:N")
                sub = base.mark_text(align="left", dx=16, dy=8, fontSize=11, color=UI["muted"], font="IBM Plex Mono").encode(x=X, y=Y, text="sub:N")
                hq = alt.Chart(pd.DataFrame([{"lat": o_lat, "lon": o_lon, "t": f"{office} · VP"}]))
                hq_dot = hq.mark_circle(color=UI["text"], size=160, opacity=1).encode(x=X, y=Y)
                hq_txt = hq.mark_text(dy=20, fontSize=12, fontWeight=600, color=UI["text"], font="IBM Plex Sans").encode(x=X, y=Y, text="t:N")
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
                st.caption("“Chưa phân loại” = PO/báo giá cũ chưa có loại hàng – từ giờ chọn loại ở cột 'Loại hàng' khi làm báo giá / PO.")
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
        with st.container(key="card_territory"): render_territory()
        # --- TỶ LỆ TRÚNG BÁO GIÁ: mỗi item của bản mới nhất mỗi báo giá = 1 lượt; trúng = có PO khách, trượt = đánh dấu kèm lý do ---
        with st.container(key="card_winrate"):
            sec("05 · TỶ LỆ TRÚNG BÁO GIÁ", "Báo giá → PO",
                help="Mỗi item trong bản MỚI NHẤT của mỗi báo giá = 1 lượt. Trúng = item đã vào PO khách (lưu PO từ báo giá / khớp báo giá). "
                     "Trượt = đánh dấu ở Báo giá › Lịch sử (kèm lý do). Tỷ lệ trúng = trúng / (trúng + trượt), chưa tính item đang chờ PO.")
            try: _oc_all = fetch_all_rows("crm_quote_outcomes")
            except Exception: _oc_all = []
            _logs_all = fetch_all_rows("crm_quotations_log")
            render_winrate_cleanup(_logs_all, _oc_all)
            _wr_by = st.radio("Theo", ["Khách hàng", "Loại hàng", "Người báo giá"], horizontal=True, key="wr_by", label_visibility="collapsed")
            _wr = win_rate_table(_logs_all, _oc_all, {"Khách hàng": "customer", "Loại hàng": "category", "Người báo giá": "created_by"}[_wr_by])
            if not _wr: st.caption("Chưa có báo giá nào.")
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
                _lost = collections.Counter(safe_str(o.get("reason")) or "(không ghi)" for o in _oc_all if safe_str(o.get("status")) == "lost")
                if _lost:
                    st.caption("Lý do trượt: " + " · ".join(f"{k} **{v}**" for k, v in _lost.most_common()))
        # --- DOANH SỐ THEO SALES (người phụ trách khách VÀO NGÀY PO) ---
        with st.container(key="card_sales"):
            render_sales_dashboard(sales_rows, None if sel_year == "Tất cả" else sel_year)

    # --- 5. CHARTS ---
    sec("04 · BIỂU ĐỒ", "Doanh số, chi phí & cơ cấu")
    if not SEE_PRICE: rev = rev.iloc[0:0]          # ẩn theo quyền: không vẽ phần không được xem
    if not SEE_COST: cost = cost.iloc[0:0]
    if not (SEE_COST and SEE_PRICE): prof = prof.iloc[0:0]
    if rev.empty and cost.empty:
        st.caption("Chưa có dữ liệu PO để vẽ biểu đồ. Hãy lưu PO Khách hàng / PO Nhà cung cấp ở tab QUẢN LÝ PO.")
    else:
        # Chỉ vẽ biểu đồ đang chọn (st.tabs vẽ cả 4 mỗi lần bấm -> chậm ~1-2s)
        _CH = ["Doanh số theo tháng", "Theo năm", "Chi phí mua theo NCC", "Cơ cấu"]
        _ch = st.radio("Biểu đồ", _CH, horizontal=True, key="dash_chart", label_visibility="collapsed")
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
                st.altair_chart(bar + line + txt, width="stretch")
            else: st.caption("Chưa có doanh thu.")
        if _ch == _CH[1]:
            yr = pd.concat([
                rev.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Doanh thu"),
                cost.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Chi phí mua"),
                prof.groupby("Year")["Amount"].sum().reset_index().assign(Loại="Lợi nhuận")], ignore_index=True)
            if not yr.empty:
                st.altair_chart(alt.Chart(yr).mark_bar().encode(
                    x=alt.X("Year:N", title="Năm"), xOffset="Loại:N", y=alt.Y("Amount:Q", title="VND"),
                    color=alt.Color("Loại:N", scale=alt.Scale(domain=["Doanh thu", "Chi phí mua", "Lợi nhuận"], range=[UI["accent"], UI["bad"], UI["warn"]])),
                    tooltip=["Year", "Loại", alt.Tooltip("Amount", format=",.0f")]), width="stretch")
                pv = yr.pivot_table(index="Year", columns="Loại", values="Amount", aggfunc="sum").fillna(0)
                st.dataframe(pv.map(fmt_num), width="stretch")
        if _ch == _CH[2]:
            if not cost.empty:
                cd = cost.groupby(["Month", "Who"])["Amount"].sum().reset_index()
                st.altair_chart(alt.Chart(cd).mark_bar().encode(
                    x=alt.X("Month:N", title="Tháng"), y=alt.Y("Amount:Q", title="Chi phí mua (VND)"),
                    color=alt.Color("Who:N", title="Nhà cung cấp"),
                    tooltip=["Month", alt.Tooltip("Who", title="NCC"), alt.Tooltip("Amount", format=",.0f")]), width="stretch")
                tb = cost.groupby(["Year", "Who"])["Amount"].sum().reset_index().rename(columns={"Who": "Nhà cung cấp", "Amount": "Chi phí (VND)"})
                tb["Chi phí (VND)"] = tb["Chi phí (VND)"].apply(fmt_num)
                st.dataframe(tb, width="stretch", hide_index=True)
            else: st.caption("Chưa có PO nhà cung cấp.")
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
# --- TAB 2: KHO HÀNG (FINAL FIX: FORCE TYPE CASTING) ---
if t2:
    _inv_rows = fetch_all_rows("crm_purchases")
    k_l, k_r = st.columns([2, 3], vertical_alignment="bottom")
    with k_l:
        sec("KHO HÀNG · GIÁ MUA", "Bảng giá mua & kho hàng", f"{len(_inv_rows):,} mặt hàng",
            help="Sửa trực tiếp trên bảng rồi bấm Lưu. Tick ô đầu dòng để sao chép / xóa (xóa cần mật khẩu). Import / xuất Excel ở menu ⋯ Công cụ.")
    with k_r, toolbar():
        with st.popover("✏️ Đổi số PO đồng bộ",help="Đổi số PO ở kho và tất cả bảng liên quan; cần mật khẩu"):
            pairs=sorted({(safe_str(r.get("customer")),safe_str(r.get("po_no"))) for r in _inv_rows if r.get("customer") and r.get("po_no")})
            if pairs:
                customer,old=st.selectbox("PO trong kho",pairs,format_func=lambda p:f"{p[0]} · {p[1]}")
                new=st.text_input("Số PO mới",key="inv_po_new")
                pw=st.text_input("Mật khẩu xác nhận",type="password",key="inv_po_pw")
                confirm=st.checkbox("Xác nhận đồng bộ số PO",key="inv_po_confirm")
                if st.button("Lưu số PO đồng bộ",key="inv_po_save"):
                    try:
                        if not confirm or not verify_password(pw): raise ValueError("Cần mật khẩu và xác nhận.")
                        rename_customer_po(customer,old,new); st.toast("Đã đồng bộ số PO."); st.rerun()
                    except Exception as e: st.error(f"Chưa đổi số PO: {e}")
            else: st.caption("Chưa có PO khách liên kết với kho.")
        search = search_box("search_pur", "Tìm theo tên, mã, quy cách…", width=300)
        with st.popover("⋯ Công cụ", help="Nhập / xuất hàng loạt"):
            if st.button("📥 Import kho từ Excel", key="tool_inv_imp", width="stretch", on_click=panel_cb("_panel_inv", "import")): pass
            if st.button("🔗 Tự gắn SKU (MISA)", key="tool_inv_sku", width="stretch",
                         help="Dòng chưa có SKU mà P/N / HEV CODE / IMV CODE khớp TUYỆT ĐỐI mã MISA hoặc mã bí danh ở Master data"):
                links = auto_link_sku(_inv_rows, build_alias_index())
                for rid, sku in links: db_update("crm_purchases", {"sku": sku}, "id", rid)
                st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                st.session_state["_inv_msg"] = f"🔗 Đã gắn SKU MISA cho {len(links)} dòng" if links else \
                    "Không có dòng nào khớp tuyệt đối mã MISA / bí danh (gắn thêm bí danh ở Master data › MÃ HÀNG (SKU))"
                st.rerun()
            st.button("🖼 Tự tìm ảnh hàng tiêu chuẩn", key="tool_inv_img", width="stretch", on_click=panel_cb("_panel_inv", "images"),
                      help="Driver, motor, inverter, sensor… có mã chuẩn: tìm ảnh đúng mã trên mạng → lưu Google Drive")
            if _inv_rows:
                # Xuất đúng FORM KHO (tiêu đề + thứ tự như mẫu) rồi các cột phụ -> sửa xong import lại được ngay
                _xd = pd.DataFrame(_inv_rows)
                for f, _ in KHO_FORM:
                    if f not in _xd.columns: _xd[f] = ""
                _extra = [c for c in ("item_code", "buying_price_vnd", "leadtime", "type", "note") if c in _xd.columns]
                _xd = _xd[[f for f, _ in KHO_FORM] + _extra].rename(columns=dict(KHO_FORM) | {"item_code": "Item code",
                      "buying_price_vnd": "Buying price (VND)", "leadtime": "Leadtime", "type": "Type", "note": "Ghi chú"})
                st.download_button("⬇️ Xuất kho ra Excel", lambda d=_xd: xlsx_bytes({"Sheet1": d}), f"KHO_HANG_{datetime.now():%Y%m%d}.xlsx", key="dl_inv", width="stretch")
            if can("danger"):
                st.divider(); st.caption("Quản trị · thao tác hàng loạt")
                st.button("🗑 Xoá toàn bộ ảnh…", key="tool_inv_imgreset", width="stretch", on_click=panel_cb("_panel_inv", "imgreset"),
                          help="Ảnh sai hàng loạt: xoá ảnh trong app + cho file ảnh trên Google Drive vào Thùng rác, rồi tìm lại theo luật mới")
            if can("danger"):
                st.button("🏷 Import mã nội bộ…", key="tool_inv_codeimp", width="stretch", on_click=panel_cb("_panel_inv", "codeimp"),
                          help="Upload Excel: cột Code + (id / HEV CODE / Name + Specs) – gán mã cho mọi dòng cùng sản phẩm, 1 mã = 1 sản phẩm")
                st.button("♊ Dọn dòng trùng…", key="tool_inv_dedup", width="stretch", on_click=panel_cb("_panel_inv", "dedup"),
                          help="Dòng PO giống hệt nhau (PO, khách, ngày, HEV, tên, quy cách, SL, giá) -> giữ 1 dòng, bỏ dòng thừa")
                st.button("🧹 Xoá toàn bộ mã nội bộ…", key="tool_inv_codereset", width="stretch", on_click=panel_cb("_panel_inv", "codereset"),
                          help="Xoá trắng cột Code (nội bộ) của mọi dòng – giữ cột, sau này import mã lại")
            if can("danger") and st.button("⚠️ Xóa sạch kho…", key="tool_inv_reset", width="stretch", on_click=panel_cb("_panel_inv", "reset")): pass
    _inv_panel = st.session_state.get("_panel_inv") or ("import" if st.session_state.get("import_step") else None)
    if st.session_state.get("_inv_msg"): st.success(st.session_state.pop("_inv_msg"))
    if st.session_state.get("_inv_bad"):
        _bad = st.session_state["_inv_bad"]
        with st.expander(f"⚠️ {len(_bad)} dòng import bị lỗi – chưa vào kho", expanded=True):
            st.dataframe(pd.DataFrame(_bad).reindex(columns=["po_no", "customer", "item_name", "specs", "hev_code", "_loi"]), hide_index=True)
            if st.button("Đã xem, ẩn", key="hide_inv_bad"): st.session_state.pop("_inv_bad", None); st.rerun()
    
    # --- HÀM LÀM SẠCH DỮ LIỆU ---
    def clean_strict(val):
        if val is None: return ""
        return re.sub(r'\s+', '', str(val)).lower()

    # --- PANEL CÔNG CỤ (chỉ hiện khi chọn trong menu ⋯) ---
    if _inv_panel:
        _pb = st.container(key="card_panel_inv")
        with _pb:
            p1, p2 = st.columns([6, 1], vertical_alignment="center")
            p1.markdown(f'<span class="crm-eyebrow">{ {"import": "IMPORT KHO TỪ EXCEL", "images": "TỰ TÌM ẢNH HÀNG TIÊU CHUẨN", "imgreset": "XOÁ TOÀN BỘ ẢNH ĐỂ TÌM LẠI", "codereset": "XOÁ TOÀN BỘ MÃ NỘI BỘ", "codeimp": "IMPORT MÃ NỘI BỘ", "dedup": "DỌN DÒNG TRÙNG"}.get(_inv_panel, "XÓA SẠCH KHO")}</span>',
                        unsafe_allow_html=True)
            if _inv_panel == "images": render_auto_images(_inv_rows)
            p2.button("✕ Đóng", key="close_panel_inv", on_click=panel_cb("_panel_inv", None, import_step=None))
            if _inv_panel == "imgreset":
                n_auto = len(image_reset_plan(_inv_rows, True)[0]); n_all = len(image_reset_plan(_inv_rows, False)[0])
                scope = st.radio("Xoá ảnh nào?", [f"Chỉ ảnh app TỰ TÌM trên mạng ({n_auto} dòng)", f"TẤT CẢ ảnh, kể cả ảnh upload tay / ảnh trong file Excel ({n_all} dòng)"],
                                 key="imgreset_scope")
                only_auto = scope.startswith("Chỉ")
                st.warning("Xoá link ảnh trong app + cho file ảnh trên Google Drive vào **Thùng rác** (khôi phục được trong 30 ngày). "
                           "Sau đó app tự tìm lại ảnh theo luật mới (đúng mã + đúng chuyên ngành); hàng không chắc chắn để trống.")
                rs_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_imgreset")
                if st.button("🗑 Xoá ảnh", key="btn_imgreset", type="primary"):
                    if not verify_password(rs_pass): st.error("Sai mật khẩu – chưa xoá.")
                    else:
                        ids, files = image_reset_plan(_inv_rows, only_auto)
                        for a in range(0, len(ids), 200):
                            chunk = ids[a:a + 200]
                            try: supabase.table("crm_purchases").update(IMAGE_RESET_PAYLOAD).in_("id", chunk).execute()
                            except Exception: supabase.table("crm_purchases").update({"image_path": "", "image_source": ""}).in_("id", chunk).execute()
                        n_tr = trash_drive_files(files)
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã xoá ảnh ở {len(ids)} dòng · {n_tr}/{len(files)} file ảnh trên Google Drive đã vào Thùng rác."
                        st.rerun()
            if _inv_panel == "codeimp":
                st.caption(f"File Excel có cột **Code** + 1 trong: **id** (từ file sao lưu mã) / **HEV CODE** / **Name + Specs**. "
                           f"Mã tối đa {MISA_CODE_MAX} ký tự (MISA); 1 mã chỉ cho 1 sản phẩm – trùng sản phẩm khác sẽ bị bỏ qua.")
                f_code = st.file_uploader("File mã nội bộ", type=["xlsx", "xls"], key="up_codeimp")
                if f_code:
                    try: plan, errs = code_import_plan(_inv_rows, f_code.getvalue())
                    except Exception as e: plan, errs = {}, [f"Không đọc được file: {e}"]
                    st.markdown(f"Sẽ gán mã cho **{len(plan):,} dòng** kho" + (f" · {len(errs)} dòng lỗi" if errs else ""))
                    if errs:
                        with st.expander(f"⚠️ {len(errs)} dòng bị bỏ qua"): st.text("\n".join(errs[:300]))
                    if plan and st.button(f"💾 Gán mã cho {len(plan):,} dòng", key="btn_codeimp", type="primary"):
                        by_code = {}
                        for rid, c in plan.items(): by_code.setdefault(c, []).append(rid)
                        for c, ids in by_code.items():
                            for a in range(0, len(ids), 200): supabase.table("crm_purchases").update({"item_code": c}).in_("id", ids[a:a + 200]).execute()
                        st.cache_data.clear()
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã gán mã nội bộ cho {len(plan):,} dòng ({len(by_code):,} sản phẩm)."; st.rerun()
            if _inv_panel == "dedup":
                _upd, _drop = kho_dup_plan(_inv_rows)
                if not _drop: st.success("Kho không có dòng trùng.")
                else:
                    st.warning(f"Bỏ **{len(_drop):,} dòng trùng** (giữ dòng có Code nội bộ / ảnh; ô trống của dòng giữ được điền từ dòng bị bỏ). "
                               "Tải file sao lưu trước – khôi phục được bằng Import kho.")
                    _byid = {r.get("id"): r for r in _inv_rows}
                    _bk = io.BytesIO(); pd.DataFrame([_byid[i] for i in _drop]).to_excel(_bk, index=False)
                    st.download_button("⬇️ Tải sao lưu dòng trùng", _bk.getvalue(), f"SAOLUU_DONG_TRUNG_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_dedupbk")
                    dd_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_dedup")
                    if st.button(f"♊ Dọn {len(_drop):,} dòng trùng", key="btn_dedup", type="primary"):
                        if not verify_password(dd_pass): st.error("Sai mật khẩu – chưa dọn.")
                        else:
                            with st.spinner("Đang dọn…"):
                                for rid, pay in _upd.items(): db_update("crm_purchases", pay, "id", rid)
                                for a in range(0, len(_drop), 200): supabase.table("crm_purchases").delete().in_("id", _drop[a:a + 200]).execute()
                            st.cache_data.clear()
                            st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                            st.session_state["_inv_msg"] = f"Đã dọn {len(_drop):,} dòng trùng · cập nhật {len(_upd):,} dòng giữ lại."; st.rerun()
            if _inv_panel == "codereset":
                _has = [r for r in _inv_rows if safe_str(r.get("item_code"))]
                st.warning(f"Xoá trắng Code (nội bộ) ở **{len(_has):,} dòng** (giữ cột, các thông tin khác không đổi). "
                           "Tải file sao lưu trước – khôi phục được bằng cách import lại.")
                _bk = io.BytesIO(); pd.DataFrame([{"id": r.get("id"), "item_code": r.get("item_code"), "item_name": r.get("item_name"),
                                                    "specs": r.get("specs"), "hev_code": r.get("hev_code")} for r in _has]).to_excel(_bk, index=False)
                st.download_button("⬇️ Tải sao lưu mã nội bộ", _bk.getvalue(), f"SAOLUU_MA_NOI_BO_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_codebk")
                cr_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_codereset")
                if st.button("🧹 Xoá mã nội bộ", key="btn_codereset", type="primary", disabled=not _has):
                    if not verify_password(cr_pass): st.error("Sai mật khẩu – chưa xoá.")
                    else:
                        ids = [r.get("id") for r in _has]
                        with st.spinner(f"Đang xoá mã ở {len(ids):,} dòng…"):     # 1 lệnh cho cả bảng (trước: 200 dòng / lệnh -> chậm)
                            supabase.table("crm_purchases").update({"item_code": ""}).neq("item_code", "").execute()
                        st.cache_data.clear()
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.session_state.pop("_panel_inv", None)
                        st.session_state["_inv_msg"] = f"Đã xoá mã nội bộ ở {len(ids):,} dòng."; st.rerun()
            if _inv_panel == "reset":
                st.warning(f"Xóa TOÀN BỘ {len(_inv_rows):,} dòng giá mua. Nên tải bản sao lưu trước (menu ⋯ › Xuất kho ra Excel).")
                adm_pass = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="adm_inv")
                if st.button("Xóa sạch kho", key="btn_inv_reset", type="primary"):
                    if verify_password(adm_pass):
                        supabase.table("crm_purchases").delete().neq("id", 0).execute()
                        st.session_state.pop("_panel_inv", None); st.toast("Đã xóa sạch kho", icon="🗑️"); st.rerun()
                    else: st.error("Sai mật khẩu – chưa xóa.")
    if _inv_panel == "import":
      with _pb:
        st.caption("Form mới: " + " · ".join(h for _, h in KHO_FORM) + ". Đọc THEO TÊN CỘT (file PROFIT CALCULATION: Ngày mua / Khách hàng / "
                   "PO KH / Nhà cung cấp cũng nhận). Ghép cột THEO TÊN – thứ tự cột đổi không sao. Ảnh dán trong file được tự lấy.")
        _rates = [to_float(r.get("exchange_rate")) for r in _inv_rows if to_float(r.get("exchange_rate")) > 0]
        ic1, ic2 = st.columns([1, 2], vertical_alignment="bottom")
        def_rate = ic1.number_input("Tỷ giá RMB→VND khi file không có", 0.0, 100000.0, float(sorted(_rates)[len(_rates) // 2]) if _rates else 0.0,
                                    step=10.0, key="inv_rate", help="Dùng để tính giá mua VND = RMB × tỷ giá (0 = không tính)")
        to_hist = ic2.checkbox("Đồng thời lưu giá bán (PO Unit Price) vào Lịch sử giá đã báo – để làm báo giá tự hiện giá cũ", value=True,
                               key="inv_to_hist")
        up_file = st.file_uploader("Upload Excel", type=["xlsx"], key="inv_up")

        if up_file and st.button("🚀 Kiểm tra & Import"):
            try:
                file_bytes = up_file.getvalue()
                wb = load_workbook(io.BytesIO(file_bytes), data_only=False); ws = wb.worksheets[0]
                recs_in, kinfo = read_kho_file(file_bytes, def_rate)
                spec_col = kinfo["map"].get("specs", kinfo["map"].get("item_code", 3)) + 1

                # --- ẢNH: đọc cả ảnh nổi, ảnh trong ô (WPS DISPIMG, Excel 365 Place-in-cell) ---
                row_imgs = extract_excel_images(file_bytes, 0)
                img_map, n_up_fail = {}, 0
                for r_idx in sorted(row_imgs):
                    specs_val = safe_str(ws.cell(row=r_idx, column=spec_col).value)
                    safe_name = re.sub(r'[\\/*?:"<>|]', "", specs_val).strip() or f"NO_SPECS_R{r_idx}"
                    link, _ = upload_to_drive_simple(io.BytesIO(row_imgs[r_idx]), "CRM_PRODUCT_IMAGES", f"{safe_name}.png")
                    if link: img_map[r_idx] = link
                    else: n_up_fail += 1
                st.session_state.import_img_report = f"🖼️ Tìm thấy {len(row_imgs)} ảnh, upload Drive OK {len(img_map)}" + (f", LỖI {n_up_fail}" if n_up_fail else "")

                raw_records = []
                for d in recs_in:
                    if not d.get("image_path") and d["_row"] in img_map: d["image_path"] = img_map[d["_row"]]
                    d["row_order"] = d.pop("_row") - kinfo["header_row"]
                    raw_records.append(d)
                st.session_state["_inv_kinfo"] = (kinfo["format"], len(raw_records))
                if to_hist and any(to_float(d.get("po_unit_price_vnd")) > 0 for d in raw_records):
                    st.session_state["_inv_hist_src"] = [{"customer": d.get("customer", ""), "date": d.get("po_date", "")[:10],
                                                          "quote_no": d.get("po_no", ""), "code": d.get("hev_code") or d.get("item_code", ""),
                                                          "name": d.get("item_name", ""), "specs": d.get("specs", ""), "qty": to_float(d.get("qty")) or 1.0,
                                                          "unit_price": to_float(d.get("po_unit_price_vnd"))}
                                                         for d in raw_records if to_float(d.get("po_unit_price_vnd")) > 0]

                if raw_records:
                    sig_of = kho_sig
                    best_records_map = {}
                    for rec in raw_records:        # dòng giá mua kiểu cũ trùng nhau: giữ giá RẺ nhất; dòng PO: mỗi dòng PO giữ 1
                        sig = sig_of(rec)
                        if sig not in best_records_map or to_float(rec.get('buying_price_rmb')) < to_float(best_records_map[sig].get('buying_price_rmb')):
                            best_records_map[sig] = rec
                    processed_records = list(best_records_map.values())

                    existing = {}  # sig -> [id,...]
                    for r in fetch_all_rows("crm_purchases"):
                        existing.setdefault(sig_of(r), []).append(r.get('id'))

                    dups = [rec for rec in processed_records if sig_of(rec) in existing]
                    non_dups = [rec for rec in processed_records if sig_of(rec) not in existing]
                    st.session_state.import_dups = dups
                    st.session_state.import_dup_ids = [i for rec in dups for i in existing[sig_of(rec)]]
                    st.session_state.import_non_dups = non_dups
                    st.session_state.import_step = "confirm" if dups else "auto_import"
                    st.rerun()
                else:
                    st.warning("File không có dòng dữ liệu nào (cần Code/Name/Specs).")

            except Exception as e: st.error(f"Lỗi xử lý file: {e}")

        if st.session_state.get("import_img_report"): st.caption(st.session_state.import_img_report)
        step = st.session_state.get("import_step", None)
        if step == "confirm":
            st.warning(f"⚠️ Có {len(st.session_state.import_dups)} item đã có trong kho.")
            with st.expander("Xem chi tiết"):
                _dv = ["po_no", "po_date", "customer", "item_code", "hev_code", "item_name", "specs", "qty", "po_unit_price_vnd"]   # file không có cột Code -> trước đây KeyError
                st.dataframe(pd.DataFrame(st.session_state.import_dups).reindex(columns=_dv).dropna(axis=1, how="all"), hide_index=True)

            c1, c2 = st.columns(2)
            if c1.button("✅ Chỉ Import dòng mới"):
                st.session_state.final_import_list = st.session_state.import_non_dups
                st.session_state.final_delete_ids = []
                st.session_state.import_step = "executing"; st.rerun()
            if pw_button("♻️ Import & GHI ĐÈ dòng trùng", "btn_imp_overwrite", c2, help="Xoá các dòng trùng cũ rồi ghi dòng mới – cần mật khẩu"):
                st.session_state.final_import_list = st.session_state.import_dups + st.session_state.import_non_dups
                st.session_state.final_delete_ids = st.session_state.import_dup_ids
                st.session_state.import_step = "executing"; st.rerun()

        elif step == "auto_import":
            st.session_state.final_import_list = st.session_state.import_non_dups
            st.session_state.final_delete_ids = []
            st.session_state.import_step = "executing"; st.rerun()

        elif step == "executing":
            final_list = st.session_state.get("final_import_list", [])
            del_ids = [i for i in st.session_state.get("final_delete_ids", []) if i is not None]
            st.session_state.import_step = None
            if final_list:
                try:
                    for k in range(0, len(del_ids), 200):
                        supabase.table("crm_purchases").delete().in_("id", del_ids[k:k+200]).execute()
                    _aidx = build_alias_index(); n_sku = 0          # SKU(Misa): tự gắn khi mã khớp TUYỆT ĐỐI mã MISA / bí danh
                    for rec in final_list:
                        if not safe_str(rec.get("sku")):
                            hit = auto_link_sku([rec], _aidx)
                            if hit: rec["sku"] = hit[0][1]; n_sku += 1
                    bad = db_insert_each("crm_purchases", final_list)
                    if bad:
                        st.session_state["_inv_bad"] = [dict(r, _loi=e) for r, e in bad]
                    msg = f"✅ Đã import {len(final_list) - len(bad)} dòng" + (f" · ⚠️ {len(bad)} dòng LỖI (xem bảng bên dưới)" if bad else "") + (f" · tự gắn SKU MISA {n_sku} dòng" if n_sku else "") + (f" (ghi đè {len(del_ids)} dòng cũ)" if del_ids else "")
                    hist = st.session_state.pop("_inv_hist_src", None)
                    if hist:   # giá bán thật theo PO -> Lịch sử giá đã báo (làm báo giá tự hiện "đã bán bao giờ, giá bao nhiêu")
                        custs = fetch_all_rows("crm_customers")
                        cmap = {n: match_customer_name(n, custs) for n in {h["customer"] for h in hist}}
                        hrecs, n_dup, n_noc = price_history_records([{"sheet": "KHO", "rows": hist}], cmap, fetch_all_rows("crm_quotations_log"),
                                                                     f"IMP-KHO-{int(time.time())}")
                        for k in range(0, len(hrecs), 200): db_insert("crm_quotations_log", hrecs[k:k + 200])
                        msg += f" · Lịch sử giá đã báo: thêm {len(hrecs)}" + (f", đã có {n_dup}" if n_dup else "") + \
                               (f", {n_noc} dòng chưa ghép được khách (bỏ qua – thêm khách ở Master data rồi import lại)" if n_noc else "")
                    st.session_state["_inv_msg"] = msg
                    st.cache_data.clear(); st.rerun()
                except Exception as e:
                    st.error(f"Lỗi SQL: {e}")
            else:
                st.caption("Không có dòng mới để import.")
    # --- BẢNG KHO (rộng hết màn hình) ---
    if True:
        try:
            # Load Data và giữ ID
            df_pur = pd.DataFrame(fetch_all_rows("crm_purchases"))
            if not df_pur.empty and 'row_order' in df_pur.columns:
                df_pur = df_pur.sort_values(by='row_order', ascending=True)
        except:
            df_pur = pd.DataFrame()

        # Drop cột rác
        cols_to_drop = ['created_at', 'row_order']
        df_pur = df_pur.drop(columns=[c for c in cols_to_drop if c in df_pur.columns], errors='ignore')

        
        if not df_pur.empty:
            if search:
                # Không dùng regex (gõ 'M3 (' trước đây làm crash) + không phân biệt dấu: 'day quay' tìm ra 'Dây quay'
                # Tách từ: mỗi từ phải có trong dòng (không cần đúng thứ tự / cùng cột): 'nozzle 3510' tìm ra Name 213510 + Specs Nozzle…
                df_pur = df_pur[kho_search_mask(df_pur, search)]
            # XEM GỌN (mặc định): cùng item + cùng khách -> 3 mức giá (cao nhất / thấp thứ 2 / thấp nhất), cùng giá gộp SL. DB không đổi.
            _vc1, _vc2 = st.columns([4, 1.4], vertical_alignment="center")
            full_hist = _vc2.toggle(f"📚 Xem toàn bộ lịch sử ({len(df_pur)} dòng)", key="inv_full_hist",
                                    help="Tắt = xem gọn: mỗi item của 1 khách chỉ hiện giá cao nhất, thấp thứ 2, thấp nhất; các lần cùng giá gộp 1 dòng (cộng SL)")
            if not full_hist and not df_pur.empty:
                _ck = (_shared()["ver"]["crm_purchases"], int(time.time() // CACHE_TTL) if CACHE_TTL > 0 else time.time(), search, len(df_pur))
                _cm = st.session_state.get("_kho_cmp_memo")
                if not _cm or _cm[0] != _ck: _cm = st.session_state["_kho_cmp_memo"] = (_ck, kho_compact(df_pur.to_dict("records")))
                _cmp, _n_hid = _cm[1]
                if _n_hid:
                    df_pur = pd.DataFrame(_cmp)
                    df_pur["_gop"] = [(f"×{r['_n']} lần" if r["_n"] > 1 else "") + (f" · ẩn {r['_hidden']} giá" if r["_hidden"] else "") for r in _cmp]
                    _vc1.caption(f"🗂 Xem gọn: {len(df_pur)} dòng (gộp / ẩn {_n_hid} dòng cùng item – cùng khách). "
                                 "SL của dòng gộp = tổng các lần cùng giá. Bật 'Xem toàn bộ lịch sử' để xem / sửa từng lần.")
            _inv_group = dict(zip(df_pur["id"], df_pur["_ids"])) if "_ids" in df_pur.columns else {}
            df_pur = df_pur.drop(columns=[c for c in ("_ids", "_n", "_hidden") if c in df_pur.columns])

            # --- 1. CHUẨN HÓA DỮ LIỆU (FIX TRIỆT ĐỂ LỖI TYPE) ---
            # Thêm cột Select (Boolean)
            df_pur.insert(0, "Select", ticks_all("inv_ver"))
            
            # Ép kiểu cột Qty (Float/Int)
            if 'qty' in df_pur.columns:
                df_pur['qty'] = pd.to_numeric(df_pur['qty'], errors='coerce').fillna(0)
                
            # Định dạng các cột tiền (Về String)
            for f, _ in KHO_FORM:                      # DB chưa chạy SQL mới -> vẫn hiện đủ cột của form (trống)
                if f not in df_pur.columns: df_pur[f] = ""
            # TỔNG TIỀN MUA luôn tính lại = đơn giá × SL đang hiện (user 25/10: dòng gộp ×N lần cộng SL nhưng Total vẫn là của 1 lần -> sai)
            if "qty" in df_pur.columns:
                _num = lambda c: pd.to_numeric(df_pur[c], errors="coerce").fillna(0) if c in df_pur.columns else pd.Series(0.0, index=df_pur.index)
                _rmb, _rate, _vnd = _num("buying_price_rmb"), _num("exchange_rate"), _num("buying_price_vnd")
                _vnd = _vnd.where(_vnd > 0, (_rmb * _rate).round(0))       # chưa có giá VND -> RMB × tỷ giá
                df_pur["buying_price_vnd"] = _vnd
                df_pur["total_buying_price_rmb"] = (_rmb * df_pur["qty"]).round(2)
                df_pur["total_buying_price_vnd"] = (_vnd * df_pur["qty"]).round(0)
            cols_money = ["buying_price_vnd", "total_buying_price_vnd", "buying_price_rmb", "total_buying_price_rmb",
                          "po_unit_price_vnd", "po_total_price_vnd", "exchange_rate"]
            for c in cols_money:
                if c in df_pur.columns: df_pur[c] = df_pur[c].apply(fmt_num)

            # ÉP TẤT CẢ CÁC CỘT CÒN LẠI VỀ STRING (Trừ Select, qty, id)
            # Điều này ngăn chặn việc Streamlit hiểu nhầm None/NaN là float trong cột Text
            exclude_cols = ['Select', 'qty', 'id']
            for col in df_pur.columns:
                if col not in exclude_cols:
                    df_pur[col] = df_pur[col].fillna("").astype(str)

            # Ảnh: link Drive cũ (sz=w200 / link xem file) -> ảnh xem trước độ phân giải cao, bấm vào ô ảnh là phóng to rõ nét
            if "image_path" in df_pur.columns: df_pur["image_path"] = df_pur["image_path"].apply(drive_img_url)

            # --- 2. THỨ TỰ CỘT = FORM KHO MỚI (No. … New/Used) + ảnh; cột phụ (tên hàng, tỷ giá, giá VND, leadtime…) trong công tắc "Đủ cột" ---
            _vc1, _vc2 = st.columns([1, 1]) if not IS_MOBILE else (st.container(), st.container())
            fit_cols = _vc1.toggle("🖥 Vừa màn hình", value=True, key="inv_fit",
                                   help="Bật: chỉ hiện cột chính – xem hết trong 1 màn hình, không phải kéo ngang. Tắt: đủ cột theo form kho "
                                        "(kéo thanh cuộn ngang dưới bảng, hoặc giữ Shift + lăn chuột).")
            full_cols = _vc2.toggle("Đủ cột", key="inv_full", disabled=fit_cols,
                                    help="Hiện thêm: tổng tiền RMB, giá mua VND, tổng VND, leadtime, ghi chú")
            inv_wrap = _vc2.toggle("↵ Xuống dòng", value=True, key="inv_wrap",
                                   help="Bật: chữ dài tự xuống dòng như Excel (mỗi dòng cao ~3 hàng chữ). Tắt: 1 hàng chữ / dòng, xem được nhiều dòng hơn")
            _rh = 72 if inv_wrap else 35
            # user 25/10: bỏ cột type (đã có ở báo giá); Nguồn ảnh dời ra cuối bên phải
            extra_cols = ["total_buying_price_rmb", "buying_price_vnd", "total_buying_price_vnd", "leadtime", "note", "image_auto"]
            _main = [f for f, _ in KHO_FORM]
            _main.insert(_main.index("sku") + 1, "item_code")          # mã nội bộ luôn hiện cạnh SKU(Misa) (user 25/10)
            col_order = ["Select", "_gop"] + _main + (extra_cols if full_cols else []) + ["image_source"]
            if fit_cols:      # user 24/10: ưu tiên xem hết trong 1 màn hình -> cột chính (điện thoại càng gọn hơn)
                col_order = (["Select", "_gop", "item_name", "specs", "customer", "qty", "po_unit_price_vnd", "image_path"] if IS_MOBILE else
                             ["Select", "_gop", "po_date", "customer", "po_no", "supplier_name", "item_name", "specs", "qty",
                              "po_unit_price_vnd", "buying_price_rmb", "image_path"])
            col_order = [c for c in col_order if c in df_pur.columns]

            # --- 3. CẤU HÌNH HIỂN THỊ ---
            column_config = {f: st.column_config.TextColumn(h) for f, h in KHO_FORM}
            column_config.update({
                "Select": st.column_config.CheckboxColumn("☐", width="small", help="Tick để sao chép / xóa"),
                "no": st.column_config.TextColumn("No.", width="small", help="Kéo / chép số xuống như Excel: số trùng hoặc ô trống tự đánh tiếp"),
                "po_date": st.column_config.TextColumn("PO date", width="small", disabled=True, help="🔒 Lịch sử – không sửa"),
                "customer": st.column_config.TextColumn("Customer", width="medium", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_no": st.column_config.TextColumn("PO No", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_unit_price_vnd": st.column_config.TextColumn("PO Unit Price (VND)", disabled=True, help="🔒 Lịch sử – không sửa"),
                "po_total_price_vnd": st.column_config.TextColumn("PO Total Price (VND)", disabled=True, help="🔒 Lịch sử – không sửa"),
                "id": None, # Ẩn cột ID (Dùng None là chuẩn nhất)
                "image_path": st.column_config.ImageColumn("Image", width="small", help="Ảnh lưu ở Google Drive – bấm vào ảnh để phóng to. "
                                                           "Chưa có ảnh: app tự tìm ảnh ĐÚNG MÃ trên mạng (chạy nền), không chắc chắn thì để trống"),
                "image_auto": st.column_config.TextColumn("Tự tìm ảnh", disabled=True, help="ok = đã tự lấy ảnh; none = chưa có ảnh khớp đúng mã (thử lại sau 30 ngày)"),
                "image_source": st.column_config.LinkColumn("Nguồn ảnh", width="small", display_text="nguồn", disabled=True,
                                                            help="Trang web lấy ảnh (ảnh tự tìm)"),
                "item_code": st.column_config.TextColumn("Code (nội bộ)", width="medium", max_chars=MISA_CODE_MAX,
                                                         help=f"Mã định danh item theo MISA (tối đa {MISA_CODE_MAX} ký tự) – 1 mã cho 1 sản phẩm. Import ở ⋯ Công cụ"),
                "item_name": st.column_config.TextColumn("Name", width="large"),
                "specs": st.column_config.TextColumn("Specs", width="large"),
                "nuoc": st.column_config.TextColumn("New/Used", width="small"),
                "buying_price_vnd": st.column_config.TextColumn("Buying (VND)"),
                "exchange_rate": st.column_config.TextColumn("Exchange", help="Tỷ giá RMB→VND"),
                "qty": st.column_config.NumberColumn("Q'ty"),
                "total_buying_price_vnd": st.column_config.TextColumn("Total (VND)", disabled=True),
                "total_buying_price_rmb": st.column_config.TextColumn("Total (RMB)", disabled=True),
                "sku": st.column_config.TextColumn("SKU(Misa)", help="Mã hàng MISA – tự gắn khi P/N / HEV CODE / IMV CODE khớp TUYỆT ĐỐI mã MISA hoặc "
                                                   "mã bí danh ở Master data › MÃ HÀNG (SKU); sửa tay được"),
                "_gop": st.column_config.TextColumn("Gộp", width="small", disabled=True, help="×N lần = N lần cùng giá gộp 1 dòng (SL cộng tổng); "
                                                    "ẩn K giá = còn K mức giá khác của item này cho khách này (bật 'Xem toàn bộ lịch sử')"),
            })
            if _inv_group:                              # dòng gộp: SL là tổng nhiều lần -> không sửa ở chế độ gọn
                column_config["qty"] = st.column_config.NumberColumn("Q'ty", disabled=True, help="Tổng SL các lần cùng giá – sửa ở 'Xem toàn bộ lịch sử'")

            _slot_inv = sel_slot("inv")
            edited_df = st.data_editor(
                df_pur,
                column_config=column_config, column_order=col_order,
                width="stretch",
                height=min(680, 38 + _rh * (len(df_pur) + 1)), row_height=_rh,
                hide_index=True,
                key=f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}"
            )
            # Cột No kiểu Excel: kéo 1 số xuống / để trống -> tự đánh tiếp (chỉ khi xem cả bảng, không lọc)
            if "no" in edited_df.columns and not search and not _inv_group:
                edited_df = edited_df.copy(); edited_df["no"] = autonumber_edited(df_pur["no"].tolist(), edited_df["no"].tolist())

            # --- LƯU CHỈNH SỬA TRỰC TIẾP TRÊN BẢNG (trước đây sửa xong không có cách lưu) ---
            EDIT_COLS = ["no", "item_code", "item_name", "specs", "qty", "buying_price_rmb", "exchange_rate", "buying_price_vnd",
                         "leadtime", "supplier_name", "type", "nuoc", "sku", "po_date", "customer", "po_no", "hev_code", "imv_code",
                         "po_unit_price_vnd", "po_total_price_vnd", "note"]
            NUM_EDIT = ("qty", "buying_price_rmb", "exchange_rate", "buying_price_vnd", "po_unit_price_vnd", "po_total_price_vnd")
            orig = {r["id"]: r for r in df_pur.to_dict("records")} if "id" in df_pur.columns else None   # dict: tra 1 dòng nhanh hơn .loc
            changes, n_locked, n_bad_f, n_long = [], 0, 0, 0
            if orig is not None:
                for r in edited_df.to_dict("records"):
                    rid = r.get("id")
                    if rid not in orig: continue
                    o = orig[rid]
                    # Công thức trong ô kiểu Excel (=RMB*RATE, =BUY*1.1 … kéo xuống): tính theo số của chính dòng đó
                    fv = {"RMB": parse_number(o.get("buying_price_rmb")), "RATE": parse_number(o.get("exchange_rate")),
                          "BUY": parse_number(o.get("buying_price_vnd")), "QTY": parse_number(o.get("qty"))}
                    for c, k, nd in [("buying_price_rmb", "RMB", 2), ("exchange_rate", "RATE", 2), ("buying_price_vnd", "BUY", 0)]:
                        if is_cell_formula(r.get(c)):
                            val = eval_cell_formula(r[c], fv)
                            if val is None: r[c] = o.get(c); n_bad_f += 1
                            else: r[c] = fmt_num(round(val, nd)); fv[k] = round(val, nd)
                    diff = {c: r[c] for c in EDIT_COLS if c in r and safe_str(r[c]) != safe_str(o.get(c))}
                    if len(safe_str(diff.get("item_code"))) > MISA_CODE_MAX: diff.pop("item_code"); n_long += 1
                    if is_kho_history(o):        # dòng LỊCH SỬ PO: không cho sửa dữ liệu lịch sử (user 23/10)
                        locked = [c for c in diff if c in KHO_HISTORY_LOCK]
                        n_locked += len(locked)
                        for c in locked: diff.pop(c)
                    if diff: changes.append((rid, diff, r))
            if n_locked: st.caption(f"🔒 {n_locked} ô thuộc dòng LỊCH SỬ PO không sửa được (đã bỏ qua) – chỉ sửa được No., Exchange, SKU(Misa), ảnh, ghi chú.")
            if n_long: st.caption(f"⚠️ {n_long} mã nội bộ dài quá {MISA_CODE_MAX} ký tự (giới hạn mã hàng MISA) – không lưu, sửa ngắn lại.")
            if n_bad_f: st.caption(f"⚠️ {n_bad_f} ô có công thức không hiểu – giữ số cũ. Dùng: RMB, RATE, BUY, QTY (vd =RMB*RATE)")
            if changes:
                _eb = st.expander("⋯ Chức năng chỉnh sửa kho",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
                _eb.markdown(f'<span class="crm-selcount">✏️ Có <b>{len(changes)}</b> dòng đã sửa – chưa lưu</span>', unsafe_allow_html=True)
                _ok_inv = del_ok("inv", cleared(f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}", df_pur), "ô đang có dữ liệu (xoá trắng)")
                if _eb.button("💾 Lưu chỉnh sửa kho", key="btn_save_inv_edits", type="primary") and del_pass(_ok_inv):
                    try:
                        for rid, diff, r in changes:
                            pay = {}
                            for c in diff:
                                pay[c] = parse_number(r[c]) if c in NUM_EDIT else (safe_str(r[c]).upper() if c == "sku" else safe_str(r[c]))
                            rmb, rate = parse_number(r.get("buying_price_rmb")), parse_number(r.get("exchange_rate"))
                            vnd, qty = parse_number(r.get("buying_price_vnd")), parse_number(r.get("qty")) or 1
                            grp = _inv_group.get(rid, [rid])
                            own_q = {x.get("id"): to_float(x.get("qty")) or 1 for x in _inv_rows if x.get("id") in set(grp)}
                            if len(grp) > 1: qty = own_q.get(rid, qty)     # dòng gộp: SL hiện là TỔNG -> tổng tiền mỗi lần tính theo SL của lần đó
                            if ("buying_price_rmb" in diff or "exchange_rate" in diff) and "buying_price_vnd" not in diff and rmb > 0 and rate > 0:
                                vnd = round(rmb * rate, 0); pay["buying_price_vnd"] = vnd
                            pay["total_buying_price_rmb"] = round(rmb * qty, 2); pay["total_buying_price_vnd"] = round(vnd * qty, 0)
                            if ("po_unit_price_vnd" in diff or "qty" in diff) and "po_total_price_vnd" not in diff:
                                pay["po_total_price_vnd"] = round(parse_number(r.get("po_unit_price_vnd")) * qty, 0)
                            db_update("crm_purchases", pay, "id", rid)
                            same = {c: v for c, v in pay.items() if c in ("exchange_rate", "sku", "note", "nuoc", "leadtime", "supplier_name")}
                            if {"buying_price_rmb", "exchange_rate", "buying_price_vnd"} & set(diff): same["buying_price_vnd"] = vnd
                            for oid in grp:            # dòng gộp (cùng giá): SKU / tỷ giá / giá / ghi chú áp cho mọi lần, tổng tiền theo SL từng lần
                                if oid == rid or not same: continue
                                q = own_q.get(oid, 1)
                                tot = {"total_buying_price_rmb": round(rmb * q, 2), "total_buying_price_vnd": round(vnd * q, 0)} if "buying_price_vnd" in same else {}
                                db_update("crm_purchases", {**same, **tot}, "id", oid)
                        st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                        st.success(f"✅ Đã lưu {len(changes)} dòng!"); st.rerun()
                    except Exception as e: st.error(f"Lỗi lưu: {e}")

            # --- THANH HÀNH ĐỘNG KHI TICK DÒNG: sao chép / xóa (cần mật khẩu) ---
            selected_rows = edited_df[edited_df["Select"] == True]
            _sel_ids = [i for i in selected_rows["id"].tolist() if i is not None] if "id" in selected_rows.columns else []
            _sel_ids = list(dict.fromkeys(x for i in _sel_ids for x in _inv_group.get(i, [i])))   # dòng gộp = mọi lần cùng giá
            def _inv_del():
                hist = [r for r in _inv_rows if r.get("id") in set(_sel_ids) and is_kho_history(r)]
                if hist and not can("danger"):         # dòng lịch sử PO: chỉ Giám đốc / Admin xóa được
                    st.error(f"🔒 {len(hist)} dòng đã chọn là LỊCH SỬ PO – chỉ Giám đốc / Admin được xóa."); return
                supabase.table("crm_purchases").delete().in_("id", _sel_ids).execute()
                st.toast(f"Đã xóa {len(_sel_ids)} dòng", icon="🗑️"); st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.rerun()
            def _inv_copy():
                src = [dict(r) for r in fetch_all_rows("crm_purchases") if r.get("id") in set(_sel_ids)]
                for r in src: r.pop("id", None); r.pop("created_at", None)
                if src: db_insert("crm_purchases", src)
                st.toast(f"Đã sao chép {len(src)} dòng", icon="📋"); st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.rerun()
            def _inv_img():   # tick dòng (cả dòng gộp) -> XOÁ ảnh sai / upload ảnh đúng; áp cho mọi dòng cùng ảnh / cùng item
                if not _sel_ids: return
                tgt = image_targets(_inv_rows, _sel_ids)
                has_img = [r for r in _inv_rows if r.get("id") in set(tgt) and safe_str(r.get("image_path")).startswith("http")]
                with st.popover("🖼 Ảnh", help="Xoá ảnh sai / upload ảnh đúng cho dòng đã chọn (lưu Google Drive)"):
                    if has_img:
                        st.image(drive_img_url(has_img[0].get("image_path"), 400), width=160)
                        if safe_str(has_img[0].get("image_source")): st.caption(f"[Nguồn ảnh]({has_img[0]['image_source']})")
                        _img_pw = st.text_input("Mật khẩu (để xoá ảnh)", type="password", key="inv_img_del_pw")
                        if st.button(f"🗑 Xoá ảnh ({len(has_img)} dòng)", key="btn_inv_img_del", width="stretch", disabled=not verify_password(_img_pw),
                                     help="Ảnh sai: bỏ ảnh ở mọi dòng đang dùng ảnh này. App sẽ KHÔNG tự gắn lại ảnh cho các dòng này."):
                            pay = image_clear_payload()
                            for r in has_img:
                                try: db_update("crm_purchases", pay, "id", r.get("id"))
                                except Exception: db_update("crm_purchases", {"image_path": "", "image_source": ""}, "id", r.get("id"))
                            st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1
                            st.toast(f"Đã xoá ảnh ở {len(has_img)} dòng", icon="🗑️"); st.rerun()
                        st.divider()
                    f = st.file_uploader("Ảnh đúng (thay / thêm mới)", type=["png", "jpg", "jpeg", "webp"], key=f"inv_img_up_{_sel_ids[0]}")
                    if f and st.button(f"💾 Lưu ảnh cho {len(tgt)} dòng", key="btn_inv_img_save", type="primary"):
                        from PIL import Image as _Image
                        try:
                            im = _Image.open(io.BytesIO(f.getvalue())).convert("RGB"); im.thumbnail((1600, 1600))
                            b = io.BytesIO(); im.save(b, "JPEG", quality=92)
                            row = next(r for r in _inv_rows if r.get("id") == _sel_ids[0])
                            link, _fid = upload_to_drive_simple(io.BytesIO(b.getvalue()), "CRM_PRODUCT_IMAGES", item_image_name(row))
                            if link:
                                for rid in tgt:
                                    try: db_update("crm_purchases", {"image_path": link, "image_source": "upload", "image_auto": "ok"}, "id", rid)
                                    except Exception: db_update("crm_purchases", {"image_path": link}, "id", rid)
                                st.session_state["inv_ver"] = st.session_state.get("inv_ver", 0) + 1; st.toast("Đã lưu ảnh lên Google Drive", icon="🖼️"); st.rerun()
                            else: st.error("☁️ Chưa lưu được lên Google Drive – kiểm tra kết nối Drive.")
                        except Exception as e: st.error(f"Ảnh lỗi: {e}")
            selection_bar(len(_sel_ids), "sel_inv", on_delete=_inv_del, on_copy=_inv_copy, what="dòng", extra=_inv_img, slot=_slot_inv,
                          total=len(df_pur), on_clear=set_ticks("inv_ver", f"data_editor_inventory_{st.session_state.get('inv_ver', 0)}", "Select"))
        else: st.caption("Kho hàng trống – bấm ⋯ Công cụ › Import kho từ Excel.")


# =============================================================================
# --- TAB 3: BÁO GIÁ (GIỮ NGUYÊN NHƯ CŨ - CHỈ CHỈNH LẠI FORMAT CHUẨN) ---
# =============================================================================
if t3:
    # --- A. CÁC HÀM HỖ TRỢ NỘI BỘ ---
    def local_parse_money(val):
        # Hiểu cả cách gõ VN: 500.000 / 1.234.567,5 / 12,5 / 500k / 1,5tr
        return parse_number(val, 0.0)

    def local_fmt_vnd(val):
        try:
            if pd.isna(val): return "0"
            return "{:,.0f}".format(round(float(val)))
        except: return str(val)

    def local_fmt_rmb(val):
        try:
            if pd.isna(val): return "0.00"
            return "{:,.2f}".format(float(val))
        except: return str(val)
    
    def to_float(val): return local_parse_money(val)

    def clean_number_for_db(val):
        try:
            f = float(val)
            if f.is_integer(): return int(f) 
            return f
        except: return val

    def normalize_match_str(val):
        return norm_key(val)   # bỏ dấu tiếng Việt -> 'Day quay' khớp 'Dây quay'

    def local_eval_formula(formula_str, val_buy, val_ap, val_rmb=0.0):
        if not formula_str: return 0.0
        s = str(formula_str).strip().upper()
        if s.startswith("="): s = s[1:]
        s = re.sub(r"\s+", " ", s)  # 'buying  price' / 'ap   price' vẫn nhận
        s = s.replace("RMB", f"({val_rmb})")     # giá mua RMB, vd: =RMB*3650*1.3
        s = s.replace("AP PRICE", f"({val_ap})").replace("BUYING PRICE", f"({val_buy})")
        s = s.replace("BUYING", f"({val_buy})").replace("AP", f"({val_ap})").replace("BUY", f"({val_buy})")
        # x/X/× = nhân, :/÷ = chia, dấu phẩy = thập phân, % = /100
        s = s.replace(",", ".").replace("%", "/100").replace("X", "*").replace("×", "*").replace(":", "/").replace("÷", "/")
        s = re.sub(r'[^0-9.+\-*/()]', '', s)
        try: 
            if not s: return 0.0
            return safe_math_eval(s)
        except: return 0.0

    # --- B. HÀM TÍNH TOÁN LOGIC TAB 3 ---
    def recalculate_quote_logic(df, params):
        return quote_calculate(df, params)

    if 'quote_df' not in st.session_state: st.session_state.quote_df = pd.DataFrame()

    # --- 2 MẢNG BÁO GIÁ (theo workflow): Hàng mới / Sửa chữa & Dịch vụ. Mỗi mảng giữ bảng tính riêng ---
    QUOTE_MODES = ["🆕 HÀNG MỚI", "🔧 SỬA CHỮA & DỊCH VỤ"]
    qh_l = st.container()
    qh_r, _quote_input_slot = st.columns([1, 1], vertical_alignment="top")
    with qh_r, st.container(horizontal=True, vertical_alignment="center", gap="small"):
        quote_mode = st.radio("Loại báo giá", QUOTE_MODES, horizontal=True, key="quote_mode", label_visibility="collapsed")
        _slot_drafts = st.container(horizontal=True, width="content")
        st.button("🗂 Lịch sử & tra cứu báo giá", key="tool_q_hist", on_click=panel_cb("_panel_q", "history"))
    is_service = quote_mode == QUOTE_MODES[1]
    with qh_l:
        sec(f"BÁO GIÁ · {re.sub(r'^[^A-Za-zÀ-ỹ]+', '', quote_mode)}", "Làm báo giá",
            help=("Sửa chữa & Dịch vụ: thêm từng hạng mục (nhân công, vật tư, dịch vụ…) và tự nhập giá vốn (VND)." if is_service else
                  "Chọn khách → import RFQ hoặc thêm hạng mục → đặt giá bằng công thức / % lãi mục tiêu → Lưu lịch sử / Xuất báo giá. "
                  "Bảng tự lưu nháp; bấm Lịch sử & tra cứu báo giá để tìm báo giá đã lưu."))
    prev_mode = st.session_state.get("_active_quote_mode", QUOTE_MODES[0])
    if prev_mode != quote_mode:
        old_source = st.session_state.get("q_input_source", "✍️ Nhập tay")
        st.session_state[f"_q_workspace_{prev_mode}_{old_source}"] = st.session_state.quote_df.copy()
        st.session_state[f"_q_entry_source_{prev_mode}"] = old_source
        new_source = st.session_state.get(f"_q_entry_source_{quote_mode}", "✍️ Nhập tay")
        st.session_state["q_input_source"] = new_source
        st.session_state[f"_quote_store_{prev_mode}"] = st.session_state.quote_df
        st.session_state.quote_df = st.session_state.get(f"_q_workspace_{quote_mode}_{new_source}", st.session_state.get(f"_quote_store_{quote_mode}", pd.DataFrame())).copy()
        st.session_state.show_review = False
        profile = st.session_state.get(f"_quote_cost_profile_{quote_mode}")
        if profile:
            quote_restore_costs(profile)
    st.session_state._active_quote_mode = quote_mode

    # --- BẢN NHÁP (tự động lưu) ---
    def draft_key():
        import uuid
        return st.session_state.setdefault(quote_draft_slot(quote_mode), uuid.uuid4().hex[:12])

    def delete_draft():
        k = st.session_state.pop(quote_draft_slot(quote_mode), None)
        if k:
            try: supabase.table("crm_quote_drafts").delete().eq("draft_key", k).execute()
            except Exception: pass

    drafts = sorted([d for d in fetch_all_rows("crm_quote_drafts") if d.get("quote_mode") == quote_mode and d.get("draft_key") != st.session_state.get(quote_draft_slot(quote_mode))],
                    key=lambda d: safe_str(d.get("updated_at")), reverse=True)[:30]
    if drafts:
        with _slot_drafts, st.popover(f"📝 Nháp ({len(drafts)})", help="Báo giá đang làm dở (tự lưu) – mở lại khi lỡ tải lại trang"):
            def _lbl(d):
                try: n = len(json.loads(d.get("data") or "{}").get("rows", []))
                except Exception: n = 0
                return f"{safe_str(d.get('updated_at'))} | {safe_str(d.get('customer')) or '(chưa chọn khách)'} | {safe_str(d.get('quote_no')) or '(chưa có số BG)'} | {n} dòng"
            labels_d = {_lbl(d): d for d in drafts}
            pick = st.selectbox("Chọn bản nháp", list(labels_d), key="draft_pick")
            dc1, dc2 = st.columns(2)
            if dc1.button("📂 Mở bản nháp", key="btn_open_draft"):
                d = labels_d[pick]; data = json.loads(d.get("data") or "{}")
                st.session_state.quote_df = pd.DataFrame(data.get("rows", []))
                quote_restore_costs(data)
                if data.get("quote_no"): st.session_state["_pending_q_no"] = data["quote_no"]
                for _k in ("entity", "warranty"):
                    if data.get(_k): st.session_state[f"_pending_q_{_k}"] = data[_k]
                if data.get("customer"):
                    st.session_state["_pending_q_cust"] = data["customer"]; st.session_state["_q_cfg_cust"] = data["customer"]
                st.session_state[quote_draft_slot(quote_mode)] = d["draft_key"]
                st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
                st.rerun()
            if pw_button("🗑️ Xóa bản nháp này", "btn_del_draft", dc2):
                supabase.table("crm_quote_drafts").delete().eq("draft_key", labels_d[pick]["draft_key"]).execute(); st.rerun()

    # Danh sách cột đầy đủ của 1 dòng báo giá
    def make_quote_row(no, code, name, specs, qty, match=None, warning="", buying_vnd_manual=0.0, sku="", code2="", vat=None):
        buying_rmb = 0.0
        exchange_rate = 0.0
        buying_vnd = float(buying_vnd_manual or 0.0)
        if buying_rmb > 0 and exchange_rate > 0: buying_vnd = buying_rmb * exchange_rate
        row = {
            "Select": False, "No": no, "Cảnh báo": warning, "SKU": safe_str(sku).upper(),
            "Item code": code, "Item code 2": code2, "Item name": name, "Specs": specs, "Q'ty": float(qty or 1.0), UNIT_COL: "EA",
            "Buying price(RMB)": float(buying_rmb), "Exchange rate": float(exchange_rate), "Buying price(VND)": float(buying_vnd),
            "AP price(VND)": 0.0, "Unit price(VND)": 0.0, "Total price(VND)": 0.0,
            "VAT %": float(vat if vat is not None else params_vat_default()),
            "Leadtime": LEADTIME_DEFAULT, "Supplier": safe_str(match.get('supplier_name')) if match else ""
        }
        if match: row["__stock_ref"] = quote_stock_reference(row, match)
        return row

    def params_vat_default():
        return local_parse_money(st.session_state.get("_q_costs_active", {}).get("vat", st.session_state.get("pct_vat", "0")))

    def line_vat_default(item):
        """VAT tính chi phí cho dòng mới: mặc định của báo giá; nếu đang tính VAT (>0) và mã hàng có quy định 8%/10% riêng -> theo mã hàng."""
        d = params_vat_default()
        iv = to_float((item or {}).get("vat_pct"))
        return iv if d > 0 and iv in (8.0, 10.0) else d

    def build_master_index(db_recs):
        """Index kho 1 lần (trước đây so từng dòng RFQ với cả kho -> chậm khi kho vài nghìn mã)."""
        idx = {"triple": {}, "code": {}, "sku": {}, "alias": build_alias_index(),
               "items": {safe_str(i.get("sku")).upper(): i for i in fetch_all_rows("crm_items") if safe_str(i.get("sku"))}}
        for c in db_recs:
            k_code = normalize_match_str(c.get('item_code'))
            idx["triple"].setdefault((k_code, normalize_match_str(c.get('item_name')), normalize_match_str(c.get('specs'))), []).append(c)
            if k_code: idx["code"].setdefault(k_code, []).append(c)
            for alt in ("hev_code", "imv_code"):      # form Kho mới: mã của khách (HEV / IMV) cũng tra được giá mua
                k_alt = normalize_match_str(c.get(alt))
                if k_alt and k_alt != k_code: idx["code"].setdefault(k_alt, []).append(c)
            if safe_str(c.get("sku")): idx["sku"].setdefault(safe_str(c["sku"]).upper(), []).append(c)
        idx["sim"] = kho_sim_prep(db_recs)
        idx["pn"] = pn_index(db_recs)      # mã chính nằm trong tên/specs/ô mã ('Vaccum pad  ZP3-T10UMNK6-B5')
        return idx

    PN_MATCH_TAG = "ℹ️ Khớp theo mã chính"

    def note_similar(index, code, name, specs, warning):
        """Không khớp tuyệt đối -> tìm hàng kho giống >= 95%; nhớ ứng viên để người bán xác nhận ở khung '🔎 Có thể đã có trong kho'."""
        if sim_line_key(code, name, specs) in (st.session_state.get("_q_pnconf") or {}): return warning   # đã chờ xác nhận mã trong tên
        cands = similar_kho(index.get("sim"), code, name, specs)
        if not cands: return warning
        st.session_state.setdefault("_q_sim", {})[sim_line_key(code, name, specs)] = cands
        return (warning + " | " if warning else "") + f"🔎 Giống kho {cands[0]['score'] * 100:.0f}% – xác nhận"

    def sim_line_key(code, name, specs):
        return "|".join(norm_key(v) for v in (code, name, specs))

    def _cheapest(cands):
        def cost(c):
            r, x, v = to_float(c.get('buying_price_rmb')), to_float(c.get('exchange_rate')), to_float(c.get('buying_price_vnd'))
            p = r * x if r > 0 and x > 0 else v
            return p if p > 0 else float("inf")
        return min(cands, key=cost)

    def find_in_master(index, code, name, specs, codes=None, customer=""):
        """Trả (dòng giá mua, ghi chú, SKU).
        1) Tìm MÃ CHUẨN (SKU) qua bảng bí danh – ưu tiên mã của chính khách (IMV CODE của IMV), rồi HEV CODE...
        2) Có SKU -> lấy giá mua của SKU đó. 3) Không có -> khớp tuyệt đối 3 biến / theo Code như cũ.
        Kho có nhiều dòng cùng mã (nhiều NCC/giá) -> lấy giá mua MỚI NHẤT (giá NCC báo gần đây) và báo giá thấp nhất trước đây để tham khảo."""
        hits, note, sku = master_hits(index, code, name, specs, codes, customer)
        if not hits: return None, (note or "⚠️ Không tìm thấy data"), sku
        if PN_MATCH_TAG in note:      # khớp theo MÃ CHÍNH (không tuyệt đối) -> CHƯA dùng, người làm báo giá kiểm tra rồi bấm OK (user 25-26/10)
            lk = sim_line_key(code, name, specs)
            st.session_state.setdefault("_q_pnconf", {})[lk] = {"opts": hits, "texts": [name, specs]}
            st.session_state.setdefault("_pnconf_decided", set()).discard(lk)      # Matching lại -> hỏi lại
            o = hits[0]
            return None, f"❓ Khớp {'quy cách' if o['kind'] == 'specs' else 'mã chính'} {o['pn']}" + (f" (+{len(hits) - 1} mã gần giống)" if len(hits) > 1 else "") + " – kiểm tra & bấm OK", sku
        priced = [h for h in hits if to_float(h.get("buying_price_rmb")) > 0 or to_float(h.get("buying_price_vnd")) > 0]
        hits = priced or hits          # Kho giờ có cả dòng lịch sử PO chưa có giá mua -> ưu tiên dòng có giá mua
        best = pick_latest_buy(hits) if len(hits) > 1 else hits[0]
        if len(hits) > 1:
            sups = sorted({safe_str(h.get('supplier_name')) for h in hits if safe_str(h.get('supplier_name'))})
            d = kho_row_date(best)
            note = (note + " | " if note else "") + f"ℹ️ {len(hits)} giá trong kho ({', '.join(sups)}) – lấy giá mới nhất" + \
                   (f" {d:%d/%m/%Y}" if d else "")
            low = _cheapest(hits)
            if kho_buy_vnd(low) > 0 and kho_buy_vnd(low) < kho_buy_vnd(best) - 0.5:
                ld = kho_row_date(low)
                note += f" (thấp nhất trước đây {kho_buy_vnd(low):,.0f} – {safe_str(low.get('supplier_name')) or '?'}" + (f" {ld:%d/%m/%Y}" if ld else "") + ")"
        return best, note, (sku or safe_str(best.get("sku")).upper())

    def buy_options(index, code, name, specs, codes=None, customer=""):
        """Các mức giá mua KHÁC NHAU trong kho cho hàng này (mỗi giá + NCC 1 dòng, lần gần nhất), mới nhất trước. < 2 mức -> []."""
        hits, note, _ = master_hits(index, code, name, specs, codes, customer)
        if PN_MATCH_TAG in note: return []           # ứng viên theo mã chính: chọn ở khung xác nhận riêng
        hits = [h for h in hits if kho_buy_vnd(h) > 0 or to_float(h.get("buying_price_rmb")) > 0]
        by = {}
        for h in hits:
            k = (round(kho_buy_vnd(h)),to_float(h.get("buying_price_rmb")),safe_str(h.get("supplier_name")).upper())
            if k not in by or pick_latest_buy([by[k], h]) is h: by[k] = h
        if not by: return []
        return sorted(by.values(), key=lambda h: (kho_row_date(h) or datetime.min.date(), safe_str(h.get("created_at")), to_float(h.get("id"))), reverse=True)[:6]

    def note_buy_options(index, code, name, specs, codes, customer, warning):
        """Nhiều giá mua khác nhau -> nhớ các lựa chọn, cảnh báo để người làm báo giá CHỌN giá (khung '⚖️ Chọn giá mua')."""
        opts = buy_options(index, code, name, specs, codes, customer)
        if not opts: return warning
        st.session_state.setdefault("_q_buyopt", {})[sim_line_key(code, name, specs)] = opts
        st.session_state.setdefault("_buyopt_decided",set()).discard(sim_line_key(code,name,specs))
        return (warning + " | " if warning else "") + "⚖️ Chờ xác nhận giá mua từ kho"

    def master_hits(index, code, name, specs, codes=None, customer=""):
        """Các dòng kho khớp TUYỆT ĐỐI hàng này (qua SKU/bí danh, 3 biến, rồi theo Code). Trả (hits, ghi chú, SKU)."""
        all_codes = [c for c in ([code] + list((codes or {}).values())) if safe_str(c)]
        if not all_codes: all_codes = lead_codes(name, specs)        # file không có cột mã: mã nằm đầu tên ('213510 (Vòi phun 3510)')
        sku = lookup_sku(index.get("alias", {}), all_codes, customer) if all_codes else ""
        note, hits = "", []
        if sku:
            hits = index["sku"].get(sku, [])
            note = f"🔗 {sku}" if hits else f"🔗 {sku} – chưa có giá mua"
        if not hits:
            n_code, n_name, n_specs = normalize_match_str(code), normalize_match_str(name), normalize_match_str(specs)
            hits = index["triple"].get((n_code, n_name, n_specs), [])
            if not hits:
                for cc in [code] + [c for c in all_codes if c != code]:      # mã chính, rồi mã thứ 2 (HEV CODE / IMV CODE…)
                    hits = index["code"].get(normalize_match_str(cc), []) if normalize_match_str(cc) else []
                    if hits: note = (note + " | " if note else "") + "ℹ️ Khớp theo Code"; break
        if not hits:      # mã chính (ô mã / trong tên / specs) -> danh sách ỨNG VIÊN cho người dùng chọn (find_in_master)
            hits = pn_candidates(index.get("pn", {}), [code] + list((codes or {}).values()), name, specs)
            sim = similar_kho(index.get("sim"), code, name, specs, top=1) if hits else []
            if sim and (all(o["kind"] == "specs" for o in hits) or not any(h is sim[0]["row"] for o in hits for h in o["hits"])):
                hits = []      # mã gõ sai 1 ký tự (cùng tên/quy cách, hoặc ứng viên mã chính không có dòng đó) -> '🔎 Giống kho' (note_similar)
            if hits: note = (note + " | " if note else "") + PN_MATCH_TAG
        return hits, note, sku

    # -------------------------------------------------------------------------
    # UI TAB 3
    # -------------------------------------------------------------------------
    # Tiêu đề luôn hiện; mũi tên cạnh tiêu đề đóng/mở lịch sử, không xóa lựa chọn.
    _q_panel = st.session_state.get("_panel_q")
    with st.container(key="card_panel_q"):
      with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown('<span class="crm-eyebrow">LỊCH SỬ & TRA CỨU BÁO GIÁ</span>', unsafe_allow_html=True, width="content")
        st.button("▴" if _q_panel else "▾", key="toggle_panel_q", help="Ẩn bảng lịch sử" if _q_panel else "Hiện bảng lịch sử",
                  on_click=panel_cb("_panel_q", None if _q_panel else "history"))
      if _q_panel:
        h_view, h_search, h_admin = st.tabs(["📂 Xem / nạp báo giá cũ", "🔎 Tra cứu & trạng thái", "🛠️ Quản trị"])
    if _q_panel:
      with h_admin:
          # Xóa hết: mật khẩu CÁ NHÂN của người bấm (quyền danger) + ghi nhật ký – giống mọi nút xóa khác (user 30/10)
          if not can("danger"): st.caption("Chỉ Giám đốc / Admin được xóa toàn bộ lịch sử báo giá.")
          else:
              st.warning("⚠️ Xóa vĩnh viễn TOÀN BỘ lịch sử báo giá của mọi khách. Không hoàn tác được.")
              if pw_button("🔴 XÓA HẾT LỊCH SỬ", "btn_clear_hist_tab3"):
                  try:
                      # Chỉ xóa lịch sử BÁO GIÁ. (Bản cũ xóa luôn crm_shared_history = chi phí/lợi nhuận PO -> mất số liệu Dashboard)
                      supabase.table("crm_quotations_log").delete().neq("history_id", "0").execute()
                      audit("xóa toàn bộ lịch sử báo giá", "crm_quotations_log", "tất cả")
                      clear_deleted_quote_cache()
                      st.toast("✅ Đã xóa sạch lịch sử báo giá và cache!", icon="🗑️")
                      time.sleep(1)
                      st.rerun()
                  except Exception as e: st.error(f"Lỗi xóa DB: {e}")

      with h_search:
          c_src1, c_src2 = st.columns(2)
          search_kw = c_src1.text_input("Nhập từ khóa", help="Tìm kiếm trong lịch sử")
          up_src = c_src2.file_uploader("Hoặc Import Excel kiểm tra", type=["xlsx"], key="src_up")
        
          if st.button("Kiểm tra trạng thái"):
              df_hist = load_data("crm_quotations_log")
              df_po = load_data("db_customer_orders")
              df_items = load_data("crm_purchases") 
              item_map = {}
              if not df_items.empty:
                  for r in df_items.to_dict('records'):
                      k = clean_key(r['item_code'])
                      item_map[k] = f"{safe_str(r['item_name'])} {safe_str(r['specs'])}"
              po_map = {}
              if not df_po.empty:
                  for r in df_po.to_dict('records'):
                      k = f"{clean_key(r['customer'])}_{clean_key(r['item_code'])}"
                      po_map[k] = r['po_number']
              results = []
              if search_kw and not df_hist.empty:
                  def check_row(row):
                      kw = search_kw.lower()
                      if kw in str(row.get('customer','')).lower(): return True
                      if kw in str(row.get('quote_no','')).lower(): return True
                      if kw in str(row.get('item_code','')).lower(): return True
                      code = clean_key(row['item_code'])
                      info = item_map.get(code, "").lower()
                      if kw in info: return True
                      return False
        
                  mask = df_hist.apply(check_row, axis=1)
                  found = df_hist[mask]
                  for _, r in found.iterrows():
                      key = f"{clean_key(r['customer'])}_{clean_key(r['item_code'])}"
                      results.append({
                          "Trạng thái": "✅ Đã báo giá", "Customer": r['customer'], "Date": r['date'],
                          "Item Code": r['item_code'], "Info": item_map.get(clean_key(r['item_code']), ""), 
                          "Unit Price": local_fmt_vnd(r['unit_price']), "Quote No": r['quote_no'], "PO No": po_map.get(key, "---")
                      })
              if up_src:
                  try:
                      df_check = pd.read_excel(up_src, dtype=str).fillna("")
                      cols_check = {clean_key(c): c for c in df_check.columns}
                      for i, r in df_check.iterrows():
                          code = ""
                          for k, col in cols_check.items():
                              if "code" in k: code = safe_str(r[col])
                          match = pd.DataFrame()
                          if not df_hist.empty and code: match = df_hist[df_hist['item_code'].str.contains(code, case=False, na=False)]
                          if not match.empty:
                              for _, m in match.iterrows():
                                  key = f"{clean_key(m['customer'])}_{clean_key(m['item_code'])}"
                                  results.append({
                                      "Trạng thái": "✅ Đã báo giá", "Customer": m['customer'], "Date": m['date'],
                                      "Item Code": m['item_code'], "Info": item_map.get(clean_key(m['item_code']), ""),
                                      "Unit Price": local_fmt_vnd(m['unit_price']), "Quote No": m['quote_no'], "PO No": po_map.get(key, "---")
                                  })
                          else: results.append({"Trạng thái": "❌ Chưa báo giá", "Item Code": code, "Customer": "---", "Date": "---", "Unit Price": "---", "Quote No": "---", "PO No": "---"})
                  except Exception as e: st.error(f"Lỗi file: {e}")
              if results: st.dataframe(pd.DataFrame(results), width="stretch")
              else: st.caption("Không tìm thấy kết quả.")

      with h_view:
          df_hist_idx = load_data("crm_quotations_log", order_by="date")
          if not df_hist_idx.empty:
              for c in ["date", "customer", "quote_no", "config_data"]:
                  if c not in df_hist_idx.columns: df_hist_idx[c] = ""
              df_hist_idx['display'] = df_hist_idx.apply(lambda x: f"{x['date']} | {x['customer']} | Quote: {x['quote_no']}", axis=1)
              _history_selected = bool(st.session_state.get("qh_sel"))
              with st.expander("📋 Danh sách lịch sử báo giá" + (" · mở để chọn báo giá khác" if _history_selected else " · chọn báo giá"), expanded=not _history_selected):
                  # Tìm mọi thông tin đã lưu, giữ toàn bộ dòng/tổng của báo giá khớp.
                  _hc1, _hc2 = st.columns([1, 1], vertical_alignment="bottom")
                  _custs_h = sorted({safe_str(c) for c in df_hist_idx["customer"] if safe_str(c)}, key=str.lower)
                  _fcust = _hc1.selectbox("Khách hàng", ["(Tất cả)"] + _custs_h, key="qh_cust")
                  _fq_no = _hc2.text_input("Tìm trong báo giá", key="qh_qno", placeholder="Số báo giá, item name, item code, specs…",
                                            help="Tìm mọi thông tin đã lưu trong báo giá, kể cả nội dung chi tiết. Không phân biệt hoa/thường, có dấu/không dấu; nhiều từ khóa được tìm đồng thời.")
                  _dfh = df_hist_idx[~df_hist_idx["history_id"].astype(str).str.startswith("IMP-")] if "history_id" in df_hist_idx.columns else df_hist_idx
                  if _fcust != "(Tất cả)": _dfh = _dfh[_dfh["customer"].astype(str) == _fcust]
                  _dfh = quote_history_search(_dfh, _fq_no)
                  if not _dfh.empty:
                      _sum = (_dfh.assign(_tot=_dfh.get("total_price_vnd", 0)).groupby(["date", "customer", "quote_no"], as_index=False)
                              .agg(**{"Số dòng": ("quote_no", "size"), "Tổng (VND)": ("_tot", lambda x: sum(to_float(v) for v in x))})
                              .sort_values("date", ascending=False))
                      _sum["Tổng (VND)"] = _sum["Tổng (VND)"].apply(local_fmt_vnd)
                      _sum = _sum.reset_index(drop=True)
                      st.caption("👆 Bấm 1 dòng (số báo giá) để mở toàn bộ nội dung và sửa luôn trong bảng tính bên dưới. "
                                 "Đổi giá rồi bấm 💾 LƯU -> tự lưu bản sửa đổi -R1, -R2…; không đổi gì thì không lưu.")
                      _history_displays = tuple(f"{r['date']} | {r['customer']} | Quote: {r['quote_no']}" for r in _sum.to_dict("records"))
                      def _open_history_selection(displays=_history_displays):
                          # Capture the event before any app rerun; rows belong to the rendered list.
                          rows = st.session_state.get("qh_sum", {}).get("selection", {}).get("rows", [])
                          if rows and 0 <= rows[0] < len(displays):
                              selected = displays[rows[0]]
                              st.session_state["_qh_sel_seen"] = selected
                              st.session_state["qh_sel"] = selected
                              st.session_state["_qh_autoload"] = selected
                          else:
                              st.session_state.pop("_qh_sel_seen", None)
                      _ev = st.dataframe(_sum.rename(columns={"date": "Ngày", "customer": "Khách", "quote_no": "Số BG"}), hide_index=True, width="stretch",
                                         height=min(260, 38 + 35 * (len(_sum) + 1)), on_select=_open_history_selection,
                                         selection_mode="single-row", key="qh_sum")
                      _rows_sel = list(_ev.get("selection", {}).get("rows", []) or [])
                      if _rows_sel and _rows_sel[0] < len(_sum):
                          _r = _sum.iloc[_rows_sel[0]]
                          _disp = f"{_r['date']} | {_r['customer']} | Quote: {_r['quote_no']}"
                          if st.session_state.get("_qh_sel_seen") != _disp:      # bấm dòng mới -> mở + nạp vào bảng tính để sửa
                              st.session_state["_qh_sel_seen"] = _disp
                              st.session_state["qh_sel"] = _disp; st.session_state["_qh_autoload"] = _disp
                              st.rerun()
                  else:
                      st.caption("Không tìm thấy báo giá phù hợp.")
              _opts_h = list(df_hist_idx['display'].unique())
              if st.session_state.get("qh_sel") not in [""] + _opts_h: st.session_state["qh_sel"] = ""
              sel_quote_hist = st.session_state.get("qh_sel", "")
              if sel_quote_hist:
                  hist_rows = df_hist_idx[df_hist_idx['display'] == sel_quote_hist]
                  hist_row = hist_rows.iloc[0]
                  st.caption(f"Đã chọn: {hist_row['quote_no']} · {hist_row['customer']}")
                  _history_actions = st.container(horizontal=True, vertical_alignment="center", gap="small")
                  _reload_history = _history_actions.button("↻ Nạp lại", key="btn_load_old_quote", help="Nạp lại báo giá đang chọn vào bảng tính và mở preview")
                  if can("danger") and pw_button("🗑 Xóa phiên bản", f"qh_delete_{sel_quote_hist}", _history_actions,
                                                help=f"Xóa riêng {hist_row['quote_no']} của {hist_row['customer']}; cần mật khẩu xác nhận"):
                      try:
                          supabase.table("crm_quotations_log").delete().eq("customer", safe_str(hist_row['customer'])).eq("quote_no", safe_str(hist_row['quote_no'])).eq("date", safe_str(hist_row['date'])).execute()
                          clear_deleted_quote_cache(safe_str(hist_row['customer']), safe_str(hist_row['quote_no']))
                          st.session_state.pop(f"qh_delete_{sel_quote_hist}_pw", None)
                          st.toast(f"Đã xóa phiên bản {hist_row['quote_no']}", icon="🗑️")
                          st.rerun()
                      except Exception:
                          st.error("Không xóa được phiên bản báo giá. Vui lòng thử lại.")
                  config_loaded = {}
                  if hist_row.get('config_data'):
                      try: config_loaded = json.loads(hist_row['config_data'])
                      except Exception: pass
                  # cấu hình mới: {"params": {...}}; rất cũ: phẳng {"end":..}; giá cũ nhập từ Sheet: {"source": "import"} -> KHÔNG có cấu hình phí
                  if not isinstance(config_loaded, dict): clean_config_for_ui = {}
                  elif "params" in config_loaded: clean_config_for_ui = config_loaded["params"] or {}
                  else: clean_config_for_ui = config_loaded if any(k in config_loaded for k in ("end", "buy", "tax", "pay", "mgmt")) else {}
                  full_data = config_loaded.get("full_data", []) if isinstance(config_loaded, dict) else []

                  if clean_config_for_ui:
                      st.caption(f"📊 **CẤU HÌNH (ĐÃ LOAD):** " + " | ".join(f"{k.upper()}: {clean_config_for_ui.get(k, 0)}" for k in ["end", "buy", "tax", "vat", "pay", "mgmt", "trans"]))
                      if sel_quote_hist != st.session_state.get('loaded_quote_id'):
                          for k in ["end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit"]:
                              v = str(clean_config_for_ui.get(k, "" if k == "rate" else f"{CIT_DEFAULT:g}" if k == "cit" else 0))
                              if k == "rate" and v in ("0", "0.0"): v = ""
                              st.session_state[f"pct_{k}"] = v
                              st.session_state[f"input_{k}"] = v
                              if k == "tax": st.session_state["_q_tax_seen"] = local_parse_money(v)   # giữ % thuế NK từng dòng của báo giá cũ
                          st.session_state.loaded_quote_id = sel_quote_hist
                          st.rerun()

                  # Bảng chi tiết lấy thẳng từ DB (config_data.full_data) -> không phụ thuộc file trên Drive nữa
                  if full_data:
                      df_full = pd.DataFrame(full_data)
                      show_cols = [c for c in ["No", "Item code", "Item name", "Specs", "Q'ty", "Buying price(VND)", "AP price(VND)",
                                               "Unit price(VND)", "Total price(VND)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"] if c in df_full.columns]
                      # Chọn item TRÚNG PO (vd 7/10) -> chuyển sang Quản lý PO: giá bán = báo giá này, giá mua = giá GẦN NHẤT trong Kho
                      try: _oc_idx = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
                      except Exception: _oc_idx = {}
                      _qb, _qc = quote_base(hist_row["quote_no"]), safe_str(hist_row["customer"]).lower()
                      _ocs = [_oc_idx.get((_qc, _qb, quote_item_key(it.get("Item code"), it.get("Item name"), it.get("Specs")))) for it in full_data]
                      _pick = df_full[show_cols].copy()
                      _pick.insert(0, "Trạng thái", [outcome_label(o) for o in _ocs])
                      # PO nhiều đợt: item đã TRÚNG / TRƯỢT không tick sẵn -> đợt sau chỉ chọn phần còn lại
                      _pick.insert(0, "Chọn", [not o for o in _ocs])
                      _nw, _nl = sum(1 for o in _ocs if o and safe_str(o.get("status")) == "won"), sum(1 for o in _ocs if o and safe_str(o.get("status")) == "lost")
                      st.caption(f"Báo giá {hist_row['quote_no']}: {len(_ocs)} item · ✅ trúng {_nw} · ❌ trượt {_nl} · ⏳ chờ PO {len(_ocs) - _nw - _nl}")
                      for _c in _pick.columns:
                          if _c != "Chọn": _pick[_c] = _pick[_c].apply(lambda v: (f"{int(v):,}" if float(v).is_integer() else f"{v:,.2f}")
                                                                         if isinstance(v, (int, float)) and not isinstance(v, bool) else safe_str(v))
                      _pick_ed = st.data_editor(_pick, hide_index=True, width="stretch", key=f"qh_pick_{sel_quote_hist}",
                                                height=min(680, max(300, 80 + 68 * len(_pick))),
                                                disabled=[c for c in _pick.columns if c not in ("Chọn", "Q'ty", "Buying price(VND)", "AP price(VND)", "Unit price(VND)")],
                                                column_config={"Chọn": st.column_config.CheckboxColumn("☐ Chọn", help="Item trúng PO (hoặc để đánh dấu trượt)"),
                                                               "Trạng thái": st.column_config.TextColumn("Trạng thái", width="medium"),
                                                               "Q'ty": st.column_config.TextColumn("Q'ty PO", help="Sửa nếu SL trên PO khác báo giá")})
                      st.caption("Sửa số lượng, Giá vốn, AP, Giá bán trực tiếp; bấm Áp dụng bên dưới rồi LƯU ở bảng tính để tạo bản sửa đổi. Thành tiền và lợi nhuận được tính lại.")
                      _preview_apply = st.button("✏️ Áp dụng sửa preview vào bảng tính", key="qh_apply_preview")
                      if _preview_apply:
                          df_full = df_full.copy()
                          for _field in ("Q'ty", "Buying price(VND)", "AP price(VND)", "Unit price(VND)"):
                              if _field in _pick_ed:
                                  for _idx in range(len(df_full)):
                                      _new = local_parse_money(_pick_ed.iloc[_idx][_field])
                                      if _new != local_parse_money(df_full.iloc[_idx].get(_field)):
                                          df_full.at[df_full.index[_idx], _field] = _new
                                          _formulas = df_full.iloc[_idx].get("__formulas")
                                          if isinstance(_formulas, dict):
                                              df_full.at[df_full.index[_idx], "__formulas"] = {k: v for k, v in _formulas.items() if k != _field}
                          df_full = quote_calculate(df_full, clean_config_for_ui)
                      _sel_lines = [i for i, v in enumerate(_pick_ed["Chọn"].tolist()) if is_true(v)]
                      _pc1, _pc2 = st.columns([1, 2], vertical_alignment="bottom")
                      _po_no_q = _pc1.text_input("Số PO khách (nếu có)", key=f"qh_pono_{sel_quote_hist}")
                      _pb = _history_actions
                      _go_po = _pb.button(f"📤 ĐƠN BÁN: chuyển {len(_sel_lines)} item sang PO khách", key="btn_qh_to_po", type="primary",
                                          disabled=not _sel_lines, help="Đơn bán (PO khách) cho công đoạn sau: giá bán theo báo giá này, "
                                                                        "giá mua gần nhất trong Kho; lưu PO -> item TRÚNG")
                      _go_ncc = _pb.button(f"🏭 ĐƠN MUA: đặt NCC {len(_sel_lines)} item", key="btn_qh_to_ncc", disabled=not _sel_lines,
                                           help="Đơn mua (order cho nhà cung cấp): giá mua gần nhất trong Kho, tách theo từng NCC")
                      with _pb.popover(f"❌ Đánh dấu trượt ({len(_sel_lines)})", disabled=not _sel_lines,
                                       help="Item không trúng PO: ghi lý do để sau này biết vì sao trượt"):
                          _lr = st.selectbox("Lý do", LOST_REASONS, key="qh_lost_reason")
                          _ln = st.text_input("Ghi chú (tùy chọn)", key="qh_lost_note")
                          if st.button("Xác nhận TRƯỢT", key="btn_qh_lost", type="primary"):
                              _have = quote_outcomes_index(fetch_all_rows("crm_quote_outcomes"))
                              for i in _sel_lines:
                                  it = full_data[i] if i < len(full_data) else {}
                                  k = quote_item_key(it.get("Item code"), it.get("Item name"), it.get("Specs"))
                                  rec = {"quote_no": _qb, "quote_rev": safe_str(hist_row["quote_no"]), "customer": safe_str(hist_row["customer"]),
                                         "item_key": k, "item_code": safe_str(it.get("Item code")), "item_name": safe_str(it.get("Item name")),
                                         "status": "lost", "reason": _lr, "note": _ln.strip(), "po_no": "", "qty": 0,
                                         "updated_by": CURRENT_USER["username"], "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
                                  old_o = _have.get((_qc, _qb, k))
                                  if old_o: db_update("crm_quote_outcomes", rec, "id", old_o.get("id"))
                                  else: db_insert("crm_quote_outcomes", [rec])
                              st.toast(f"Đã ghi {len(_sel_lines)} item TRƯỢT ({_lr})", icon="❌"); st.rerun()
                      if can("danger") and any(_ocs[i] for i in _sel_lines) and pw_button("↩️ Bỏ trạng thái", "btn_qh_reset_oc", _pb,
                                                                       help="Đưa item đã chọn về 'Chờ PO' (đánh dấu nhầm)"):
                          ids = [_ocs[i].get("id") for i in _sel_lines if _ocs[i] and _ocs[i].get("id") is not None]
                          if ids: supabase.table("crm_quote_outcomes").delete().in_("id", ids).execute()
                          st.rerun()
                      if _go_po or _go_ncc:
                          _lines = []
                          for i in _sel_lines:
                              it = full_data[i] if i < len(full_data) else {}
                              _lines.append({"code": safe_str(it.get("Item code")), "name": safe_str(it.get("Item name")), "specs": safe_str(it.get("Specs")),
                                             "qty": local_parse_money(_pick_ed.iloc[i]["Q'ty"]) or local_parse_money(it.get("Q'ty")) or 1.0,
                                             "unit_price": local_parse_money(it.get("Unit price(VND)")),
                                             "codes": ({"code2": safe_str(it.get("Item code 2"))} if safe_str(it.get("Item code 2")) else {}),
                                             "leadtime": safe_str(it.get("Leadtime")), "customer": safe_str(hist_row["customer"]),
                                             "po_no": _po_no_q.strip(), "ocr": False})
                          st.session_state["_po_from_quote"] = {"customer": safe_str(hist_row["customer"]), "quote_no": safe_str(hist_row["quote_no"]),
                                                                "po_no": _po_no_q.strip(), "lines": _lines, "open_parts": bool(_go_ncc)}
                          st.session_state["_pending_nav"] = "Quản lý PO"
                          st.rerun()
                      _auto = st.session_state.get("_qh_autoload") == sel_quote_hist
                      if _reload_history or _auto or _preview_apply:
                          st.session_state.pop("_qh_autoload", None)
                          df_load = df_full.drop(columns=[c for c in ["Profit_Pct_Raw"] if c in df_full.columns])
                          if "Select" not in df_load.columns: df_load.insert(0, "Select", False)
                          df_load["Select"] = False
                          if not st.session_state.quote_df.empty: st.session_state.pop(quote_draft_slot(quote_mode), None)   # bảng đang làm dở giữ ở 📝 Nháp
                          st.session_state.quote_df = df_load.reset_index(drop=True)
                          quote_restore_costs(config_loaded)
                          # Số BG + khách + pháp nhân + bảo hành của bản cũ -> lưu lại = bản sửa đổi của CHÍNH báo giá này (không thành báo giá mới)
                          _hc = safe_str(hist_row["customer"])
                          st.session_state["_pending_q_no"] = safe_str(hist_row["quote_no"])
                          st.session_state["_pending_q_cust"] = _hc; st.session_state["_q_cfg_cust"] = _hc   # giữ cấu hình phí của bản này
                          st.session_state["_pending_q_entity"] = config_loaded.get("entity") if config_loaded.get("entity") in ENTITIES else ""
                          st.session_state["_pending_q_warranty"] = config_loaded.get("warranty") or WARRANTY_DEFAULT
                          if config_loaded.get("code_labels"): st.session_state["quote_code_labels"] = config_loaded["code_labels"]
                          st.session_state.show_review = True
                          st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
                          st.toast(f"✅ Đã mở {hist_row['quote_no']} để sửa – đổi giá rồi bấm 💾 LƯU (tự thành bản -R mới)", icon="📝")
                          st.rerun()
                  else:
                      # Báo giá rất cũ không có full_data: hiển thị các dòng log trong DB
                      cols_log = [c for c in ["item_code", "item_name", "specs", "qty", "unit_price", "total_price_vnd", "profit_vnd"] if c in hist_rows.columns]
                      st.dataframe(hist_rows[cols_log], width="stretch", hide_index=True)
                      q_no, cust = safe_str(hist_row['quote_no']), safe_str(hist_row['customer'])
                      fid, fname, pid = search_file_in_drive_by_name(f"HIST_{q_no}_{cust}")
                      if fid and st.button(f"📥 Tải file chi tiết trên Drive: {fname}"):
                          fh = download_from_drive(fid)
                          if fh:
                              if fname.lower().endswith('.csv'): st.dataframe(pd.read_csv(fh), width="stretch")
                              else: st.dataframe(pd.read_excel(fh), width="stretch")
          else: st.caption("Chưa có lịch sử.")


    # 3. INPUTS CHÍNH
    if st.session_state.get("_pending_q_no"): st.session_state["q_no"] = st.session_state.pop("_pending_q_no")
    if st.session_state.get("_pending_q_cust"): st.session_state["q_cust"] = st.session_state.pop("_pending_q_cust")
    for _k in ("q_entity", "q_warranty"):        # nạp báo giá cũ / bản nháp -> pháp nhân + bảo hành của bản đó
        if f"_pending_{_k}" in st.session_state: st.session_state[_k] = st.session_state.pop(f"_pending_{_k}")
    if st.session_state.get("q_warranty") not in WARRANTY_OPTS: st.session_state["q_warranty"] = WARRANTY_DEFAULT
    c0, c1, c_id, c2, c_w = st.columns([.8, 2, .9, 2, .8], vertical_alignment="bottom")
    # Pháp nhân: chọn NGAY TỪ ĐẦU (user 24/10) – quyết định form báo giá + tiền tố số BG; khách nào cũng báo được bằng PN nào
    # Pháp nhân KHÔNG bắt buộc khi làm báo giá (user 26/10): chọn khách là đủ để khớp mã / SKU / NCC; pháp nhân chỉ quyết định form + tiền tố số BG khi xuất
    entity = c0.selectbox("Pháp nhân", [""] + ENTITIES, key="q_entity", help="Không bắt buộc khi làm báo giá. Chọn khi xuất: form báo giá + số BG theo pháp nhân này")
    cust_db = load_data("crm_customers")
    cust_opts = [""] + (cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else [])
    cust_name = c1.selectbox("Chọn Khách Hàng", cust_opts, key="q_cust")
    customer_code = safe_str(customer_info(cust_name).get("cust_code")) if cust_name else ""
    st.session_state["q_customer_code"] = customer_code
    c_id.text_input("Mã khách hàng", value=customer_code, disabled=True,
                  help="Mã định danh trong Master data, tự cập nhật khi chọn khách hàng.")
    if cust_name and not customer_code: c_id.caption("Chưa có mã trong Master data.")
    if not st.session_state.quote_df.empty:
        st.session_state.quote_df["Mã khách hàng"] = customer_code
    quote_no = c2.text_input("Số Báo Giá", key="q_no", help="Có pháp nhân: gõ TÊN báo giá (vd VACUUM PAD) -> app tự thành <PN>-<tên>-<yyyymmdd>; "
                             "lưu lại báo giá đã có -> bản sửa đổi -R1, -R2…")
    if entity and quote_no.strip() and entity_quote_no(entity, quote_no) != quote_no.strip():
        st.session_state["_pending_q_no"] = entity_quote_no(entity, quote_no); st.rerun()
    warranty = c_w.selectbox("🛡 Bảo hành", WARRANTY_OPTS, key="q_warranty", help="In trên báo giá gửi khách; lưu cùng lịch sử báo giá")

    def suggest_quote_no():
        if entity: return entity_quote_no(entity, "BG")
        prefix = f"BG{datetime.now().strftime('%y%m%d')}-"
        used = [safe_str(r.get("quote_no")) for t in ("crm_quotations_log", "crm_quote_drafts") for r in fetch_all_rows(t)]   # cả số đang làm dở của người khác
        nums = [int(q[len(prefix):]) for q in used if q.startswith(prefix) and q[len(prefix):].isdigit()]
        return f"{prefix}{(max(nums) + 1) if nums else 1:02d}"

    _qa_box = _quote_input_slot.expander("⋯ Chức năng nhập báo giá", expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
    _qa = _qa_box.container(horizontal=True, vertical_alignment="center", gap="small")
    if _qa.button("🔢 Số tự động", help="Tạo số báo giá BGyymmdd-NN chưa dùng"):
        st.session_state["_pending_q_no"] = suggest_quote_no(); st.rerun()
    with _qa.popover("＋ KH mới", help="Thêm khách chưa có trong danh sách"):
        nk_short = st.text_input("Tên viết tắt *", key="nk_short")
        nk_name = st.text_input("Tên công ty", key="nk_name")
        nk_term = st.text_input("Payment term (ngày)", value="30", key="nk_term")
        if st.button("💾 Lưu khách hàng", key="btn_nk_save"):
            short = nk_short.strip()
            if not short: st.error("Nhập tên viết tắt!")
            elif short.upper() in [c.strip().upper() for c in cust_opts if c]: st.error(f"Khách '{short}' đã có!")
            else:
                db_insert("crm_customers", [{"short_name": short, "eng_name": nk_name.strip(), "vn_name": nk_name.strip(), "payment_term": nk_term.strip()}])
                st.session_state["_pending_q_cust"] = short
                st.rerun()
    if _qa.button("↺ Làm mới", help="Xóa bảng đang làm để bắt đầu báo giá mới"):
        st.session_state["_q_reset_source"] = st.session_state.get("q_input_source", "✍️ Nhập tay")
        st.session_state["rfq_upload_ver"] = st.session_state.get("rfq_upload_ver",0)+1
        delete_draft()
        st.session_state.quote_df = pd.DataFrame(); st.session_state.pop("_quote_project", None)
        st.session_state.show_review = False
        st.session_state.pop(f"_manual_input_{quote_mode}", None)
        mv_key = f"q_man_ver_{quote_mode}"
        st.session_state[mv_key] = st.session_state.get(mv_key, 0) + 1
        st.rerun()

    def link_quote_df(df, kho=None):
        """Điền mã nội bộ của khách / SKU / NCC cho các dòng (từ Kho + mã đã học) – xem link_cust_info."""
        if df is None or df.empty or not cust_name: return df, 0
        recs = df.to_dict("records")
        n = link_cust_info(recs, cust_name, kho if kho is not None else load_data("crm_purchases").to_dict("records"),
                           fetch_all_rows("crm_item_aliases"), cust_db.to_dict("records") if not cust_db.empty else [])
        return (pd.DataFrame(recs) if n else df), n

    # Chọn khách -> tự nạp cấu hình phí lần báo giá gần nhất của khách đó (mỗi khách 1 cấu hình riêng)
    if cust_name and st.session_state.get("_q_cfg_cust") != cust_name:
        st.session_state["_q_cfg_cust"] = cust_name
        st.session_state.quote_df, _n_link = link_quote_df(st.session_state.quote_df)    # đã có dòng rồi mới chọn khách -> tự link luôn
        if _n_link:
            st.session_state["_q_match_msg"] = f"🔗 Đã tự điền mã nội bộ / SKU / NCC của {cust_name} cho {_n_link} dòng."
            st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
        logs = [r for r in fetch_all_rows("crm_quotations_log") if safe_str(r.get("customer")).lower() == cust_name.lower() and r.get("config_data")]
        logs.sort(key=lambda r: (safe_str(r.get("date")), safe_str(r.get("history_id"))), reverse=True)
        for r in logs:
            try: cfgp = json.loads(r["config_data"]).get("params", {})
            except Exception: cfgp = {}
            if cfgp:
                v2 = json.loads(r["config_data"]).get("vat_mode") == "buy"   # cấu hình cũ: VAT tính trên giá bán -> không dùng lại
                for k in ["end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit"]:
                    if k == "vat" and not v2: continue
                    v = str(cfgp.get(k, "" if k == "rate" else f"{CIT_DEFAULT:g}" if k == "cit" else 0))
                    if k == "rate" and v in ("0", "0.0"): v = ""
                    if k == "vat": v = vat_opt(v)
                    st.session_state[f"pct_{k}"] = v; st.session_state[f"input_{k}"] = v
                st.session_state["_q_cfg_msg"] = f"📊 Đã nạp cấu hình phí của lần báo giá gần nhất cho {cust_name} ({safe_str(r.get('quote_no'))})."
                break
        if not any(json.loads(x["config_data"]).get("vat_mode") == "buy" for x in logs[:1] if x.get("config_data")):
            # Chưa có cấu hình VAT kiểu mới: khách chế xuất -> mặc định 10% (VAT đầu vào không lấy lại được = chi phí); khách thường -> 0%
            v = "10" if is_epe_customer(cust_name) else "0"
            st.session_state["pct_vat"] = v; st.session_state["input_vat"] = v
    if st.session_state.get("_q_cfg_msg"): st.toast(st.session_state.pop("_q_cfg_msg"), icon="📊")

    apply_all_costs = False
    # Cấu hình chi phí + Công thức giá: 2 nút XỔ XUỐNG gọn 1 hàng bên phải (user 26/10, kiểu menu ☰) – tóm tắt phí hiện bên trái
    _cfg_bar = st.expander("⚙️ Cấu hình chi phí · End user, Buyer, thuế, vận chuyển & công thức", expanded=True)
    with _cfg_bar:
        cols = st.columns(3) * 3
        keys = ["end", "buy", "pay", "mgmt", "tax", "vat", "trans"]
        labels = {"end": "END USER (%)", "buy": "BUYER (%)", "tax": "THUẾ NK (%)", "vat": "VAT tính chi phí (%)",
                  "pay": "PAYBACK (%)", "mgmt": "QUẢN LÝ (%)", "trans": "VẬN CHUYỂN (VND/dòng)"}
        params = {}
        for i, k in enumerate(keys):
            default_val = st.session_state.get(f"pct_{k}", "0")
            if k == "vat":
                # Chỉ để TỰ TÍNH giá & lợi nhuận (VAT đầu vào không lấy lại được = chi phí). Báo giá gửi khách luôn CHƯA gồm VAT.
                if st.session_state.get("input_vat") not in VAT_OPTS: st.session_state["input_vat"] = vat_opt(default_val)
                val = cols[i].selectbox(labels[k], VAT_OPTS, key="input_vat",
                                        help="Mặc định cho dòng mới. Từng dòng chọn lại 0/8/10% ở cột 'VAT %' trong bảng. Khách chế xuất thường 8% hoặc 10%; khách thường 0%.")
            else:
                st.session_state.setdefault(f"input_{k}", str(default_val))
                val = cols[i].text_input(labels[k], key=f"input_{k}")
            st.session_state[f"pct_{k}"] = val
            params[k] = local_parse_money(val)
        r1, r2 = cols[7], cols[8]
        st.session_state.setdefault("input_rate", str(st.session_state.get("pct_rate", "")))
        rate_in = r1.text_input("TỶ GIÁ RMB (trống = theo kho)", key="input_rate")
        st.session_state["pct_rate"] = rate_in
        params["rate"] = local_parse_money(rate_in)
        ROUND_OPTS = {"Không làm tròn": 0, "Làm tròn lên 100": 100, "Làm tròn lên 1.000": 1000, "Làm tròn lên 10.000": 10000}
        round_step = ROUND_OPTS[r2.selectbox("Làm tròn GIÁ BÁN", list(ROUND_OPTS), key="q_round")]
        r3, r4 = st.columns([1, 2])
        st.session_state.setdefault("input_cit", str(st.session_state.get("pct_cit", "") or f"{CIT_DEFAULT:g}"))
        cit_in = r3.text_input("THUẾ TNDN (%)", key="input_cit",
                               help="Chỉ để ước tính LÃI SAU THUẾ – không ảnh hưởng giá bán")
        st.session_state["pct_cit"] = cit_in
        params["cit"] = local_parse_money(cit_in)
        st.session_state.setdefault("q_nondeduct", list(NONDEDUCT_DEFAULT))
        nondeduct = r4.multiselect("Chi KHÔNG hóa đơn (không trừ thuế)", list(NONDEDUCT_OPTS), key="q_nondeduct",
                                   help="Các khoản này không được trừ khi tính thuế TNDN -> thuế tính trên cả phần đó")
        qdf_ = st.session_state.quote_df
        # Loại hàng (Machine / Spare part / Service...): mặc định cho dòng chưa chọn + nút áp cho tất cả; sửa từng dòng ở cột 'Loại hàng'
        lc1, lc2 = st.columns([1, 1], vertical_alignment="bottom")
        cat_default = lc1.selectbox("LOẠI HÀNG mặc định", PRODUCT_CATS, index=PRODUCT_CATS.index("Service" if is_service else "Spare part"),
                                    key=f"q_cat_default_{quote_mode}", help="Dùng cho dòng chưa chọn loại. Mặt hàng đã báo trước đây tự lấy loại cũ.")
        if not qdf_.empty and lc2.button(f"↻ Áp loại '{cat_default}' cho tất cả dòng", key="btn_cat_all"):
            qdf_[CAT_COL] = cat_default
            st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
            st.toast(f"Đã đặt loại hàng '{cat_default}' cho {len(qdf_)} dòng", icon="✅")
        apply_all_costs = st.button("Apply cấu hình chi phí", key="q_apply_costs", type="primary",
                                    help="Tính lại tiền cho tất cả dòng trong bảng đang làm.")
        candidate_params = dict(params, round_step=round_step)
        profile_key = f"_quote_cost_profile_{quote_mode}"
        profile = st.session_state.get(profile_key)
        restore_costs = st.session_state.pop("_q_restore_costs", False)
        customer_changed = st.session_state.get("_q_cost_customer") != cust_name
        if apply_all_costs or profile is None or restore_costs or customer_changed:
            profile = {"params": candidate_params, "nondeduct": list(nondeduct)}
            st.session_state[profile_key] = profile
            st.session_state["_q_cost_customer"] = cust_name
        if apply_all_costs and not qdf_.empty:
            for k, col in {**LINE_PARAM_COLS, "tax": TAX_PCT_COL, "vat": "VAT %"}.items():
                qdf_[col] = float(candidate_params[k])
            if "Buying price(RMB)" in qdf_:
                for idx, record in qdf_.iterrows():
                    if candidate_params.get("rate", 0) > 0:
                        if not safe_str(record.get("__rate_before_global")):
                            qdf_.at[idx, "__rate_before_global"] = to_float(record.get("Exchange rate"))
                        qdf_.at[idx, "Exchange rate"] = candidate_params["rate"]
                    elif safe_str(record.get("__rate_before_global")):
                        qdf_.at[idx, "Exchange rate"] = to_float(record.get("__rate_before_global"))
            st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1
        params = dict(profile["params"])
        nondeduct = list(profile["nondeduct"])
        round_step = params.get("round_step", 0)
        st.session_state["_q_costs_active"] = params
        if candidate_params != params:
            st.caption("Có thay đổi chưa áp dụng — bấm Apply để tính lại.")

    import math
    def round_price(v):
        """Làm tròn LÊN (không bao giờ làm giảm lợi nhuận)."""
        return math.ceil(v / round_step - 1e-9) * round_step if round_step and v > 0 else v

    def bump_editor():
        """Đổi key bảng sửa -> bỏ các ô sửa tay cũ, tránh đè lên kết quả công thức (lỗi 'ấn Apply không tác dụng')."""
        st.session_state.editor_ver = st.session_state.get("editor_ver", 0) + 1

    # 4. NHẬP DỮ LIỆU: (a) Upload RFQ  (b) Thêm thủ công
    if st.session_state.get("_q_match_msg"): st.success(st.session_state.pop("_q_match_msg"))
    if "_q_reset_source" in st.session_state:
        st.session_state["q_input_source"] = st.session_state.pop("_q_reset_source")
    q_input_source = st.radio("Nguồn dữ liệu", ["✍️ Nhập tay", "📥 Import Excel/CSV"], horizontal=True,
                              key="q_input_source", label_visibility="collapsed")
    manual_source = q_input_source == "✍️ Nhập tay"
    workspace = (quote_mode, q_input_source)
    previous_workspace = st.session_state.get("_q_entry_context")
    loaded_workspace = st.session_state.pop("_q_loaded_workspace", False)
    if previous_workspace and previous_workspace != workspace and previous_workspace[0] == quote_mode and not loaded_workspace:
        st.session_state[f"_q_workspace_{previous_workspace[0]}_{previous_workspace[1]}"] = st.session_state.quote_df.copy()
        st.session_state.quote_df = st.session_state.get(f"_q_workspace_{quote_mode}_{q_input_source}", pd.DataFrame()).copy()
        for k, col in {**LINE_PARAM_COLS, "tax": TAX_PCT_COL, "vat": "VAT %"}.items():
            if not st.session_state.quote_df.empty: st.session_state.quote_df[col] = float(params[k])
        st.session_state["_q_entry_context"] = workspace
        st.session_state[f"_q_entry_source_{quote_mode}"] = q_input_source
        bump_editor(); st.rerun()
    st.session_state["_q_entry_context"] = workspace
    st.session_state[f"_q_entry_source_{quote_mode}"] = q_input_source
    if not manual_source:
        cf1, cf2 = st.columns([1, 2])
        rfq = cf1.file_uploader("Upload RFQ (Excel / CSV / PDF / Ảnh)", type=["xlsx", "xls", "csv", "pdf", "png", "jpg", "jpeg","webp","bmp","tif","tiff"], key=f"rfq_file_{st.session_state.get('rfq_upload_ver',0)}")
        cf2.caption("Tự tìm dòng tiêu đề (file có logo/tiêu đề phía trên vẫn đọc được). Cột: Item code / Part No / Mã hàng, "
                    "Item name / Description / Tên hàng, Specs / Quy cách, Q'ty / Quantity / Số lượng.")
        rfq_append = cf2.checkbox("➕ Thêm vào bảng đang làm (không xóa các dòng hiện có)", key="rfq_append")
        if rfq and cf2.button("🔍 Matching (3 Biến Tuyệt Đối)"):
            db_recs = load_data("crm_purchases").to_dict('records')
            index = build_master_index(db_recs)
            df_rfq, msg = quote_read_file(rfq)
            if df_rfq.empty:
                st.warning(msg or "⚠️ Không đọc được dòng hàng nào trong file RFQ.")
            else:
                # Chỉ upload form + chọn pháp nhân (user 25/10): chưa chọn khách -> lấy khách theo nhãn trên form ('Customer:', 'Company Name'…);
                # chưa có số BG -> <PN>-<tên file>-<yyyymmdd>
                _auto = rfq_auto_header(rfq, cust_db.to_dict("records") if not cust_db.empty else [], cust_name, quote_no, entity)
                if _auto.get("customer"): cust_name = _auto["customer"]; st.session_state["_pending_q_cust"] = cust_name
                if _auto.get("quote_no"): st.session_state["_pending_q_no"] = _auto["quote_no"]
                cur = st.session_state.quote_df if rfq_append else pd.DataFrame()
                res = []
                labels_seen = []
                for r in df_rfq.to_dict("records"):
                    codes = r.get("codes") or {}
                    for lbl in codes:
                        if lbl not in labels_seen: labels_seen.append(lbl)
                    vals = list(codes.values())
                    code1 = r["code"] or (vals[0] if vals else "")
                    code2 = next((v for v in vals if norm_key(v) != norm_key(code1)), "")
                    match, warning, sku = find_in_master(index, code1, r["name"], r["specs"], codes, cust_name)
                    if match is None: warning = note_similar(index, code1, r["name"], r["specs"], warning)
                    item = index["items"].get(sku, {})
                    if match is not None: warning = note_buy_options(index, code1, r["name"] or safe_str(item.get("item_name")), r["specs"] or safe_str(item.get("specs")), codes, cust_name, warning)
                    new_row = make_quote_row(len(cur) + len(res) + 1, code1, r["name"] or safe_str(item.get("item_name")),
                                              r["specs"] or safe_str(item.get("specs")), r["qty"] or 1.0, match, warning,
                                              sku=sku, code2=code2, vat=line_vat_default(item))
                    extra = r.get("__quote_inputs") if isinstance(r.get("__quote_inputs"), dict) else {}
                    new_row.update(extra)
                    if not extra and to_float(r.get("unit_price")) > 0: new_row["Unit price(VND)"] = to_float(r["unit_price"])
                    if to_float(extra.get("Buying price(VND)")) > 0 and not to_float(extra.get("Buying price(RMB)")) > 0:
                        new_row["Buying price(RMB)"] = 0.0; new_row["__manual_buy"] = True
                    res.append(new_row)
                if labels_seen: st.session_state["quote_code_labels"] = labels_seen[:2]
                if not db_recs: st.session_state["quote_msg"] = "⚠️ Kho hàng (Master data) đang trống – chưa có giá mua để khớp."
                new_df, n_link = link_quote_df(pd.DataFrame(res), db_recs)
                new_df = recalculate_quote_logic(new_df, params)
                # Giá đã báo cho khách này (lịch sử + giá cũ nhập) -> tự điền vào dòng chưa có giá bán (user 25/10)
                n_old = 0
                if cust_name and not new_df.empty:
                    _px = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name, safe_str(_auto.get("quote_no") or quote_no).strip())
                    for i, r in enumerate(new_df.to_dict("records")):
                        h = find_old_price(_px, r)[1]
                        if not h or local_parse_money(r.get("Unit price(VND)")) > 0: continue
                        if local_parse_money(r.get("Buying price(VND)")) > 0 or local_parse_money(r.get("Buying price(RMB)")) > 0: continue   # có giá vốn kho -> hỏi ở thẻ 'đã từng báo' (tránh giá cũ < vốn)
                        p, ap = h[0]["price"], h[0]["ap"]
                        new_df.at[i, "Unit price(VND)"] = p
                        new_df.at[i, "AP price(VND)"] = ap if 0 < ap <= p else p
                        w = safe_str(r.get("Cảnh báo"))
                        new_df.at[i, "Cảnh báo"] = (w + " | " if w else "") + f"📜 Giá cũ {fmt_dmy(h[0]['date'])} ({h[0]['quote_no']})"
                        n_old += 1
                    if n_old: new_df = recalculate_quote_logic(new_df, params)
                st.session_state.quote_df = pd.concat([cur, new_df], ignore_index=True) if not cur.empty else new_df
                n_miss = sum(1 for x in res if "Không tìm thấy" in x["Cảnh báo"])
                st.session_state["_q_match_msg"] = f"✅ Đọc {len(res)} dòng RFQ – khớp kho {len(res) - n_miss}/{len(res)}" + (f" ({n_miss} dòng chưa có giá mua)" if n_miss else "") + \
                    (f" · tự điền giá đã báo cho {n_old} dòng" if n_old else "") + (f" · khách {cust_name} (theo form)" if _auto.get("customer") else "") + \
                    (f" · 🔗 mã nội bộ KH / SKU / NCC: {n_link} dòng" if n_link else "")
                bump_editor()
                st.rerun()

    # Manual and imported lines use the same canonical working table below.
    def match_working_quote():
        current = st.session_state.quote_df
        if current.empty:
            st.warning("Nhập ít nhất một hạng mục trong bảng.")
            return
        index = build_master_index(load_data("crm_purchases").to_dict("records"))
        matched_rows, hits = [], 0
        for r in current.to_dict("records"):
            code, name, specs = (safe_str(r.get(c)) for c in ["Item code", "Item name", "Specs"])
            match, warning, sku = find_in_master(index, code, name, specs, None, cust_name)
            if match:
                hits += 1
                r["SKU"] = sku or r.get("SKU", "")
                for src, dst in [("item_name", "Item name"), ("specs", "Specs"), ("supplier_name", "Supplier")]:
                    if not safe_str(r.get(dst)): r[dst] = safe_str(match.get(src))
                # Matching identifies the item; applying stock prices requires explicit consent below.
                warning = note_buy_options(index, code, r.get("Item name"), r.get("Specs"), None, cust_name, warning)
                r["__stock_ref"] = quote_stock_reference(r, match)
            elif parse_number(r.get("Buying price(VND)"), 0) > 0 or parse_number(r.get("Buying price(RMB)"), 0) > 0:
                warning = "✍️ Giá mua nhập tay"
            else: warning = note_similar(index, code, name, specs, warning)
            r["Cảnh báo"] = warning
            r["Mã khách hàng"] = customer_code
            matched_rows.append(r)
        linked, _ = link_quote_df(pd.DataFrame(matched_rows))
        st.session_state.quote_df = recalculate_quote_logic(linked, params)
        bump_editor()
        st.session_state["_q_match_msg"] = f"Đã cập nhật tại bảng này: {len(matched_rows)} dòng, khớp kho {hits}/{len(matched_rows)}."
        st.rerun()

    # Từ trang Dự án › Hạng mục nháp › 📤 Tạo báo giá: khớp kho như thêm thủ công; chưa có trong kho -> giá vốn ước tính của dự án
    _pq = st.session_state.pop("_prj_to_quote", None)
    if _pq and _pq.get("lines"):
        idx_m = build_master_index(load_data("crm_purchases").to_dict('records'))
        cur, new_rows = st.session_state.quote_df, []
        for ln in _pq["lines"]:
            match, warning, sku = find_in_master(idx_m, ln["code"], ln["name"], ln["specs"], None, cust_name)
            if not match: warning = "" if ln["cost"] > 0 else note_similar(idx_m, ln["code"], ln["name"], ln["specs"], warning)
            else: warning = note_buy_options(idx_m, ln["code"], ln["name"], ln["specs"], None, cust_name, warning)
            item = idx_m["items"].get(sku, {})
            new_rows.append(make_quote_row(len(cur) + len(new_rows) + 1, ln["code"], ln["name"], ln["specs"], ln["qty"], match, warning,
                                           0.0 if match else ln["cost"], sku=sku, vat=line_vat_default(item)))
        _new_p = link_quote_df(pd.DataFrame(new_rows))[0]
        st.session_state.quote_df = pd.concat([cur, _new_p], ignore_index=True) if not cur.empty else _new_p
        st.session_state["_quote_project"] = {"project": _pq["project"], "items": [ln["id"] for ln in _pq["lines"] if ln.get("id") is not None]}
        bump_editor()
        st.success(f"📤 Đã đưa {len(new_rows)} hạng mục từ dự án {_pq['project']} vào báo giá. Lưu báo giá xong, dự án tự gắn số báo giá.")   # không rerun: bảng bên dưới vẽ luôn dữ liệu mới
    if st.session_state.get("_quote_project"):
        st.caption(f"🔗 Báo giá này thuộc dự án **{st.session_state['_quote_project']['project']}** – lưu xong sẽ tự gắn số báo giá vào dự án.")
    # --- KHỐI FORMULA BUTTONS ---
    FORMULA_HELP = ("Dùng BUY (giá mua VND), RMB (giá mua RMB), AP (giá AP); phép tính + − x * : / %, dấu phẩy thập phân. "
                    "VD: buy*1,1 · ap x 1.2 · RMB*3650*1.3 · (buy+50000)/0.9")
    # Nằm trong nút xổ xuống '🧮 Công thức giá' cạnh Cấu hình chi phí (user 26/10: gọn sang 1 bên); mỗi ô nhập + nút cùng 1 hàng
    _pop_f = _cfg_bar.popover("🧮 Công thức giá", help="Công thức AP / giá bán, tính giá theo % lãi mục tiêu – áp cho tất cả dòng")
    c_form1, c_form2, c_form3 = _pop_f.container(), _pop_f.container(), _pop_f.container()
    with c_form1:
        _fi, _fb = st.columns([2.3, 1.5], vertical_alignment="bottom")
        ap_f = _fi.text_input("Công thức AP", key="f_ap", placeholder="vd BUY*1.1", help=FORMULA_HELP)
        if _fb.button("Apply AP", width="stretch"):
            if "__formulas" not in st.session_state.quote_df: st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            elif not ap_f.strip(): st.warning("Chưa nhập công thức AP.")
            else:
                for idx, row in st.session_state.quote_df.iterrows():
                    buy = local_parse_money(row.get("Buying price(VND)", 0))
                    ap = local_parse_money(row.get("AP price(VND)", 0))
                    formula = ap_f if ap_f.startswith("=") else "=" + ap_f
                    new_ap = eval_cell_formula(formula, quote_formula_values(row, params))
                    if new_ap is None:
                        st.toast("Công thức AP không hợp lệ — giữ giá cũ.", icon="⚠️")
                        continue
                    st.session_state.quote_df.at[idx, "AP price(VND)"] = new_ap
                    forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
                    formula = ap_f if ap_f.startswith("=") else "=" + ap_f
                    if "AP" not in quote_formula_deps(formula): forms["AP price(VND)"] = formula
                    else: forms.pop("AP price(VND)", None)
                    st.session_state.quote_df.at[idx, "__formulas"] = forms
                bump_editor()
                st.toast("✅ Đã áp dụng công thức AP!", icon="✨")
                st.rerun()

    with c_form2:
        _fi, _fb = st.columns([2.3, 1.5], vertical_alignment="bottom")
        unit_f = _fi.text_input("Công thức giá bán (Unit)", key="f_unit", placeholder="vd AP*1.2", help=FORMULA_HELP)
        if _fb.button("Apply Unit", width="stretch"):
            if "__formulas" not in st.session_state.quote_df: st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            elif not unit_f.strip(): st.warning("Chưa nhập công thức Unit.")
            else:
                for idx, row in st.session_state.quote_df.iterrows():
                    buy = local_parse_money(row.get("Buying price(VND)", 0))
                    ap = local_parse_money(row.get("AP price(VND)", 0))
                    formula = unit_f if unit_f.startswith("=") else "=" + unit_f
                    new_unit = eval_cell_formula(formula, quote_formula_values(row, params))
                    if new_unit is None:
                        st.toast("Công thức giá bán không hợp lệ — giữ giá cũ.", icon="⚠️")
                        continue
                    st.session_state.quote_df.at[idx, "Unit price(VND)"] = round_price(new_unit)
                    if "__explicit_unit_formula" not in st.session_state.quote_df: st.session_state.quote_df["__explicit_unit_formula"] = False
                    st.session_state.quote_df.at[idx, "__explicit_unit_formula"] = True
                    forms = dict(row.get("__formulas")) if isinstance(row.get("__formulas"), dict) else {}
                    formula = unit_f if unit_f.startswith("=") else "=" + unit_f
                    if "UNIT" not in quote_formula_deps(formula): forms["Unit price(VND)"] = formula
                    else: forms.pop("Unit price(VND)", None)
                    st.session_state.quote_df.at[idx, "__formulas"] = forms
                bump_editor()
                st.toast("✅ Đã áp dụng công thức Unit Price!", icon="✨")
                st.rerun()

    with c_form3:
        # % lợi nhuận mong muốn (workflow): tự tính giá để Profit(%) = mục tiêu
        _fi, _fb = st.columns([1.5, 2.3], vertical_alignment="bottom")
        target_pct = _fi.number_input("🎯 % lãi mục tiêu", min_value=0.0, max_value=90.0, value=15.0, step=1.0, key="target_pct",
                                      help="Tự tính giá để lãi trước thuế (đã gồm Payback) = % này. Dòng đã có giá bán: giữ giá bán, tính AP.")
        if _fb.button("🎯 Tính giá theo % LN", width="stretch"):
            if st.session_state.quote_df.empty: st.warning("Chưa có dòng nào trong bảng báo giá.")
            else:
                if "__formulas" in st.session_state.quote_df:
                    st.session_state.quote_df["__formulas"] = [{} for _ in range(len(st.session_state.quote_df))]
                t = target_pct / 100.0
                pe, pb, pt, pv, pm, pp = (params.get(k, 0) / 100.0 for k in ["end", "buy", "tax", "vat", "mgmt", "pay"])
                trans = float(params.get("trans", 0))
                n_fail = 0
                for idx, row in st.session_state.quote_df.iterrows():
                    lp = {k: line_param(row, k, params) for k in LINE_PARAM_COLS}    # biến số của TỪNG dòng
                    pe, pb, pm, pp = (lp[k] / 100.0 for k in ("end", "buy", "mgmt", "pay")); trans = lp["trans"]
                    qty = local_parse_money(row.get("Q'ty", 0)) or 1.0
                    buy_rmb = local_parse_money(row.get("Buying price(RMB)", 0)); rate = local_parse_money(row.get("Exchange rate", 0))
                    if params.get("rate", 0) > 0 and buy_rmb > 0: rate = params["rate"]
                    buy_unit = round(buy_rmb * rate, 0) if buy_rmb > 0 and rate > 0 else local_parse_money(row.get("Buying price(VND)", 0))
                    lt = row.get(TAX_PCT_COL)
                    buy_tot = buy_unit * qty; tax = buy_tot * (pt if lt is None or safe_str(lt) == "" else local_parse_money(lt) / 100.0)
                    v_cost = buy_tot * local_parse_money(row.get("VAT %", params_vat_default())) / 100.0   # VAT không lấy lại được = chi phí trên giá mua
                    unit_now = local_parse_money(row.get("Unit price(VND)", 0))
                    # Profit = AP_tot*(1-pe) - buy - tax - trans - VATcost - U_tot*(pb+pm) + pp*(U_tot-AP_tot)
                    if unit_now > 0:   # Giữ giá bán, tính AP
                        u_tot = unit_now * qty
                        denom = 1 - pe - pp
                        ap_tot = (t * u_tot + buy_tot + tax + trans + v_cost + u_tot * (pb + pm) - pp * u_tot) / denom if denom > 0 else 0
                        if 0 < ap_tot <= u_tot:
                            st.session_state.quote_df.at[idx, "AP price(VND)"] = round(ap_tot / qty, 0)
                        else: n_fail += 1
                    else:              # Chưa có giá bán: AP = Unit (không GAP)
                        denom = 1 - pe - pb - pm - t
                        if denom > 0 and buy_tot > 0:
                            u = round_price(round((buy_tot + tax + trans + v_cost) / denom / qty, 0))
                            st.session_state.quote_df.at[idx, "AP price(VND)"] = u
                            st.session_state.quote_df.at[idx, "Unit price(VND)"] = u
                        else: n_fail += 1
                bump_editor()
                if n_fail: st.session_state.quote_msg = f"⚠️ {n_fail} dòng không đạt được % mục tiêu (thiếu giá vốn hoặc Unit price quá thấp)."
                st.toast(f"🎯 Đã tính giá theo LN {target_pct:.0f}%", icon="🎯")
                st.rerun()
    if st.session_state.get("quote_msg"): st.warning(st.session_state.pop("quote_msg"))
    # 5. ONE QUOTATION WORKSHEET
    if manual_source or not st.session_state.quote_df.empty:
        if st.session_state.quote_df.empty:
            st.session_state.quote_df = pd.DataFrame(columns=["Select", "__row_id", "Cảnh báo", "SKU", *QUOTE_SHEET_LABELS])
        st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
        # Loại hàng còn trống: lấy loại đã dùng lần trước cho mặt hàng này (cùng khách) > đoán (dịch vụ / mã DV) > loại mặc định
        _qd = st.session_state.quote_df
        _qd["Mã khách hàng"] = customer_code
        if UNIT_COL not in _qd.columns: _qd[UNIT_COL] = "EA"                # báo giá cũ / bản nháp trước khi có cột ĐVT
        _qd[UNIT_COL] = _qd[UNIT_COL].apply(lambda u: safe_str(u).upper() or "EA")
        if CAT_COL not in _qd.columns: _qd[CAT_COL] = ""
        if (_qd[CAT_COL].apply(safe_str) == "").any():
            _cidx = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name) if cust_name else {}
            for i, r in enumerate(_qd.to_dict("records")):
                if safe_str(r.get(CAT_COL)): continue
                learned = next((x["cat"] for x in find_old_price(_cidx, r)[1] if x.get("cat") in PRODUCT_CATS), "")
                _qd.at[i, CAT_COL] = learned or guess_category(r, is_service) or cat_default

        ordered_cols = ["Select", *QUOTE_SHEET_LABELS, "Cảnh báo", "__row_id"]
        import uuid
        if "__row_id" not in _qd.columns: _qd["__row_id"] = [uuid.uuid4().hex for _ in range(len(_qd))]
        for col in QUOTE_SHEET_LABELS:
            if col not in _qd.columns: _qd[col] = None
        if "Leadtime" in st.session_state.quote_df.columns:      # ô trống (bản nháp / BG cũ) -> mặc định 2-4WKS
            st.session_state.quote_df["Leadtime"] = st.session_state.quote_df["Leadtime"].apply(lambda v: safe_str(v) if safe_str(v) not in ("", "None", "nan") else LEADTIME_DEFAULT)
        ordered_cols = [c for c in ordered_cols if c not in LINE_PARAM_COLS.values()]
        display_cols = [c for c in ordered_cols if c in st.session_state.quote_df.columns]
        df_display = st.session_state.quote_df[display_cols].copy()
        if TAX_PCT_COL in df_display.columns: df_display[TAX_PCT_COL] = pd.to_numeric(df_display[TAX_PCT_COL], errors="coerce")   # cột số sửa được
        for c in LINE_PARAM_COLS.values():      # dạng chữ -> gõ được số hoặc công thức (=BUYER*2) như Excel
            if c in df_display.columns: df_display[c] = df_display[c].apply(lambda v: "" if safe_str(v) == "" else f"{to_float(v):,.10g}")

        # Giá đã báo gần nhất cho KHÁCH NÀY cùng mã hàng -> giữ giá nhất quán, tránh báo lệch lần trước
        # (gồm cả giá cũ nhập từ Google Sheet / Excel – Master Data > GIÁ CŨ)
        px_idx = price_history_index(fetch_all_rows("crm_quotations_log"), cust_name, quote_no.strip()) if cust_name else {}
        if px_idx:
            pos = df_display.columns.get_loc("Unit price(VND)") + 1
            def _last(row):
                h = find_old_price(px_idx, row)[1]
                return f"{local_fmt_vnd(h[0]['price'])} ({h[0]['quote_no']} · {fmt_dmy(h[0]['date'])})" + (f" +{len(h) - 1} lần" if len(h) > 1 else "") if h else ""
            df_display.insert(pos, "Giá đã báo", [_last(r) for r in st.session_state.quote_df.to_dict("records")])

        # --- TOTAL ROW ---
        total_row = {"Select": False, "No": "TOTAL", "Cảnh báo": "", "Item code": "", "Item name": "", "Specs": "", "Q'ty": 0}
        sum_cols = ["Q'ty", "Buying price(RMB)", "Total buying price(rmb)", 
                    "Buying price(VND)", "Total buying price(VND)",
                    "AP price(VND)", "AP total price(VND)", 
                    "Unit price(VND)", "Total price(VND)", "GAP",
                    "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", 
                    "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)"]
        for c in sum_cols:
            if c in st.session_state.quote_df.columns:
                val = st.session_state.quote_df[c].apply(local_parse_money).sum()
                if "RMB" in c or "rmb" in c: total_row[c] = local_fmt_rmb(val)
                else: total_row[c] = local_fmt_vnd(val)
        
        t_profit = local_parse_money(total_row.get("Profit(VND)", "0"))
        t_price = local_parse_money(total_row.get("Total price(VND)", "0"))
        total_row["Profit(%)"] = f"{(t_profit / t_price * 100) if t_price > 0 else 0:.1f}%"
        
        # Totals appear once in the summary, never as an editable data row.
        if manual_source:
            empty_rows = max(0, 3 - len(df_display)) if len(df_display) < 3 else 1
            blank = [{**{c: None for c in df_display.columns}, "Select": False, "Q'ty": 1.0,
                      "Mã khách hàng": customer_code} for _ in range(empty_rows)]
            df_display = pd.DataFrame(df_display.to_dict("records") + blank, columns=df_display.columns)

        # Tóm tắt lãi: trước thuế (đã gồm payback) -> thuế TNDN ước tính -> lãi sau thuế
        tax_est = estimate_after_tax(st.session_state.quote_df.to_dict("records"), params.get("cit", CIT_DEFAULT), nondeduct)
        bad_ap = ap_over_rows(st.session_state.quote_df)
        if bad_ap: st.error(f"🔴 Dòng {', '.join(bad_ap)}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.")
        low_margin=quote_low_margin_rows(st.session_state.quote_df,target_pct)
        if low_margin:st.warning(f"⚠️ Dòng {', '.join(low_margin)}: lãi % thấp hơn mục tiêu {target_pct:g}% trong Công thức giá.")

        # Mặt hàng ĐÃ TỪNG BÁO cho khách này (kể cả giá cũ nhập từ Google Sheet) -> hỏi có dùng lại giá cũ không
        decided = st.session_state.setdefault("_oldpx_decided", set())
        offers = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            k_px, h = find_old_price(px_idx, r)
            if not h: continue
            dkey = (cust_name.lower(), k_px, h[0]["price"])
            if dkey in decided or abs(local_parse_money(r.get("Unit price(VND)")) - h[0]["price"]) < 0.5: continue
            offers.append((i, dkey, h, r))
        if offers:
            with st.container(key="card_oldpx"):
                st.markdown(f"📜 **{len(offers)} mặt hàng đã từng báo cho {cust_name}** – dùng lại giá cũ? (bỏ tick dòng nào muốn tính như hàng mới)")
                df_off = pd.DataFrame([{"Dùng giá cũ": True, "No": safe_str(r.get("No")), "Mặt hàng": safe_str(r.get("Item code")) or safe_str(r.get("Item name")),
                                        "Giá cũ": local_fmt_vnd(h[0]["price"]), "Ngày báo": fmt_dmy(h[0]["date"]), "Số BG": h[0]["quote_no"],
                                        "Các lần trước": "; ".join(f"{local_fmt_vnd(x['price'])} ({fmt_dmy(x['date'])})" for x in h[1:4]),
                                        "Giá đang tính": local_fmt_vnd(local_parse_money(r.get("Unit price(VND)")))} for i, _, h, r in offers])
                ed_off = st.data_editor(df_off, hide_index=True, width="stretch", disabled=[c for c in df_off.columns if c != "Dùng giá cũ"],
                                        key=f"oldpx_ed_{st.session_state.get('editor_ver', 0)}")
                b_yes = b_no = st.expander("⋯ Áp dụng giá lịch sử",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
                if b_yes.button("✅ Dùng giá cũ cho dòng đã chọn", key="btn_oldpx_yes", type="primary"):
                    n_used = 0
                    for (i, dkey, h, r), use in zip(offers, ed_off["Dùng giá cũ"].tolist()):
                        decided.add(dkey)
                        if not is_true(use): continue
                        p, ap = h[0]["price"], h[0]["ap"]
                        st.session_state.quote_df.at[i, "Unit price(VND)"] = p
                        st.session_state.quote_df.at[i, "AP price(VND)"] = ap if 0 < ap <= p else p
                        w = safe_str(st.session_state.quote_df.at[i, "Cảnh báo"])
                        st.session_state.quote_df.at[i, "Cảnh báo"] = (w + " | " if w else "") + f"📜 Giá cũ {fmt_dmy(h[0]['date'])}"
                        n_used += 1
                    st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
                    bump_editor(); st.toast(f"Đã dùng giá cũ cho {n_used} dòng", icon="📜"); st.rerun()
                if b_no.button("✖ Bỏ qua – tính như hàng mới", key="btn_oldpx_no"):
                    decided.update(d for _, d, _, _ in offers); st.rerun()

        # Khớp kho theo MÃ CHÍNH (ô mã / trong tên / specs, không tuyệt đối) -> người làm báo giá kiểm tra mã phụ (loại hàng Việt/Anh), ảnh kho,
        # ảnh trên mạng rồi CHỌN 1 ứng viên: OK = lấy giá mua + giá ĐÃ BÁN; không chọn = hàng mới chưa bán bao giờ (user 25-26/10). Mọi pháp nhân.
        pn_map = st.session_state.get("_q_pnconf") or {}
        pn_done = st.session_state.setdefault("_pnconf_decided", set())
        pn_rows = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in pn_map and lk not in pn_done: pn_rows.append((i, lk, r, pn_map[lk]))
        pn_slot = st.empty()
        if pn_rows:
            _logs = fetch_all_rows("crm_quotations_log")
            _px = price_history_index(_logs, cust_name) if cust_name else {}
            def _same_cust(k):
                a, b = norm_key(k.get("customer")), norm_key(cust_name)
                return bool(a and b and (a in b or b in a))
            def _sold(hits):
                """Giá đã bán: lịch sử báo giá của khách này (theo mã/tên của hàng kho), rồi giá PO trong kho (ưu tiên khách này). -> (giá, ngày, nguồn, AP) | None"""
                for k in sorted(hits, key=lambda k: kho_row_date(k) or datetime.min.date(), reverse=True):
                    h = find_old_price(_px, {"SKU": k.get("sku"), "Item code": k.get("item_code") or k.get("hev_code"), "Item name": k.get("item_name"), "Specs": k.get("specs")})[1]
                    if h: return h[0]["price"], h[0]["date"], f"BG {h[0]['quote_no']}", h[0]["ap"]
                sold = [k for k in hits if to_float(k.get("po_unit_price_vnd")) > 0]
                k = max(sold, key=lambda k: (_same_cust(k), kho_row_date(k) or datetime.min.date())) if sold else None
                if k: return to_float(k["po_unit_price_vnd"]), safe_str(k.get("po_date")), " · ".join(v for v in (f"PO {safe_str(k.get('po_no'))}" if safe_str(k.get("po_no")) else "", safe_str(k.get("customer"))) if v), 0.0
                return None
            def _sub(texts, k):
                v = sub_code_check(texts, k)
                if v[0] == "same": return "✅ cùng loại " + ", ".join(sorted(v[1]))
                if v[0] == "diff": return f"⚠️ KHÁC loại: báo giá {', '.join(sorted(v[1]))} ≠ kho {', '.join(sorted(v[2]))}"
                return "❔ chưa rõ loại"
            with pn_slot.container(key="card_pnconf"):
                st.markdown(f"❓ **{len(pn_rows)} mặt hàng khớp kho theo MÃ CHÍNH** (không khớp tuyệt đối). Kiểm tra mã chính, mã phụ (loại hàng), "
                            "ảnh kho / ảnh trên mạng rồi **tick 1 dòng đúng** cho mỗi mặt hàng và bấm OK (lấy giá mua + giá đã bán). "
                            "Không tick dòng nào = **hàng mới** chưa bán bao giờ.")
                lines = []
                for i, lk, r, c in pn_rows:
                    for j, o in enumerate(c["opts"]):
                        k = pick_latest_buy(o["hits"]); sd = _sold(o["hits"]); sub = _sub(c["texts"], k)
                        lines.append((i, lk, o, k, sd, {
                            "Chọn": j == 0 and o["kind"] == "exact" and not sub.startswith("⚠️"),
                            "No": safe_str(r.get("No")), "Hàng báo giá": safe_str(r.get("Item name")) or safe_str(r.get("Specs")),
                            "Hàng trong kho": " · ".join(dict.fromkeys(v for v in (safe_str(k.get("item_name")), safe_str(k.get("specs"))) if v)),
                            "Mã chính": o["pn"] + {"exact": "", "specs": " (cùng quy cách)"}.get(o["kind"], " (gần giống)"), "Mã phụ": sub,
                            "Ảnh kho": drive_img_url(k.get("image_path")) or None,
                            "Ảnh trên mạng": "https://www.google.com/search?tbm=isch&q=" + __import__("urllib.parse").parse.quote(f"{o['pn']} {' '.join(sorted(text_types(*c['texts'])))}".strip()),
                            "Khách đã mua": quote_sales_history_text(dict(r,__stock_ref=quote_stock_reference(r,k)),fetch_all_rows("db_customer_orders")+load_data("crm_purchases").to_dict("records"),fetch_all_rows("crm_item_aliases")),
                            "Giá đã bán (VND)": f"{local_fmt_vnd(sd[0])} ({fmt_dmy(sd[1])} · {sd[2]})" if sd else "chưa có",
                            "Giá mua (VND)": local_fmt_vnd(kho_buy_vnd(k)) if kho_buy_vnd(k) > 0 else "chưa có (kho chỉ có giá bán)"}))
                df_pn = pd.DataFrame([x[5] for x in lines])
                ed_pn = st.data_editor(df_pn, hide_index=True, width="stretch", disabled=[c for c in df_pn.columns if c != "Chọn"],
                                       column_config={"Ảnh kho": st.column_config.ImageColumn("Ảnh kho", width="small"),
                                                      "Ảnh trên mạng": st.column_config.LinkColumn("Ảnh trên mạng", display_text="🔎 Xem ảnh", width="small"),
                                                      "Mã phụ": st.column_config.TextColumn("Mã phụ (loại hàng)", width="medium")},
                                       key=f"pnconf_ed_{st.session_state.get('editor_ver', 0)}")
                bp = st.expander("⋯ Xác nhận matching",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
                if bp.button("✅ OK – dùng data kho cho dòng đã tick", key="btn_pnconf_ok", type="primary"):
                    picks = {}
                    for (i, lk, o, k, sd, _), ok in zip(lines, ed_pn["Chọn"].tolist()):
                        if is_true(ok): picks.setdefault(i, []).append((o, k, sd))
                    multi = sorted({safe_str(st.session_state.quote_df.at[i, "No"]) for i, v in picks.items() if len(v) > 1})
                    if multi: st.error(f"Dòng {', '.join(multi)}: chỉ tick 1 mã kho cho mỗi mặt hàng.")
                    else:
                        q, n_ok = st.session_state.quote_df, 0
                        for i in dict.fromkeys(i for i, *_ in lines):
                            ws = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("❓ Khớp mã", "⚠️ Không tìm thấy"))]
                            if i in picks:
                                (o, k, sd), = picks[i]
                                rmb, rate = to_float(k.get("buying_price_rmb")), to_float(k.get("exchange_rate"))
                                q.at[i, "Buying price(RMB)"] = rmb if rmb > 0 and rate > 0 else 0.0
                                q.at[i, "Exchange rate"] = rate if rmb > 0 and rate > 0 else 0.0
                                q.at[i, "Buying price(VND)"] = float(kho_buy_vnd(k))
                                q.at[i, "Supplier"] = safe_str(k.get("supplier_name"))
                                if not safe_str(q.at[i, "SKU"]) and safe_str(k.get("sku")): q.at[i, "SKU"] = safe_str(k.get("sku")).upper()
                                quote_set_stock(q, i, k)
                                ws.append(f"✔️ Data kho (mã {o['pn']}, người dùng xác nhận)" + ("" if kho_buy_vnd(k) > 0 else " – chưa có giá mua"))
                                if sd and local_parse_money(q.at[i, "Unit price(VND)"]) <= 0:
                                    q.at[i, "Unit price(VND)"] = sd[0]; q.at[i, "AP price(VND)"] = sd[3] if 0 < sd[3] <= sd[0] else sd[0]
                                    ws.append(f"📜 Giá đã bán {fmt_dmy(sd[1])} ({sd[2]})")
                                n_ok += 1
                            else: ws.append("🆕 Hàng mới (không phải hàng trong kho)")
                            q.at[i, "Cảnh báo"] = " | ".join(ws)
                        pn_done.update(lk for _, lk, *_ in lines)
                        for _, lk, *_ in lines: pn_map.pop(lk, None)
                        pn_slot.empty()
                        st.session_state.quote_df = recalculate_quote_logic(q, params)
                        bump_editor(); st.toast(f"Đã lấy data kho cho {n_ok}/{len({i for i, *_ in lines})} mặt hàng", icon="✔️"); st.rerun()
                if bp.button("✖ Không đồng ý – coi là hàng mới",key="btn_pnconf_no"):
                    for i,lk,*_ in pn_rows:
                        pn_done.add(lk);pn_map.pop(lk,None)
                        st.session_state.get("_q_buyopt",{}).pop(lk,None)
                        q=st.session_state.quote_df
                        if "__stock_ref" in q:q.at[i,"__stock_ref"]=None
                        q.at[i,"Cảnh báo"]="🆕 Hàng mới – bỏ qua data kho theo xác nhận"
                    pn_slot.empty();bump_editor();st.rerun()

        # Hàng mới GIỐNG hàng trong kho >= 95% (không khớp tuyệt đối) -> người bán xác nhận đúng item thì lấy giá mua / NCC / leadtime của kho
        sim_map = st.session_state.get("_q_sim") or {}
        sim_done = st.session_state.setdefault("_simkho_decided", set())
        sim_offers = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            if local_parse_money(r.get("Buying price(VND)")) > 0 or local_parse_money(r.get("Buying price(RMB)")) > 0: continue
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            for c in sim_map.get(lk, []):
                dk = (lk, safe_str(c["row"].get("id")) or kho_sig(c["row"]))
                if dk not in sim_done: sim_offers.append((i, dk, c, r))
        if sim_offers:
            today = datetime.now().date()
            with st.container(key="card_simkho"):
                st.markdown(f"🔎 **{len({i for i, *_ in sim_offers})} mặt hàng CÓ THỂ ĐÃ CÓ TRONG KHO** (giống ≥ {SIMILAR_KHO_MIN * 100:.0f}% nhưng không khớp tuyệt đối). "
                            "Kiểm tra mã / tên / specs – đúng item thì tick để lấy giá mua, NCC, leadtime của kho.")
                def _desc(x, code_f, name_f, specs_f): return " · ".join(v for v in (safe_str(x.get(code_f)), safe_str(x.get(name_f)), safe_str(x.get(specs_f))) if v)
                def _age(c):
                    if not c["date"]: return "? (không rõ ngày)"
                    d = (today - c["date"]).days
                    return f"{d} ngày" + (" 🕰️ quá lâu – hỏi lại giá NCC" if d > SIMILAR_KHO_STALE_DAYS else "")
                def _buy(x):
                    rmb, rate = to_float(x.get("buying_price_rmb")), to_float(x.get("exchange_rate"))
                    return rmb * rate if rmb > 0 and rate > 0 else to_float(x.get("buying_price_vnd"))
                df_sim = pd.DataFrame([{"Đúng item này": False, "No": safe_str(r.get("No")), "Hàng báo giá": _desc(r, "Item code", "Item name", "Specs"),
                                        "Hàng trong kho": _desc(c["row"], "item_code", "item_name", "specs"), "Giống": f"{c['score'] * 100:.1f}%",
                                        "Ngày giá kho": fmt_dmy(c["date"].isoformat()) if c["date"] else "", "Cách đây": _age(c),
                                        "NCC": safe_str(c["row"].get("supplier_name")),
                                        "Lịch sử khách hàng / PO":quote_sales_history_text(dict(r,__stock_ref=quote_stock_reference(r,c["row"])),fetch_all_rows("db_customer_orders")+load_data("crm_purchases").to_dict("records"),fetch_all_rows("crm_item_aliases")),
                                        "Giá mua (VND)": local_fmt_vnd(_buy(c["row"])) if _buy(c["row"]) > 0 else "chưa có giá"} for i, _, c, r in sim_offers])
                ed_sim = st.data_editor(df_sim, hide_index=True, width="stretch", disabled=[c for c in df_sim.columns if c != "Đúng item này"],
                                        key=f"simkho_ed_{st.session_state.get('editor_ver', 0)}")
                bs = st.expander("⋯ Chọn hàng tương tự",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
                if bs.button("✅ Dùng data kho cho dòng đã tick", key="btn_simkho_yes", type="primary"):
                    picked = {}
                    for (i, dk, c, r), use in zip(sim_offers, ed_sim["Đúng item này"].tolist()):
                        if is_true(use) and (i not in picked or c["score"] > picked[i][1]["score"]): picked[i] = (dk, c)
                    if not picked: st.warning("Chưa tick dòng nào.")
                    else:
                        for i, (dk, c) in picked.items():
                            k = c["row"]; q = st.session_state.quote_df
                            rmb, rate = to_float(k.get("buying_price_rmb")), to_float(k.get("exchange_rate"))
                            q.at[i, "Buying price(RMB)"] = rmb; q.at[i, "Exchange rate"] = rate; q.at[i, "Buying price(VND)"] = _buy(k)
                            quote_set_stock(q, i, k)
                            q.at[i, "Supplier"] = safe_str(k.get("supplier_name")); q.at[i, "Leadtime"] = safe_str(q.at[i, "Leadtime"]) or LEADTIME_DEFAULT
                            if not safe_str(q.at[i, "SKU"]) and safe_str(k.get("sku")): q.at[i, "SKU"] = safe_str(k.get("sku")).upper()
                            old_w = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("⚠️ Không tìm thấy", "🔎 Giống kho"))]
                            age = (today - c["date"]).days if c["date"] else None
                            q.at[i, "Cảnh báo"] = " | ".join(old_w + [f"✔️ Data kho ({c['score'] * 100:.0f}%) ngày {fmt_dmy(c['date'].isoformat()) if c['date'] else '?'}"
                                                              + (f" 🕰️ {age} ngày" if age is not None and age > SIMILAR_KHO_STALE_DAYS else "")])
                        sim_done.update(dk for i, dk, _, _ in sim_offers if i in picked)
                        st.session_state.quote_df = recalculate_quote_logic(st.session_state.quote_df, params)
                        bump_editor(); st.toast(f"Đã lấy data kho cho {len(picked)} dòng", icon="✔️"); st.rerun()
                if bs.button("✖ Không phải – giữ là hàng mới", key="btn_simkho_no"):
                    sim_done.update(dk for _, dk, _, _ in sim_offers)
                    for i in {i for i, *_ in sim_offers}:
                        q = st.session_state.quote_df
                        q.at[i, "Cảnh báo"] = " | ".join(w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith("🔎 Giống kho"))
                    bump_editor(); st.rerun()

        # Kho có NHIỀU GIÁ MUA khác nhau cho 1 hàng (NCC báo lại giá mới, nhiều NCC...) -> app tạm lấy giá mới nhất, người làm báo giá CHỌN giá dùng
        opt_map = st.session_state.get("_q_buyopt") or {}
        opt_done = st.session_state.setdefault("_buyopt_decided", set())
        opt_rows = []
        for i, r in enumerate(st.session_state.quote_df.to_dict("records")):
            lk = sim_line_key(r.get("Item code"), r.get("Item name"), r.get("Specs"))
            if lk in opt_map and lk not in opt_done: opt_rows.append((i, lk, r, opt_map[lk]))
        if opt_rows:
            today = datetime.now().date()
            with st.container(key="card_buyopt"):
                st.markdown(f"⚖️ **Xác nhận giá mua từ kho cho {len(opt_rows)} mặt hàng**. "
                            "Giá mới nhất được đề xuất bên dưới; chỉ áp dụng sau khi bạn đồng ý. Có thể bỏ qua để giữ giá đang nhập.")
                history_orders = fetch_all_rows("db_customer_orders") + load_data("crm_purchases").to_dict("records")
                history_aliases = fetch_all_rows("crm_item_aliases")
                lines = []
                for i, lk, r, opts in opt_rows:
                    cur = round(local_parse_money(r.get("Buying price(VND)")))
                    low = min(round(kho_buy_vnd(o)) for o in opts)
                    for j, o in enumerate(opts):
                        d = kho_row_date(o)
                        tag = " · ".join(t for t in ("🆕 mới nhất" if j == 0 else "", "💰 thấp nhất" if round(kho_buy_vnd(o)) == low else "") if t)
                        lines.append((i, lk, o, {"Chọn": j == 0,
                                                 "No": safe_str(r.get("No")), "Hàng": safe_str(r.get("Item code")) or safe_str(r.get("Item name")),
                                                 "Giá mua (RMB)":to_float(o.get("buying_price_rmb")), "Tỷ giá":to_float(o.get("exchange_rate")),
                                                 "Giá mua (VND)": local_fmt_vnd(kho_buy_vnd(o)), "NCC": safe_str(o.get("supplier_name")),
                                                 "Ngày giá": d.strftime("%d/%m/%Y") if d else "", "Cách đây": f"{(today - d).days} ngày" if d else "",
                                                 "Lịch sử khách hàng / PO":quote_sales_history_text(dict(r,SKU=r.get("SKU") or o.get("sku")),history_orders,history_aliases),
                                                 "Leadtime": safe_str(o.get("leadtime")), "Ghi chú": tag}))
                df_opt = pd.DataFrame([x[3] for x in lines])
                ed_opt = st.data_editor(df_opt, hide_index=True, width="stretch", disabled=[c for c in df_opt.columns if c != "Chọn"],
                                        key=f"buyopt_ed_{st.session_state.get('editor_ver', 0)}")
                bo = st.expander("⋯ Chọn giá mua",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
                if bo.button("✅ Áp giá đã chọn", key="btn_buyopt_yes", type="primary"):
                    picks = {}
                    for (i, lk, o, _), use in zip(lines, ed_opt["Chọn"].tolist()):
                        if is_true(use): picks.setdefault((i, lk), []).append(o)
                    multi = sorted({safe_str(st.session_state.quote_df.at[i, "No"]) for (i, _), v in picks.items() if len(v) > 1})
                    if not picks: st.warning("Chưa tick giá nào.")
                    elif multi: st.error(f"Dòng {', '.join(multi)}: chỉ tick 1 giá cho mỗi dòng.")
                    else:
                        q = st.session_state.quote_df
                        for (i, lk), (o,) in picks.items():
                            rmb, rate = to_float(o.get("buying_price_rmb")), to_float(o.get("exchange_rate"))
                            q.at[i, "Buying price(RMB)"] = rmb
                            q.at[i, "Exchange rate"] = rate if rmb > 0 and rate > 0 else 0.0
                            q.at[i, "Buying price(VND)"] = float(kho_buy_vnd(o))
                            if "__formulas" in q and isinstance(q.at[i,"__formulas"],dict):
                                q.at[i,"__formulas"]={k:v for k,v in q.at[i,"__formulas"].items() if k not in ("Buying price(RMB)","Buying price(VND)","Exchange rate")}
                            quote_set_stock(q, i, o)
                            q.at[i, "Supplier"] = safe_str(o.get("supplier_name")); q.at[i, "Leadtime"] = safe_str(q.at[i, "Leadtime"]) or LEADTIME_DEFAULT
                            d = kho_row_date(o)
                            ws = [w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith(("⚖️", "ℹ️"))]
                            q.at[i, "Cảnh báo"] = " | ".join(ws + [f"✔️ Chọn giá {kho_buy_vnd(o):,.0f} – {safe_str(o.get('supplier_name')) or '?'}" + (f" {d:%d/%m/%Y}" if d else "")])
                            opt_done.add(lk)
                        st.session_state.quote_df = recalculate_quote_logic(q, params)
                        bump_editor(); st.toast(f"Đã áp giá cho {len(picks)} dòng", icon="⚖️"); st.rerun()
                if bo.button("Không lấy giá kho – giữ giá đang nhập", key="btn_buyopt_latest"):
                    q = st.session_state.quote_df
                    for i, lk, r, opts in opt_rows:
                        opt_done.add(lk)
                        q.at[i, "Cảnh báo"] = " | ".join(w for w in safe_str(q.at[i, "Cảnh báo"]).split(" | ") if w and not w.startswith("⚖️"))
                    bump_editor(); st.rerun()

        cols_vnd_fmt = ["Buying price(VND)", "Total buying price(VND)", "AP price(VND)", "AP total price(VND)",
                        "Unit price(VND)", "Total price(VND)", "GAP", "Profit(VND)", 
                        "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Transportation", "Management fee(%)", "Payback(%)"]
        for c in cols_vnd_fmt:
            if c in df_display.columns: 
                df_display[c] = df_display.apply(lambda x: (local_fmt_vnd(x[c]) if safe_str(x[c]) else "") if x["No"] != "TOTAL" else x[c], axis=1)
            
        cols_rmb_fmt = ["Buying price(RMB)", "Total buying price(rmb)", "Exchange rate"]
        for c in cols_rmb_fmt:
            if c in df_display.columns: 
                df_display[c] = df_display.apply(lambda x: (local_fmt_rmb(x[c]) if safe_str(x[c]) else "") if x["No"] != "TOTAL" else x[c], axis=1)
        
        title, view = st.columns([4, 1])
        title.caption(f"{len(st.session_state.quote_df)} hạng mục · Nhập hoặc dán vào bảng. Công thức: `=BUY*1.2`, `=AP*1.25`, `=RMB*RATE`. Đơn vị: VND.")
        full_cols = view.toggle("Đủ cột", key="q_full_cols", help="Tắt để xem các cột chính vừa màn hình; bật để xem đủ cột theo mẫu Profit.")
        compact = ["Select", "No", "Item code", "Item name", "Specs", "Q'ty", "Buying price(VND)",
                   "AP price(VND)", "Unit price(VND)", "Total price(VND)", "Profit(VND)","Profit(%)"]
        visible = [c for c in (["Select", *QUOTE_SHEET_LABELS, "Cảnh báo"] if full_cols else compact) if c in df_display]
        quote_first = [c for c in ("Select", "No", "Item code", "Item name", "Specs") if c in visible]
        visible = quote_first + [c for c in visible if c not in quote_first]
        table_labels = dict(QUOTE_SHEET_LABELS)
        if not full_cols:
            table_labels.update({"Buying price(VND)": "Giá vốn", "AP price(VND)": "AP", "Unit price(VND)": "Giá bán",
                                 "Total price(VND)": "Thành tiền", "Profit(VND)": "Lãi", "Profit(%)":"Lãi (%)"})
        widths, row_height = quote_table_geometry(df_display[visible], table_labels, compact=not full_cols)
        for col in df_display:
            if col not in (CAT_COL, UNIT_COL, "Select"):
                df_display[col] = df_display[col].map(lambda v: "" if not safe_str(v) else v)
        col_cfg = {c: st.column_config.TextColumn(table_labels.get(c, c), width=widths.get(c, 160),
                   disabled=c not in QUOTE_EDIT_FIELDS, help=QUOTE_SHEET_LABELS.get(c, c))
                   for c in df_display.columns}
        col_cfg["Select"] = st.column_config.CheckboxColumn("✓", width=48)
        # Streamlit moves pinned columns ahead of all others: pin the entire
        # requested leading group so selection stays at the far left.
        for c in quote_first:
            col_cfg[c]["pinned"] = True
        col_cfg["__row_id"] = None
        # Use the existing single selection toolbar for delete/copy; suppress the
        # global dynamic-editor wrapper's additional delete checkbox column.
        df_display[DEL_COL] = False
        col_cfg[DEL_COL] = None
        col_cfg[CAT_COL] = st.column_config.SelectboxColumn(QUOTE_SHEET_LABELS[CAT_COL], options=PRODUCT_CATS, width=widths.get(CAT_COL, 140))
        col_cfg[UNIT_COL] = st.column_config.SelectboxColumn(QUOTE_SHEET_LABELS[UNIT_COL], options=UNIT_OPTS, width=widths.get(UNIT_COL, 90))
        # All editable numeric cells are text-capable to accept Excel-like formulas.
        for c in QUOTE_PRICE_VARS:
            if c in df_display: df_display[c] = df_display[c].map(lambda v: "" if not safe_str(v) else (f"{parse_number(v, 0):.12g}" if c == "Q'ty" else str(v)))
        if "No" in df_display: df_display["No"] = df_display["No"].map(lambda v: str(int(parse_number(v, 0))) if safe_str(v) else "")
        _slot_q = sel_slot("q")
        edited_df = st.data_editor(df_display, column_config=col_cfg, column_order=visible,
                                  _crm_finance={"cit":params.get("cit",CIT_DEFAULT),"nondeduct":nondeduct},
                                  num_rows="dynamic" if manual_source else "fixed", width="stretch",
                                  row_height=row_height, height=min(690, max(190, 45 + row_height * (len(df_display) + 1))),
                                  key=f"main_editor_{st.session_state.get('editor_ver', 0)}", hide_index=True)
        synced = quote_sync_editor(edited_df, st.session_state.quote_df, params, customer_code, cat_default)
        before = st.session_state.quote_df.to_json(orient="records", force_ascii=False)
        after = synced.to_json(orient="records", force_ascii=False)
        if before != after:
            st.session_state.quote_df = synced
            st.rerun()
        if manual_source:
            def request_match(): st.session_state["_q_pending_match"] = True
            st.button("🔗 Matching & tính giá tại bảng này", key="btn_q_man_add", type="primary", on_click=request_match)
            if st.session_state.pop("_q_pending_match", False): match_working_quote()

        sel = st.session_state.quote_df["Select"].apply(is_true) if "Select" in st.session_state.quote_df.columns else pd.Series(dtype=bool)
        def _q_del():
            q = st.session_state.quote_df[~sel].reset_index(drop=True)
            q["No"] = range(1, len(q) + 1)
            st.session_state.quote_df = q
            bump_editor(); st.rerun()
        def _q_copy():
            dup = st.session_state.quote_df[sel].copy(); dup["Select"] = False
            q = pd.concat([st.session_state.quote_df.assign(Select=False), dup], ignore_index=True)
            q["No"] = range(1, len(q) + 1)
            st.session_state.quote_df = q
            bump_editor(); st.rerun()
        selection_bar(int(sel.sum()), "sel_q", on_delete=_q_del, on_copy=_q_copy, what="dòng", need_pw=False, slot=_slot_q,
                      total=len(st.session_state.quote_df),
                      on_clear=set_ticks("editor_ver", before=lambda on: st.session_state.quote_df.__setitem__("Select", on)))
    # 6. TOOLBAR & SAVING
    CUSTOMER_COLS = ["No", "Item code", "Item name", "Specs", "Q'ty", "Unit price(VND)", "Total price(VND)", "Leadtime"]

    def build_quote_workbook(qdf):
        """File báo giá cho khách: CHỈ thông tin cơ bản (không hoa hồng/phí/lợi nhuận).
        Đã chọn pháp nhân + có form QUOTE-<PN> -> điền form của pháp nhân (theo nhãn / tên cột).
        Chưa chọn pháp nhân: template 'AAA-QUOTATION' nếu có; không có thì tự tạo form chuẩn."""
        tmpl_id = None
        df_tmpl = load_data("crm_templates")
        if entity:
            ent_id = ""
            if not df_tmpl.empty and {"template_name", "file_id"}.issubset(df_tmpl.columns):
                m = df_tmpl[df_tmpl["template_name"].astype(str).str.strip().str.upper() == f"QUOTE-{entity}"]
                if not m.empty: ent_id = safe_str(m.iloc[-1]["file_id"])
            fh_e = download_from_drive(ent_id) if ent_id else None
            if fh_e:
                crow = next((c for c in cust_db.to_dict("records") if safe_str(c.get("short_name")) == cust_name), {}) if not cust_db.empty else {}
                lts = [safe_str(x) for x in qdf.get("Leadtime", pd.Series(dtype=str)).tolist() if safe_str(x)]
                imgs = quote_line_images(qdf) if st.session_state.get("q_add_img") else {}
                lines = [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("Specs"), "qty": local_parse_money(r.get("Q'ty")),
                          "unit": safe_str(r.get(UNIT_COL)) or "EA", "price": local_parse_money(r.get("Unit price(VND)")),
                          "leadtime": safe_str(r.get("Leadtime")), "category": safe_str(r.get(CAT_COL)), "image": imgs.get(i)}
                         for i, r in enumerate(qdf.to_dict("records"))]
                info = {"quote_no": quote_no.strip(), "date": datetime.now().date(), "leadtime": max(lts, key=leadtime_days) if lts else "", "warranty": warranty,
                        "prepared_by": CURRENT_USER.get("full_name") or CURRENT_USER.get("username", ""),
                        "known_shorts": cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else [],
                        "customer": {"short": cust_name, "name": safe_str(crow.get("eng_name")) or safe_str(crow.get("vn_name")) or cust_name,
                                     "name_vn": safe_str(crow.get("vn_name")), "address": safe_str(crow.get("address_1")),
                                     "address2": safe_str(crow.get("address_2")), "contact": safe_str(crow.get("contact_person")),
                                     "phone": safe_str(crow.get("phone")), "is_epe": safe_str(crow.get("is_epe"))}}
                return load_workbook(io.BytesIO(fill_entity_quote(fh_e.getvalue(), entity, info, lines,
                                                                   add_images=bool(st.session_state.get("q_add_img"))))), f"form pháp nhân {entity}"
            st.warning(f"⚠️ Chưa có form báo giá của pháp nhân {entity} (Master data › Template, tên QUOTE-{entity}) "
                       + ("hoặc không tải được từ Drive" if ent_id else "") + " – đang xuất form mặc định.")
        if not df_tmpl.empty and {"template_name", "file_id"}.issubset(df_tmpl.columns):
            m = df_tmpl[df_tmpl['template_name'].astype(str).str.contains("AAA-QUOTATION", case=False, na=False)]
            if not m.empty: tmpl_id = safe_str(m.iloc[-1]['file_id'])
        fh = download_from_drive(tmpl_id) if tmpl_id else None
        if fh:
            from copy import copy as _copy
            wb = load_workbook(fh); ws = wb.active
            # Leadtime chung = leadtime DÀI NHẤT trong báo giá (trước đây lấy dòng đầu tiên)
            lts = [safe_str(x) for x in qdf.get("Leadtime", pd.Series(dtype=str)).tolist() if safe_str(x)]
            ws['H8'] = max(lts, key=leadtime_days) if lts else ""
            # Tìm dòng TOTAL của template: nếu số dòng hàng nhiều hơn chỗ trống -> chèn thêm dòng, không ghi đè phần cuối
            n, start, total_r = len(qdf), 11, None
            for rr in range(start, ws.max_row + 1):
                if any(norm_key(ws.cell(rr, cc).value).startswith(("total", "tongcong", "grandtotal")) for cc in range(1, 11)):
                    total_r = rr; break
            if total_r and n > total_r - start:
                extra = n - (total_r - start)
                below = [mr for mr in list(ws.merged_cells.ranges) if mr.min_row >= total_r]
                for mr in below: ws.unmerge_cells(str(mr))
                ws.insert_rows(total_r, extra)
                for mr in below: mr.shift(row_shift=extra); ws.merge_cells(str(mr))
                for rr in range(total_r, total_r + extra):        # chép định dạng của dòng hàng đầu tiên
                    for cc in range(1, 11):
                        src = ws.cell(start, cc)
                        if src.has_style: ws.cell(rr, cc)._style = _copy(src._style)
                total_r += extra
            if total_r: ws.cell(total_r, 8).value = qdf["Total price(VND)"].apply(local_parse_money).sum()
            for i, row in enumerate(qdf.to_dict('records')):
                r = start + i
                ws[f'A{r}'] = row.get('No'); ws[f'C{r}'] = row.get('Item code'); ws[f'D{r}'] = row.get('Item name')
                ws[f'E{r}'] = row.get('Specs'); ws[f'F{r}'] = local_parse_money(row.get("Q'ty"))
                ws[f'G{r}'] = local_parse_money(row.get("Unit price(VND)")); ws[f'H{r}'] = local_parse_money(row.get("Total price(VND)"))
            put_warranty(ws, warranty, skip=(start, start + n - 1))
            quote_autofit_sheet(ws, start - 1, start + n - 1, 8)
            put_document_number(ws, quote_no, header_row=start - 1)
            excel_print_setup(ws, header_row=start - 1)
            return wb, "template AAA-QUOTATION"
        wb = Workbook(); ws = wb.active; ws.title = "QUOTATION"
        bold = Font(bold=True)
        ws.append(["QUOTATION / BẢNG BÁO GIÁ"]); ws["A1"].font = Font(bold=True, size=16)
        ws.append(["Khách hàng:", cust_name]); ws.append(["Số báo giá:", quote_no])
        ws.append(["Ngày:", datetime.now().strftime("%d/%m/%Y")]); ws.append(["Loại:", "Sửa chữa & Dịch vụ" if is_service else "Hàng mới"])
        ws.append([])
        lbls = st.session_state.get("quote_code_labels") or []
        has2 = False   # trống -> không in cột
        # Mã hiện trên báo giá = mã của KHÁCH (HEV CODE / IMV CODE...), không bao giờ in SKU nội bộ hay NCC
        hdr = ["No", lbls[0] if lbls else "Item code"] + ([lbls[1] if len(lbls) > 1 else "Customer code"] if has2 else []) + \
              ["Item name", "Specs", "Q'ty", "Unit price (VND)", "Amount (VND)", "Leadtime"]
        ws.append(hdr)
        for c in ws[ws.max_row]: c.font = bold
        for row in qdf.to_dict('records'):
            ws.append([row.get("No"), row.get("Item code")] + ([safe_str(row.get("Item code 2"))] if has2 else []) +
                      [row.get("Item name"), row.get("Specs"), local_parse_money(row.get("Q'ty")),
                       local_parse_money(row.get("Unit price(VND)")), local_parse_money(row.get("Total price(VND)")), safe_str(row.get("Leadtime"))])
        ws.append(["TOTAL", ""] + ([""] if has2 else []) + ["", "", qdf["Q'ty"].apply(local_parse_money).sum(), "", qdf["Total price(VND)"].apply(local_parse_money).sum(), ""])
        for c in ws[ws.max_row]: c.font = bold
        ws.append([]); ws.append(["Ghi chú: Đơn giá chưa bao gồm thuế GTGT (VAT). / Prices exclude VAT."])
        _wn = re.sub(r"\D", "", warranty)
        ws.append([f"Bảo hành / Warranty: {warranty} ({_wn} months)"])
        for col, w in zip("ABCDEFGHI", [6, 18, 18 if has2 else 30, 30, 30 if has2 else 8, 8 if has2 else 16, 16 if has2 else 18, 18 if has2 else 12, 12]):
            ws.column_dimensions[col].width = w
        # In / PDF rõ ràng: chữ 11, viền bảng, số có dấu phẩy, tiêu đề bảng nền xám + lặp lại mỗi trang
        from openpyxl.styles import PatternFill, Side, Border, Alignment
        thin = Side(style="thin", color="999999"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
        h_row = 7; n_cols = len(hdr)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if c.font.sz is None or c.font.sz < 11: c.font = Font(bold=c.font.b, size=11)
        for r in range(h_row, h_row + len(qdf) + 2):
            for cc in range(1, n_cols + 1):
                cell = ws.cell(r, cc); cell.border = box
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                if r == h_row: cell.fill = PatternFill("solid", fgColor="E8ECEF"); cell.font = Font(bold=True, size=11)
                elif isinstance(cell.value, (int, float)): cell.number_format = "#,##0.##" if cc == n_cols - 3 else "#,##0"
        quote_autofit_sheet(ws, h_row, h_row + len(qdf), n_cols)
        excel_print_setup(ws, header_row=h_row, last_col=n_cols)
        return wb, ("form mặc định – ⚠️ KHÔNG tải được template AAA-QUOTATION từ Drive" if tmpl_id else "form mặc định (chưa có template AAA-QUOTATION)")

    if not st.session_state.quote_df.empty:
        st.divider()
        c_rev = c_exp = c_sv = st.expander("⋯ Chức năng báo giá",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
        if c_rev.button("🔍 REVIEW BÁO GIÁ"): st.session_state.show_review = True

        if st.session_state.get('show_review', False):
            st.write("### 📋 BẢNG REVIEW (Bản khách hàng nhìn thấy)")
            st.caption(f"🛡 Bảo hành: **{warranty}**" + (f" · Pháp nhân: **{entity}**" if entity else " · Chưa chọn pháp nhân (xuất form mặc định)"))
            valid_cols = [c for c in CUSTOMER_COLS if c in st.session_state.quote_df.columns]
            if "Item code 2" in valid_cols and not st.session_state.quote_df["Item code 2"].apply(safe_str).any():
                valid_cols.remove("Item code 2")       # user 25/10: không có mã thứ 2 -> bỏ cột
            df_review = st.session_state.quote_df[valid_cols].copy()
            total_qty = df_review["Q'ty"].apply(local_parse_money).sum() if "Q'ty" in df_review.columns else 0
            total_price = df_review["Total price(VND)"].apply(local_parse_money).sum() if "Total price(VND)" in df_review.columns else 0
            for c in ["Unit price(VND)", "Total price(VND)"]:
                if c in df_review.columns: df_review[c] = df_review[c].apply(local_fmt_vnd)
            if "Q'ty" in df_review.columns: df_review["Q'ty"] = df_review["Q'ty"].apply(fmt_num)
            df_review = pd.concat([df_review, pd.DataFrame([{"No": "TOTAL", "Q'ty": fmt_num(total_qty), "Total price(VND)": local_fmt_vnd(total_price)}])], ignore_index=True)
            df_review["No"] = df_review["No"].astype(str)
            st.dataframe(df_review, width="stretch", hide_index=True)
            st.markdown(f'<div class="total-view">💰 TỔNG CỘNG: {local_fmt_vnd(total_price)} VND</div>', unsafe_allow_html=True)

        c_exp.checkbox("🖼 Chèn ảnh SP", key="q_add_img", help="Khách cần ảnh: chèn ảnh sản phẩm (từ Kho / Google Drive) vào báo giá – "
                       "vào cột Hình ảnh của form, form không có cột ảnh thì thêm cột 'Image'")
        if c_exp.button("📤 XUẤT BÁO GIÁ (Excel)", disabled=any(is_true(r.get("__formula_error")) or to_float(r.get("Q'ty")) <= 0 for r in st.session_state.quote_df.to_dict("records"))):
            if not cust_name: st.error("Chưa chọn khách hàng!")
            elif not quote_no.strip(): st.error("Nhập Số Báo Giá trước khi xuất file!")
            else:
                try:
                    wb, how = build_quote_workbook(st.session_state.quote_df)
                    out = io.BytesIO(); wb.save(out); data_bytes = out.getvalue()
                    fname = f"QUOTE_{safe_fname(quote_no or 'NO')}_{safe_fname(cust_name)}_{int(time.time())}.xlsx"
                    path_list = ["QUOTATION_HISTORY", cust_name, datetime.now().strftime("%Y"), datetime.now().strftime("%b").upper()]
                    lnk, _ = upload_to_drive_structured(io.BytesIO(data_bytes), path_list, fname)
                    st.success(f"✅ Đã xuất báo giá: {fname} (dùng {how})")
                    if lnk: st.markdown(f"📂 [Mở Folder]({lnk})")
                    else: st.warning("⚠️ CHƯA lưu được lên Google Drive – bấm 📥 Tải File để giữ bản báo giá.")
                    st.download_button("📥 Tải File", data=data_bytes, file_name=fname, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                    # PDF gửi khách: đúng form, A4 vừa trang, chữ rõ (LibreOffice trên máy chủ)
                    with st.spinner("Đang tạo PDF…"):
                        pdf = xlsx_to_pdf(data_bytes)
                    if pdf:
                        pname = fname[:-5] + ".pdf"
                        try: upload_to_drive_structured(io.BytesIO(pdf), path_list, pname)
                        except Exception: pass
                        st.download_button("📄 Tải PDF", data=pdf, file_name=pname, mime="application/pdf", key="dl_quote_pdf", type="primary")
                    else:
                        st.caption("Máy chủ chưa có LibreOffice nên chưa tạo được PDF – mở file Excel › In › Lưu PDF (đã đặt sẵn A4, vừa trang, chữ rõ).")
                except Exception as e: st.error(f"Lỗi xuất Excel: {e}")

        # Giá mua mới (tự điền trong bảng, vd tìm được NCC rẻ hơn) -> THÊM 1 dòng giá vào kho (ngày hôm nay); giá cũ giữ nguyên làm lịch sử
        if st.session_state.get("_quote_saved_msg"): st.toast(st.session_state.pop("_quote_saved_msg"),icon="✅")
        if c_exp.button("💲 Lưu giá mua mới vào kho", key="btn_q_newbuy", disabled=not cust_name,
                        help="So giá mua trong bảng với kho: hàng mới / rẻ hơn / đắt hơn -> tick để thêm giá mới (ngày hôm nay) vào kho"):
            st.session_state["_q_newbuy_open"] = not st.session_state.get("_q_newbuy_open")
        if st.session_state.get("_q_newbuy_open"):
            with st.container(key="card_q_newbuy"):
                st.info("Bạn có muốn lưu giá mua mới này vào kho không? Chỉ các dòng đã tick mới được lưu; giá cũ giữ nguyên lịch sử.")
                if st.button("Không lưu giá mua vào kho",key="btn_q_newbuy_no"):
                    st.session_state["_q_newbuy_open"]=False;st.rerun()
                _nb_purchases = load_data("crm_purchases").to_dict("records")
                _nb_orders = fetch_all_rows("db_customer_orders") + [p for p in _nb_purchases
                    if safe_str(p.get("po_no")) and not safe_str(p.get("note")).startswith("Giá NCC mới")]
                _nb_aliases = fetch_all_rows("crm_item_aliases")
                def _bv(rmb, rate, vnd): return round(rmb * rate) if rmb > 0 and rate > 0 else round(vnd)
                nb = []
                for r in st.session_state.quote_df.to_dict("records"):
                    rmb,rate,buy=quote_buy_for_stock(r,params.get("rate",0))
                    buy=round(buy)
                    if buy <= 0: continue
                    code, name, specs = safe_str(r.get("Item code")), safe_str(r.get("Item name")), safe_str(r.get("Specs"))
                    m, old, already_stored = quote_buy_comparison(r, _nb_purchases)
                    if already_stored: continue
                    od = fmt_dmy(safe_str(m.get("po_date")) or safe_str(m.get("created_at"))) if m else ""
                    if old <= 0: why, dflt = "🆕 Chưa có giá mua trong kho", True
                    elif buy < old: why, dflt = f"⬇️ Rẻ hơn kho {(old - buy) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})", True
                    else: why, dflt = f"⬆️ Đắt hơn kho {(buy - old) / old * 100:.1f}% (kho {local_fmt_vnd(old)}{' · ' + od if od else ''})", True   # NCC tăng giá
                    nb.append({"Lưu": dflt, "No": safe_str(r.get("No")), "Hàng": " · ".join(v for v in (code, name, specs) if v), "Giá mua mới (VND)": local_fmt_vnd(buy),
                               "Giá mua mới (RMB)":rmb,"Tỷ giá":rate,"So với kho": why, "NCC": safe_str(r.get("Supplier")), "_rec": {
                                   "item_code": code or name, "item_name": name, "specs": specs, "sku": safe_str(r.get("SKU")).upper(),
                                   "buying_price_rmb": rmb if rmb > 0 and rate > 0 else 0.0, "exchange_rate": rate if rmb > 0 and rate > 0 else 0.0,
                                   "buying_price_vnd": float(buy), "leadtime": safe_str(r.get("Leadtime")),
                                   **quote_purchase_context(r, cust_name, _nb_orders, _nb_aliases)}})
                if not nb:
                    st.session_state["_q_newbuy_open"] = False
                    st.toast("Giá mua đã có trong kho – không có giá mới để lưu.", icon="✅")   # không rerun: giữ thông báo _q_match_msg vừa hiện
                else:
                    st.markdown(f"💲 **{len(nb)} dòng có giá mua mới cần lưu** – tick dòng muốn lưu (thêm giá mới ngày {datetime.now():%d/%m/%Y}, giá cũ giữ làm lịch sử). "
                                "Điền NCC nếu còn trống.")
                    df_nb = pd.DataFrame([{k: v for k, v in x.items() if k != "_rec"} for x in nb])
                    ed_nb = st.data_editor(df_nb, hide_index=True, width="stretch", disabled=[c for c in df_nb.columns if c not in ("Lưu", "NCC")],
                                           key=f"q_newbuy_ed_{st.session_state.get('editor_ver', 0)}")
                    if st.button("💾 Thêm giá mới vào kho", key="btn_q_newbuy_save", type="primary"):
                        pick = [(x, safe_str(e["NCC"])) for x, e in zip(nb, ed_nb.to_dict("records")) if is_true(e["Lưu"])]
                        if not pick: st.warning("Chưa tick dòng nào.")
                        elif any(not s for _, s in pick): st.error("Điền NCC cho các dòng đã tick (để biết giá này của nhà cung cấp nào).")
                        else:
                            note = f"Giá NCC mới {datetime.now():%d/%m/%Y} – BG {quote_no.strip() or '(chưa số)'} ({CURRENT_USER['username']})"
                            payloads={}
                            fresh_purchases=_read_table("crm_purchases")
                            for x,s in pick:
                                record=dict(x["_rec"],supplier_name=s,note=note)
                                probe={"Item code":record["item_code"],"Item name":record["item_name"],"Specs":record["specs"],
                                       "SKU":record.get("sku"),"Buying price(RMB)":record["buying_price_rmb"],"Exchange rate":record["exchange_rate"],
                                       "Buying price(VND)":record["buying_price_vnd"],"Supplier":s}
                                if not quote_buy_comparison(probe,fresh_purchases)[2]:payloads[kho_sig(record)]=record
                            if payloads:db_insert("crm_purchases",list(payloads.values()))
                            st.session_state["_q_newbuy_open"] = False; st.cache_data.clear()
                            st.toast(f"Đã thêm {len(payloads)} giá mua mới vào kho", icon="💲"); st.rerun()

        # Nhiều người dùng: số BG đã dùng cho KHÁCH KHÁC -> chặn; số BG do NGƯỜI KHÁC lưu -> phải xác nhận ghi đè
        _me = CURRENT_USER["username"]
        _same_q = [h for h in fetch_all_rows("crm_quotations_log") if quote_no.strip() and safe_str(h.get("quote_no")) == quote_no.strip()
                   and not safe_str(h.get("history_id")).startswith("IMP-")]
        _q_other_cust = sorted({safe_str(h.get("customer")) for h in _same_q if safe_str(h.get("customer")) != cust_name})
        _q_other_user = sorted({safe_str(h.get("created_by")) for h in _same_q if safe_str(h.get("customer")) == cust_name
                                and safe_str(h.get("created_by")) not in ("", _me)})
        if _same_q and not _q_other_cust:
            st.caption(f"ℹ️ Báo giá {quote_no.strip()} đã lưu trước đó" + (f" (bởi {', '.join(_q_other_user)})" if _q_other_user else "") +
                       " – lưu lại sẽ tạo BẢN SỬA ĐỔI mới (…-R1, -R2…), bản cũ giữ nguyên (lịch sử không ghi đè).")
        if c_sv.button("💾 LƯU LỊCH SỬ (QUAN TRỌNG)", type="primary", disabled=any(is_true(r.get("__formula_error")) or to_float(r.get("Q'ty")) <= 0 for r in st.session_state.quote_df.to_dict("records"))):
            if not cust_name: st.error("Chọn khách!")
            elif not quote_no.strip(): st.error("Nhập Số Báo Giá trước khi lưu!")
            elif _q_other_cust: st.error(f"Số báo giá {quote_no.strip()} đã dùng cho khách {', '.join(_q_other_cust)} – bấm 'Tạo Số Báo Giá tự động' để lấy số mới.")
            else:
                clean_params = {k: (0.0 if isinstance(v, float) and (np.isnan(v) or np.isinf(v)) else v) for k, v in params.items()}
                full_data_list = []
                for r in st.session_state.quote_df.to_dict('records'):
                    clean_row = {}
                    for k_row, v_row in r.items():
                        if isinstance(v_row, (pd.Timestamp, datetime)): clean_row[k_row] = str(v_row)
                        elif isinstance(v_row, (np.integer,)): clean_row[k_row] = int(v_row)
                        elif isinstance(v_row, (np.floating, float)): clean_row[k_row] = 0.0 if (np.isnan(v_row) or np.isinf(v_row)) else float(v_row)
                        elif isinstance(v_row, (np.bool_,)): clean_row[k_row] = bool(v_row)
                        else: clean_row[k_row] = v_row
                    full_data_list.append(clean_row)
                quote_type = "service" if is_service else "new"
                config_json = json.dumps({"params": clean_params, "quote_type": quote_type, "vat_mode": "buy", "entity": entity, "warranty": warranty,
                                          "code_labels": st.session_state.get("quote_code_labels") or [], "nondeduct": nondeduct,
                                          "input_source": q_input_source, "full_data": full_data_list}, ensure_ascii=False)
                import uuid
                history_id_gen = f"{cust_name}_{int(time.time())}_{uuid.uuid4().hex[:6]}"      # 2 người lưu cùng giây không chung history_id
                now_str = datetime.now().strftime("%Y-%m-%d")
                recs = []
                for r in st.session_state.quote_df.to_dict('records'):
                    def get_num(key): return local_parse_money(r.get(key, 0))
                    recs.append({
                        "history_id": history_id_gen, "date": now_str, "quote_no": quote_no.strip(), "customer": cust_name,
                        "item_code": str(r.get("Item code", "")), "item_name": str(r.get("Item name", "")), "specs": str(r.get("Specs", "")),
                        "qty": clean_number_for_db(get_num("Q'ty")), "unit_price": get_num("Unit price(VND)"),
                        "total_price_vnd": get_num("Total price(VND)"), "profit_vnd": get_num("Profit(VND)"),
                        "buying_price_rmb": get_num("Buying price(RMB)"), "total_buying_price_rmb": get_num("Total buying price(rmb)"),
                        "exchange_rate": get_num("Exchange rate"), "buying_price_vnd": get_num("Buying price(VND)"),
                        "total_buying_price_vnd": get_num("Total buying price(VND)"), "ap_price_vnd": get_num("AP price(VND)"),
                        "ap_total_price_vnd": get_num("AP total price(VND)"), "gap": get_num("GAP"),
                        "end_user_pct": line_param(r, "end", clean_params), "buyer_pct": line_param(r, "buy", clean_params),
                        "import_tax_pct": get_num(TAX_PCT_COL), "vat_pct": get_num("VAT %"),
                        "vat_money": get_num("VAT"), "transportation": get_num("Transportation"),
                        "management_fee_pct": line_param(r, "mgmt", clean_params), "payback_pct": line_param(r, "pay", clean_params),
                        "profit_pct_display": str(r.get("Profit(%)", "")),
                        "total_cogs_vnd": get_num("Total price(VND)") - get_num("Profit(VND)"),
                        "supplier_name": str(r.get("Supplier", "") or ""), "leadtime": str(r.get("Leadtime", "") or ""),
                        "sku": safe_str(r.get("SKU")).upper(), "cust_item_code": safe_str(r.get("Item code 2")), "vat_in_pct": get_num("VAT %"),
                        "category": safe_str(r.get(CAT_COL)), "created_by": _me,
                        "config_data": config_json
                    })
                try:
                    # Lịch sử KHÔNG ghi đè: số đã có + nội dung đổi -> bản sửa đổi …-R1, -R2; giống hệt bản mới nhất -> không lưu thêm
                    with _quote_save_lock():     # đọc thẳng DB (không cache) trong khoá -> người lưu sau thấy ngay số người trước vừa lưu
                        _fresh = _read_table("crm_quotations_log")
                        _taken = sorted({safe_str(h.get("customer")) for h in _fresh if safe_str(h.get("quote_no")) == quote_no.strip()
                                         and safe_str(h.get("customer")) != cust_name and not safe_str(h.get("history_id")).startswith("IMP-")})
                        if _taken: raise _QuoteNoTaken(", ".join(_taken))
                        save_no, prev = plan_quote_save(quote_no.strip(), cust_name, recs, _fresh)
                        if save_no is None:
                            raise _QuoteUnchanged(prev)
                        for rr in recs: rr["quote_no"] = save_no
                        old = prev != "new"
                        db_insert("crm_quotations_log", recs)
                    if save_no != quote_no.strip(): st.session_state["_pending_q_no"] = save_no
                    _qp = st.session_state.pop("_quote_project", None)      # báo giá làm từ dự án -> gắn số BG + đánh dấu hạng mục đã báo giá
                    if _qp:
                        prj_link(_qp["project"], "quote_refs", save_no, "4. Báo giá", "Báo giá")
                        for _iid in _qp.get("items", []):
                            try: db_update("crm_project_items", {"status": "quoted", "quote_no": save_no}, "id", _iid)
                            except Exception: pass
                    n_learn = learn_aliases(cust_name, st.session_state.quote_df, st.session_state.get("quote_code_labels") or [])

                    df_save = st.session_state.quote_df.copy()
                    required_cols_order = ["Item code", "Item name", "Specs", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                                           "Buying price(VND)", "Total buying price(VND)", "AP price(VND)", "AP total price(VND)",
                                           "Unit price(VND)", "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                                           "Transportation", "Management fee(%)", "Payback(%)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"]
                    for c in required_cols_order:
                        if c not in df_save.columns: df_save[c] = ""
                    xlsx_buffer = io.BytesIO(); df_save[required_cols_order].to_excel(xlsx_buffer, index=False); xlsx_buffer.seek(0)
                    path_list_hist = ["QUOTATION_HISTORY", cust_name, datetime.now().strftime("%Y"), datetime.now().strftime("%b").upper()]
                    lnk, _ = upload_to_drive_structured(xlsx_buffer, path_list_hist, f"HIST_{safe_fname(save_no)}_{safe_fname(cust_name)}_{int(time.time())}.xlsx")
                    st.session_state["_q_match_msg"] = (f"✅ Đã lưu Lịch sử báo giá {save_no} ({len(recs)} dòng)" + (f" – BẢN SỬA ĐỔI, giữ nguyên bản {prev}" if old else "") + "!"
                               + (f" 🔗 Ghi nhớ {n_learn} mã của {cust_name} để lần sau tự khớp." if n_learn else "")
                               + (f"  \n📂 [Folder Lịch Sử]({lnk})" if lnk else ""))
                    delete_draft(); st.session_state["_skip_draft_once"] = True   # đã lưu chính thức -> không tạo lại nháp
                    st.session_state["_q_newbuy_open"] = True
                    st.session_state["_quote_saved_msg"] = f"Đã lưu báo giá {save_no}."
                    st.rerun()
                except _QuoteUnchanged as e:
                    st.session_state["_quote_saved_msg"]=f"Không có thay đổi so với bản {e}; kiểm tra giá mua mới cần lưu."
                    st.session_state["_q_newbuy_open"]=True;st.rerun()
                except _QuoteNoTaken as e:
                    st.error(f"Số báo giá {quote_no.strip()} vừa được người khác lưu cho khách {e} – bấm '🔢 Số tự động' để lấy số mới rồi lưu lại.")
                except Exception as e:
                    st.error(f"Lỗi lưu DB: {e}")

    # --- TỰ ĐỘNG LƯU NHÁP: đang làm dở mà F5 / tắt trình duyệt / mất mạng không mất báo giá ---
    if not st.session_state.quote_df.empty:
        try:
            draft_payload = json.dumps({"rows": json.loads(st.session_state.quote_df.to_json(orient="records", force_ascii=False)),
                                        "params": dict(params), "nondeduct": nondeduct, "input_source": q_input_source,
                                        "customer": cust_name, "quote_no": quote_no, "mode": quote_mode,
                                        "entity": entity, "warranty": warranty}, ensure_ascii=False)
            h = hash(draft_payload)
            if st.session_state.pop("_skip_draft_once", False): st.session_state["_draft_saved_hash"] = h
            if st.session_state.get("_draft_saved_hash") != h:
                rec = {"draft_key": draft_key(), "customer": cust_name, "quote_no": quote_no.strip(), "quote_mode": quote_mode,
                       "data": draft_payload, "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                exists = [d for d in fetch_all_rows("crm_quote_drafts") if d.get("draft_key") == rec["draft_key"]]
                if exists: db_update("crm_quote_drafts", rec, "draft_key", rec["draft_key"])
                else: db_insert("crm_quote_drafts", [rec])
                st.session_state["_draft_saved_hash"] = h
            st.caption(f"💾 Nháp tự động lưu lúc {datetime.now().strftime('%H:%M:%S')} – lỡ tải lại trang vẫn mở lại được ở mục 'BẢN NHÁP'.")
        except Exception as e:
            st.caption(f"(Chưa lưu được nháp: {str(e)[:120]})")
import pandas as pd
import streamlit as st
import numpy as np
import io
from datetime import datetime
from openpyxl import Workbook
import time

# =============================================================================
# --- HELPER FUNCTIONS (XỬ LÝ FORMAT TIỀN TỆ) ---
# =============================================================================
def local_parse_money(value):
    """Chuyển chuỗi '1,200,000' / '1.200.000' / '1,200.50' thành số float."""
    return parse_number(value, 0.0)

def local_fmt_vnd(value):
    """Format số thành chuỗi integer có dấu phẩy: 1,200,000"""
    try:
        val = float(value)
        return "{:,.0f}".format(val)
    except:
        return "0"

def local_fmt_rmb(value):
    """Format số thành chuỗi float 2 số lẻ: 1,200.50"""
    try:
        val = float(value)
        return "{:,.2f}".format(val)
    except:
        return "0.00"
# =============================================================================
# --- TAB 4: QUẢN LÝ PO (FULL VERSION - ĐÃ THÊM UPLOAD PDF/IMG CHO KHÁCH) ---
# =============================================================================
# LƯU Ý: Đảm bảo không có lệnh 'try:' nào bị bỏ dở ngay phía trên dòng này
if t4:
    # --- 1. CÁC HÀM HỖ TRỢ (HELPER FUNCTIONS) ---
    def local_parse_money(val):
        """Chuyển chuỗi có dấu phẩy/text về số (hiểu cả cách gõ VN: 500.000, 12,5, 500k...)"""
        return parse_number(val, 0.0)

    def local_fmt_vnd(val):
        try:
            if val is None or val == "" or pd.isna(val): return "0"
            return "{:,.0f}".format(round(float(val)))
        except: return str(val)

    def local_fmt_rmb(val):
        try:
            if val is None or val == "" or pd.isna(val): return "0.00"
            return "{:,.2f}".format(float(val))
        except: return str(val)

    def normalize_match_str(val):
        return norm_key(val)

    def get_history_payload(record):
        raw = record.get("config_data")
        try:
            cfg = raw if isinstance(raw, dict) else json.loads(raw or "{}")
            return cfg if isinstance(cfg, dict) else {}
        except (TypeError, ValueError):
            return {}

    def get_history_config(record):
        params = get_history_payload(record).get("params", {})
        return params if isinstance(params, dict) else {}

    def get_history_line(record, target_code):
        rows = get_history_payload(record).get("full_data", [])
        if not isinstance(rows, list): return {}
        candidates = [r for r in rows if isinstance(r, dict) and normalize_match_str(r.get("Item code")) == normalize_match_str(target_code)]
        exact = [r for r in candidates if normalize_match_str(r.get("Item name")) == normalize_match_str(record.get("item_name"))
                 and normalize_match_str(r.get("Specs", r.get("SPECS"))) == normalize_match_str(record.get("specs"))]
        candidates = exact or candidates
        return candidates[0] if len(candidates) == 1 else {}

    def get_deep_history_info(record, target_code):
        item = get_history_line(record, target_code)
        return (safe_str(record.get("supplier_name")) or safe_str(item.get("Supplier")),
                safe_str(record.get("leadtime")) or safe_str(item.get("Leadtime")))

    def po_history_stock_supplier(record, rows, code, name, specs, aliases, customer):
        # Only recover an unambiguous supplier at the quoted buying price.
        price = kho_buy_vnd(record)
        hits = [r for r in rows if safe_str(r.get("supplier_name")) and price > 0
                and abs(kho_buy_vnd(r) - price) < 0.5
                and po_stock_match([r], code, name, specs, aliases, customer)]
        suppliers = {norm_key(r.get("supplier_name")) for r in hits}
        return safe_str(hits[0].get("supplier_name")) if len(suppliers) == 1 else ""

    def po_missing_suppliers(df):
        return [str(r.get("No", i + 1)) + " (" + safe_str(r.get("Item code")) + ")"
                for i, r in enumerate(df.to_dict("records"))
                if safe_str(r.get("Supplier")).strip().upper() in ("", "UNKNOWN", "NAN", "NONE")]

    def kho_latest_buy(rows, code, name, specs, codes=()):
        """Dòng kho có giá mua GẦN NHẤT (theo PO date, rồi ngày tạo) cho mặt hàng: khớp mã (P/N / HEV / IMV) hoặc tên + quy cách."""
        keys = {normalize_match_str(c) for c in [code, *codes] if normalize_match_str(c)}
        nn, ns = normalize_match_str(name), normalize_match_str(specs)
        cand = []
        for r in rows:
            if not (to_float(r.get("buying_price_rmb")) > 0 or to_float(r.get("buying_price_vnd")) > 0): continue
            rk = {normalize_match_str(r.get(f)) for f in ("item_code", "hev_code", "imv_code")} - {""}
            if (keys & rk) or (nn and normalize_match_str(r.get("item_name")) == nn and normalize_match_str(r.get("specs")) == ns): cand.append(r)
        return max(cand, key=lambda r: (safe_str(r.get("po_date"))[:10], safe_str(r.get("created_at")), to_float(r.get("id")))) if cand else None

    def match_triple_then_code(recs, code, name, specs, code_f, name_f, specs_f, ok=lambda r: True):
        n_code, n_name, n_specs = normalize_match_str(code), normalize_match_str(name), normalize_match_str(specs)
        for h in recs:
            if (normalize_match_str(h.get(code_f)) == n_code and normalize_match_str(h.get(name_f)) == n_name
                    and normalize_match_str(h.get(specs_f)) == n_specs and ok(h)):
                return h
        if n_code:
            for h in recs:   # recs đã sắp xếp mới nhất trước
                if normalize_match_str(h.get(code_f)) == n_code and ok(h): return h
        return None

    # --- 2. LOGIC TÍNH TOÁN (CORE) ---
    def recalculate_po_logic_final(df):
        if df.empty: return df
        for idx, row in df.iterrows():
            try:
                if str(row.get("No")) == "TOTAL": continue
                qty = local_parse_money(row.get("Q'ty", 0))
                buy_vnd = local_parse_money(row.get("Buying price(VND)", 0))
                buy_rmb = local_parse_money(row.get("Buying price(RMB)", 0))
                ex_rate = local_parse_money(row.get("Exchange rate", 0))
                if buy_vnd == 0 and buy_rmb > 0 and ex_rate > 0:
                    buy_vnd = round(buy_rmb * ex_rate, 0)
                total_buy_vnd = round(buy_vnd * qty, 0)
                total_buy_rmb = round(buy_rmb * qty, 2)
                ap_vnd = local_parse_money(row.get("AP price(VND)", 0))
                ap_total = round(ap_vnd * qty, 0)
                unit_price = local_parse_money(row.get("Unit price(VND)", 0))
                total_sell = round(unit_price * qty, 0)
                if safe_str(row.get("Báo giá nguồn")) and local_parse_money(row.get("Giá báo giá(VND)")) > 0:
                    df.at[idx, "Chênh PO-BG(VND)"] = unit_price - local_parse_money(row.get("Giá báo giá(VND)"))
                gap = total_sell - ap_total
                val_imp_tax = local_parse_money(row.get("Import tax(%)", 0))
                val_end = local_parse_money(row.get("End user(%)", 0))
                val_buyer = local_parse_money(row.get("Buyer(%)", 0))
                val_vat = local_parse_money(row.get("VAT", 0))
                val_mgmt = local_parse_money(row.get("Management fee(%)", 0))
                val_trans = local_parse_money(row.get("Transportation", 0))
                val_payback = local_parse_money(row.get("Payback(%)", 0))
                if gap <= 0: val_payback = 0.0
                sum_deductions = (total_buy_vnd + gap + val_end + val_buyer + val_imp_tax + val_vat + val_trans + val_mgmt)
                val_profit = round(total_sell - sum_deductions + val_payback, 0)
                pct_profit = (val_profit / total_sell) * 100 if total_sell != 0 else 0.0
                df.at[idx, "Buying price(VND)"] = buy_vnd
                df.at[idx, "Total buying price(rmb)"] = total_buy_rmb
                df.at[idx, "Total buying price(VND)"] = total_buy_vnd
                df.at[idx, "AP total price(VND)"] = ap_total
                df.at[idx, "Total price(VND)"] = total_sell
                df.at[idx, "GAP"] = gap
                df.at[idx, "Payback(%)"] = val_payback
                df.at[idx, "Profit(VND)"] = val_profit
                df.at[idx, "Profit(%)"] = f"{pct_profit:.2f}%"
            except Exception: continue
        return df

    def bump_po_editor():
        st.session_state.po_editor_ver = st.session_state.get("po_editor_ver", 0) + 1

    # --- 3. ĐẦU TRANG: tiêu đề + thanh công cụ (☰ thông tin PO · tra cứu PO · làm mới) ---
    if st.session_state.get("_pending_po_no"): st.session_state["po_no_input_val"] = st.session_state.pop("_pending_po_no")
    if st.session_state.get("_pending_po_cust"): st.session_state["po_cust_sel"] = st.session_state.pop("_pending_po_cust")
    if st.session_state.get("_pending_po_date"): st.session_state["po_date_val"] = st.session_state.pop("_pending_po_date")
    c_title, c_tools = st.columns([2, 3], vertical_alignment="bottom")
    with c_title:
        sec("PO · KHÁCH HÀNG & NHÀ CUNG CẤP", "Quản lý PO",
            help="Nhập số PO, chọn khách, tải file PO (Excel / CSV / PDF / ảnh – PDF scan tự OCR) → Tải PO & Load lịch sử → kiểm tra bảng "
                 "→ ✅ XÁC NHẬN PO (lưu PO khách + tách PO cho từng NCC + chi phí + tracking).")
    with c_tools, toolbar():
        # Số PO, khách, ngày, file PO, cấu hình phí, nút Tải: gom vào 1 menu ☰ xổ xuống (user 26/10, giống Dashboard)
        _lab = " · ".join(x for x in [safe_str(st.session_state.get("po_no_input_val")), safe_str(st.session_state.get("po_cust_sel"))] if x)
        po_menu = st.popover(f"☰ {_lab or 'Nhập PO mới'}", help="Số PO, khách hàng, ngày PO, file PO, cấu hình chi phí, Tải PO")
        kw = search_box("po_search_kw", "Tra cứu số PO, khách, NCC, mã hàng, specs, HEV code…", width=300)
        with st.popover("⏷ Lọc", help="Lọc kết quả tra cứu theo khách / năm / tháng"):
            _cl = sorted({safe_str(r.get("customer")) for tb in ("db_customer_orders", "db_supplier_orders", "crm_purchases") for r in fetch_all_rows(tb) if safe_str(r.get("customer"))})
            f_cust = st.selectbox("Khách hàng", ["Tất cả"] + _cl, key="po_f_cust")
            f_year = st.selectbox("Năm", ["Tất cả"] + [str(y) for y in range(datetime.now().year, 2019, -1)], key="po_f_year")
            f_mon = st.selectbox("Tháng", ["Tất cả"] + [f"{m:02d}" for m in range(1, 13)], key="po_f_mon")
        if st.button("↺ Làm mới", key="btn_reset_po_t4", help="Xóa bảng PO đang làm"):
            reset_po_workspace(); bump_po_editor()
            st.rerun()
    render_po_register(pn_parse(kw) or kw, f_cust, f_year, f_mon)

    if 'po_main_df' not in st.session_state: st.session_state.po_main_df = pd.DataFrame()

    # --- 3.1 INPUTS & CHỌN KHÁCH HÀNG (Số PO / Khách có thể tự điền từ file) ---
    _pm = po_menu.container()
    c_in1, c_in2, c_inD = _pm.columns([1.2, 1.2, 1])
    c_in3 = _pm
    po_no_input = c_in1.text_input("Số PO", key="po_no_input_val")
    if c_in1.button("Chưa có PO final · tạo số tạm",key="po_make_temporary"):
        import uuid
        st.session_state["_pending_po_no"] = f"TAM-{vn_now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
        st.rerun()
    st.session_state["po_no_input"] = po_no_input.strip()
    cust_db = load_data("crm_customers")
    cust_list = cust_db["short_name"].astype(str).tolist() if not cust_db.empty and "short_name" in cust_db.columns else []
    cust_name = c_in2.selectbox("Khách Hàng", [""] + cust_list, key="po_cust_sel")
    po_date = c_inD.date_input("Ngày PO", value=datetime.now().date(), format="DD/MM/YYYY", key="po_date_val",
                               help="Ngày trên PO của khách – doanh số tính theo ngày này (file có cột PO date thì tự điền)")
    uploaded_files = c_in3.file_uploader("Upload PO (Excel, CSV, PDF, Word, Ảnh / file đính kèm)", type=None, accept_multiple_files=True,key=f"po_upload_{st.session_state.get('po_upload_ver',0)}")

    # --- 3.2 LOGIC TỰ ĐỘNG LOAD CẤU HÌNH TỪ LỊCH SỬ ---
    # VAT ở đây = VAT tính CHI PHÍ trên giá mua (khách chế xuất: VAT đầu vào không lấy lại được). Khách thường mặc định 0%.
    d_tax, d_end, d_buy, d_vat, d_mgmt, d_pay = 0.0, 0.0, 0.0, (10.0 if cust_name and is_epe_customer(cust_name) else 0.0), 0.0, 0.0
    if cust_name:
        try:
            df_hist_c = load_data("crm_quotations_log")
            if not df_hist_c.empty:
                df_cust_hist = df_hist_c[df_hist_c['customer'].astype(str).str.lower() == str(cust_name).lower()]
                if not df_cust_hist.empty:
                    sort_cols = [c for c in ["date", "history_id"] if c in df_cust_hist.columns]
                    df_cust_hist = df_cust_hist.sort_values(by=sort_cols, ascending=False)
                    for _, last_rec in df_cust_hist.iterrows():
                        cfg_json = last_rec.get('config_data', '{}')
                        if cfg_json and cfg_json != "{}":
                            parsed_cfg = json.loads(cfg_json).get('params', {})
                            if parsed_cfg:
                                d_tax = float(parsed_cfg.get('tax', 0)); d_end = float(parsed_cfg.get('end', 0))
                                d_buy = float(parsed_cfg.get('buy', 0))
                                if json.loads(cfg_json).get("vat_mode") == "buy": d_vat = float(vat_opt(parsed_cfg.get('vat', d_vat)))
                                d_mgmt = float(parsed_cfg.get('mgmt', 0)); d_pay = float(parsed_cfg.get('pay', 0))
                                break
        except Exception: pass

    with _pm.expander("⚙️ Cấu hình chi phí mặc định (bấm để sửa)", expanded=False):
        st.caption(f"Tự nạp theo khách: {cust_name or 'mặc định'}. Dòng đã báo giá dùng đúng cấu hình của báo giá đó.")
        cg1, cg2, cg3, cg4, cg5, cg6 = st.columns(6)
        k_suffix = f"_{cust_name}" if cust_name else "_def"
        g_tax = cg1.number_input("Thuế NK (%)", value=d_tax, step=1.0, key=f"gtax{k_suffix}")
        g_end = cg2.number_input("End User (%)", value=d_end, step=1.0, key=f"gend{k_suffix}")
        g_buy = cg3.number_input("Buyer (%)", value=d_buy, step=1.0, key=f"gbuy{k_suffix}")
        g_vat = cg4.number_input("VAT chi phí (%)", value=d_vat, step=1.0, key=f"gvat{k_suffix}", help="0 / 8 / 10%: VAT không lấy lại được, tính trên GIÁ MUA (khách chế xuất). Khách thường để 0.")
        g_mgmt = cg5.number_input("Mgmt Fee (%)", value=d_mgmt, step=1.0, key=f"gmgmt{k_suffix}")
        g_pay = cg6.number_input("Payback (%)", value=d_pay, step=1.0, key=f"gpay{k_suffix}")
    _pm.caption(f"⚙️ Đang dùng ({cust_name or 'mặc định'}): Thuế NK **{g_tax:g}%** · End user **{g_end:g}%** · Buyer **{g_buy:g}%** · "
               f"VAT **{g_vat:g}%** · Quản lý **{g_mgmt:g}%** · Payback **{g_pay:g}%**")

    # --- ACTION: TẢI PO (từ file PO, hoặc từ item đã chọn trong 1 báo giá cũ – menu Báo giá › Lịch sử) ---
    _fq = st.session_state.pop("_po_from_quote", None)
    if _pm.button("🚀 Tải PO & Load Lịch Sử", key="btn_load_po_action", type="primary", width="stretch") or _fq:
        if not uploaded_files and not _fq:
            st.error("Chưa upload file PO!")
        else:
            try:
                df_po, msgs = pd.DataFrame(), []
                if _fq:
                    df_po = pd.DataFrame(_fq["lines"]); uploaded_files = []
                # One fresh quote snapshot for OCR and matching; no stale/deleted history.
                po_quote_rows = po_read_quote_history()
                # Mã hàng đã biết (Kho + Lịch sử báo giá) -> giúp OCR sửa mã đọc sai
                known_codes = [(r.get("item_code"), None) for r in fetch_all_rows("crm_purchases")] + \
                              [(r.get("item_code"), to_float(r.get("unit_price")) or None) for r in po_quote_rows]
                prio = lambda f: 0 if f.name.lower().endswith(('.xlsx', '.xls', '.csv')) else (1 if f.name.lower().endswith('.pdf') else 2)
                for f in sorted(uploaded_files or [], key=prio):   # Excel trước, rồi PDF, cuối cùng ảnh chụp (OCR)
                    if not f.name.lower().endswith(('.xlsx', '.xls', '.csv', '.pdf', '.png', '.jpg', '.jpeg','.webp','.bmp','.tif','.tiff','.docx','.doc','.odt','.rtf')): continue
                    with st.spinner(f"Đang đọc {f.name}{' (OCR có thể mất 10-40 giây)...' if f.name.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg')) else '...'}"):
                        d, msg = read_po_file(f, known_codes)
                    if msg: msgs.append(msg)
                    if not d.empty: df_po = d; break
                for m in msgs: (st.info if m.startswith("🔎") else st.warning)(m)

                # Khách hàng: chọn tay, hoặc tự nhận từ cột Customer trong file
                eff_cust = (_fq or {}).get("customer") or cust_name
                if not eff_cust and not df_po.empty:
                    file_cust = next((c for c in df_po["customer"] if c), "")
                    eff_cust = next((c for c in cust_list if c.strip().lower() == file_cust.strip().lower()), "")
                    if not eff_cust and file_cust:   # vd OCR dòng 'Buyer: CÔNG TY TNHH HANSOL ELECTRONICS...' -> HANSOL
                        hits = [c for c in cust_list if len(c.strip()) >= 3 and re.search(rf"(?<!\w){re.escape(c.strip())}(?!\w)", file_cust, re.I)]
                        eff_cust = max(hits, key=len) if hits else ""
                if df_po.empty:
                    if not msgs: st.warning("⚠️ Không tìm thấy file Excel/CSV/PDF dữ liệu trong các file đã upload.")
                elif not eff_cust:
                    st.error("Chưa chọn Khách hàng (và không nhận được từ file)!")
                else:
                    hist_recs = po_customer_quote_history(po_quote_rows, eff_cust, (_fq or {}).get("quote_no", ""))
                    master_recs = load_data("crm_purchases").to_dict('records')
                    ordered_recs = fetch_all_rows("db_customer_orders")
                    alias_idx = build_alias_index()
                    has_price = lambda h: any(to_float(h.get(k)) > 0 for k in ("unit_price", "ap_price_vnd", "buying_price_vnd", "buying_price_rmb"))

                    res_po = []
                    for i, r in enumerate(df_po.to_dict('records')):
                        p_code, p_name, p_specs = r["code"], r["name"], r["specs"]
                        p_qty = r["qty"] or 1.0
                        match_hist = match_triple_then_code(hist_recs, p_code, p_name, p_specs, "item_code", "item_name", "specs", has_price)
                        if not match_hist:
                            # Saved customer codes / SKU are exact aliases, never fuzzy substitutes.
                            pkey = norm_key(p_code)
                            psku = lookup_sku(alias_idx, [p_code], eff_cust)
                            match_hist = next((h for h in hist_recs if has_price(h) and (
                                (pkey and pkey == norm_key(h.get("cust_item_code"))) or
                                (psku and safe_str(h.get("sku")).upper() == psku.upper()))), None)
                        match_master = None if match_hist else po_stock_match(master_recs,p_code,p_name,p_specs,alias_idx,eff_cust)

                        buy_rmb = ex_rate = buy_vnd = ap_vnd = unit_price = 0.0
                        m_tax = m_end = m_buy = m_vat = m_mgmt = m_trans = m_pay = 0.0
                        supplier, leadtime, warning, hidden_cfg = "", r.get("leadtime", ""), "⚠️ New Item", {}
                        repeat = po_stock_match([h for h in ordered_recs if safe_str(h.get("customer"))==eff_cust],p_code,p_name,p_specs,alias_idx,eff_cust)
                        if repeat: warning = "↻ Repeat order · " + safe_str(repeat.get("po_number"))
                        p_tax_, p_end_, p_buy_, p_vat_, p_mgmt_, p_pay_ = (g_tax / 100, g_end / 100, g_buy / 100, g_vat / 100, g_mgmt / 100, g_pay / 100)

                        if match_hist:
                            warning = "✓ Khớp báo giá " + safe_str(match_hist.get("quote_no"))
                            supplier, lt = get_deep_history_info(match_hist, match_hist.get('item_code', ''))
                            leadtime = leadtime or lt
                            if not supplier:
                                supplier = po_history_stock_supplier(match_hist, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
                            buy_rmb = to_float(match_hist.get('buying_price_rmb', 0)); ex_rate = to_float(match_hist.get('exchange_rate', 0))
                            buy_vnd = to_float(match_hist.get('buying_price_vnd', 0))
                            if buy_vnd == 0 and buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
                            ap_vnd = to_float(match_hist.get('ap_price_vnd', 0)); unit_price = to_float(match_hist.get('unit_price', 0))
                            if buy_rmb <= 0 and buy_vnd <= 0:
                                warning += " | ⚠️ Báo giá chưa có giá mua"
                            hidden_cfg = get_history_config(match_hist)
                            p_tax_ = to_float(hidden_cfg.get('tax', g_tax)) / 100.0; p_end_ = to_float(hidden_cfg.get('end', g_end)) / 100.0
                            p_buy_ = to_float(hidden_cfg.get('buy', g_buy)) / 100.0; p_vat_ = to_float(hidden_cfg.get('vat', g_vat)) / 100.0
                            p_mgmt_ = to_float(hidden_cfg.get('mgmt', g_mgmt)) / 100.0; p_pay_ = to_float(hidden_cfg.get('pay', g_pay)) / 100.0
                        elif match_master:
                            warning = "ℹ️ Chưa báo giá – giá mua lấy từ Kho"
                            supplier = safe_str(match_master.get('supplier_name')); leadtime = leadtime or safe_str(match_master.get('leadtime'))
                            buy_rmb = to_float(match_master.get('buying_price_rmb')); ex_rate = to_float(match_master.get('exchange_rate'))
                            buy_vnd = to_float(match_master.get('buying_price_vnd'))
                            if buy_rmb > 0 and ex_rate > 0: buy_vnd = buy_rmb * ex_rate
                        if _fq:      # từ báo giá: giá mua = giá GẦN NHẤT trong Kho (khớp mã / HEV / IMV hoặc tên + quy cách)
                            lb = kho_latest_buy(master_recs, p_code, p_name, p_specs, list((r.get("codes") or {}).values())) or match_master
                            if lb:
                                buy_rmb, ex_rate = to_float(lb.get("buying_price_rmb")), to_float(lb.get("exchange_rate"))
                                buy_vnd = buy_rmb * ex_rate if buy_rmb > 0 and ex_rate > 0 else to_float(lb.get("buying_price_vnd"))
                                supplier = safe_str(lb.get("supplier_name")) or po_history_stock_supplier(lb, master_recs, p_code, p_name, p_specs, alias_idx, eff_cust)
                                leadtime = leadtime or safe_str(lb.get("leadtime"))
                                _d = safe_str(lb.get("po_date"))[:10] or safe_str(lb.get("created_at"))[:10]
                                warning = (warning + " | " if warning else "") + f"💰 Giá mua gần nhất Kho{(' ' + fmt_dmy(_d)) if _d else ''}"
                            elif not match_hist: warning = "⚠️ Chưa có giá mua trong Kho"
                        if not supplier:
                            warning = (warning + " | " if warning else "") + "⚠️ Chưa xác định NCC – chọn Supplier trước khi đặt hàng"
                        if not hidden_cfg: hidden_cfg = {'tax': g_tax, 'end': g_end, 'buy': g_buy, 'vat': g_vat, 'mgmt': g_mgmt, 'pay': g_pay}
                        if repeat and "Repeat order" not in warning:
                            warning = "↻ Repeat order · " + safe_str(repeat.get("po_number")) + (" | " + warning if warning else "")

                        # Giá bán: ưu tiên giá trên PO của khách (doanh thu thật)
                        po_price = r.get("unit_price", 0.0)
                        if po_price > 0:
                            if unit_price > 0 and abs(po_price - unit_price) / unit_price > 0.005:
                                warning = (warning + " | " if warning else "") + f"⚠️ Giá PO {fmt_num(po_price)} ≠ báo giá {fmt_num(unit_price)}"
                            unit_price = po_price
                            ap_vnd = min(ap_vnd, po_price) if (match_hist and ap_vnd > 0) else po_price
                        if ap_vnd == 0: ap_vnd = unit_price
                        if is_true(r.get("ocr")): warning = "🔎 OCR – kiểm tra lại" + (" | " + warning if warning else "")

                        curr_buy_total, curr_ap_total, curr_sell_total = buy_vnd * p_qty, ap_vnd * p_qty, unit_price * p_qty
                        curr_gap = curr_sell_total - curr_ap_total
                        m_end = round(curr_ap_total * p_end_, 0); m_buy = round(curr_sell_total * p_buy_, 0)
                        m_mgmt = round(curr_sell_total * p_mgmt_, 0)
                        vpct, tpct = None, None
                        p_cat = safe_str((match_hist or {}).get("category"))
                        if match_hist:   # lấy % VAT / % thuế NK / loại hàng của đúng dòng đó trong báo giá (sửa tay từng dòng)
                            try:
                                cfg_h = get_history_payload(match_hist)
                                it = get_history_line(match_hist, match_hist.get("item_code"))
                                if cfg_h.get("vat_mode") == "buy" and safe_str(it.get("VAT %")) != "": vpct = to_float(it.get("VAT %"))
                                if safe_str(it.get(TAX_PCT_COL)) != "": tpct = to_float(it.get(TAX_PCT_COL))
                                p_cat = p_cat or safe_str(it.get(CAT_COL))
                            except Exception: pass
                        if vpct is None: vpct = float(g_vat)
                        if tpct is None: tpct = p_tax_ * 100
                        m_tax = round(curr_buy_total * tpct / 100.0, 0)
                        m_vat = round(curr_buy_total * vpct / 100.0, 0)
                        if match_hist:
                            h_old_qty = to_float(match_hist.get('qty', 1)) or 1
                            for keyname in ['transportation']:
                                if match_hist.get(keyname) not in [None, ""]:
                                    m_trans = round(to_float(match_hist[keyname]) / h_old_qty * p_qty, 0)
                        if curr_gap > 0: m_pay = round(curr_gap * p_pay_, 0)

                        res_po.append({
                            "✅": False, "No": i + 1, "Cảnh báo": warning,
                            "SKU": lookup_sku(alias_idx, [p_code] + list((r.get("codes") or {}).values()), eff_cust)
                                   or (safe_str((match_hist or match_master or {}).get("sku")).upper()),
                            "Item code": p_code, "Item name": p_name, "SPECS": p_specs, "Q'ty": float(p_qty),
                            "Báo giá nguồn": safe_str((match_hist or {}).get("quote_no")),
                            "Giá báo giá(VND)": to_float((match_hist or {}).get("unit_price")) if match_hist else None,
                            "Chênh PO-BG(VND)": float(unit_price) - to_float(match_hist.get("unit_price")) if match_hist and to_float(match_hist.get("unit_price")) > 0 else None,
                            CAT_COL: p_cat if p_cat in PRODUCT_CATS else guess_category({"SKU": safe_str((match_hist or match_master or {}).get("sku"))}),
                            "Buying price(RMB)": float(buy_rmb), "Exchange rate": float(ex_rate), "Buying price(VND)": float(buy_vnd),
                            "AP price(VND)": float(ap_vnd), "Unit price(VND)": float(unit_price),
                            "Total buying price(rmb)": 0.0, "Total buying price(VND)": 0.0,
                            "AP total price(VND)": 0.0, "Total price(VND)": 0.0, "GAP": 0.0,
                            "Import tax(%)": float(m_tax), "End user(%)": float(m_end), "Buyer(%)": float(m_buy),
                            "VAT": float(m_vat), "VAT %": float(vpct), TAX_PCT_COL: float(tpct), "Management fee(%)": float(m_mgmt), "Transportation": float(m_trans),
                            "Payback(%)": float(m_pay), "Profit(VND)": 0.0, "Profit(%)": "",
                            "Supplier": supplier, "Leadtime": leadtime, "_hidden_cfg": json.dumps(hidden_cfg),
                            # báo giá nguồn của dòng (để đánh dấu item TRÚNG khi lưu PO khách)
                            "_quote_no": (_fq["quote_no"] if _fq else safe_str(match_hist.get("quote_no"))
                                          if match_hist and not safe_str(match_hist.get("history_id")).startswith("IMP-") else "")
                        })

                    clear_po_outputs()
                    st.session_state.pop("_po_edit_identity",None)
                    if _fq and _fq.get("po_no"): st.session_state["_po_edit_identity"]=(eff_cust,_fq["po_no"])
                    st.session_state.po_main_df = clean_po_items(pd.DataFrame((_fq or {}).get("saved_full") or res_po))
                    st.session_state["_po_load_msgs"] = msgs   # giữ thông báo (vd kết quả OCR) sau khi tải lại trang
                    file_po = next((p for p in df_po["po_no"] if p), "")
                    if file_po: st.session_state["_pending_po_no"] = file_po
                    file_date = po_file_date(df_po["po_date"]) if "po_date" in df_po.columns else None
                    if file_date: st.session_state["_pending_po_date"] = file_date
                    if eff_cust != cust_name: st.session_state["_pending_po_cust"] = eff_cust
                    if _fq:
                        st.session_state["_po_quote_ref"] = _fq["quote_no"]
                        msgs.append(f"📋 Từ báo giá {_fq['quote_no']} ({eff_cust}): {len(res_po)} item – giá bán theo báo giá, giá mua gần nhất trong Kho. "
                                    + ("Nhập Số PO rồi bấm ✅ XÁC NHẬN PO, hoặc 🏭 Đặt hàng NCC." if not _fq.get("po_no") else
                                       "Kiểm tra rồi bấm ✅ XÁC NHẬN PO (hoặc chỉ 🏭 Đặt hàng NCC)."))
                        st.session_state["_po_load_msgs"] = msgs
                    bump_po_editor()
                    st.toast(f"✅ Đã load PO: {len(res_po)} dòng hàng!", icon="🔥")
                    st.rerun()
            except Exception as e: st.error(f"Lỗi: {e}")

    st.session_state.po_main_df = clean_po_items(st.session_state.po_main_df)
    # --- 4. HIỂN THỊ & EDIT ---
    if not st.session_state.po_main_df.empty:
        for m in st.session_state.get("_po_load_msgs", []): (st.info if m.startswith("🔎") else st.warning)(m)
        cols_show = ["✅", "No", "Cảnh báo", "Item code", "Item name", "SPECS", CAT_COL,
                     "Q'ty", "Exchange rate", "Buying price(RMB)", "Total buying price(rmb)",
                     "Buying price(VND)", "Total buying price(VND)",
                     "AP price(VND)", "AP total price(VND)", "Unit price(VND)", "Báo giá nguồn", "Giá báo giá(VND)", "Chênh PO-BG(VND)", "Total price(VND)", "GAP",
                     "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)",
                     "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"]
        for c in cols_show:
            if c not in st.session_state.po_main_df.columns: st.session_state.po_main_df[c] = ""

        st.session_state.po_main_df = recalculate_po_logic_final(st.session_state.po_main_df)
        df_show = st.session_state.po_main_df[cols_show].copy()

        cols_fmt_vnd = ["Giá báo giá(VND)", "Chênh PO-BG(VND)", "Buying price(VND)", "Total buying price(VND)",
                        "AP price(VND)", "AP total price(VND)", "Unit price(VND)",
                        "Total price(VND)", "GAP", "End user(%)", "Buyer(%)",
                        "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)", "Profit(VND)"]
        cols_fmt_rmb = ["Exchange rate", "Buying price(RMB)", "Total buying price(rmb)"]
        df_show["Q'ty"] = df_show["Q'ty"].apply(fmt_num)
        for c in cols_fmt_vnd:
            df_show[c] = df_show[c].apply(lambda v: "" if c in ("Giá báo giá(VND)", "Chênh PO-BG(VND)") and (v is None or pd.isna(v) or v == "") else local_fmt_vnd(v))
        for c in cols_fmt_rmb: df_show[c] = df_show[c].apply(local_fmt_rmb)

        total_row = {"No": "TOTAL", "Item code": "", "Item name": ""}
        sum_cols = ["Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Buying price(VND)",
                    "Total buying price(VND)", "AP price(VND)", "AP total price(VND)", "Unit price(VND)",
                    "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                    "Transportation", "Payback(%)", "Profit(VND)"]
        numeric_sums = {c: st.session_state.po_main_df[c].apply(local_parse_money).sum() for c in sum_cols}
        for c in sum_cols:
            if c in cols_fmt_rmb: total_row[c] = local_fmt_rmb(numeric_sums[c])
            elif c == "Q'ty": total_row[c] = fmt_num(numeric_sums[c])
            else: total_row[c] = local_fmt_vnd(numeric_sums[c])
        t_prof, t_rev = numeric_sums["Profit(VND)"], numeric_sums["Total price(VND)"]
        total_po_val = t_rev
        total_row["Profit(%)"] = f"{(t_prof/t_rev)*100:.1f}%" if t_rev > 0 else "0%"
        po_tax = estimate_after_tax(st.session_state.po_main_df.to_dict("records"))
        bad_ap = ap_over_rows(st.session_state.po_main_df)
        if bad_ap: st.error(f"🔴 Dòng {', '.join(bad_ap)}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.")
        df_show["No"] = df_show["No"].astype(str)
        df_show = pd.concat([df_show, pd.DataFrame([total_row])], ignore_index=True)

        col_cfg = {
            "✅": st.column_config.CheckboxColumn("✅", width="small"),
            "No": st.column_config.TextColumn("No", width="small", disabled=True),
            "Cảnh báo": st.column_config.TextColumn("Cảnh báo", width="medium", disabled=True),
            "Báo giá nguồn": st.column_config.TextColumn("Báo giá nguồn", disabled=True),
            "Giá báo giá(VND)": st.column_config.TextColumn("Giá báo giá(VND)", disabled=True),
            "Chênh PO-BG(VND)": st.column_config.TextColumn("Chênh PO-BG(VND)", disabled=True),
            "Supplier": st.column_config.TextColumn("Supplier", width="medium"),
            "Leadtime": st.column_config.TextColumn("Leadtime", width="small"),
            "Profit(%)": st.column_config.TextColumn("Profit(%)", disabled=True),
            "End user(%)": st.column_config.TextColumn("End User (Tiền)", width="small"),
            "Buyer(%)": st.column_config.TextColumn("Buyer (Tiền)", width="small"),
            "Management fee(%)": st.column_config.TextColumn("Quản lý (Tiền)", width="small"),
            "Transportation": st.column_config.TextColumn("Vận chuyển", width="small"),
            "Import tax(%)": st.column_config.TextColumn("Thuế NK", width="small"),
            "Q'ty": st.column_config.TextColumn("Q'ty", width="small"),
            CAT_COL: st.column_config.SelectboxColumn(CAT_COL, options=PRODUCT_CATS, width="small", help="Loại hàng – để xem doanh số theo loại ở Dashboard"),
        }
        for c in cols_fmt_vnd + cols_fmt_rmb:
            if c not in col_cfg:
                if c in ["Total buying price(VND)", "AP total price(VND)", "Total price(VND)", "GAP", "Profit(VND)", "Total buying price(rmb)"]:
                    col_cfg[c] = st.column_config.TextColumn(c, width="small", disabled=True)
                else: col_cfg[c] = st.column_config.TextColumn(c, width="small")

        _slot_po = sel_slot("po")
        edited_po = st.data_editor(df_show, column_config=col_cfg, width="stretch", height=min(600, 35 * (len(df_show) + 1) + 40), hide_index=True,   # co theo số dòng (user 26/10)
                                   _crm_edit_costs=True,
                                   key=f"po_editor_fix_string_fmt_{st.session_state.get('po_editor_ver', 0)}")

        # Sync Logic
        df_new = edited_po[edited_po["No"] != "TOTAL"].reset_index(drop=True)
        if len(df_new) == len(st.session_state.po_main_df):      # công thức trong ô kiểu Excel (=BUY*1.2, kéo xuống) – tính theo từng dòng
            df_new = df_new.astype(object); n_bad_f = 0
            for i in range(len(df_new)):
                o = st.session_state.po_main_df.iloc[i]
                fv = {"BUY": local_parse_money(o.get("Buying price(VND)", 0)), "RMB": local_parse_money(o.get("Buying price(RMB)", 0)),
                      "RATE": local_parse_money(o.get("Exchange rate", 0)), "AP": local_parse_money(o.get("AP price(VND)", 0)),
                      "UNIT": local_parse_money(o.get("Unit price(VND)", 0)), "QTY": local_parse_money(o.get("Q'ty", 0))}
                for col, key, nd in [("Q'ty", "QTY", 3), ("Buying price(RMB)", "RMB", 2), ("Buying price(VND)", "BUY", 0), ("AP price(VND)", "AP", 0),
                                     ("Unit price(VND)", "UNIT", 0), ("Transportation", "_", 0)]:
                    if col in df_new.columns and is_cell_formula(df_new.at[i, col]):
                        val = eval_cell_formula(df_new.at[i, col], fv)
                        if val is None: df_new.at[i, col] = o.get(col, 0); n_bad_f += 1
                        else: df_new.at[i, col] = round(val, nd); fv[key] = round(val, nd)
            if n_bad_f: st.toast(f"{n_bad_f} ô có công thức không hiểu – giữ số cũ. Dùng: BUY, RMB, RATE, AP, UNIT, QTY", icon="⚠️")
        if len(df_new) == len(st.session_state.po_main_df):
            has_change = False
            if "✅" in df_new.columns:
                st.session_state.po_main_df["✅"] = [is_true(v) for v in df_new["✅"].tolist()]
            if CAT_COL in df_new.columns:   # loại hàng sửa tay (chữ, không cần tính lại)
                st.session_state.po_main_df[CAT_COL] = [safe_str(v) for v in df_new[CAT_COL].tolist()]
            for i, row_n in df_new.iterrows():
                row_o = st.session_state.po_main_df.iloc[i]
                n_qty, n_buy, n_unit = local_parse_money(row_n["Q'ty"]), local_parse_money(row_n["Buying price(VND)"]), local_parse_money(row_n["Unit price(VND)"])
                n_rmb, n_ap = local_parse_money(row_n["Buying price(RMB)"]), local_parse_money(row_n["AP price(VND)"])
                n_rate=local_parse_money(row_n.get("Exchange rate",row_o.get("Exchange rate",0)))
                if abs(n_rate-local_parse_money(row_o.get("Exchange rate",0)))>0.0001:
                    st.session_state.po_main_df.at[i,"Exchange rate"]=n_rate
                    if n_rmb>0:n_buy=round(n_rmb*n_rate,0)
                    has_change=True
                o_qty, o_buy, o_unit = local_parse_money(row_o["Q'ty"]), local_parse_money(row_o["Buying price(VND)"]), local_parse_money(row_o["Unit price(VND)"])
                o_rmb, o_ap = local_parse_money(row_o["Buying price(RMB)"]), local_parse_money(row_o["AP price(VND)"])
                if (abs(n_qty-o_qty)>0.001) or (abs(n_buy-o_buy)>10) or (abs(n_unit-o_unit)>10) or (abs(n_rmb-o_rmb)>0.1) or (abs(n_ap-o_ap)>10):
                    for col, v in [("Q'ty", n_qty), ("Buying price(VND)", n_buy), ("Unit price(VND)", n_unit), ("Buying price(RMB)", n_rmb), ("AP price(VND)", n_ap)]:
                        st.session_state.po_main_df.at[i, col] = v
                    try:
                        cfg = json.loads(row_o.get("_hidden_cfg", "{}") or "{}") or {'tax': g_tax, 'end': g_end, 'buy': g_buy, 'vat': g_vat, 'mgmt': g_mgmt, 'pay': g_pay}
                        if abs(n_qty-o_qty) > 0.001:
                            ratio = n_qty / o_qty if o_qty > 0 else 1
                            for sc in ["Transportation", "End user(%)", "Buyer(%)", "Management fee(%)"]:
                                st.session_state.po_main_df.at[i, sc] = round(local_parse_money(row_o.get(sc, 0)) * ratio, 0)
                        # Thuế NK & VAT chi phí tính trên GIÁ MUA -> đổi SL hoặc giá mua đều phải tính lại
                        t_pct = row_o.get(TAX_PCT_COL)
                        t_pct = to_float(cfg.get('tax', g_tax)) if t_pct is None or safe_str(t_pct) == "" else to_float(t_pct)
                        st.session_state.po_main_df.at[i, "Import tax(%)"] = round((n_buy * n_qty) * t_pct / 100.0, 0)
                        st.session_state.po_main_df.at[i, "VAT"] = round((n_buy * n_qty) * to_float(row_o.get("VAT %", g_vat)) / 100.0, 0)
                    except: pass
                    has_change = True
                for k in ["Transportation", "VAT", "Import tax(%)", "End user(%)", "Buyer(%)", "Payback(%)", "Management fee(%)"]:
                    val_n, val_o = local_parse_money(row_n[k]), local_parse_money(row_o.get(k, 0))
                    if abs(val_n - val_o) > 10:
                        st.session_state.po_main_df.at[i, k] = val_n; has_change = True
                for k in ["Item code", "Item name", "SPECS", "Supplier", "Leadtime"]:
                    if safe_str(row_n[k]) != safe_str(row_o.get(k, "")):
                        st.session_state.po_main_df.at[i, k] = safe_str(row_n[k]); has_change = True
            if has_change:
                st.session_state.po_main_df = recalculate_po_logic_final(st.session_state.po_main_df)
                st.rerun()

        _po = st.session_state.po_main_df
        _po_sel = _po["✅"].apply(is_true) if "✅" in _po.columns else pd.Series(False, index=_po.index)
        def _po_del():
            q = _po[~_po_sel].reset_index(drop=True); q["No"] = range(1, len(q) + 1)
            st.session_state.po_main_df = q; bump_po_editor(); st.rerun()
        def _po_copy():
            dup = _po[_po_sel].copy(); dup["✅"] = False
            q = pd.concat([_po.assign(**{"✅": False}), dup], ignore_index=True); q["No"] = range(1, len(q) + 1)
            st.session_state.po_main_df = recalculate_po_logic_final(q); bump_po_editor(); st.rerun()
        selection_bar(int(_po_sel.sum()), "sel_po", on_delete=_po_del, on_copy=_po_copy, what="dòng", need_pw=False, slot=_slot_po,
                      total=len(_po),
                      on_clear=set_ticks("po_editor_ver", before=lambda on: st.session_state.po_main_df.__setitem__("✅", on)))
        total_box("Tổng cộng (VND)", local_fmt_vnd(total_po_val))

        # --- CÁC HÀM LƯU (dùng chung cho nút riêng lẻ & nút XÁC NHẬN PO) ---
        cols_ncc = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                    "Buying price(VND)", "Total buying price(VND)", "Supplier"]
        cols_kh = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Unit price(VND)", "Total price(VND)", "Leadtime"]
        cols_cost = ["No", "Item code", "Item name", "SPECS", "Q'ty", "Buying price(RMB)", "Total buying price(rmb)", "Exchange rate",
                     "Buying price(VND)", "Total buying price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT",
                     "Transportation", "Management fee(%)", "Profit(%)"]
        now = datetime.combine(po_date, datetime.now().time())   # ngày PO thật (doanh số / ETA / thư mục Drive theo ngày này)
        curr_year = now.strftime("%Y"); curr_month = now.strftime("%m"); today_s = now.strftime("%d/%m/%Y")

        def _same_po(r, field="po_number"):
            return safe_str(r.get(field)).upper() == st.session_state["po_no_input"].upper() and safe_str(r.get("customer")).lower() == str(cust_name).lower()

        def po_already_saved():
            return any(_same_po(r) for r in fetch_all_rows("db_customer_orders"))

        def _wb_from(df_part, cols, title, total_vals, head=()):
            wb = Workbook(); ws = wb.active; ws.title = title
            for h in head: ws.append(h)
            ws.append(cols)
            d = df_part.copy()
            for c in cols:
                if c not in d.columns: d[c] = ""
            for r in d[cols].to_dict('records'): ws.append(list(r.values()))
            ws.append(total_vals)
            out = io.BytesIO(); wb.save(out); out.seek(0); return out

        def save_customer_po(track=True):
            curr_po = st.session_state["po_no_input"]; df = st.session_state.po_main_df
            old_ids = [r["id"] for r in fetch_all_rows("db_customer_orders") if _same_po(r) and r.get("id") is not None]
            if old_ids: supabase.table("db_customer_orders").delete().in_("id", old_ids).execute()
            db_recs = []
            _owner = sales_of(sales_periods(load_sales_assignments()[0]), cust_name, now.date())   # Sales phụ trách lúc đặt PO (ghi lại)
            for r in df.to_dict('records'):
                db_recs.append({"po_number": curr_po, "customer": cust_name, "order_date": today_s,
                                "item_code": r.get("Item code", ""), "item_name": r.get("Item name", ""), "specs": r.get("SPECS", ""),
                                "qty": to_float(r.get("Q'ty", 0)), "unit_price": to_float(r.get("Unit price(VND)", 0)),
                                "total_price": to_float(r.get("Total price(VND)", 0)), "eta": calc_eta(now, r.get("Leadtime", 0)),
                                "category": safe_str(r.get(CAT_COL)), "created_by": CURRENT_USER["username"],
                                "quote_ref": safe_str(r.get("_quote_no")), "sales_owner": _owner})
            db_insert("db_customer_orders", db_recs)
            if db_recs:   # Telegram: KHÔNG ghi giá trị tiền (nhóm có thể có người không được xem giá bán)
                _etas = sorted(d for d in (parse_date(x["eta"]) for x in db_recs) if d)
                tg_event(f"po:{cust_name}:{curr_po}", f"{'✏️ Sửa' if old_ids else '🆕 PO mới'} <b>{tg_esc(curr_po)}</b> · {tg_esc(cust_name)} · "
                         f"{len(db_recs)} mặt hàng" + (f" · giao trước {_etas[0]:%d/%m}" if _etas else "")
                         + (f" · Sales {tg_esc(_owner)}" if _owner else ""), "po")
            try:       # PO từ báo giá của dự án -> dự án tự gắn số PO + chuyển giai đoạn 'Có PO'
                for _p in prj_projects_for_quotes(fetch_all_rows("crm_projects"), {x["quote_ref"] for x in db_recs}):
                    prj_link(_p.get("project_code"), "po_refs", curr_po, "5. Có PO", "PO")
            except Exception: pass
            try: record_quote_wins(cust_name, curr_po, df, CURRENT_USER["username"])   # item của báo giá -> TRÚNG (số PO, SL)
            except Exception: pass
            path_list = ["PO_KHACH_HANG", curr_year, str(cust_name), curr_month, safe_fname(curr_po)]
            # Form PO CHUẨN (user 24/10): mọi kiểu PO của khách (Excel / PDF / ảnh) -> 1 form cố định: khách, địa chỉ, số PO + bảng hàng
            crow = next((c for c in cust_db.to_dict("records") if safe_str(c.get("short_name")) == str(cust_name)), {}) if not cust_db.empty else {}
            std = build_po_standard_wb({"short": cust_name, "name": safe_str(crow.get("eng_name")) or safe_str(crow.get("vn_name")),
                                        "address": safe_str(crow.get("address_1"))}, curr_po, now.strftime("%d/%m/%Y"),
                                       [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("SPECS"), "qty": r.get("Q'ty"),
                                         "price": r.get("Unit price(VND)"), "note": safe_str(r.get("Note"))} for r in df.to_dict("records")])
            lnk, _ = upload_to_drive_structured(io.BytesIO(std), path_list, f"PO_{safe_fname(curr_po)}_{safe_fname(cust_name)}.xlsx")
            st.session_state["_po_std_file"] = (f"PO_{safe_fname(curr_po)}_{safe_fname(cust_name)}.xlsx", std)
            for up_file in (uploaded_files or []):   # Lưu PDF/ảnh/Excel gốc của PO
                try: upload_to_drive_structured(io.BytesIO(up_file.getvalue()), path_list, up_file.name)
                except Exception: pass
            if uploaded_files:                        # file PO gốc của khách = chứng từ -> kho Hóa đơn & Chứng từ (gắn PO / khách / pháp nhân)
                try:
                    _ok, _err = doc_link_po([curr_po], uploaded_files, "PO khách hàng", cust_name, curr_po, now.date(),
                                            sum(to_float(r.get("Total price(VND)")) for r in df.to_dict("records")))
                    if _err: st.session_state["_po_doc_err"] = f"File PO gốc {_err}"
                except Exception as _e: st.session_state["_po_doc_err"] = f"File PO gốc chưa vào kho chứng từ: {str(_e)[:200]}"
            if track:   # 'Chỉ lưu doanh số' (PO không qua báo giá / PO cũ): bỏ tracking + đếm ngược
                upsert_tracking(curr_po, cust_name, "KH", "Waiting", max_eta(df["Leadtime"].tolist()))
                try: follow_from_crm_po(curr_po, cust_name, df, now.date())   # PO theo quy trình cũng vào bảng đếm ngược giao hàng
                except Exception as _e: st.session_state["_follow_err"] = str(_e)[:300]   # chưa chạy SQL -> không chặn lưu PO
            return lnk, bool(old_ids)

        def create_supplier_pos():
            curr_po = st.session_state["po_no_input"]; df = st.session_state.po_main_df.copy()
            missing = po_missing_suppliers(df)
            if missing: raise ValueError("Thiếu nhà cung cấp tại dòng " + ", ".join(missing) + ". Điền cột Supplier trước khi đặt hàng.")
            df["Supplier"] = df["Supplier"].apply(lambda s: safe_str(s).strip().upper())
            all_supp = fetch_all_rows("db_supplier_orders")
            olds = [r for r in all_supp if safe_str(r.get("customer_po")).upper() == curr_po.upper() and safe_str(r.get("customer")).lower() == str(cust_name).lower()]
            keep = {safe_str(r.get("supplier")).upper(): safe_str(r.get("po_number")) for r in olds if safe_str(r.get("po_number"))}
            # Số PO NCC theo thứ tự (user 26/10): <mã NCC>-<mã đơn chung>-<i>-<n>. Lưu lại PO: giữ mã đơn chung; số NCC đổi thì i/n đổi theo
            trk_all = fetch_all_rows("crm_tracking")
            taken = {safe_str(r.get("po_number")).upper() for r in all_supp} | {safe_str(r.get("po_no")).upper() for r in trk_all}
            cores = {m[2] for m in (PN_SEQ_RE.fullmatch(x) for x in taken) if m}
            old_core = next((m[2] for m in (PN_SEQ_RE.fullmatch(v.upper()) for v in keep.values()) if m), None)
            core = old_core or pn_core_new(cores)
            sups = {safe_str(r.get("short_name")).upper(): r for r in fetch_all_rows("crm_suppliers")}
            groups = list(df.groupby("Supplier")); n_sup = len(groups)
            old_ids = [r["id"] for r in olds if r.get("id") is not None]
            if old_ids: supabase.table("db_supplier_orders").delete().in_("id", old_ids).execute()
            tmpl = template_bytes("QUOTE-APL")   # form PO NCC = form báo giá APL (user 26/10)
            created, outs = [], []
            for idx, (supp_name, group) in enumerate(groups, 1):
                srow = sups.get(supp_name, {})
                code = safe_str(srow.get("supp_code")).upper() or re.sub(r"[^A-Z0-9]", "", supp_name)[:6] or "NCC"
                old = keep.get(supp_name, "")
                if old and not PN_SEQ_RE.fullmatch(old.upper()): ncc_po = old            # số cũ dạng khác (P26-…, {PO}-{NCC}): giữ nguyên
                else:
                    ncc_po = pn_seq(code, core, idx, n_sup)
                    if old and old.upper() != ncc_po:                                     # đổi i/n -> đổi luôn số trên tracking (giữ trạng thái)
                        db_update("crm_tracking", {"po_no": ncc_po}, "po_no", old); st.session_state["_ncc_renum"] = True
                taken.add(ncc_po)
                recs = [{"po_number": ncc_po, "customer_po": curr_po, "customer": cust_name, "supplier": supp_name, "order_date": today_s,
                         "item_code": r.get("Item code", ""), "item_name": r.get("Item name", ""), "specs": r.get("SPECS", ""),
                         "qty": to_float(r.get("Q'ty")), "buying_price_rmb": to_float(r.get("Buying price(RMB)")),
                         "total_rmb": to_float(r.get("Total buying price(rmb)")), "exchange_rate": to_float(r.get("Exchange rate")),
                         "buying_price_vnd": to_float(r.get("Buying price(VND)")), "total_vnd": to_float(r.get("Total buying price(VND)")),
                         "leadtime": safe_str(r.get("Leadtime")), "eta": calc_eta(now, r.get("Leadtime", 0))} for r in group.to_dict('records')]
                db_insert("db_supplier_orders", recs)
                rmb = group["Buying price(RMB)"].apply(to_float).sum() > 0
                data = None
                if tmpl:
                    try:
                        lts = [safe_str(x) for x in group["Leadtime"].tolist() if safe_str(x)] if "Leadtime" in group.columns else []
                        data = fill_supplier_po(tmpl, "APL", ncc_po,
                            {"short": supp_name, "name": safe_str(srow.get("eng_name")) or safe_str(srow.get("vn_name")) or supp_name,
                             "address": safe_str(srow.get("address_1")), "contact": safe_str(srow.get("contact_person")), "phone": safe_str(srow.get("phone"))},
                            [{"name": r.get("Item name"), "code": r.get("Item code"), "specs": r.get("SPECS"), "qty": to_float(r.get("Q'ty")), "unit": "EA",
                              "price": to_float(r.get("Buying price(RMB)" if rmb else "Buying price(VND)"))} for r in group.to_dict("records")],
                            "CNY" if rmb else "VND", leadtime=max(lts, key=leadtime_days) if lts else "")
                    except Exception as e: st.session_state["_ncc_form_err"] = str(e)[:200]
                if data is None:                                                          # chưa có form QUOTE-APL -> file bảng đơn giản
                    data = _wb_from(group, cols_ncc, "PO NCC", ["TOTAL", "", "", "", group["Q'ty"].apply(to_float).sum(), "",
                                    group["Total buying price(rmb)"].apply(to_float).sum(), "", "", group["Total buying price(VND)"].apply(to_float).sum(), ""],
                                    head=[["PO No.", ncc_po, "", "Date", today_s], [PO_NCC_NOTE], []]).getvalue()
                fname = f"{safe_fname(ncc_po)}.xlsx"
                try:
                    link = store_supplier_po_file(ncc_po,supp_name,curr_po,cust_name,fname,data)
                except Exception as e:
                    link = ""; st.session_state["_ncc_drive_err"] = str(e)[:200]
                upsert_tracking(ncc_po, supp_name, "NCC", ORDER_WAIT, max_eta(group["Leadtime"].tolist()))   # chờ xác nhận đã đặt (≤ 24h)
                created.append(f"{supp_name}: {ncc_po}")
                text = supplier_po_text(group.to_dict('records'),rmb)
                txt_folder = ""
                try:
                    txt_folder, txt_id = upload_to_drive_structured(io.BytesIO(text.encode('utf-8')),supplier_po_path(supp_name,curr_po),f"{safe_fname(ncc_po)}.txt",public=False)
                    if not txt_id: raise RuntimeError("Không nhận được file ID")
                except Exception as e: st.warning(f"TXT chưa lưu Drive, hãy tải về và thử lại: {str(e)[:150]}")
                outs.append({"supplier": supp_name, "po": ncc_po, "fname": fname, "data": data, "link": link,"text":text,"folder":txt_folder,"customer_po":curr_po,"customer":cust_name})
            st.session_state["_ncc_out"] = outs          # link Drive + nút tải file cho từng NCC (hiện dưới các nút Lưu)
            return created

        def save_cost():
            curr_po = st.session_state["po_no_input"]; df = st.session_state.po_main_df
            old_ids = [r["id"] for r in fetch_all_rows("crm_shared_history") if _same_po(r, "quote_no") and r.get("id") is not None]
            if old_ids: supabase.table("crm_shared_history").delete().in_("id", old_ids).execute()
            ts = int(time.time())
            recs_hist = [{"history_id": f"PO_{curr_po}_{ts}_{i}", "date": now.strftime("%Y-%m-%d"), "quote_no": curr_po, "customer": cust_name,
                          "item_code": r.get("Item code", ""), "qty": to_float(r.get("Q'ty", 0)), "unit_price": to_float(r.get("Unit price(VND)", 0)),
                          "total_price_vnd": to_float(r.get("Total price(VND)", 0)), "profit_vnd": to_float(r.get("Profit(VND)", 0)), "config_data": (json.dumps({"full_data":json.loads(df.to_json(orient="records"))},ensure_ascii=False) if i==0 else "{}")}
                         for i, r in enumerate(df.to_dict('records'))]
            db_insert("crm_shared_history", recs_hist)
            tc = {c: df[c].apply(to_float).sum() for c in ["Q'ty", "Buying price(VND)", "Total buying price(VND)", "GAP", "End user(%)", "Buyer(%)",
                                                           "Import tax(%)", "VAT", "Transportation", "Management fee(%)"]}
            out = _wb_from(df, cols_cost, "COST", ["TOTAL", "", "", "", tc["Q'ty"], "", "", "", tc["Buying price(VND)"], tc["Total buying price(VND)"],
                                                    tc["GAP"], tc["End user(%)"], tc["Buyer(%)"], tc["Import tax(%)"], tc["VAT"], tc["Transportation"], tc["Management fee(%)"], ""])
            try: lnk, _ = upload_to_drive_structured(out, ["CHI PHI", curr_year, str(cust_name), curr_month, safe_fname(curr_po)], f"{safe_fname(curr_po)}.xlsx")
            except Exception: lnk = ""
            return lnk

        def check_ready(need_cust=True, need_supplier=False):
            editing=st.session_state.get("_po_edit_identity")
            if editing and editing != (cust_name,st.session_state.get("po_no_input")):
                st.error("Đang sửa PO đã lưu. Dùng Cập nhật số PO khách (mật khẩu + xác nhận) để đổi số đồng bộ; không tạo bản PO trùng."); return False
            if not st.session_state.get("po_no_input"): st.error("Thiếu số PO Khách Hàng!"); return False
            if need_cust and not cust_name: st.error("Chưa chọn Khách hàng!"); return False
            missing = po_missing_suppliers(st.session_state.po_main_df) if need_supplier else []
            if missing:
                st.error("Thiếu nhà cung cấp tại dòng " + ", ".join(missing) + ". Điền cột Supplier trước khi đặt hàng."); return False
            return True

        # --- 5. XÁC NHẬN PO (1 NÚT – ĐÚNG WORKFLOW) ---
        sec("XÁC NHẬN", "Lưu PO", help="Một nút làm hết: lưu PO khách (→ doanh số) + tách & đặt PO cho từng NCC (→ chi phí mua) "
                                         "+ lưu chi phí / lợi nhuận + tạo tracking đếm ngược giao hàng.")
        saved_before = bool(st.session_state.get("po_no_input")) and bool(cust_name) and po_already_saved()
        if saved_before: st.warning(f"⚠️ PO {st.session_state['po_no_input']} của {cust_name} ĐÃ được lưu trước đó.")
        # 4 chức năng (user 26/10 – bỏ "Lưu từng phần"): a) Ghi đè · b) XÁC NHẬN PO · c) Chỉ lưu doanh số · d) Đặt hàng NCC (+ chi phí)
        po_save_menu=st.expander("⋯ Lưu / xuất PO",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small")
        overwrite = po_save_menu.checkbox("Ghi đè nếu PO đã tồn tại", value=False, key="po_overwrite")
        def _blocked():
            if saved_before and not overwrite: st.error("PO đã tồn tại – tick 'Ghi đè' nếu muốn lưu lại."); return True
            return False
        b_all, b_sales, b_ncc = po_save_menu.columns(3)
        if b_all.button("✅ XÁC NHẬN PO (Lưu tất cả)", type="primary", key="btn_confirm_po", width="stretch",
                        help="Lưu PO khách + tách PO NCC + chi phí + tracking"):
            if check_ready(need_supplier=True) and not _blocked():
                try:
                    lnk, _ = save_customer_po(); supps = create_supplier_pos(); save_cost()
                    st.success(f"✅ Đã lưu PO {st.session_state['po_no_input']}: PO khách + {len(supps)} PO NCC ({', '.join(supps)}) + chi phí + tracking!")
                    if lnk: st.markdown(f"📂 [Link File Drive]({lnk}) – form PO chuẩn + file PO gốc của khách")
                    if st.session_state.get("_po_doc_err"): st.warning(f"⚠️ {st.session_state.pop('_po_doc_err')} – thêm tay ở Hóa đơn & Chứng từ.")
                    if st.session_state.get("_po_std_file"):
                        _fn, _fb = st.session_state["_po_std_file"]
                        st.download_button("📥 Tải form PO chuẩn", data=_fb, file_name=_fn, key="dl_po_std",
                                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                except Exception as e: st.error(f"Lỗi lưu PO: {e}")
        if b_sales.button("💰 Chỉ lưu doanh số (không đặt NCC)", key="btn_po_sales_only", width="stretch",
                          help="PO không qua báo giá / PO cũ: chỉ lưu PO khách vào doanh số theo Ngày PO. Không tạo PO NCC, chi phí, tracking."):
            if check_ready() and not _blocked():
                try:
                    _df = st.session_state.po_main_df
                    n0 = int((_df["Unit price(VND)"].apply(to_float) <= 0).sum())
                    lnk, _ = save_customer_po(track=False)
                    st.success(f"✅ Đã lưu PO {st.session_state['po_no_input']} vào doanh số: {len(_df)} dòng · "
                               f"{_df['Total price(VND)'].apply(to_float).sum():,.0f} VND · ngày {today_s}.")
                    if n0: st.warning(f"⚠️ {n0} dòng giá bán = 0 → chưa có doanh số. Sửa cột Unit price rồi lưu lại (ghi đè).")
                    if lnk: st.markdown(f"📂 [Link File Drive]({lnk})")
                except Exception as e: st.error(f"Lỗi lưu PO: {e}")
        if b_ncc.button("🏭 Đặt hàng NCC (link sang chi phí)", key="btn_po_ncc_only", width="stretch",
                        help="Chỉ tách & đặt PO cho từng NCC + lưu chi phí (Dashboard). Không lưu PO khách vào doanh số."):
            if check_ready(need_supplier=True):
                try:
                    supps = create_supplier_pos(); save_cost()
                    st.success(f"✅ Đã đặt {len(supps)} PO NCC ({', '.join(supps)}) + lưu chi phí.")
                except Exception as e: st.error(f"Lỗi đặt NCC: {e}")
        # File PO NCC vừa tạo: link Drive + tải về máy để gửi NCC
        if st.session_state.pop("_ncc_renum", None): st.warning("🔢 Số nhà cung cấp của PO đã đổi → số PO NCC được đánh lại thứ tự. Gửi lại file PO mới cho NCC.")
        if st.session_state.get("_ncc_form_err"): st.warning(f"⚠️ Không điền được form QUOTE-APL ({st.session_state.pop('_ncc_form_err')}) – đã xuất bảng đơn giản.")
        for _o in st.session_state.get("_ncc_out", []):
            if (_o.get("customer_po"),_o.get("customer")) != (st.session_state.get("po_no_input"),cust_name): continue
            f1, f2, f3 = st.columns([3, 1.4, 1.2], vertical_alignment="center")
            f1.markdown(f"🏭 **{_esc(_o['supplier'])}** · PO NCC **{_o['po']}**")
            if _o.get("link"): f2.link_button("📂 Mở Google Drive", _o["link"], width="stretch")
            else: f2.caption("☁️ Chưa lưu được lên Drive")
            f3.download_button("📥 Tải file PO", data=_o["data"], file_name=_o["fname"], key=f"dl_ncc_{_o['po']}", width="stretch",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            st.download_button("📋 Tải nội dung TXT",data=_o.get("text",""),file_name=f"{safe_fname(_o['po'])}.txt",mime="text/plain",key=f"txt_ncc_{_o['po']}")
            if _o.get("folder"): st.link_button("📁 Thư mục Excel + TXT",_o["folder"])
            st.caption(" / ".join(supplier_po_path(_o["supplier"],st.session_state.get("po_no_input",""))))
            if not _o.get("link") and st.button("☁️ Lưu lại PO NCC lên Drive",key=f"retry_ncc_{_o['po']}"):
                try:
                    _o["link"] = store_supplier_po_file(_o["po"],_o["supplier"],st.session_state["po_no_input"],cust_name,_o["fname"],_o["data"])
                    st.toast("Đã lưu PO NCC lên Drive."); st.rerun()
                except Exception as e: st.error(str(e))
            _tr = next((r for r in fetch_all_rows("crm_tracking") if r.get("po_no")==_o["po"] and r.get("order_type")=="NCC"),{})
            if not _tr.get("ordered_at") and st.button("✅ Đã đặt hàng với NCC",key=f"confirm_ncc_out_{_o['po']}"):
                try: confirm_supplier_order(_o["po"]); st.toast("Đã xác nhận đặt hàng."); st.rerun()
                except Exception as e: st.error(str(e))

# =============================================================================
def render_payments():
    """Thanh toán & xuất hoá đơn (trang Hóa đơn & Chứng từ; trước nằm ở Tracking)."""
    df_pay = pd.DataFrame(fetch_all_rows("crm_payments"))
    for c in ["po_no", "partner", "payment_status", "payment_date", "invoice_no", "eta_payment"]:
        if not df_pay.empty and c not in df_pay.columns: df_pay[c] = ""
    df_pay_active = pd.DataFrame()
    if not df_pay.empty:
        df_pay_active = df_pay[~df_pay.apply(lambda r: is_paid_row(r.to_dict()), axis=1)].copy()
        df_pay_active.insert(0, "Hạn TT", df_pay_active["eta_payment"].apply(
            lambda e: deadline_badge(e) if safe_str(e) else "🧾 Chờ xuất hóa đơn"))
    _docs_po = docs_by_po()
    # --- XUẤT HOÁ ĐƠN CUỐI THÁNG: gom đơn đã giao chờ HĐ theo khách -> 1 số HĐ cho nhiều PO ---
    _wait = invoice_waiting(fetch_all_rows("crm_payments"))
    # khung LUÔN hiện (ô nhập không tự biến mất khi hết đơn chờ – tránh mất trạng thái ô đang nhập)
    with st.expander(f"🧾 Xuất hoá đơn cuối tháng – {sum(len(v) for v in _wait.values())} đơn đã giao chờ hoá đơn · {len(_wait)} khách",
                     expanded=bool(_wait) and datetime.now().day >= INVOICE_REMIND_DAY):
        st.caption("Đơn giao xong (có bằng chứng) tự vào đây. Cuối tháng: chọn khách → tick các PO cùng 1 hoá đơn → nhập số + ngày HĐ → "
                   "hạn thanh toán tự tính theo điều khoản của khách.")
        _ic = st.selectbox("Khách hàng", list(_wait), key="inv_cus", format_func=lambda c: f"{c} ({len(_wait[c])} đơn)",
                           placeholder="Không có đơn chờ xuất hoá đơn", disabled=not _wait)
        _rows = _wait.get(_ic, [])
        df_w = pd.DataFrame([{"Chọn": True, "id": r.get("id"), "PO": safe_str(r.get("po_no")), "Ngày giao": safe_str(r.get("delivered_date")),
                              "Giá trị": to_float(r.get("amount")) or None} for r in _rows], columns=["Chọn", "id", "PO", "Ngày giao", "Giá trị"])
        ed_w = st.data_editor(df_w, hide_index=True, width="stretch", key=f"ed_inv_{_ic}", disabled=["id", "PO", "Ngày giao", "Giá trị"],
                              column_config={"id": None, "Chọn": st.column_config.CheckboxColumn("☐", width="small"),
                                             "Giá trị": st.column_config.NumberColumn("Giá trị (VND)", format="localized")})
        i1, i2, i3 = st.columns([2, 1.3, 1], vertical_alignment="bottom")
        _inv_no = i1.text_input("Số hoá đơn", key="inv_no_batch", disabled=not _wait)
        _inv_dt = i2.date_input("Ngày hoá đơn", value=datetime.now().date(), format="DD/MM/YYYY", key="inv_dt_batch", disabled=not _wait)
        _inv_f = st.file_uploader("📎 File hoá đơn * (PDF / XML hoá đơn điện tử) – tự lưu vào Hóa đơn & Chứng từ", accept_multiple_files=True,
                                  key="inv_file_batch", disabled=not _wait)
        _pick = [int(r["id"]) for r in ed_w.to_dict("records") if is_true(r.get("Chọn")) and r.get("id") is not None]
        if i3.button(f"🧾 Xuất HĐ cho {len(_pick)} PO", key="btn_inv_batch", type="primary", disabled=not _pick):
            _pk = [r for r in _rows if r.get("id") in _pick]
            if not _inv_no.strip(): st.error("Nhập số hoá đơn.")
            elif not _inv_f: st.error("📎 Bắt buộc đính kèm file hoá đơn (PDF / XML) – chưa ghi gì.")
            elif not (_dl := doc_link_po([r.get("po_no") for r in _pk], _inv_f, "Hóa đơn GTGT", _ic, _inv_no, _inv_dt,
                                         sum(to_float(r.get("amount")) for r in _pk)))[0]:
                st.error(f"☁️ {_dl[1]} – CHƯA ghi hoá đơn, thử lại.")
            else:
                pay = invoice_batch_payload(_ic, _inv_no, _inv_dt)
                for rid in _pick: db_update("crm_payments", pay, "id", rid)
                tg_event(f"inv:{_ic}:{_inv_no.strip()}", f"🧾 Đã xuất HĐ <b>{tg_esc(_inv_no.strip())}</b> · {tg_esc(_ic)} · {len(_pick)} PO · "
                         f"hạn TT {tg_esc(pay['eta_payment'])}", "po")
                st.success(f"Đã ghi hoá đơn {_inv_no.strip()} cho {len(_pick)} PO – hạn thanh toán {pay['eta_payment']}."); time.sleep(0.5); st.rerun()
    if not df_pay_active.empty:
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown('<span class="crm-eyebrow">CẬP NHẬT THANH TOÁN</span>', unsafe_allow_html=True)
            sel_p = st.selectbox("Chọn PO", df_pay_active['po_no'].unique(), key="sel_po_pay")
            row_p = df_pay_active[df_pay_active['po_no'] == sel_p].iloc[0]
            _due_preview, term_txt = payment_due_date(row_p.get("partner", ""), datetime.now().date())
            st.caption(f"Payment term của {row_p.get('partner', '')}: **{term_txt}** (Master Data → Khách hàng)")
            inv = st.text_input("Số Hóa Đơn", value=safe_str(row_p.get('invoice_no')), key=f"inp_inv_pay_{sel_p}")
            inv_date = st.date_input("Ngày xuất hóa đơn", value=parse_date(row_p.get("invoice_date")) or datetime.now().date(), format="DD/MM/YYYY", key=f"inv_date_pay_{sel_p}")
            ops_p = ["Đợi xuất hóa đơn", "Đợi thanh toán", PAID_STATUS]
            st_p = safe_str(row_p.get('payment_status'))
            new_st_p = st.selectbox("Trạng thái", ops_p, index=ops_p.index(st_p) if st_p in ops_p else 0, key=f"sel_st_pay_{sel_p}")
            paid_day=st.date_input("Ngày nhận thanh toán thực tế",value=parse_date(row_p.get("payment_date")) or vn_now().date(),max_value=vn_now().date(),format="DD/MM/YYYY",key=f"paid_act_{sel_p}")
            st.caption(f"Hạn TT hiện tại: {safe_str(row_p.get('eta_payment')) or '—'}")
            _pdocs = _docs_po.get(po_key(sel_p), [])
            st.caption(f"📎 Chứng từ PO: {doc_po_summary(_pdocs)}")
            _has_inv = lambda no: any(d.get("doc_type") == "Hóa đơn GTGT" and safe_str(d.get("doc_no")).strip() == no for d in _pdocs)
            inv_f = st.file_uploader("📎 File hoá đơn (PDF / XML) – bắt buộc khi ghi số HĐ mới; tự lưu vào Hóa đơn & Chứng từ",
                                     accept_multiple_files=True, key=f"inv_file_pay_{sel_p}")

            if st.button("💾 LƯU & CẬP NHẬT", key="btn_sv_pay"):
                _need_f = new_st_p != "Đợi xuất hóa đơn" and inv.strip() and not _has_inv(inv.strip())
                if new_st_p != "Đợi xuất hóa đơn" and not inv.strip():
                    st.error("Nhập Số Hóa Đơn trước khi chuyển sang 'Đợi thanh toán'!")
                elif _need_f and not inv_f:
                    st.error("📎 Bắt buộc đính kèm file hoá đơn (PDF / XML) cho số HĐ này – chưa lưu gì.")
                elif inv_f and not (_dl := doc_link_po([sel_p], inv_f, "Hóa đơn GTGT", row_p.get("partner", ""), inv.strip(), inv_date,
                                                       to_float(row_p.get("amount"))))[0]:
                    st.error(f"☁️ {_dl[1]} – CHƯA lưu, thử lại.")
                else:
                    load_p = {"invoice_no": inv.strip(), "payment_status": new_st_p}
                    if new_st_p != "Đợi xuất hóa đơn":
                        # Hạn thanh toán = ngày hóa đơn + payment term của khách
                        load_p["invoice_date"] = inv_date.strftime("%d/%m/%Y")
                        load_p["eta_payment"] = payment_due_date(row_p.get("partner", ""), inv_date)[0].strftime("%d/%m/%Y")
                    load_p["payment_date"] = paid_day.strftime("%d/%m/%Y") if new_st_p == PAID_STATUS else ""
                    db_update("crm_payments", load_p, "po_no", sel_p)
                    st.success("Đã lưu! (Nếu 'Đã nhận', đơn sẽ chuyển sang Tab Lịch Sử)")
                    time.sleep(1.0)
                    st.rerun()

            with st.popover("🗑 Xóa dòng này"):
                pw = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="pw_del_pay")
                if st.button("Xác nhận xóa", key="btn_del_pay", type="primary"):
                    if verify_password(pw):
                        supabase.table("crm_payments").delete().eq("po_no", sel_p).execute(); st.rerun()
                    else: st.error("Sai mật khẩu!")
        with c2:
            st.dataframe(df_pay_active.drop(columns=[c for c in ["id", "created_at"] if c in df_pay_active.columns]), width="stretch", hide_index=True)
    else:
        st.success("👏 Tuyệt vời! Không còn đơn nào nợ tiền/chưa xử lý.")

# --- TAB 5: TRACKING & PAYMENT (PHIÊN BẢN FINAL - TỰ ĐỘNG CHUYỂN LỊCH SỬ) ---
# =============================================================================
def po_follow_groups(rows, today=None):
    """One order per customer + PO; partial deliveries remain open."""
    grouped = {}
    for row in rows:
        key = (safe_str(row.get("customer")).strip(), safe_str(row.get("po_no")).strip())
        if not key[1]: key += (row.get("id"),)
        grouped.setdefault(key, []).append(row)
    result = []
    for key, items in grouped.items():
        pending = [r for r in items if follow_status(r, today)[0] not in ("done", "late")]
        deadlines = [parse_po_date(r.get("deadline")) for r in pending or items]
        deadlines = [d for d in deadlines if d]
        base = dict(items[0], deadline=min(deadlines).isoformat() if deadlines else "",
                    status="open" if pending else "delivered")
        lv, label, days = follow_status(base, today)
        if not pending:
            delivered = [parse_po_date(r.get("delivered_date")) for r in items]
            delivered = [d for d in delivered if d]
            late = max((follow_status(r,today)[2] or 0 for r in items),default=0)
            lv = "late" if late > 0 else "done"
            label = (f"Đã giao {max(delivered):%d/%m/%Y}" if delivered else "Đã giao") + (f" · trễ tối đa {late} ngày" if late > 0 else "")
        result.append(dict(key=key, items=items, pending=len(pending), level=lv, label=label,
                           days=days, deadline=min(deadlines) if deadlines else None,
                           status=(f"Đã giao một phần ({len(items)-len(pending)}/{len(items)})" if pending and len(pending)<len(items)
                                   else "Cần giao" if pending else "Đã giao")))
    return result

def render_po_follow():
    import datetime as _dt
    rows, err = po_follow_rows()
    today = _dt.date.today()
    f_l, f_r = st.columns([3, 2], vertical_alignment="bottom")
    with f_l:
        sec("TRACKING · ĐẾM NGƯỢC GIAO HÀNG", "PO cần giao",
            help=f"Mọi PO đang mở ở 1 chỗ: PO có sẵn (đồng bộ từ file theo dõi PO, KHÔNG cần báo giá) + PO xác nhận trong app. "
                 f"Hạn giao = ngày PO + {FOLLOW_LEAD_DAYS} ngày (sửa được ở cột Hạn giao). Màu càng gắt càng gần hạn. "
                 f"Chọn số PO để xem item và cập nhật giao hàng; giao sau hạn app ghi rõ trễ bao nhiêu ngày.")
    with f_r, toolbar():
        q = search_box("pf_q", "Tìm PO, khách, mã, tên hàng…", width=260)
        with st.popover("⟳ Đồng bộ PO", help="Lấy PO mới từ file theo dõi PO (Google Sheet / Excel)"):
            link = st.text_input("Link Google Sheet / Drive", value=safe_str(st.secrets.get("po_follow_sheet", "")) if hasattr(st, "secrets") else "",
                                 placeholder=PO_FOLLOW_SHEET, key="pf_link") or PO_FOLLOW_SHEET
            c1, c2 = st.columns(2)
            win = c1.number_input("Lấy PO trong (ngày gần nhất)", 1, 365, FOLLOW_WINDOW_DAYS, key="pf_win")
            lead = c2.number_input("Hạn giao = ngày PO +", 1, 365, FOLLOW_LEAD_DAYS, key="pf_lead")
            up = st.file_uploader("Hoặc file Excel", type=["xlsx", "xlsm"], key="pf_up")
            if st.button("⟳ Đồng bộ ngay", key="btn_pf_sync", type="primary", width="stretch"):
                data, e = (up.getvalue(), "") if up else fetch_google_sheet_xlsx(link)
                if not data: st.error(e)
                else:
                    try:
                        with st.spinner("Đang đọc file PO…"):
                            lines, info = read_po_follow(data, int(win), int(lead))
                            n_ins, n_upd = follow_save_lines(lines, rows)
                        st.session_state["_pf_msg"] = (f"Đồng bộ xong: {len(lines)} dòng PO trong {int(win)} ngày gần nhất "
                                                       f"({', '.join(f'{s}: {n}' for s, n in info['sheets']) or 'không có sheet tháng phù hợp'}) · "
                                                       f"thêm mới {n_ins} · cập nhật {n_upd}" + (f" · {info['no_date']} dòng thiếu ngày PO" if info["no_date"] else ""))
                        st.rerun()
                    except Exception as ex: st.error(f"Không đọc được file PO: {str(ex)[:300]}")
    if st.session_state.get("_pf_msg"): st.toast(st.session_state.pop("_pf_msg"), icon="✅")
    if st.session_state.get("_follow_err"):
        st.caption(f"⚠️ PO vừa xác nhận chưa vào được bảng đếm ngược: {st.session_state.pop('_follow_err')}")
    if err:
        st.caption(f"⚠️ Chưa đọc được bảng đếm ngược ({err}). Nếu là lần đầu: chạy lại SUPABASE_MIGRATION.sql trong Supabase.")
        return
    if not rows:
        st.caption("Chưa có PO nào – bấm ⟳ Đồng bộ PO để lấy PO từ file theo dõi."); return

    for r in rows: r["_lv"], r["_lbl"], r["_n"] = follow_status(r, today)
    open_rows = [r for r in rows if r["_lv"] not in ("done", "late")]
    order_groups = po_follow_groups(rows, today)
    cnt = collections.Counter(g["level"] for g in order_groups if g["pending"])
    chips = [("overdue", "⛔ Quá hạn"), ("today", "🔴 Hạn hôm nay"), ("crit", "🔴 1–3 ngày"), ("high", "🟠 4–7 ngày"),
             ("mid", "🟡 8–14 ngày"), ("ok", "🟢 > 14 ngày"), ("none", "⚪ Chưa có hạn")]
    late_n = sum(1 for g in order_groups if not g["pending"] and any(r["_lv"] == "late" for r in g["items"]))
    html = "".join(f'<span class="crm-chip" style="background:{FOLLOW_LEVELS[k][0]};color:{FOLLOW_LEVELS[k][1]};border-color:{FOLLOW_LEVELS[k][0]}">'
                   f'{t}: <b>{cnt[k]}</b></span>' for k, t in chips if cnt[k])
    html += f'<span class="crm-chip">Đã giao: <b>{sum(not g["pending"] for g in order_groups)}</b>' + (f' (trễ {late_n})' if late_n else "") + " PO</span>"
    st.markdown(f'<div class="crm-chips">{html}</div>', unsafe_allow_html=True)

    v1, v2 = st.columns([2, 3], vertical_alignment="bottom")
    view = v1.radio("Hiển thị", ["Chưa giao", "Đã giao", "Tất cả"], horizontal=True, key="pf_view", label_visibility="collapsed")
    custs = sorted({safe_str(r.get("customer")) for r in rows if safe_str(r.get("customer"))}, key=str.lower)
    cust_f = v2.multiselect("Khách", custs, key="pf_cust", placeholder="Lọc theo khách…", label_visibility="collapsed")
    _mine = globals().get("MY_CUSTOMERS") or []
    only_mine = st.toggle(f"👤 Khách của tôi ({len(_mine)} khách)", value=bool(_mine), key="pf_mine", disabled=not _mine,
                          help="Chỉ hiện PO của khách bạn đang phụ trách (gán ở Master data › Khách hàng › ⋯ › 👤 Gán Sales)") if _mine else False
    chosen_groups = [g for g in order_groups if (g["pending"] if view == "Chưa giao" else not g["pending"] if view == "Đã giao" else True)]
    show = [r for g in chosen_groups for r in g["items"]]
    if cust_f: show = [r for r in show if safe_str(r.get("customer")) in cust_f]
    if only_mine: show = [r for r in show if any(customer_match(c, r.get("customer")) for c in _mine)]
    if q:
        kw = norm_key(q); show = [r for r in show if kw in norm_key(" ".join(safe_str(r.get(c)) for c in ("po_no", "customer", "item_code", "item_name", "note")))]
    big = 10 ** 6
    show = sorted(show, key=lambda r: (r["_n"] if r["_n"] is not None and r["_lv"] not in ("done", "late") else big,
                                       safe_str(r.get("po_no")), safe_str(r.get("item_name"))))
    if st.session_state.get("_pf_doc_err"): st.warning(st.session_state.pop("_pf_doc_err"))
    if not show: st.caption("Không có dòng nào khớp bộ lọc."); return

    visible_keys = {(safe_str(r.get("customer")).strip(), safe_str(r.get("po_no")).strip()) for r in show}
    groups = [g for g in chosen_groups if g["key"][:2] in visible_keys]
    groups.sort(key=lambda g: (g["days"] if g["pending"] and g["days"] is not None else big, g["key"][:2]))
    st.dataframe(pd.DataFrame([{"Số PO":g["key"][1] or "(chưa có số)", "Khách":g["key"][0],
                               "Tình trạng giao hàng":g["status"], "Hạn giao":g["deadline"],
                               "Tiến độ":g["label"]} for g in groups]),hide_index=True,width="stretch")
    options = [json.dumps(g["key"],ensure_ascii=False) for g in groups]
    selected = st.selectbox("PO cần xem chi tiết", options, index=None,
                            format_func=lambda key:f"{json.loads(key)[1] or '(chưa có số)'} · {json.loads(key)[0]}",key="pf_detail_po",
                            placeholder="Chọn số PO để xem các item và cập nhật giao hàng")
    if selected is None: return
    selected = tuple(json.loads(selected))
    selected_group = next((g for g in groups if g["key"] == selected), None)
    if not selected_group: return
    show = selected_group["items"]
    st.caption(f"Chi tiết PO {selected[1]} · {selected[0]} · {len(show)} item")

    fmt_d = lambda s: (parse_po_date(s).strftime("%d/%m/%Y") if parse_po_date(s) else "")
    df = pd.DataFrame([{"Chọn": ticks_all("pf_ver"), "Tình trạng": r["_lbl"], "Hạn giao": parse_po_date(r.get("deadline")),
                        "Ngày PO": fmt_d(r.get("po_date")), "Số PO": safe_str(r.get("po_no")) or "(chưa có số)", "Khách": safe_str(r.get("customer")),
                        "Mã": safe_str(r.get("item_code")), "Tên hàng": safe_str(r.get("item_name")), "SL": to_float(r.get("qty")),
                        "ĐVT": safe_str(r.get("unit")), "Thành tiền": to_float(r.get("amount")), "Ghi chú": safe_str(r.get("note")),
                        "Nguồn": {"SHEET": "File PO", "CRM": "App"}.get(safe_str(r.get("source")), safe_str(r.get("source"))), "id": r.get("id"),
                        "_lv": r["_lv"]} for r in show])
    lv = df.pop("_lv")
    def _style(row):
        bg, fg = FOLLOW_LEVELS.get(lv.iloc[row.name], FOLLOW_LEVELS["none"])
        strong = lv.iloc[row.name] in ("overdue", "today")
        return [f"background-color:{bg};color:{fg};" + ("font-weight:600;" if strong else "") for _ in row]
    styled = df.style.apply(_style, axis=1).format({"SL": "{:,.0f}", "Thành tiền": "{:,.0f}"})
    _slot_pf = sel_slot("pf")
    ed = st.data_editor(styled, hide_index=True, width="stretch", key=f"ed_pf_{st.session_state.get('pf_ver', 0)}",
                        height=min(620, 38 + 35 * (len(df) + 1)),
                        disabled=[c for c in df.columns if c not in ("Chọn", "Hạn giao")],
                        column_config={"id": None, "Chọn": st.column_config.CheckboxColumn("☐", width="small", help="Tick để chốt giao hàng"),
                                       "Tình trạng": st.column_config.TextColumn("Tình trạng", width="medium"),
                                       "Hạn giao": st.column_config.DateColumn("Hạn giao", format="DD/MM/YYYY", help="Sửa nếu khách hẹn khác 30 ngày"),
                                       "Tên hàng": st.column_config.TextColumn("Tên hàng", width="large"),
                                       "Thành tiền": st.column_config.NumberColumn("Thành tiền", format="localized")})
    # Sửa hạn giao tay -> lưu (đánh dấu tay để lần đồng bộ sau không ghi đè)
    by_id = {r.get("id"): r for r in show}
    changed, n_hist_dl = [], 0
    for rec in ed.to_dict("records"):
        o = by_id.get(rec.get("id"))
        new_dl = rec.get("Hạn giao")
        new_s = new_dl.isoformat() if hasattr(new_dl, "isoformat") else safe_str(new_dl)[:10]
        if o is not None and new_s and new_s != safe_str(o.get("deadline"))[:10]:
            if safe_str(o.get("status")) == "delivered": n_hist_dl += 1; continue        # đã giao = lịch sử, khóa
            changed.append((o.get("id"), new_s))
    if n_hist_dl: st.caption("🔒 Đơn đã giao là lịch sử – không sửa hạn giao.")
    if changed:
        for rid, d in changed: db_update("crm_po_follow", {"deadline": d, "deadline_manual": "Y"}, "id", rid)
        st.session_state["pf_ver"] = st.session_state.get("pf_ver", 0) + 1
        st.session_state["_pf_msg"] = f"Đã đổi hạn giao {len(changed)} dòng"; st.rerun()

    sel_ids = [rec.get("id") for rec in ed.to_dict("records") if is_true(rec.get("Chọn"))]
    sel = [by_id[i] for i in sel_ids if i in by_id]
    def _deliver():
        with st.popover(f"🚚 Giao hàng ({len(sel)})", help="Chốt đã giao – xóa trạng thái cảnh báo của đơn"):
            whole = st.checkbox("Giao cả PO (mọi dòng cùng số PO + khách)", value=True, key="pf_whole")
            dd = st.date_input("Ngày giao", value=today, format="DD/MM/YYYY", key="pf_dd")
            proofs = st.file_uploader("📎 Bằng chứng giao hàng * (ảnh, biên bản PDF / Word, phiếu xuất kho… file bất kỳ)",
                                      accept_multiple_files=True, key="pf_proof")
            def _confirm():
                targets = sel
                if whole:
                    keys = {(safe_str(r.get("po_no")), safe_str(r.get("customer"))) for r in sel if safe_str(r.get("po_no"))}
                    targets = sel + [r for r in rows if (safe_str(r.get("po_no")), safe_str(r.get("customer"))) in keys and r not in sel]
                targets = [r for r in targets if safe_str(r.get("status")) != "delivered"]
                if not proofs: st.error("📎 Bắt buộc đính kèm bằng chứng giao hàng (ảnh / biên bản / file bất kỳ) trước khi chốt giao."); return
                folder, _img, names = {}, "", []
                for po in dict.fromkeys(safe_str(r.get("po_no")) for r in targets):
                    folder[po], _img, names = upload_proof(po, proofs)
                if not all(folder.values()):
                    st.error("☁️ Chưa lưu được bằng chứng lên Google Drive – CHƯA chốt giao. Kiểm tra kết nối Drive rồi thử lại."); return
                for cus in dict.fromkeys(safe_str(r.get("customer")) for r in targets):        # bằng chứng -> kho chứng từ (Biên bản giao hàng)
                    _pos = [r.get("po_no") for r in targets if safe_str(r.get("customer")) == cus]
                    _ok, _err = doc_link_po(_pos, proofs, "Biên bản giao hàng", cus, doc_date=dd,
                                            amount=sum(to_float(r.get("amount")) for r in targets if safe_str(r.get("customer")) == cus))
                    if _err: st.session_state["_pf_doc_err"] = f"⚠️ Đã chốt giao nhưng {_err}. Vào Hóa đơn & Chứng từ thêm tay."
                n_late = 0
                for r in targets:
                    dl = parse_po_date(r.get("deadline")); late = max(0, (dd - dl).days) if dl else 0
                    n_late += late > 0
                    db_update("crm_po_follow", {"status": "delivered", "delivered_date": dd.isoformat(), "late_days": late,
                                                "delivered_by": CURRENT_USER["username"], "proof_folder": folder[safe_str(r.get("po_no"))],
                                                "proof_files": ", ".join(names)}, "id", r.get("id"))
                # Giao xong -> phiếu 'Đợi xuất hóa đơn' (cuối tháng xuất HĐ ở Hóa đơn & Chứng từ › Thanh toán)
                new_inv = invoice_rows_needed([(r.get("po_no"), r.get("customer"), dd.strftime("%d/%m/%Y"), r.get("amount")) for r in targets],
                                              fetch_all_rows("crm_payments"))
                if new_inv: db_insert("crm_payments", new_inv)
                for (po, cus) in dict.fromkeys((safe_str(r.get("po_no")), safe_str(r.get("customer"))) for r in targets):
                    n = sum(1 for r in targets if safe_str(r.get("po_no")) == po)
                    tg_event(f"deliver:{cus}:{po}", f"✅ Đã giao PO <b>{tg_esc(po)}</b> · {tg_esc(cus)} · {n} mặt hàng · {dd:%d/%m} · 📎 {len(names)} file → chờ xuất HĐ", "po")
                st.session_state["pf_ver"] = st.session_state.get("pf_ver", 0) + 1
                st.session_state["_pf_msg"] = (f"Đã chốt giao {len(targets)} dòng" + (f" – {n_late} dòng giao TRỄ" if n_late else " – đúng hạn")
                                               + f" · lưu {len(names)} file bằng chứng" + (f" · tạo {len(new_inv)} phiếu chờ xuất hoá đơn" if new_inv else ""))
                st.rerun()
            if st.button("Xác nhận đã giao", key="btn_pf_deliver", type="primary"): _confirm()
        if can("danger") and any(safe_str(r.get("status")) == "delivered" for r in sel) and st.button("↩️ Bỏ đã giao", key="btn_pf_undo",
                                                                                     help="Đánh dấu nhầm -> trở lại đang chờ giao"):
            for r in sel:
                db_update("crm_po_follow", {"status": "open", "delivered_date": "", "late_days": 0}, "id", r.get("id"))
            _undo = {po_key(r.get("po_no")) for r in sel}           # phiếu chờ HĐ tạo nhầm (chưa xuất HĐ) -> gỡ
            _ids = [p.get("id") for p in fetch_all_rows("crm_payments")
                    if po_key(p.get("po_no")) in _undo and safe_str(p.get("payment_status")) == INVOICE_WAIT]
            if _ids: supabase.table("crm_payments").delete().in_("id", _ids).execute()
            st.session_state["pf_ver"] = st.session_state.get("pf_ver", 0) + 1; st.rerun()
    def _del():
        ids = [r.get("id") for r in sel if r.get("id") is not None]
        if ids: supabase.table("crm_po_follow").delete().in_("id", ids).execute()
        st.session_state["pf_ver"] = st.session_state.get("pf_ver", 0) + 1; st.rerun()
    selection_bar(len(sel), "sel_pf", on_delete=_del if can("danger") else None, what="dòng", extra=_deliver, slot=_slot_pf,
                  total=len(df), on_clear=set_ticks("pf_ver", f"ed_pf_{st.session_state.get('pf_ver', 0)}", "Chọn"))

if t5:
    if st.session_state.get("_po_tracking_number"):
        _pc = st.session_state["_po_tracking_customer"]
        _pn = st.session_state["_po_tracking_number"]
        st.info(f"Đang tra cứu PO {_pn} · {_pc}. Các bảng Tracking bên dưới vẫn có bộ lọc riêng.")
        _related = [r for r in fetch_all_rows("crm_tracking") if r.get("order_type") == "KH" and po_register_key(r.get("partner"), r.get("po_no")) == po_register_key(_pc, _pn)]
        _related_suppliers = {(safe_str(r.get("supplier")), safe_str(r.get("po_number"))) for r in fetch_all_rows("db_supplier_orders") if po_register_key(r.get("customer"), r.get("customer_po")) == po_register_key(_pc, _pn)}
        _related += [r for r in fetch_all_rows("crm_tracking") if r.get("order_type") == "NCC" and (safe_str(r.get("partner")), safe_str(r.get("po_no"))) in _related_suppliers]
        if _related: st.dataframe(pd.DataFrame(_related), hide_index=True, width="stretch")
        else: st.caption("PO này chưa có bản Tracking.")
        if st.button("Đóng tra cứu PO", key="po_tracking_close"):
            st.session_state.pop("_po_tracking_number", None); st.session_state.pop("_po_tracking_customer", None); st.rerun()
    tk_l, tk_r = st.columns([3, 2], vertical_alignment="bottom")
    with tk_l:
        sec("TRACKING · GIAO HÀNG", "Theo dõi đơn hàng",
            help="Đang theo dõi: cập nhật trạng thái giao, ETA, ảnh bằng chứng (bắt buộc khi Delivered). Thanh toán & xuất HĐ: trang Hóa đơn & Chứng từ "
                 "(hạn TT tự tính theo payment term). Đơn KH đã giao + đã thu tiền, đơn NCC đã về + có ảnh → tự chuyển sang Lịch sử.")
    with tk_r, toolbar():
        if st.button("↻ Làm mới", key="btn_f5_act", help="Đọc lại dữ liệu mới nhất"): _RUN_CACHE.clear(); st.cache_data.clear(); st.rerun()
    render_alerts(cached_alerts(), "trk")
    t5_0, t5_1, t5_ship, t5_3 = st.tabs(["⏱️ ĐẾM NGƯỢC GIAO HÀNG", "📦 THEO DÕI (ACTIVE)", "🚛 KIỆN HÀNG", "📜 LỊCH SỬ"])
    with t5_ship: render_shipments()
    with t5_0: render_po_follow()

    def sv_fetch_data(table_name):
        try: return pd.DataFrame(fetch_all_rows(table_name))
        except Exception: return pd.DataFrame()

    def sv_clean_po(val):
        return str(val).strip().upper()

    def has_link(v):
        s = safe_str(v); return len(s) > 10 and s.lower().startswith("http")

    df_track = sv_fetch_data("crm_tracking")
    df_pay = sv_fetch_data("crm_payments")
    _docs_po = docs_by_po()
    for c in ["po_no", "partner", "status", "order_type", "eta", "last_update", "proof_image"]:
        if not df_track.empty and c not in df_track.columns: df_track[c] = ""
    for c in ["po_no", "partner", "payment_status", "payment_date", "invoice_no", "eta_payment"]:
        if not df_pay.empty and c not in df_pay.columns: df_pay[c] = ""

    # A. Thanh toán: đã xong (đã nhận tiền + có ngày) / chưa xong
    df_pay_active, df_pay_hist, paid_set = pd.DataFrame(), pd.DataFrame(), set()
    if not df_pay.empty:
        mask_done = df_pay.apply(lambda r: is_paid_row(r.to_dict()), axis=1)
        df_pay_hist = df_pay[mask_done].copy()
        df_pay_active = df_pay[~mask_done].copy()
        paid_set = {sv_clean_po(p) for p in df_pay_hist["po_no"] if safe_str(p)}
        df_pay_active.insert(0, "Hạn TT", df_pay_active["eta_payment"].apply(
            lambda e: deadline_badge(e) if safe_str(e) else "🧾 Chờ xuất hóa đơn"))

    # B. Tracking: Active / History
    active_rows, history_rows, active_idx, history_idx = [], [], [], []
    if not df_track.empty:
        for idx, row in zip(df_track.index, df_track.to_dict("records")):     # dict thay vì iterrows + gán Series (chậm ~5s/500 dòng)
            po_raw = sv_clean_po(row.get("po_no", "")); otype = safe_str(row.get("order_type")); status = safe_str(row.get("status"))
            is_paid = po_raw in paid_set
            # NCC: hàng về + có ảnh  |  KH: đã giao + đã nhận thanh toán (kết thúc 1 lưu trình)
            to_history = (otype == "NCC" and status in ("Arrived", "Delivered") and has_link(row.get("proof_image"))) or \
                         (otype == "KH" and status == "Delivered" and is_paid)
            row["TRANG_THAI_TIEN"] = ("✅ ĐÃ TRẢ" if is_paid else "❌ CHƯA") if otype == "KH" else "—"
            done = (otype == "NCC" and status in ("Arrived", "Delivered")) or (otype == "KH" and status == "Delivered")
            row["HẠN GIAO"] = deadline_badge(row.get("eta"), done)
            (history_rows if to_history else active_rows).append(row); (history_idx if to_history else active_idx).append(idx)
    df_track_active = pd.DataFrame(active_rows, index=active_idx)
    df_track_history = pd.DataFrame(history_rows, index=history_idx)

    # ==========================================================================
    with t5_1:
        # NHẬN HÀNG THEO SỐ PO NCC (user 26/10): gõ số in trên kiện -> ra PO khách, khách, NCC, dòng hàng -> 1 nút xác nhận hàng về
        rcv = st.text_input("📦 Nhận hàng: gõ số PO NCC ghi trên kiện / packing list", key="rcv_pn", placeholder="VD: SKM482-K7M3X-1-3")
        if safe_str(rcv) and shipment_order_managed(pn_parse(rcv) or sv_clean_po(rcv)):st.info("PO này đã được chia kiện. Cập nhật nhận từng item trong Theo dõi kiện vận chuyển phía trên để giữ đúng số lượng.")
        if safe_str(rcv) and not shipment_order_managed(pn_parse(rcv) or sv_clean_po(rcv)):
            pn = pn_parse(rcv) or sv_clean_po(rcv)
            items = [r for r in fetch_all_rows("db_supplier_orders") if safe_str(r.get("po_number")).upper() == pn]
            trk_r = next((r for r in df_track.to_dict("records") if sv_clean_po(r.get("po_no")) == pn), None) if not df_track.empty else None
            if not items and not trk_r:
                st.error("❌ Sai số PO (kiểm tra lại từng ký tự)." if not pn_parse(rcv) else f"❌ Không có PO NCC {pn} trong hệ thống.")
            else:
                i0 = items[0] if items else {}
                st.success(f"PO NCC **{pn}** · NCC **{i0.get('supplier') or (trk_r or {}).get('partner')}** · PO khách **{i0.get('customer_po', '')}** · "
                           f"Khách **{i0.get('customer', '')}** · Trạng thái **{(trk_r or {}).get('status', '')}**"
                           + (f" · Bill **{(trk_r or {}).get('awb')}** ({(trk_r or {}).get('carrier', '')})" if safe_str((trk_r or {}).get("awb")) else ""))
                _open = trk_r and safe_str(trk_r.get("status")) not in ("Arrived", "Delivered")
                ed = None
                if items:   # SL nhận từng dòng (nhận thiếu / nhiều đợt) -> bảng matching biết còn thiếu bao nhiêu
                    _d = pd.DataFrame(items).reindex(columns=["id", "item_code", "item_name", "specs", "qty", "qty_received"])
                    _d["qty_received"] = _d["qty_received"].apply(lambda v: to_float(v) if safe_str(v) else None)
                    ed = st.data_editor(_d, hide_index=True, width="stretch", disabled=["id", "item_code", "item_name", "specs", "qty"], key=f"rcv_ed_{pn}",
                                        column_config={"id": None, "qty": "SL đặt", "qty_received": st.column_config.NumberColumn("SL đã nhận (tổng)", min_value=0)},
                                        height=min(400, 35 * (len(_d) + 1) + 3))
                if items and st.button("💾 Lưu SL nhận (nhận thiếu / nhiều đợt)", key="btn_rcv_qty"):
                    for r in ed.to_dict("records"):
                        db_update("db_supplier_orders", {"qty_received": to_float(r.get("qty_received"))}, "id", r["id"])
                    full = all(to_float(r.get("qty_received")) >= to_float(r.get("qty")) for r in ed.to_dict("records"))
                    if trk_r:
                        db_update("crm_tracking", {"status": "Arrived" if full else "Shipping", "bill_note": "" if full else "Nhận thiếu – chờ đợt sau",
                                                   "last_update": datetime.now().strftime("%d/%m/%Y")}, "po_no", trk_r["po_no"])
                    tg_event(f"rcv:{pn}:{int(time.time())}", f"📦 Nhận hàng PO NCC <b>{tg_esc(pn)}</b>: " + ("ĐỦ" if full else "<b>THIẾU</b> – chờ đợt sau"), "po")
                    st.success("Đã lưu SL nhận." + ("" if full else " Còn thiếu → xem bảng Matching ở trang PO.")); time.sleep(0.3); st.rerun()
                if _open and st.button("📦 Xác nhận hàng ĐÃ VỀ KHO (đủ hết)", key="btn_rcv_pn", type="primary"):
                    for r in items: db_update("db_supplier_orders", {"qty_received": to_float(r.get("qty"))}, "id", r["id"])
                    db_update("crm_tracking", {"status": "Arrived", "last_update": datetime.now().strftime("%d/%m/%Y")}, "po_no", trk_r["po_no"])
                    tg_event(f"trk:{pn}", f"📦 Hàng về PO NCC <b>{tg_esc(pn)}</b> · {tg_esc(i0.get('supplier'))} → PO khách <b>{tg_esc(i0.get('customer_po'))}</b>", "po")
                    st.success("Đã ghi hàng về kho. Về đủ các PO NCC của PO khách -> app tự báo 'cần giao'."); time.sleep(0.3); st.rerun()

        with st.expander("🚚 Bill / vận đơn NCC (AWB)", expanded=False):
            _nb = bill_inbox_sync()
            if _nb: st.success(f"📧 Tự gán {_nb} bill từ email DHL."); df_track = sv_fetch_data("crm_tracking")
            _ncc = [r for r in (df_track.to_dict("records") if not df_track.empty else []) if safe_str(r.get("order_type")) == "NCC"]
            _open = [safe_str(r["po_no"]) for r in _ncc if safe_str(r.get("status")) in BILL_OPEN]
            up_bill = st.file_uploader("Chụp / tải bill hoặc invoice (ảnh, PDF) → tự đọc số PO + AWB", type=["pdf", "png", "jpg", "jpeg"], key="bill_up")
            if up_bill is not None and st.session_state.get("_bill_f") != up_bill.name:
                _t = file_text(up_bill.getvalue(), up_bill.name); st.session_state["_bill_f"] = up_bill.name
                _p = bill_candidates(pn_find(_t), "", _ncc)
                if _p: st.session_state["bill_po"] = _p[0]
                if awb_find(_t): st.session_state["bill_awb"] = awb_find(_t)
                if not _t: st.warning("Không đọc được chữ trong file – nhập tay bên dưới.")
            b1, b2, b3 = st.columns([2, 2, 1])
            b_po = b1.text_input("Số PO NCC", key="bill_po", placeholder="P26-K7M3X-Q")
            b_awb = b2.text_input("Số bill / AWB", key="bill_awb")
            b_car = b3.selectbox("Hãng", ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"], key="bill_car")
            if st.button("💾 Gán bill vào PO NCC", key="btn_bill_save"):
                _pn = pn_parse(b_po) or sv_clean_po(b_po)
                if not safe_str(b_awb): st.error("Thiếu số bill / AWB.")
                elif not bill_apply(_pn, b_awb, b_car, "Nhập tay"): st.error(f"❌ Không có PO NCC {_pn} trong Tracking.")
                else: st.success(f"Đã gán bill {safe_str(b_awb).upper()} → {_pn} (Đang vận chuyển)."); time.sleep(0.3); st.rerun()
            _pend = [r for r in bill_inbox_rows() if safe_str(r.get("status")) == "pending"]
            if _pend:
                st.markdown(f"**📧 Bill từ email chưa khớp PO: {len(_pend)}** – chọn PO NCC rồi bấm Gán")
                for r in _pend:
                    _c = [c for c in safe_str(r.get("note")).split(", ") if c]
                    q1, q2 = st.columns([3, 2])
                    q1.caption(f"AWB **{r.get('awb') or '?'}** · {safe_str(r.get('sender'))[:40]} · {safe_str(r.get('received_at'))[:16]}")
                    _sel = q2.selectbox("PO NCC", [""] + _c + [p for p in _open if p not in _c], key=f"bill_pick_{r['id']}", label_visibility="collapsed")
                    if _sel and safe_str(r.get("awb")) and st.button("Gán", key=f"btn_bill_pick_{r['id']}"):
                        bill_apply(_sel, r["awb"], safe_str(r.get("carrier")) or "DHL", "Email DHL: hàng đã về VN, chờ thông quan", "email")
                        db_update(BILL_INBOX, {"status": "matched", "po_no": _sel, "files": ""}, "id", r["id"]); st.rerun()

        if not df_track_active.empty:
            c1, c2 = st.columns([1, 2])
            with c1:
                st.markdown('<span class="crm-eyebrow">CẬP NHẬT ĐƠN HÀNG</span>', unsafe_allow_html=True)
                po_list = df_track_active['po_no'].unique()
                sel_po = st.selectbox("Chọn PO", po_list, key="sel_po_act")
                curr = df_track_active[df_track_active['po_no'] == sel_po].iloc[0]
                otype = safe_str(curr.get("order_type"))
                st.caption(f"Loại **{otype}** · Hạn giao **{curr.get('HẠN GIAO')}** · Tiền {curr.get('TRANG_THAI_TIEN')}")

                # Gợi ý theo workflow
                if otype == "KH":
                    _lk = ncc_links(fetch_all_rows("db_supplier_orders"))
                    kids = df_track[(df_track["order_type"] == "NCC") & df_track["po_no"].apply(lambda n: is_ncc_of(sel_po, n, _lk))]
                    if not kids.empty:
                        n_arr = int(kids["status"].isin(["Arrived", "Delivered"]).sum())
                        st.caption(f"📦 Hàng NCC đã về: {n_arr}/{len(kids)} PO NCC")
                        if n_arr == len(kids) and curr.get("status") != "Delivered":
                            st.warning("📦 Hàng đã về đủ → chụp ảnh sản phẩm/tem nhãn rồi GIAO HÀNG cho khách!")
                    if curr.get('TRANG_THAI_TIEN') == "❌ CHƯA" and curr.get("status") == "Delivered":
                        st.caption("👉 Đã giao – đơn chỉ kết thúc khi nhận được thanh toán (Hóa đơn & Chứng từ › Thanh toán).")

                # PO NCC: "Chờ đặt hàng" (Waiting cũ gộp vào) · PO khách: "Chờ hàng về" – mỗi loại chỉ 1 trạng thái chờ
                ops = [ORDER_WAIT, "Ordered", "Shipping", "Arrived", "Delivered"] if otype == "NCC" else ["Waiting", "Ordered", "Shipping", "Arrived", "Delivered"]
                st_now = safe_str(curr.get("status")) or "Ordered"
                if otype == "NCC" and st_now == "Waiting": st_now = ORDER_WAIT
                if otype == "NCC" and st_now == ORDER_WAIT:     # xuất PO NCC xong phải xác nhận đã đặt hàng (≤ 24h)
                    _h = next((h for r_, h in order_pending([curr]) ), 0.0)
                    (st.error if _h >= ORDER_CONFIRM_HOURS else st.warning)(
                        f"⏳ PO này CHƯA xác nhận đã đặt hàng với NCC ({int(_h)} giờ"
                        + (f", còn {order_left_txt(_h)}" if _h < ORDER_CONFIRM_HOURS else ", QUÁ HẠN") + "). Đặt hàng xong bấm nút bên dưới.")
                    if st.button("✅ Đã đặt hàng với NCC", key=f"btn_ordered_{sel_po}", type="primary"):
                        try: confirm_supplier_order(sel_po); st.success("Đã xác nhận đặt hàng."); time.sleep(0.3); st.rerun()
                        except Exception as e: st.error(str(e))
                new_st = st.selectbox("Trạng thái", ops, index=ops.index(st_now) if st_now in ops else 0, key=f"sel_st_act_{sel_po}",
                                      format_func=lambda v, t=otype: track_status_vi(v, t))
                new_eta = st.date_input("ETA (hạn giao)", value=parse_date(curr.get("eta")) or datetime.now().date(), format="DD/MM/YYYY", key=f"eta_act_{sel_po}")
                actual_day=st.date_input("Ngày nhận / giao thực tế",value=parse_date(curr.get("received_on") if otype=="NCC" else curr.get("delivered_on")) or vn_now().date(),max_value=vn_now().date(),format="DD/MM/YYYY",key=f"actual_act_{sel_po}")
                # Bằng chứng giao hàng: file BẤT KỲ (ảnh, biên bản PDF / Word, phiếu xuất kho…) – user 24/10
                up_imgs = st.file_uploader("📎 Bằng chứng giao hàng (ảnh, biên bản PDF / Word, phiếu xuất kho… file bất kỳ)",
                                           accept_multiple_files=True, key=f"up_img_act_{sel_po}")
                if has_link(curr.get("proof_image")): st.image(drive_img_url(curr.get("proof_image")), caption="Ảnh đã lưu", width=150)
                if has_link(curr.get("proof_folder")): st.link_button("📂 Bằng chứng đã lưu", curr.get("proof_folder"))
                if otype == "KH": st.caption(f"📎 Chứng từ PO (trang Hóa đơn & Chứng từ): {doc_po_summary(_docs_po.get(po_key(sel_po), []))}")

                if st.button("💾 LƯU TRẠNG THÁI", key="btn_sv_act"):
                    has_proof = bool(up_imgs) or has_link(curr.get("proof_image")) or has_link(curr.get("proof_folder"))
                    if otype=="NCC" and new_st in ("Arrived","Delivered") and shipment_order_managed(sel_po):
                        st.error("PO đã chia kiện: cập nhật nhận item trong Kiện hàng / Invoice(HQ), không chốt toàn PO tại đây.")
                    elif otype == "KH" and new_st == "Delivered" and not has_proof:
                        st.error("📎 Bắt buộc đính kèm bằng chứng giao hàng (ảnh / biên bản / file bất kỳ) trước khi chuyển sang 'Delivered'.")
                    else:
                        load = {"status": new_st, "last_update": datetime.now().strftime("%d/%m/%Y"), "eta": new_eta.strftime("%d/%m/%Y")}
                        if otype=="NCC" and new_st=="Arrived":load["received_on"]=actual_day.isoformat()
                        if otype=="KH" and new_st=="Delivered":load["delivered_on"]=actual_day.isoformat()
                        if otype == "NCC" and st_now == ORDER_WAIT and new_st != ORDER_WAIT:   # đổi qua ô chọn cũng ghi ai đặt, lúc nào
                            load.update(ordered_at=vn_now().strftime("%Y-%m-%d %H:%M"), ordered_by=CURRENT_USER["username"])
                        folder_link = ""
                        if up_imgs:
                            folder_link, img_link, names = upload_proof(sel_po, up_imgs)
                            if img_link: load["proof_image"] = img_link
                            if names: load["proof_files"] = ", ".join(names)
                        if folder_link: load["proof_folder"] = folder_link
                        if up_imgs and not folder_link:
                            # ảnh chỉ lưu trên Google Drive (DB chỉ giữ link) -> Drive lỗi thì KHÔNG đổi trạng thái, tránh "Delivered" mà mất ảnh
                            st.error("☁️ Chưa lưu được ảnh lên Google Drive – trạng thái CHƯA đổi. Kiểm tra kết nối Drive rồi thử lại."); st.stop()
                        if up_imgs and otype == "KH":                       # bằng chứng giao khách -> kho chứng từ
                            _ok, _err = doc_link_po([sel_po], up_imgs, "Biên bản giao hàng", curr.get("partner", ""))
                            if _err: st.warning(f"⚠️ {_err}. Vào Hóa đơn & Chứng từ thêm tay.")
                        db_update("crm_tracking", load, "po_no", sel_po)
                        _old_eta = parse_date(curr.get("eta"))
                        if new_st != st_now or (_old_eta and _old_eta != new_eta):        # Telegram: chỉ khi trạng thái / hạn THẬT SỰ đổi
                            _ic = {"Arrived": "📦 Hàng về", "Delivered": "✅ Đã giao", "Shipping": "🚚 Đang vận chuyển", "Waiting": "⏸ Chờ"}.get(new_st, "🔄")
                            tg_event(f"trk:{sel_po}", f"{_ic} PO <b>{tg_esc(sel_po)}</b> · {tg_esc(curr.get('partner'))}"
                                     + (f": {tg_esc(st_now)} → <b>{tg_esc(new_st)}</b>" if new_st != st_now else "")
                                     + (f" · hạn mới {new_eta:%d/%m}" if _old_eta and _old_eta != new_eta else ""), "po")

                        # KH Delivered -> tự tạo phiếu theo dõi xuất hóa đơn / thanh toán
                        if new_st == "Delivered" and otype == "KH":
                            _ni = invoice_rows_needed([(sel_po, curr.get("partner", ""), actual_day.strftime("%d/%m/%Y"), 0)],
                                                      df_pay.to_dict("records") if not df_pay.empty else [])
                            if _ni: db_insert("crm_payments", _ni)
                        st.success("Đã lưu!")
                        time.sleep(0.5)
                        st.rerun()

                with st.popover("🗑 Xóa đơn này"):
                    pw = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="pw_del_act")
                    if st.button("Xác nhận xóa", key="btn_del_act", type="primary"):
                        if verify_password(pw):
                            supabase.table("crm_tracking").delete().eq("po_no", sel_po).execute(); st.rerun()
                        else: st.error("Sai mật khẩu!")

            with c2:
                show = df_track_active.drop(columns=[c for c in ["id", "created_at"] if c in df_track_active.columns])
                front = [c for c in ["HẠN GIAO", "po_no", "order_type", "partner", "status", "eta", "TRANG_THAI_TIEN"] if c in show.columns]
                show = show[front + [c for c in show.columns if c not in front]]
                if "proof_image" in show.columns: show["proof_image"] = show["proof_image"].apply(drive_img_url)
                if "status" in show.columns: show["status"] = [track_status_vi(v, t) for v, t in zip(show["status"], show.get("order_type", [""] * len(show)))]
                st.dataframe(show, column_config={"proof_image": st.column_config.ImageColumn("Proof"),
                                                  "proof_folder": st.column_config.LinkColumn("Thư mục ảnh")}, width="stretch", hide_index=True)
        else:
            st.success("🎉 Tất cả đơn hàng đã hoàn tất (Đã qua Lịch Sử).")

    # ==========================================================================

    # ==========================================================================
    with t5_3:
        st.markdown('<span class="crm-eyebrow">ĐƠN HÀNG ĐÃ HOÀN TẤT</span>', unsafe_allow_html=True)
        if not df_track_history.empty:
            st.dataframe(df_track_history.drop(columns=[c for c in ["id", "created_at"] if c in df_track_history.columns])
                         .assign(**({"status": [track_status_vi(v, t) for v, t in zip(df_track_history["status"], df_track_history.get("order_type", [""] * len(df_track_history)))]}
                                    if "status" in df_track_history.columns else {}))
                         .assign(**({"proof_image": df_track_history["proof_image"].apply(drive_img_url)} if "proof_image" in df_track_history.columns else {})),
                         column_config={"proof_image": st.column_config.ImageColumn("Proof")}, width="stretch", hide_index=True)
            with st.popover("🗑 Xóa tracking cũ…"):
                d_sel = st.selectbox("Chọn PO xóa", df_track_history['po_no'].unique(), key="sel_del_hist")
                pw = st.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key="pw_del_hist")
                if st.button("Xác nhận xóa Tracking", key="btn_del_hist_confirm", type="primary"):
                    if verify_password(pw):
                        supabase.table("crm_tracking").delete().eq("po_no", d_sel).execute(); st.rerun()
                    else: st.error("Sai mật khẩu!")
        else:
            st.caption("Chưa có đơn hàng tracking trong lịch sử.")
        st.markdown('<span class="crm-eyebrow">THANH TOÁN ĐÃ HOÀN TẤT</span>', unsafe_allow_html=True)
        if not df_pay_hist.empty:
            st.dataframe(df_pay_hist.drop(columns=[c for c in ["id", "created_at"] if c in df_pay_hist.columns]), width="stretch", hide_index=True)
            with st.popover("⋯ Sửa / xóa thanh toán…"):
                st.caption("Chỉ dùng khi cần khôi phục lại trạng thái 'Chưa thanh toán' hoặc xóa vĩnh viễn.")
                p_hist_sel = st.selectbox("Chọn PO Thanh Toán", df_pay_hist['po_no'].unique(), key="sel_p_hist_edit")
                c_h1, c_h2 = st.columns(2)
                with c_h1:
                    if st.button("Quay lại 'Đợi thanh toán'", key="btn_revert_pay"):
                        db_update("crm_payments", {"payment_status": "Đợi thanh toán", "payment_date": ""}, "po_no", p_hist_sel)
                        st.rerun()
                with c_h2:
                    pw = st.text_input("Mật khẩu của bạn", type="password", key="pw_del_pay_hist")
                    if st.button("Xóa vĩnh viễn Payment", key="btn_del_pay_hist"):
                        if verify_password(pw):
                            supabase.table("crm_payments").delete().eq("po_no", p_hist_sel).execute(); st.rerun()
                        else: st.error("Sai mật khẩu!")
        else:
            st.caption("Chưa có đơn hàng nào đã hoàn tất thanh toán.")
# =============================================================================
# --- TAB 6: MASTER DATA (RESTORED ALGORITHM V6025 - SELF HEALING IMPORT) ---
if t6:
    # Reset TOÀN BỘ Master data (khách, NCC, mã hàng + bí danh, giá cũ import, tồn kho MISA, template, import data) – không đụng
    # báo giá / PO / tracking và sổ mã kín. Mỗi tab còn có nút Reset riêng.
    with st.expander("⋯ Chức năng dữ liệu",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
        reset_box("md_all", "Master data (mọi tab)", [("crm_customers", None), ("crm_suppliers", None), ("crm_items", None),
                  ("crm_item_aliases", None), ("crm_quotations_log", lambda r: safe_str(r.get("history_id")).startswith("IMP-")), ("crm_misa_stock", None), ("crm_templates", None),
                  ("crm_import_data", None)], button="⚠️ Reset toàn bộ Master data")
    tc, ts, tsku, tgia, tmisa, tt, ti = st.tabs(["KHÁCH HÀNG", "NHÀ CUNG CẤP", "MÃ HÀNG (SKU)", "📜 GIÁ CŨ", "IMPORT MISA", "TEMPLATE", "IMPORT DATA"])
    PARTNER_COLS = ["no", "short_name", "eng_name", "vn_name", "address_1", "address_2", "contact_person", "director",
                    "phone", "fax", "tax_code", "destination", "payment_term"]

    def render_code_file(table, key, kind, rows, code_col):
        """Cấp mã kín hàng loạt từ file Excel (Mục CRM | Tên công ty | Mã kín) + tải bảng mã hiện tại."""
        who = "khách" if kind == "KH" else "NCC"
        if True:   # (nằm trong panel '⋯ Công cụ › Cấp mã kín từ Excel'; nút tải bảng mã ở menu ⋯)
            st.caption("File gồm cột **Mục CRM** (tên viết tắt; nhiều tên cách dấu phẩy → chung mã + đuôi -1, -2), **Tên công ty**, **Mã kín** "
                       f"(đủ {'CHE482' if kind == 'KH' else 'SKM305'}, hoặc chỉ `{'CHE' if kind == 'KH' else 'SKM'}###` để app tự cấp 3 số).")
            f = st.file_uploader("File mã kín (.xlsx)", type=["xlsx"], key=f"codefile_{key}")
            if not f: return
            c1, c2 = st.columns(2)
            ow = c1.checkbox("Đổi cả mục đang có mã khác", key=f"code_ow_{key}")
            cr = c2.checkbox(f"Tạo mới {who} chưa có trong CRM", value=True, key=f"code_new_{key}")
            data = f.getvalue()
            sig = (hash(data), ow, cr, len(rows))
            if st.session_state.get(f"_codeplan_{key}", (None,))[0] != sig:   # giữ nguyên số đã bốc giữa các lần rerun
                reg = fetch_all_rows("crm_code_registry")
                owners = {safe_str(r.get("code")).upper(): safe_str(r.get("owner")) for r in reg if safe_str(r.get("kind")) == kind}
                owners.update({safe_str(r.get(code_col)).upper(): safe_str(r.get("short_name")) for r in rows if safe_str(r.get(code_col))})
                try: fr = read_code_file(data)
                except Exception as e: st.error(f"Không đọc được file: {e}"); return
                st.session_state[f"_codeplan_{key}"] = (sig, plan_partner_codes(fr, rows, kind, used_codes(kind), owners, ow, cr))
            plan, errors, notes = st.session_state[f"_codeplan_{key}"][1]
            for n in notes: st.info(n)
            if errors:
                st.error("❌ File có lỗi – sửa rồi upload lại (chưa ghi gì):\n\n" + "\n".join(f"- {e}" for e in errors)); return
            todo = [p for p in plan if p["action"] == "cấp mã" or p["action"].startswith(("đổi", "tạo"))]
            st.dataframe(pd.DataFrame(plan).drop(columns=["id"]).rename(columns={"short_name": "Mục CRM", "company": "Tên công ty", "old": "Mã cũ",
                                                                                 "new": "Mã kín", "action": "Việc"}), hide_index=True, width="stretch")
            st.write(f"Sẽ ghi **{len(todo)}** mục (giữ nguyên {sum(p['action'] == 'giữ nguyên' for p in plan)}, "
                     f"bỏ qua {sum(p['action'].startswith('bỏ qua') for p in plan)}).")
            if todo and st.button(f"✅ ÁP DỤNG MÃ ({len(todo)} mục)", key=f"apply_codes_{key}"):
                reg_have = {safe_str(r.get("code")).upper() for r in fetch_all_rows("crm_code_registry") if safe_str(r.get("kind")) == kind}
                new_reg = [{"code": p["new"], "kind": kind, "owner": p["short_name"]} for p in todo if p["new"] not in reg_have]
                for k in range(0, len(new_reg), 200): db_insert("crm_code_registry", new_reg[k:k + 200])
                creates = [{"short_name": p["short_name"], "eng_name": p["company"], "vn_name": p["company"], code_col: p["new"]} for p in todo if p["id"] is None]
                if creates: db_insert(table, creates)
                for p in todo:
                    if p["id"] is not None: db_update(table, {code_col: p["new"]}, "id", p["id"])
                st.session_state[f"_msg_{key}"] = (f"✅ Đã áp dụng mã kín cho {len(todo)} mục (tạo mới {len(creates)}). "
                                                   "Từ giờ chứng từ gửi NCC dùng mã này thay tên thật.")
                st.session_state.pop(f"_codeplan_{key}", None)
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                st.rerun()

    def render_partner_master(table, title, key, kind="KH"):
        who = "khách hàng" if kind == "KH" else "nhà cung cấp"
        code_col = "cust_code" if kind == "KH" else "supp_code"
        extra = [code_col, "misa_code"] + (["is_epe", "province"] if kind == "KH" else [])
        rows = fetch_all_rows(table)
        df = pd.DataFrame(rows)
        if df.empty: df = pd.DataFrame(columns=["id"] + PARTNER_COLS + extra)
        data_cols = [c for c in df.columns if c not in ("id", "created_at")]
        for c in PARTNER_COLS + extra:
            if c not in data_cols: data_cols.append(c); df[c] = ""
        form = PARTNER_FORM_KH if kind == "KH" else PARTNER_FORM_NCC        # thứ tự cột = FORM MỚI, cột khác (địa chỉ 2, nơi giao…) sau
        for f, _ in form:
            if f not in data_cols: data_cols.append(f); df[f] = ""
        data_cols = [f for f, _ in form if f in data_cols] + [c for c in data_cols if c not in dict(form)]
        df = df.sort_values("id") if "id" in df.columns and df["id"].notna().all() and len(df) else df
        df_edit = df[["id"] + data_cols].copy()
        for c in data_cols: df_edit[c] = df_edit[c].apply(safe_str)
        if "is_epe" in df_edit.columns: df_edit["is_epe"] = df_edit["is_epe"].apply(lambda v: v.upper() in ("Y", "YES", "TRUE", "1", "X"))
        # Tỉnh/thành trống -> tự điền từ địa chỉ công ty (giống cách Dashboard tính; đổi địa chỉ là tỉnh tự đổi theo).
        # Không ghi DB lúc mở trang (150 dòng × 0,5 s); chỉ tỉnh người dùng SỬA TAY mới được lưu.
        if kind == "KH":
            blank = df_edit["province"] == ""
            if blank.any(): df_edit.loc[blank, "province"] = df_edit[blank].apply(lambda r: customer_province(r.to_dict()), axis=1)
        n_nocode = int((df_edit[code_col] == "").sum())
        ex = "CHE482 (C + HE = Hansol Electronics + 3 số)" if kind == "KH" else "SKM305 (S + KM = Kami + 3 số)"
        if st.session_state.get(f"_msg_{key}"): st.toast(st.session_state.pop(f"_msg_{key}"), icon="✅")

        # --- Tiêu đề + thanh công cụ (tìm · thêm · công cụ) trên 1 hàng ---
        h_l, h_r = st.columns([2, 3], vertical_alignment="bottom")
        with h_l:
            sec(f"MASTER DATA · {who.upper()}", f"Danh sách {who}",
                f"{len(df_edit)} {who}" + (f" · {n_nocode} chưa có mã kín" if n_nocode else ""),
                help=f"Mã kín dùng trên chứng từ gửi NCC thay cho tên thật, dạng {ex}. Gõ 2 chữ (vd {'HE' if kind == 'KH' else 'KM'}) vào cột Mã kín "
                     f"rồi bấm Lưu – app tự cấp 3 số ngẫu nhiên, không trùng, không cấp lại. Sửa trực tiếp trên bảng; tick ô đầu dòng để sao chép / xóa.")
        with h_r, toolbar():
            q = search_box(f"q_{key}", f"Tìm {who}…")
            with st.popover("＋ Thêm", help=f"Thêm {who} mới"):
                with st.form(f"f_add_{key}", clear_on_submit=True):
                    a_short = st.text_input("Tên viết tắt *"); a_eng = st.text_input("Tên công ty (tiếng Anh)"); a_vn = st.text_input("Tên công ty (tiếng Việt)")
                    a_tax = st.text_input("Mã số thuế"); a_addr = st.text_input("Địa chỉ")
                    a_code = st.text_input("Mã kín – gõ 2 chữ (vd HE)", max_chars=8)
                    if st.form_submit_button("Thêm", type="primary"):
                        if not a_short.strip(): st.error("Cần tên viết tắt.")
                        elif a_short.strip().upper() in {safe_str(r.get("short_name")).upper() for r in rows}: st.error(f"'{a_short}' đã có.")
                        else:
                            code, err = resolve_partner_code(kind, a_code, used_codes(kind)) if a_code.strip() else ("", "")
                            if err: st.error(err)
                            else:
                                rec = {"short_name": a_short.strip(), "eng_name": a_eng.strip(), "vn_name": a_vn.strip(), "tax_code": a_tax.strip(),
                                       "address_1": a_addr.strip(), code_col: code}
                                db_insert(table, [rec])
                                if code: db_insert("crm_code_registry", [{"code": code, "kind": kind, "owner": rec["short_name"]}])
                                st.session_state[f"_msg_{key}"] = f"Đã thêm {rec['short_name']}" + (f" (mã kín {code})" if code else "")
                                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; st.rerun()
            with st.popover("⋯ Công cụ", help="Nhập / xuất hàng loạt"):
                st.button("🔐 Cấp mã kín từ file Excel", key=f"tool_codes_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "codes"))
                st.button(f"📥 Import danh sách {who} từ Excel", key=f"tool_imp_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "import"))
                if kind == "KH":
                    st.button("👤 Gán Sales phụ trách", key=f"tool_sales_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "sales"),
                              help="Gán / đổi Sales phụ trách nhiều khách cùng lúc – lưu lịch sử từ ngày nào đến ngày nào")
                have = sorted([r for r in rows if safe_str(r.get(code_col))], key=lambda r: safe_str(r.get(code_col)))
                if have:
                    _codes_df = pd.DataFrame([{"Mục CRM": safe_str(r.get("short_name")), "Tên công ty": safe_str(r.get("eng_name")) or safe_str(r.get("vn_name")),
                                   "Mã kín": safe_str(r.get(code_col))} for r in have])
                    st.download_button(f"⬇️ Tải bảng mã kín ({len(have)})", lambda d=_codes_df: xlsx_bytes({"Sheet1": d}), f"MA_KIN_{'KHACH_HANG' if kind == 'KH' else 'NCC'}.xlsx",
                                       key=f"dl_codes_{key}", help="Chỉ dùng NỘI BỘ – không gửi file này cho NCC", width="stretch")
                _xl = df_edit.drop(columns=["id"]).copy()        # xuất đúng FORM (tiêu đề như mẫu) -> sửa xong import lại được
                if "is_epe" in _xl.columns: _xl["is_epe"] = _xl["is_epe"].apply(lambda v: "Y" if is_true(v) else "")
                st.download_button(f"⬇️ Xuất danh sách ra Excel", lambda d=_xl.rename(columns=dict(form)): xlsx_bytes({"Sheet1": d}), f"DANH_SACH_{key.upper()}.xlsx", key=f"dl_list_{key}", width="stretch")
                if can("danger"):
                    st.button(f"⚠️ Reset – xóa toàn bộ {who}…", key=f"tool_reset_{key}", width="stretch", on_click=panel_cb(f"_panel_{key}", "reset"),
                              help="Xóa sạch danh sách để import lại từ đầu (cần mật khẩu)")

        # --- Panel công cụ (chỉ hiện khi chọn trong menu ⋯) ---
        panel = st.session_state.get(f"_panel_{key}")
        if panel:
            with st.container(key=f"card_panel_{key}"):
                p1, p2 = st.columns([6, 1], vertical_alignment="center")
                p1.markdown(f'<span class="crm-eyebrow">{ {"codes": "CẤP MÃ KÍN TỪ FILE EXCEL", "reset": f"RESET – XÓA TOÀN BỘ {who.upper()}", "sales": "GÁN SALES PHỤ TRÁCH KHÁCH"}.get(panel, "IMPORT DANH SÁCH TỪ EXCEL")}</span>',
                            unsafe_allow_html=True)
                p2.button("✕ Đóng", key=f"close_panel_{key}", on_click=panel_cb(f"_panel_{key}"))
                if panel == "codes": render_code_file(table, key, kind, rows, code_col)
                elif panel == "sales" and kind == "KH": render_sales_assign(rows)
                elif panel == "reset" and can("danger"):
                    st.warning(f"Xóa TOÀN BỘ {len(rows):,} {who} để import lại từ đầu. Không hoàn tác được – tải bản sao lưu trước. "
                               "Mã kín đã cấp vẫn giữ trong sổ đăng ký (không cấp trùng cho mục khác).")
                    bk = io.BytesIO(); pd.DataFrame(rows).drop(columns=[c for c in ("id", "created_at") if rows and c in rows[0]]).to_excel(bk, index=False)
                    st.download_button("⬇️ Tải bản sao lưu trước khi xóa", bk.getvalue(), f"SAO_LUU_{key.upper()}_{datetime.now():%Y%m%d_%H%M}.xlsx",
                                       key=f"dl_bk_{key}")
                    rc1, rc2 = st.columns([2, 1], vertical_alignment="bottom")
                    pw = rc1.text_input("Nhập mật khẩu của bạn để xác nhận", type="password", key=f"pw_reset_{key}")
                    if rc2.button(f"Xóa toàn bộ {who}", key=f"btn_reset_{key}", type="primary"):
                        if verify_password(pw):
                            supabase.table(table).delete().neq("id", 0).execute()
                            audit("reset danh sách", table, f"xóa {len(rows)} dòng")
                            st.session_state.pop(f"_panel_{key}", None)
                            st.session_state[f"_msg_{key}"] = f"Đã xóa toàn bộ {len(rows)} {who} – import lại ở ⋯ Công cụ › Import."
                            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; st.rerun()
                        else: st.error("Sai mật khẩu – chưa xóa.")
                else: render_partner_import(table, title, key)

        if q:
            df_edit = df_edit[df_edit[data_cols].apply(lambda col: col.astype(str).str.contains(q, case=False, na=False, regex=False)).any(axis=1)]
        df_edit.insert(0, "Chọn", ticks_all(f"ver_{key}"))
        if kind == "KH":                     # Sales đang phụ trách (chỉ xem – đổi ở ⋯ Công cụ › 👤 Gán Sales, có lưu lịch sử)
            _per = sales_periods(load_sales_assignments()[0]); _nm = sales_user_names()
            df_edit.insert(3 if len(df_edit.columns) > 3 else len(df_edit.columns), "_sales",
                           [_nm.get(sales_of(_per, s, datetime.now().date()), sales_of(_per, s, datetime.now().date())) for s in df_edit["short_name"]])
        _slot_m = sel_slot(key)
        ed = st.data_editor(df_edit, num_rows="fixed", width="stretch", hide_index=True, key=f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}",
                            height=min(560, 38 + 35 * (len(df_edit) + 1)),
                            column_config={"id": None, "Chọn": st.column_config.CheckboxColumn("☐", width="small", help="Tick để sao chép / xóa"),
                                           "_sales": st.column_config.TextColumn("👤 Sales phụ trách", disabled=True,
                                                                                 help="Đổi ở ⋯ Công cụ › 👤 Gán Sales phụ trách (lưu lịch sử từng giai đoạn)"),
                                           "short_name": st.column_config.TextColumn("Tên viết tắt *"),
                                           code_col: st.column_config.TextColumn("🔐 Mã kín", help="Gõ 2 chữ (vd HE) -> app tự cấp đủ mã"),
                                           "misa_code": st.column_config.TextColumn("Mã MISA", help="Mã đối tượng bên kế toán (thường = MST)"),
                                           "is_epe": st.column_config.CheckboxColumn("Chế xuất", help="Doanh nghiệp chế xuất (VAT 0%): VAT đầu vào tính chi phí"),
                                           "province": st.column_config.TextColumn("Tỉnh/thành", help="Tự lấy từ địa chỉ công ty; sửa tay nếu sai"),
                                           "no": st.column_config.TextColumn("No", width="small", help="Kéo / chép số xuống như Excel: số trùng hoặc ô trống tự đánh tiếp khi Lưu"),
                                           "eng_name": st.column_config.TextColumn("Tên tiếng Anh"), "vn_name": st.column_config.TextColumn("Tên tiếng Việt"),
                                           "address_1": st.column_config.TextColumn("Địa chỉ"), "address_2": st.column_config.TextColumn("Địa chỉ 2"),
                                           "contact_person": st.column_config.TextColumn("Người liên hệ"), "director": st.column_config.TextColumn("Giám đốc"),
                                           "phone": st.column_config.TextColumn("Điện thoại"), "tax_code": st.column_config.TextColumn("MST"),
                                           "payment_term": st.column_config.TextColumn("Thanh toán"), "destination": st.column_config.TextColumn("Nơi giao")})
        sel = [r for r in ed.to_dict("records") if is_true(r.get("Chọn"))]

        def _copy():
            recs = []
            for r in sel:
                rec = {c: safe_str(r.get(c)) for c in data_cols if c != "is_epe"}
                rec.update({"short_name": f"{rec['short_name']} (copy)", code_col: "", "misa_code": ""})
                if "is_epe" in data_cols: rec["is_epe"] = "Y" if is_true(r.get("is_epe")) else ""
                recs.append(rec)
            db_insert(table, recs)
            st.session_state[f"_msg_{key}"] = f"Đã sao chép {len(recs)} {who} (thêm '(copy)' – sửa tên viết tắt rồi Lưu)."
            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; st.rerun()

        def _delete():
            ids = [r["id"] for r in sel if r.get("id") is not None and pd.notna(r.get("id"))]
            if ids: supabase.table(table).delete().in_("id", ids).execute()
            st.session_state[f"_msg_{key}"] = f"Đã xóa {len(ids)} {who}: {', '.join(safe_str(r.get('short_name')) for r in sel)[:200]}"
            st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1; st.rerun()

        selection_bar(len(sel), f"sel_{key}", on_delete=_delete if can("danger") or CURRENT_USER["role"] in ("Sales", "Kế toán") else None,
                      on_copy=_copy, what=who, slot=_slot_m,
                      total=len(df_edit), on_clear=set_ticks(f"ver_{key}", f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}", "Chọn"))
        _ok_m = del_ok(f"m_{key}", cleared(f"ed_{key}_{st.session_state.get(f'ver_{key}', 0)}", df_edit), "ô đang có dữ liệu (xoá trắng)")
        if st.button("💾 Lưu thay đổi", key=f"save_{key}", type="primary") and del_pass(_ok_m):
            before = {r["id"]: r for r in df_edit.drop(columns=["Chọn"]).to_dict("records") if pd.notna(r.get("id"))}
            n_up, n_ins = 0, 0
            # 1) Kiểm tra / cấp mã kín cho cả bảng TRƯỚC khi ghi -> sai 1 dòng thì không ghi dòng nào
            taken = used_codes(kind); errors, new_codes, recs_all = [], [], []
            ed = ed.copy()
            if "no" in ed.columns:      # đánh số kiểu Excel (chỉ khi bảng không lọc – lọc thì số ẩn ở dòng khác vẫn có thể trùng)
                if not q and len(ed) == len(df_edit):
                    ed["no"] = autonumber_edited(df_edit["no"].tolist(), ed["no"].tolist(), skip=[not safe_str(x) for x in ed["short_name"]])
            for r in ed.to_dict("records"):
                rec = {c: safe_str(r.get(c)) for c in data_cols if c != "is_epe"}
                if "is_epe" in data_cols: rec["is_epe"] = "Y" if is_true(r.get("is_epe")) else ""
                if not rec.get("short_name"): continue
                old_code = safe_str(before.get(r.get("id"), {}).get(code_col)).upper() if r.get("id") in before else ""
                typed = rec[code_col].upper().replace(" ", "")
                if typed != old_code:
                    code, err = resolve_partner_code(kind, typed, taken)
                    if err: errors.append(f"{rec['short_name']}: {err}")
                    elif code and code in taken: errors.append(f"{rec['short_name']}: mã {code} đã được dùng")
                    elif code: taken.add(code); new_codes.append((code, rec["short_name"]))
                    rec[code_col] = code
                else: rec[code_col] = old_code
                recs_all.append((r, rec))
            if errors:
                st.error("❌ Chưa lưu – sửa các mã sau:\n\n" + "\n".join(f"- {e}" for e in errors))
                st.stop()
            try:
                if new_codes: db_insert("crm_code_registry", [{"code": cd, "kind": kind, "owner": w} for cd, w in new_codes])
                for r, rec in recs_all:
                    rid = r.get("id")
                    if rid is not None and pd.notna(rid) and rid in before:
                        old = dict(before[rid])
                        if "is_epe" in old: old["is_epe"] = "Y" if is_true(old["is_epe"]) else ""
                        if any(rec[c] != safe_str(old.get(c)) for c in data_cols):
                            db_update(table, rec, "id", rid); n_up += 1
                    else:
                        db_insert(table, [rec]); n_ins += 1
                st.session_state[f"_msg_{key}"] = f"Đã lưu: sửa {n_up}, thêm {n_ins} dòng." + \
                    (f" Cấp mã mới: {', '.join(f'{w} → {cd}' for cd, w in new_codes)}" if new_codes else "")
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                st.rerun()
            except Exception as e: st.error(f"Lỗi lưu: {e}")

    def render_partner_import(table, title, key):
        kind = "KH" if table == "crm_customers" else "NCC"
        form = PARTNER_FORM_KH if kind == "KH" else PARTNER_FORM_NCC
        code_col = "cust_code" if kind == "KH" else "supp_code"
        st.caption("Form chuẩn: " + " · ".join(h for _, h in form) + ". Ghép cột THEO TÊN (đổi thứ tự cột không sao; thiếu cột nào thì bỏ qua cột đó). "
                   "Trùng short_name = cập nhật, chưa có = thêm mới. Mã kín trong file đã cấp cho mục khác -> báo lỗi, không ghi gì.")
        up = st.file_uploader(f"Upload Excel {title}", type=["xlsx"], key=f"up_{key}_master")
        replace_all = st.checkbox("Xóa TOÀN BỘ dữ liệu cũ trước khi import", key=f"repl_{key}") if can("danger") else False
        pw = st.text_input("Mật khẩu của bạn (xác nhận xóa toàn bộ)", type="password", key=f"pw_{key}") if replace_all else ""
        if up and st.button("🚀 Import", key=f"imp_{key}", type="primary"):
            try:
                recs, info = read_partner_file(up.getvalue(), kind)
                seen = {}
                for r in recs: seen[r["short_name"].upper()] = r                # trùng tên trong file: giữ dòng cuối
                recs = list(seen.values())
                if not recs: st.warning("File không có dòng nào có short_name (Tên viết tắt)!"); return
                if replace_all and not verify_password(pw): st.error("Sai mật khẩu – không xóa dữ liệu cũ."); return
                old_rows = [] if replace_all else fetch_all_rows(table)
                existing = {safe_str(r.get("short_name")).upper(): r for r in old_rows}
                # Mã kín: không được trùng mục KHÁC (trong CRM hoặc sổ đăng ký), định dạng phải đúng
                owners = {safe_str(r.get(code_col)).upper(): safe_str(r.get("short_name")).upper() for r in old_rows if safe_str(r.get(code_col))}
                reg = {safe_str(r.get("code")).upper(): safe_str(r.get("owner")).upper() for r in fetch_all_rows("crm_code_registry")
                       if safe_str(r.get("kind")) == kind}
                errs, new_codes, in_file = [], [], {}
                for r in recs:
                    c = r.get(code_col, "")
                    if not c: continue
                    me = r["short_name"].upper()
                    if not PARTNER_CODE_RE[kind].fullmatch(c): errs.append(f"{r['short_name']}: mã '{c}' sai định dạng")
                    elif owners.get(c, me) != me or reg.get(c, me) != me or in_file.get(c, me) != me:
                        errs.append(f"{r['short_name']}: mã '{c}' đã dùng cho {owners.get(c) or reg.get(c) or in_file.get(c)}")
                    else:
                        in_file[c] = me
                        if c not in reg: new_codes.append((c, r["short_name"]))
                if errs:
                    st.error("❌ Chưa import – sửa các mã kín sau:\n\n" + "\n".join(f"- {e}" for e in errs[:30])); return
                if replace_all: supabase.table(table).delete().neq("id", 0).execute()
                n_up, new_recs = 0, []
                for rec in recs:
                    old = existing.get(rec["short_name"].upper())
                    if old is not None:
                        if any(safe_str(rec[k]) != safe_str(old.get(k)) for k in rec):   # chỉ ghi dòng có thay đổi
                            db_update(table, rec, "id", old.get("id")); n_up += 1
                    else: new_recs.append(rec)
                for k in range(0, len(new_recs), 100): db_insert(table, new_recs[k:k + 100])
                if new_codes: db_insert("crm_code_registry", [{"code": c, "kind": kind, "owner": w} for c, w in new_codes])
                miss = [h for f, h in form if f not in info["map"]]
                st.session_state[f"_msg_{key}"] = f"Import xong: thêm mới {len(new_recs)}, cập nhật {n_up}." + \
                    (f" File không có cột: {', '.join(miss)} (giữ nguyên dữ liệu cũ của các cột này)." if miss else "")
                st.session_state[f"ver_{key}"] = st.session_state.get(f"ver_{key}", 0) + 1
                st.session_state.pop(f"_panel_{key}", None)
                st.rerun()
            except ValueError as e: st.error(f"❌ {e}")
            except Exception as e: st.error(f"Lỗi Import: {e}")

    # ------------------------------------------------------------------ MÃ HÀNG (SKU)
    def render_item_master():
        import difflib
        sec("MASTER DATA · MÃ HÀNG", "Danh mục mã hàng chuẩn (MISA)", help="Mã chuẩn = mã hàng MISA (HH00196, DV00012…). Mã của khách (HEV CODE, IMV CODE…) và mã NCC là bí danh trỏ về mã chuẩn. Hàng mới: CRM cấp mã tiếp theo rồi xuất file cho kế toán đưa vào MISA.")
        if st.session_state.get("_msg_sku"): st.success(st.session_state.pop("_msg_sku"))
        items = fetch_all_rows("crm_items")
        df = pd.DataFrame(items)
        cols = ["sku", "item_name", "specs", "unit", "item_type", "vat_pct", "source", "misa_synced"]
        if df.empty: df = pd.DataFrame(columns=["id"] + cols)
        for c in cols:
            if c not in df.columns: df[c] = ""
        not_synced = df[(df["source"].apply(safe_str) == "CRM") & (df["misa_synced"].apply(safe_str) != "Y")]
        m1, m2, m3 = st.columns(3)
        m1.metric("Tổng mã hàng", len(df)); m2.metric("Tạo mới trong CRM, CHƯA có trong MISA", len(not_synced))
        m3.metric("Mã bí danh (mã khách/NCC)", len(fetch_all_rows("crm_item_aliases")))

        q = st.text_input("🔍 Tìm mã / tên / specs (không cần dấu)", key="q_sku")
        view = df[["id"] + cols].copy()
        for c in ["sku", "item_name", "specs", "unit", "item_type", "source"]: view[c] = view[c].apply(safe_str)
        view["vat_pct"] = view["vat_pct"].apply(lambda v: float(vat_opt(v)) if safe_str(v) != "" else None)
        view["misa_synced"] = view["misa_synced"].apply(lambda v: safe_str(v).upper() == "Y")
        if q:
            kw = norm_key(q); view = view[view.apply(lambda r: kw in norm_key(f"{r['sku']} {r['item_name']} {r['specs']}"), axis=1)]
        ed = st.data_editor(view.head(500), hide_index=True, width="stretch", key=f"ed_sku_{st.session_state.get('ver_sku', 0)}",
                            column_config={"id": None, "sku": st.column_config.TextColumn("Mã (MISA)", disabled=True),
                                           "item_type": st.column_config.SelectboxColumn("Loại", options=list(SKU_PREFIX)),
                                           "vat_pct": st.column_config.SelectboxColumn("VAT %", options=[0.0, 8.0, 10.0]),
                                           "source": st.column_config.TextColumn("Nguồn", disabled=True),
                                           "misa_synced": st.column_config.CheckboxColumn("Đã có trong MISA")})
        if len(view) > 500: st.caption(f"Đang hiện 500/{len(view)} dòng – gõ ô tìm kiếm để lọc.")
        _ok_sku = del_ok("sku", cleared(f"ed_sku_{st.session_state.get('ver_sku', 0)}", view.head(500)), "ô đang có dữ liệu (xoá trắng)")
        if st.button("💾 Lưu danh mục mã hàng", key="btn_save_sku") and del_pass(_ok_sku):
            orig = view.set_index("id"); n = 0
            for r in ed.to_dict("records"):
                if r["id"] not in orig.index: continue
                o = orig.loc[r["id"]]
                pay = {c: safe_str(r[c]) for c in ["item_name", "specs", "unit", "item_type"] if safe_str(r[c]) != safe_str(o[c])}
                if safe_str(r["vat_pct"]) != safe_str(o["vat_pct"]): pay["vat_pct"] = to_float(r["vat_pct"])
                if is_true(r["misa_synced"]) != is_true(o["misa_synced"]): pay["misa_synced"] = "Y" if is_true(r["misa_synced"]) else ""
                if pay: db_update("crm_items", pay, "id", r["id"]); n += 1
            st.session_state["_msg_sku"] = f"✅ Đã lưu {n} mã hàng."; st.session_state["ver_sku"] = st.session_state.get("ver_sku", 0) + 1; st.rerun()

        with st.expander("➕ TẠO MÃ HÀNG MỚI (khi hàng chưa có trong MISA)", expanded=False):
            f1, f2, f3, f4 = st.columns([1, 3, 3, 1])
            n_type = f1.selectbox("Loại", list(SKU_PREFIX), key="new_sku_type")
            n_name = f2.text_input("Tên hàng chuẩn *", key="new_sku_name")
            n_specs = f3.text_input("Specs / Model", key="new_sku_specs")
            n_unit = f4.text_input("ĐVT", value="Cái", key="new_sku_unit")
            g1, g2 = st.columns([1, 3])
            n_vat = g1.selectbox("VAT %", ["8", "10", "0"], key="new_sku_vat")
            code_preview = next_sku(SKU_PREFIX[n_type], [i.get("sku") for i in items] + [r.get("code") for r in fetch_all_rows("crm_code_registry") if r.get("kind") == "SKU"])
            g2.info(f"Mã sẽ cấp: **{code_preview}**")
            # Chống tạo trùng: tìm hàng đã có gần giống
            similar = []
            if n_name.strip():
                target = norm_key(n_name + n_specs)
                for it in items:
                    s = difflib.SequenceMatcher(None, target, norm_key(safe_str(it.get("item_name")) + safe_str(it.get("specs")))).ratio()
                    if s >= 0.8: similar.append((s, it))
                similar.sort(key=lambda x: -x[0])
            force = False
            if similar:
                st.warning("⚠️ Đã có mã gần giống – kiểm tra trước để tránh 1 hàng 2 mã:\n\n" +
                           "\n".join(f"- **{safe_str(it.get('sku'))}** – {safe_str(it.get('item_name'))} {safe_str(it.get('specs'))} (giống {s:.0%})" for s, it in similar[:5]))
                force = st.checkbox("Vẫn là hàng KHÁC, tạo mã mới", key="new_sku_force")
            if st.button("✅ Tạo mã hàng", key="btn_new_sku"):
                if not n_name.strip(): st.error("Nhập tên hàng!")
                elif similar and not force: st.error("Có mã gần giống – tick 'Vẫn là hàng KHÁC' nếu chắc chắn.")
                else:
                    db_insert("crm_items", [{"sku": code_preview, "item_name": n_name.strip(), "specs": n_specs.strip(), "unit": n_unit.strip(),
                                             "item_type": n_type, "vat_pct": to_float(n_vat), "source": "CRM", "misa_synced": ""}])
                    db_insert("crm_code_registry", [{"code": code_preview, "kind": "SKU", "owner": n_name.strip()}])
                    st.session_state["_msg_sku"] = f"✅ Đã tạo mã {code_preview}. Nhớ xuất file 'Mã mới cho MISA' gửi kế toán."
                    st.rerun()

        with st.expander("🔗 MÃ BÍ DANH: mã của khách (HEV CODE, IMV CODE…) / mã NCC cho 1 mã hàng", expanded=False):
            opts = {f"{safe_str(i.get('sku'))} – {safe_str(i.get('item_name'))[:60]}": safe_str(i.get("sku")) for i in items}
            if not opts: st.caption("Chưa có mã hàng – import tồn kho MISA hoặc tạo mã mới trước.")
            else:
                pick = st.selectbox("Chọn mã hàng", list(opts), key="alias_pick")
                sku = opts[pick]
                als = [a for a in fetch_all_rows("crm_item_aliases") if safe_str(a.get("sku")).upper() == sku.upper()]
                partners = sorted({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers")} |
                                  {safe_str(r.get("short_name")) for r in fetch_all_rows("crm_suppliers")} - {""})
                adf = pd.DataFrame([{"partner_type": a.get("partner_type", "KH"), "partner": safe_str(a.get("partner")), "code_type": safe_str(a.get("code_type")),
                                     "alias_code": safe_str(a.get("alias_code"))} for a in als] or [], columns=["partner_type", "partner", "code_type", "alias_code"])
                st.caption("Vd: KH | HANSOL | HEV CODE | 02006-NOZZL-002  ·  KH | IMV | IMV CODE | 1039116000  ·  NCC | KAMI | Part No | KM-BELT-15")
                aed = st.data_editor(adf, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_alias_{sku}_{st.session_state.get('ver_alias', 0)}",
                                     column_config={"partner_type": st.column_config.SelectboxColumn("Loại", options=["KH", "NCC"]),
                                                    "partner": st.column_config.SelectboxColumn("Khách / NCC", options=partners),
                                                    "code_type": st.column_config.TextColumn("Tên loại mã (vd HEV CODE)"),
                                                    "alias_code": st.column_config.TextColumn("Mã")})
                _ok_al = del_ok("alias", len(als) - sum(1 for r in aed.to_dict("records") if safe_str(r.get("alias_code"))), "mã bí danh")
                if st.button("💾 Lưu mã bí danh", key="btn_save_alias") and del_pass(_ok_al):
                    clash = []
                    other = {(safe_str(a.get("partner")).lower(), norm_key(a.get("alias_code"))): safe_str(a.get("sku"))
                             for a in fetch_all_rows("crm_item_aliases") if safe_str(a.get("sku")).upper() != sku.upper()}
                    rows_new = [r for r in aed.to_dict("records") if safe_str(r.get("alias_code"))]
                    for r in rows_new:
                        k = (safe_str(r.get("partner")).lower(), norm_key(r.get("alias_code")))
                        if k in other: clash.append(f"{r.get('partner')} – {r.get('alias_code')} đang thuộc mã {other[k]}")
                    if clash: st.error("❌ Mã bí danh bị trùng với mã hàng khác:\n\n" + "\n".join(f"- {x}" for x in clash))
                    else:
                        if als: supabase.table("crm_item_aliases").delete().in_("id", [a["id"] for a in als]).execute()
                        db_insert("crm_item_aliases", [{"sku": sku, "partner_type": safe_str(r.get("partner_type")) or "KH", "partner": safe_str(r.get("partner")),
                                                        "code_type": safe_str(r.get("code_type")), "alias_code": safe_str(r.get("alias_code")),
                                                        "alias_name": ""} for r in rows_new])
                        st.session_state["_msg_sku"] = (f"✅ Đã lưu {len(rows_new)} mã bí danh cho {sku}." if rows_new else f"✅ Đã xoá hết mã bí danh của {sku}.")
                        st.session_state["ver_alias"] = st.session_state.get("ver_alias", 0) + 1; st.rerun()

        with st.expander("🔗 GẮN MÃ MISA CHO BẢNG GIÁ MUA (Kho) – gợi ý tự động theo tên", expanded=False):
            buys = [b for b in fetch_all_rows("crm_purchases") if not safe_str(b.get("sku"))]
            st.caption(f"{len(buys)} dòng giá mua chưa có mã chuẩn. App gợi ý mã MISA giống nhất theo tên + specs; tick để xác nhận.")
            # Chỉ tính gợi ý khi bấm (so từng dòng với cả danh mục rất nặng -> trước đây làm trang Master Data chậm ~10 giây)
            if buys and items and st.button("🔍 Tạo gợi ý", key="btn_make_sugg"):
                st.session_state["_sugg_on"] = True
            if buys and items and st.session_state.get("_sugg_on"):
                keys_i = [(norm_key(safe_str(i.get("item_name")) + safe_str(i.get("specs"))), norm_key(i.get("item_name")), i) for i in items]
                sug = []
                for b in buys[:300]:
                    t1 = norm_key(safe_str(b.get("item_name")) + safe_str(b.get("specs"))); t2 = norm_key(b.get("item_name") or b.get("item_code"))
                    best, bs = None, 0.0
                    for k1, k2, it in keys_i:
                        s = max(difflib.SequenceMatcher(None, t1, k1).ratio(), difflib.SequenceMatcher(None, t2, k2).ratio())
                        if s > bs: best, bs = it, s
                    sug.append({"id": b["id"], "OK": bs >= 0.92, "Giá mua: mã/tên": f"{safe_str(b.get('item_code'))} | {safe_str(b.get('item_name'))}"[:80],
                                "Specs": safe_str(b.get("specs"))[:50], "Gợi ý SKU": safe_str(best.get("sku")) if best and bs >= 0.6 else "",
                                "Tên MISA": safe_str(best.get("item_name"))[:60] if best and bs >= 0.6 else "", "Giống": f"{bs:.0%}"})
                sdf = pd.DataFrame(sug)
                sed = st.data_editor(sdf, hide_index=True, width="stretch", key=f"ed_sugg_{st.session_state.get('ver_sugg', 0)}",
                                     column_config={"id": None, "OK": st.column_config.CheckboxColumn("Xác nhận"),
                                                    "Gợi ý SKU": st.column_config.TextColumn("SKU (sửa được)")},
                                     disabled=["Giá mua: mã/tên", "Specs", "Tên MISA", "Giống"])
                if st.button("💾 Gắn mã cho các dòng đã xác nhận", key="btn_link_sku"):
                    valid = {safe_str(i.get("sku")).upper() for i in items}
                    ok = [r for r in sed.to_dict("records") if is_true(r["OK"]) and safe_str(r["Gợi ý SKU"]).upper() in valid]
                    for r in ok: db_update("crm_purchases", {"sku": safe_str(r["Gợi ý SKU"]).upper()}, "id", r["id"])
                    st.session_state["_msg_sku"] = f"✅ Đã gắn mã chuẩn cho {len(ok)} dòng giá mua."; st.session_state["_sugg_on"] = False
                    st.session_state["ver_sugg"] = st.session_state.get("ver_sugg", 0) + 1; st.rerun()

        if len(not_synced):
            _misa_df = pd.DataFrame({"Mã hàng": not_synced["sku"], "Tên hàng": not_synced["item_name"], "Quy cách": not_synced["specs"],
                          "ĐVT": not_synced["unit"], "Tính chất": not_synced["item_type"], "Thuế suất GTGT (%)": not_synced["vat_pct"]})
            st.download_button(f"📤 Xuất {len(not_synced)} mã mới cho kế toán đưa vào MISA", lambda d=_misa_df: xlsx_bytes({"Sheet1": d}), "MA_HANG_MOI_CHO_MISA.xlsx",
                               help="Kế toán đối chiếu cột với mẫu import 'Vật tư hàng hóa' của MISA AMIS rồi import. Xong thì tick 'Đã có trong MISA'.")

    # ------------------------------------------------------------------ GIÁ CŨ (Google Sheet / Excel)
    def render_price_history_import():
        sec("MASTER DATA · GIÁ CŨ", "Lịch sử giá đã báo", help="Nhập giá đã báo cũ (Google Sheet / Excel) để khi làm báo giá app tự hiện giá cũ + ngày báo và hỏi có dùng lại không. Nhập lại nhiều lần không bị trùng.")
        if st.session_state.get("_msg_ph"): st.success(st.session_state.pop("_msg_ph"))
        logs = fetch_all_rows("crm_quotations_log")
        n_imp = sum(1 for r in logs if safe_str(r.get("history_id")).startswith("IMP-"))
        st.caption(f"Nhập giá đã báo cũ (lưu trên Google Sheet / Excel) để khi làm báo giá app tự hiện **giá cũ + ngày báo** và hỏi có dùng lại không. "
                   f"Đang có {n_imp:,} dòng giá cũ đã nhập. Nhập lại / đồng bộ lại nhiều lần **không bị trùng**.")
        src = st.radio("Nguồn dữ liệu", ["🌐 Google Sheet (link)", "📄 File Excel"], horizontal=True, key="ph_src", label_visibility="collapsed")
        if src.startswith("🌐"):
            g1, g2 = st.columns([4, 1])
            url = g1.text_input("Link Google Sheet", value=safe_str(st.secrets.get("price_history_sheet", "")), key="ph_url",
                                placeholder="https://docs.google.com/spreadsheets/d/...", label_visibility="collapsed")
            if g2.button("⬇️ Đọc Sheet", key="ph_fetch", width="stretch"):
                with st.spinner("Đang tải Google Sheet..."): data, err = fetch_google_sheet_xlsx(url)
                if err: st.error(err)
                else: st.session_state["_ph_data"] = (data, "Google Sheet")
        else:
            f = st.file_uploader("File Excel lịch sử giá", type=["xlsx", "xlsm"], key="ph_file", label_visibility="collapsed")
            if f: st.session_state["_ph_data"] = (f.getvalue(), f.name)
        if "_ph_data" not in st.session_state: return
        data, fname = st.session_state["_ph_data"]
        try: sheets = read_price_history(data)
        except Exception as e: st.error(f"Không đọc được file: {e}"); return
        ok = [s for s in sheets if s["rows"]]
        bad = [s for s in sheets if not s["rows"]]
        if bad:
            with st.expander(f"⚠️ {len(bad)} sheet không nhận ra cột giá / mã hàng (bỏ qua)"):
                for s in bad: st.write(f"**{s['sheet']}** – tiêu đề: {', '.join(h for h in s['headers'] if h)[:300] or '(trống)'}")
                st.caption("Cần có cột giá (vd 'Giá bán', 'Unit price', 'Đơn giá') và cột 'Mã hàng'/'Item code' hoặc 'Tên hàng'/'Description'.")
        if not ok: st.warning("Không sheet nào có dữ liệu giá."); return
        sel = st.multiselect("Sheet cần nhập", [s["sheet"] for s in ok], default=[s["sheet"] for s in ok], key="ph_sheets")
        use = [s for s in ok if s["sheet"] in sel]
        fld = {"customer": "Khách", "date": "Ngày", "quote_no": "Số BG", "code": "Mã", "name": "Tên", "specs": "Quy cách", "qty": "SL", "unit_price": "Giá"}
        st.dataframe(pd.DataFrame([{"Sheet": s["sheet"], "Số dòng giá": len(s["rows"]),
                                    "Cột nhận ra": ", ".join(f"{fld[k]}='{s['headers'][i]}'" for k, i in s["map"].items() if k in fld and i < len(s["headers"])),
                                    "Khách lấy từ": "cột Khách" if "customer" in s["map"] else "TÊN SHEET"} for s in use]), hide_index=True, width="stretch")
        # Ghép tên khách trong file -> khách trong CRM (tự đoán, sửa được)
        customers = fetch_all_rows("crm_customers")
        raw_names = sorted({r["customer"] or s["sheet"] for s in use for r in s["rows"]})
        SKIP = "— bỏ qua —"
        shorts = sorted({safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))})
        df_map = pd.DataFrame([{"Tên khách trong file": n, "Khách trong CRM": match_customer_name(n, customers) or SKIP} for n in raw_names])
        st.markdown(f"**Ghép khách hàng** ({sum(df_map['Khách trong CRM'] != SKIP)}/{len(df_map)} tự nhận ra – sửa ô nào sai/thiếu):")
        ed_map = st.data_editor(df_map, hide_index=True, width="stretch", disabled=["Tên khách trong file"], key=f"ph_map_{hash(data) % 10**8}",
                                column_config={"Khách trong CRM": st.column_config.SelectboxColumn(options=[SKIP] + shorts)})
        cust_map = {r["Tên khách trong file"]: ("" if r["Khách trong CRM"] in (SKIP, None) else r["Khách trong CRM"]) for r in ed_map.to_dict("records")}
        recs, n_dup, n_nocust = price_history_records(use, cust_map, logs, f"IMP-{datetime.now().strftime('%y%m%d%H%M%S')}")
        st.write(f"Sẽ nhập **{len(recs):,}** dòng giá cũ" + (f" · bỏ {n_dup:,} dòng đã có" if n_dup else "") + (f" · bỏ {n_nocust:,} dòng chưa ghép khách" if n_nocust else ""))
        if recs:
            with st.expander("Xem trước 50 dòng đầu"):
                st.dataframe(pd.DataFrame(recs[:50])[["customer", "date", "quote_no", "item_code", "item_name", "specs", "qty", "unit_price"]], hide_index=True, width="stretch")
            if st.button(f"✅ NHẬP {len(recs):,} DÒNG GIÁ CŨ", key="ph_import", type="primary"):
                for k in range(0, len(recs), 500): db_insert("crm_quotations_log", recs[k:k + 500])
                st.session_state["_msg_ph"] = f"✅ Đã nhập {len(recs):,} dòng giá cũ từ {fname} cho {len({r['customer'] for r in recs})} khách."
                st.session_state.pop("_ph_data", None); st.rerun()

    # ------------------------------------------------------------------ BÁO GIÁ PHÁP NHÂN (file đã làm) -> LỊCH SỬ + FORM (user 25/10)
    def render_entity_quote_import():
        sec("MASTER DATA · BÁO GIÁ PHÁP NHÂN", "Import file báo giá theo pháp nhân",
            help="Upload file báo giá đã làm (form APL / CSG / OLP / NEXGA): app đọc số BG, ngày, khách, bảng hàng -> lưu vào Lịch sử báo giá gắn pháp nhân. "
                 "Tùy chọn lưu luôn file làm form QUOTE-<PN> để xuất báo giá sau này (thay form đang có cần mật khẩu Admin).")
        if st.session_state.get("_msg_eq"): st.success(st.session_state.pop("_msg_eq"))
        files = st.file_uploader("File báo giá pháp nhân (.xlsx)", type=["xlsx", "xlsm"], accept_multiple_files=True, key=f"eq_up_{st.session_state.get('ver_eq', 0)}")
        if not files: return
        customers = fetch_all_rows("crm_customers")
        shorts = sorted({safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))})
        logs = fetch_all_rows("crm_quotations_log")
        tmpl_names = {safe_str(t.get("template_name")).strip().upper() for t in fetch_all_rows("crm_templates")}
        plan, forms = [], []
        for fi, f in enumerate(files):
            try: qs = read_entity_quote_file(f.getvalue(), f.name)
            except Exception as e: st.error(f"❌ {f.name}: không đọc được file ({e})"); continue
            if not qs: st.warning(f"⚠️ {f.name}: không tìm thấy bảng hàng (cần cột Item / Description, Q'ty, Unit price)."); continue
            for qi, q in enumerate(qs):
                k = f"eq_{fi}_{qi}_{hash(f.name) % 10**6}"
                with st.container(border=True):
                    st.markdown(f"**{f.name}**" + (f" · sheet {q['sheet']}" if len(qs) > 1 else "") + f" – {len(q['lines'])} dòng hàng")
                    c1, c2, c3, c4 = st.columns([1, 2, 2, 1])
                    ent = c1.selectbox("Pháp nhân *", [""] + ENTITIES, index=([""] + ENTITIES).index(q["entity"]), key=f"{k}_ent")
                    guess = match_customer_name(q["customer"], customers)
                    cust = c2.selectbox("Khách *", [""] + shorts, index=([""] + shorts).index(guess) if guess in shorts else 0, key=f"{k}_cust",
                                        help=f"Trong file: {q['customer'] or '(không thấy)'}")
                    qn = q["quote_no"] or re.sub(r"\.xls[xm]?$", "", f.name, flags=re.I)
                    qn = c3.text_input("Số báo giá", value=qn if not ent or qn.upper().startswith(ent + "-") else f"{ent}-{qn}", key=f"{k}_no")
                    c4.text_input("Ngày", value=q["date"], key=f"{k}_date", disabled=True)
                    st.dataframe(pd.DataFrame(q["lines"])[["code", "name", "specs", "qty", "unit_price"]].rename(columns={
                        "code": "Mã", "name": "Tên hàng", "specs": "Specs", "qty": "SL", "unit_price": "Đơn giá"}), hide_index=True, width="stretch")
                    if qi == 0 and ent and st.checkbox(f"Lưu file này làm form QUOTE-{ent} (xuất báo giá {ent} theo form này)", key=f"{k}_tmpl"):
                        forms.append((f, ent))
                    plan.append((q, ent, cust, qn.strip()))
        if not plan: return
        miss = [p for p in plan if not (p[1] and p[2] and p[3])]
        overwrite = [e for _, e in forms if f"QUOTE-{e}" in tmpl_names]
        pw = st.text_input("Mật khẩu Admin (thay form " + ", ".join(f"QUOTE-{e}" for e in overwrite) + " đang có)", type="password", key="eq_pw") if overwrite else ""
        if st.button(f"✅ LƯU {len(plan)} BÁO GIÁ VÀO LỊCH SỬ" + (f" + {len(forms)} FORM" if forms else ""), type="primary", key="eq_save"):
            if miss: st.error("Chọn đủ Pháp nhân, Khách và Số báo giá cho mọi file."); return
            if overwrite and pw != ADMIN_PASS: st.error("Sai mật khẩu Admin – không thay form đang có."); return
            done, same, me = [], [], CURRENT_USER.get("username", "")
            for i, (q, ent, cust, qn) in enumerate(plan):
                recs = entity_quote_records(q, ent, cust, qn, f"QIMP-{datetime.now().strftime('%y%m%d%H%M%S')}-{i}", me)
                save_no, prev = plan_quote_save(qn, cust, recs, logs)
                if save_no is None: same.append(qn); continue
                for r in recs: r["quote_no"] = save_no
                db_insert("crm_quotations_log", recs); logs += recs; done.append(f"{save_no} ({ent}, {cust}, {len(recs)} dòng)")
            msg_f = []
            for f, ent in forms:
                try: fill_entity_quote(f.getvalue(), ent, {"quote_no": "TEST"}, [{"name": "Test", "qty": 1, "price": 1}])
                except ValueError as e: st.error(f"❌ Form {f.name}: {e}"); continue
                lnk, fid = upload_to_drive_simple(io.BytesIO(f.getvalue()), "CRM_TEMPLATES", f"TMP_QUOTE-{ent}.xlsx")
                if fid:
                    db_insert("crm_templates", [{"template_name": f"QUOTE-{ent}", "file_id": fid, "last_updated": datetime.now().strftime("%d/%m/%Y")}])
                    msg_f.append(f"QUOTE-{ent}")
                else: st.error(f"❌ Upload form QUOTE-{ent} lên Google Drive thất bại.")
            st.session_state["_msg_eq"] = ("✅ Đã lưu lịch sử: " + "; ".join(done) if done else "Không có báo giá mới.") + \
                (f" · Bỏ qua (đã có, giống hệt): {', '.join(same)}" if same else "") + (f" · Đã lưu form: {', '.join(msg_f)}" if msg_f else "")
            st.session_state["ver_eq"] = st.session_state.get("ver_eq", 0) + 1; st.rerun()

    # ------------------------------------------------------------------ IMPORT MISA
    def render_misa_import():
        sec("MASTER DATA · MISA AMIS", "Đồng bộ với MISA AMIS", help="Xuất file từ MISA AMIS rồi upload vào đây. CRM nối khách/NCC theo mã số thuế, hàng hóa theo mã hàng MISA. Không xóa dữ liệu CRM.")
        if st.session_state.get("_msg_misa"): st.success(st.session_state.pop("_msg_misa"))
        c1, c2, c3 = st.columns(3)
        f_kh = c1.file_uploader("Danh sách khách hàng (MISA)", type=["xlsx"], key="misa_kh")
        f_ncc = c2.file_uploader("Danh sách nhà cung cấp (MISA)", type=["xlsx"], key="misa_ncc")
        f_tk = c3.file_uploader("Tổng hợp tồn kho (MISA)", type=["xlsx"], key="misa_tk")

        def sync_partners(fobj, table, label):
            dfm = read_misa_partner_list(fobj.getvalue())
            if dfm.empty: st.error(f"Không đọc được file {label} (cần cột 'Mã khách hàng'/'Mã nhà cung cấp')."); return
            crm = fetch_all_rows(table)
            # 1 MST có thể ứng với NHIỀU mục trong CRM (vd Dreamtech: DRT PBA SMT, DRT FTR 1... = các bộ phận cùng 1 công ty)
            # -> nối TẤT CẢ với cùng 1 mã MISA (kế toán xuất hóa đơn cho cả công ty)
            by_mst, by_misa = {}, {}
            for r in crm:
                d = re.sub(r"\D", "", safe_str(r.get("tax_code")))
                if d: by_mst.setdefault(d, []).append(r)
                if safe_str(r.get("misa_code")): by_misa.setdefault(safe_str(r.get("misa_code")).upper(), []).append(r)
            same_mst = {k: [safe_str(x.get("short_name")) for x in v] for k, v in by_mst.items() if len(v) > 1}
            shorts = {safe_str(r.get("short_name")).upper() for r in crm}
            n_link, n_new, new_recs = 0, 0, []
            for m in dfm.to_dict("records"):
                mst = re.sub(r"\D", "", m["tax_code"]) or (re.sub(r"\D", "", m["misa_code"]) if re.fullmatch(r"[\d-]+", m["misa_code"]) else "")
                hits = {h["id"]: h for h in (by_misa.get(m["misa_code"].upper(), []) + (by_mst.get(mst, []) if mst else []))}
                if hits:
                    for hit in hits.values():
                        pay = {"misa_code": m["misa_code"]}
                        if not safe_str(hit.get("tax_code")) and m["tax_code"]: pay["tax_code"] = m["tax_code"]
                        if not safe_str(hit.get("address_1")) and m["address"]: pay["address_1"] = m["address"]
                        if safe_str(hit.get("misa_code")) != m["misa_code"] or len(pay) > 1:
                            db_update(table, pay, "id", hit["id"])
                    n_link += 1
                else:
                    short = derive_short_name(m["name"]); base = short; k = 2
                    while short.upper() in shorts: short = f"{base} {k}"; k += 1
                    shorts.add(short.upper())
                    new_recs.append({"short_name": short, "eng_name": m["name"], "vn_name": m["name"], "address_1": m["address"],
                                     "tax_code": m["tax_code"] or mst, "misa_code": m["misa_code"]}); n_new += 1
            for k in range(0, len(new_recs), 100): db_insert(table, new_recs[k:k + 100])
            linked = {safe_str(x).upper() for x in dfm["misa_code"]}
            crm_only = [safe_str(r.get("short_name")) for r in fetch_all_rows(table) if safe_str(r.get("misa_code")).upper() not in linked]
            dup_names = [k for k, v in collections.Counter(safe_str(r.get("short_name")).upper() for r in fetch_all_rows(table)).items() if v > 1 and k]
            st.session_state["_msg_misa"] = (f"✅ {label}: nối được {n_link}, thêm mới {n_new} (tên viết tắt tự gợi ý – nên kiểm tra & đặt mã kín). "
                                             f"{len(crm_only)} đối tượng trong CRM chưa có trong MISA" + (f": {', '.join(crm_only[:15])}…" if crm_only else ".")
                                             + (f" ℹ️ Nhiều mục CRM chung 1 MST (đã nối cùng mã MISA): " + "; ".join(", ".join(v) for v in same_mst.values()) + "." if same_mst else "")
                                             + (f" ⚠️ Tên viết tắt bị TRÙNG trong CRM – nên gộp/xóa bớt: {', '.join(dup_names)}." if dup_names else ""))
            st.rerun()

        if f_kh and c1.button("🔄 Đồng bộ khách hàng", key="btn_misa_kh"): sync_partners(f_kh, "crm_customers", "Khách hàng")
        if f_ncc and c2.button("🔄 Đồng bộ nhà cung cấp", key="btn_misa_ncc"): sync_partners(f_ncc, "crm_suppliers", "Nhà cung cấp")

        if f_tk:
            as_of, dft = read_misa_stock(f_tk.getvalue())
            if dft.empty: st.error("Không đọc được file Tổng hợp tồn kho (cần cột 'Mã hàng').")
            else:
                st.write(f"**Tồn kho MISA đến ngày {as_of or '?'}**: {dft.sku.nunique()} mã, giá trị **{fmt_num(dft.value.sum())} đ**")
                an = stock_anomalies(dft)
                bad_val = sum(v.value.abs().sum() for k, v in an.items() if k != "Cùng tên nhưng khác mã" and k != "1 mã nằm ở nhiều kho")
                if any(len(v) for v in an.values()):
                    st.warning(f"⚠️ Sổ kho MISA có lỗi cần kế toán xử lý trước khi chốt số dư đầu kỳ (giá trị liên quan ~{fmt_num(bad_val)} đ):")
                    for k, v in an.items():
                        if len(v):
                            with st.expander(f"{k}: {v.sku.nunique()} mã" + (f" – {fmt_num(v.value.sum())} đ" if v.value.sum() else "")):
                                st.dataframe(v, hide_index=True, width="stretch")
                    out = io.BytesIO()
                    with pd.ExcelWriter(out) as xw:
                        for k, v in an.items():
                            if len(v): v.to_excel(xw, sheet_name=re.sub(r"[^\w ]", "", norm_key(k))[:30] or "loi", index=False)
                    st.download_button("📥 Tải báo cáo lỗi sổ kho (gửi kế toán)", out.getvalue(), f"LOI_SO_KHO_MISA_{safe_fname(as_of)}.xlsx")
                if st.button("🔄 Nhập danh mục hàng + số tồn MISA vào CRM", key="btn_misa_tk"):
                    have = {safe_str(i.get("sku")).upper(): i for i in fetch_all_rows("crm_items")}
                    typ = lambda w: next((t for t in SKU_PREFIX if norm_key(t) in norm_key(w)), "Hàng hóa")
                    new_items, n_upd = [], 0
                    for r in dft.drop_duplicates("sku").to_dict("records"):
                        if r["sku"] in have:
                            it = have[r["sku"]]
                            pay = {k: v for k, v in [("item_name", r["item_name"]), ("unit", r["unit"])] if v and safe_str(it.get(k)) != v}
                            if safe_str(it.get("misa_synced")) != "Y": pay["misa_synced"] = "Y"
                            if pay: db_update("crm_items", pay, "id", it["id"]); n_upd += 1   # chỉ ghi mã có thay đổi (mỗi lệnh ~0,5s)
                        else:
                            new_items.append({"sku": r["sku"], "item_name": r["item_name"], "unit": r["unit"], "item_type": typ(r["warehouse"]),
                                              "source": "MISA", "misa_synced": "Y"})
                    for k in range(0, len(new_items), 200): db_insert("crm_items", new_items[k:k + 200])
                    old_snap = [s["id"] for s in fetch_all_rows("crm_misa_stock") if safe_str(s.get("as_of")) == as_of]
                    for k in range(0, len(old_snap), 200): supabase.table("crm_misa_stock").delete().in_("id", old_snap[k:k + 200]).execute()
                    snap = [dict(r, as_of=as_of) for r in dft.to_dict("records")]
                    for k in range(0, len(snap), 200): db_insert("crm_misa_stock", snap[k:k + 200])
                    st.session_state["_msg_misa"] = f"✅ Tồn kho MISA {as_of}: thêm {len(new_items)} mã hàng mới, cập nhật {n_upd} mã, lưu {len(snap)} dòng tồn để đối soát."
                    st.rerun()

    with tc: render_partner_master("crm_customers", "1. QUẢN LÝ KHÁCH HÀNG", "cust", "KH")
    with ts: render_partner_master("crm_suppliers", "2. QUẢN LÝ NHÀ CUNG CẤP", "supp", "NCC")
    with tsku:
        with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
            reset_box("md_sku", "danh mục mã hàng (SKU) + mã bí danh", [("crm_items", None), ("crm_item_aliases", None)])
        render_item_master()
    with tgia:
        if can("see_price"):
            with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
                reset_box("md_gia", "giá cũ đã import (giữ nguyên báo giá làm trong app)", [("crm_quotations_log", lambda r: safe_str(r.get("history_id")).startswith("IMP-"))])
            render_price_history_import()
            st.divider(); render_entity_quote_import()
        else: st.info("🔒 Tab này chứa giá bán đã báo – vai trò của bạn không được xem.")
    with tmisa:
        with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
            reset_box("md_misa", "số tồn kho MISA đã import", [("crm_misa_stock", None)])
        render_misa_import()

    # --- TEMPLATE ---
    with tt:
        with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
            reset_box("md_tmpl", "danh sách template (file trên Drive giữ nguyên)", [("crm_templates", None)])
        sec("MASTER DATA · TEMPLATE", "Template báo giá", help="Form báo giá của từng PHÁP NHÂN: đặt tên QUOTE-APL, QUOTE-CSG, QUOTE-OLP, QUOTE-NEXGA "
            "(upload lại cùng tên = thay form). App điền theo NHÃN ô (Quote No., Date, Company Name…) và TÊN CỘT bảng hàng – thêm/bớt/đổi chỗ cột "
            "(vd thêm cột Remark) là tự nhận, không cần sửa phần mềm. Con dấu + chữ ký có sẵn trong form được giữ và tự dời xuống dưới bảng hàng.")
        st.caption("Pháp nhân: " + " · ".join(f"QUOTE-{e}" for e in ENTITIES) + "  ·  Chưa chọn pháp nhân: dùng template tên chứa AAA-QUOTATION hoặc form mặc định.")
        if st.session_state.get("_msg_tmpl"): st.success(st.session_state.pop("_msg_tmpl"))
        up_t = st.file_uploader("File Template (.xlsx)", type=["xlsx"], key="up_tmpl")
        t_name = st.text_input("Tên Template (Báo giá dùng tên chứa: AAA-QUOTATION)", value="AAA-QUOTATION", key="tmpl_name")
        if st.button("Lưu Template", key="btn_save_tmpl"):
            if not up_t: st.error("Chưa chọn file template!")
            elif not t_name.strip(): st.error("Chưa nhập tên template!")
            elif t_name.strip().upper().startswith("QUOTE-") and t_name.strip().upper()[6:] not in ENTITIES:
                st.error(f"Tên form pháp nhân phải là một trong: {', '.join('QUOTE-' + e for e in ENTITIES)}")
            else:
                if t_name.strip().upper().startswith("QUOTE-"):          # thử điền 1 dòng -> form sai (không thấy dòng tiêu đề) thì báo ngay
                    try: fill_entity_quote(up_t.getvalue(), t_name.strip().upper()[6:], {"quote_no": "TEST"}, [{"name": "Test", "qty": 1, "price": 1}])
                    except ValueError as e: st.error(f"❌ {e}"); t_name = ""
                    else: t_name = t_name.strip().upper()
                lnk, fid = upload_to_drive_simple(io.BytesIO(up_t.getvalue()), "CRM_TEMPLATES", f"TMP_{t_name.strip()}.xlsx") if t_name.strip() else ("", "")
                if not t_name.strip(): pass
                elif fid:
                    db_insert("crm_templates", [{"template_name": t_name.strip(), "file_id": fid, "last_updated": datetime.now().strftime("%d/%m/%Y")}])
                    st.session_state["_msg_tmpl"] = f"✅ Đã lưu template '{t_name.strip()}' thành công (File ID: {fid})."
                    st.rerun()
                else: st.error("❌ Upload template lên Google Drive thất bại – kiểm tra kết nối Drive/quyền thư mục.")

        df_t = pd.DataFrame(fetch_all_rows("crm_templates"))
        if df_t.empty:
            st.caption("Chưa có template nào – nút Xuất báo giá đang dùng form mặc định.")
        else:
            show_t = df_t.drop(columns=[c for c in ["created_at"] if c in df_t.columns]).copy()
            show_t.insert(0, "Chọn", False)
            ed_t = st.data_editor(show_t, hide_index=True, width="stretch", disabled=[c for c in show_t.columns if c != "Chọn"],
                                  column_config={"id": None}, key=f"ed_tmpl_{st.session_state.get('ver_tmpl', 0)}")
            c_d1, c_d2, c_d3 = st.columns([2, 1, 1])
            pw_t = c_d1.text_input("Mật khẩu Admin", type="password", key="pw_tmpl")
            if c_d2.button("🗑️ Xóa dòng đã chọn", key="btn_del_tmpl"):
                ids = [r["id"] for r in ed_t.to_dict("records") if r.get("Chọn") and r.get("id") is not None]
                if pw_t != ADMIN_PASS: st.error("Sai mật khẩu!")
                elif not ids: st.warning("Chưa chọn dòng nào.")
                else:
                    supabase.table("crm_templates").delete().in_("id", ids).execute()
                    st.session_state["_msg_tmpl"] = f"✅ Đã xóa {len(ids)} template."; st.session_state["ver_tmpl"] = st.session_state.get("ver_tmpl", 0) + 1
                    st.rerun()
            if c_d3.button("⚠️ Reset tất cả", key="btn_reset_tmpl"):
                if pw_t != ADMIN_PASS: st.error("Sai mật khẩu!")
                else:
                    supabase.table("crm_templates").delete().neq("id", 0).execute()
                    st.session_state["_msg_tmpl"] = "✅ Đã xóa toàn bộ template."; st.rerun()
    # --- IMPORT DATA (UPDATED) ---
    with ti:
      if not can("see_cost"): st.info("🔒 Tab này chứa giá mua (giá vốn) – vai trò của bạn không được xem.")
      else:
            with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
                reset_box("md_imp", "dữ liệu IMPORT DATA", [("crm_import_data", None)])
            sec("MASTER DATA · IMPORT DATA", "Dữ liệu import (forwarder / HS code)")
        
            # Load data
            try:
                df_i = load_data("crm_import_data", order_by="id")
            
                if not df_i.empty:
                    # 1. Bỏ cột created_at (Requirement)
                    if "created_at" in df_i.columns:
                        df_i = df_i.drop(columns=["created_at"])
                
                    # 2. Format Price USD (Requirement: $ và 2 số thập phân)
                    if "import_price_usd" in df_i.columns:
                        def fmt_price(x):
                            try:
                                # Xóa ký tự lạ, chuyển sang float rồi format
                                clean_val = str(x).replace('$', '').replace(',', '').strip()
                                if clean_val == "": return ""
                                val = float(clean_val)
                                return f"${val:,.2f}"
                            except:
                                return x
                        df_i["import_price_usd"] = df_i["import_price_usd"].apply(fmt_price)

                    # 3. Search Box (Requirement)
                    col_search, col_dummy = st.columns([1, 2])
                    with col_search:
                        search_term = st.text_input("🔎 Tìm kiếm (Tên, HS Code, Part Number...)", key="search_import_master")
                
                    if search_term:
                        # Lọc dữ liệu trên các cột quan trọng
                        mask = (
                            df_i["name_in_forwarder"].astype(str).str.contains(search_term, case=False, na=False) |
                            df_i["name_in_supplier"].astype(str).str.contains(search_term, case=False, na=False) |
                            df_i["name_in_customer"].astype(str).str.contains(search_term, case=False, na=False) |
                            df_i["hscode"].astype(str).str.contains(search_term, case=False, na=False)
                        )
                        df_i = df_i[mask]

                # 4. Hiển thị bảng (Requirement: Tăng chiều cao > 20 dòng)
                st.dataframe(
                    df_i, 
                    width="stretch", 
                    hide_index=True, 
                    height=800  # ~25-30 dòng
                )
            except Exception as e:
                st.info(f"Chưa có dữ liệu hoặc đang tải... ({e})")

            st.write("---")
            st.write("📥 **Import Dữ Liệu IMPORT DATA (Ghi đè toàn bộ)**")
            st.caption("Yêu cầu file có 10 cột theo đúng thứ tự: No, Name Forwarder, Name Supplier, Name Customer, Qty, UoM, Price, Tax, HSCode, Info")
            up_i = st.file_uploader("Upload Excel IMPORT DATA", type=["xlsx"], key="up_import_data_master")

            _ok_imp = del_ok("import_data", len(fetch_all_rows("crm_import_data")) if up_i else 0, "dòng IMPORT DATA cũ (thay bằng file mới)")
            if up_i and st.button("🚀 CẬP NHẬT IMPORT DATA") and del_pass(_ok_imp):
                try:
                    # 1. Read Excel
                    df = pd.read_excel(up_i, dtype=str).fillna("")
                
                    # 2. Mapping Columns (Force mapping by index to match DB schema exactly)
                    target_cols = [
                        "no", "name_in_forwarder", "name_in_supplier", "name_in_customer", 
                        "qty", "uom", "import_price_usd", "import_tax_percent", 
                        "hscode", "clearance_custom_info"
                    ]
                
                    if len(df.columns) < 10:
                        st.error("File Excel không đủ 10 cột dữ liệu yêu cầu.")
                    else:
                        # Lấy 10 cột đầu tiên và gán tên chuẩn DB
                        df = df.iloc[:, :10]
                        df.columns = target_cols
                    
                        data = df.to_dict('records')
                    
                        if data:
                            # 3. Clear Old Data
                            supabase.table("crm_import_data").delete().neq("id", 0).execute()
                        
                            # 4. Insert New Data (Chunking)
                            chunk_size = 100
                            for k in range(0, len(data), chunk_size):
                                batch = data[k:k+chunk_size]
                                supabase.table("crm_import_data").insert(batch).execute()
                            
                            st.success(f"✅ Đã import thành công {len(data)} dòng dữ liệu!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.warning("File rỗng!")
                except Exception as e:
                    st.error(f"Lỗi Import: {e}")
# =============================================================================
# --- TAB 7: PROJECT MANAGEMENT (FINAL FIX - NO MORE ERROR) ---
# =============================================================================

if t7:
    _prj_all = fetch_all_rows("crm_projects")
    _today = vn_now().date()
    _people = [""] + sorted({safe_str(u.get("full_name")) or safe_str(u.get("username")) for u in (load_users() or [])} - {""})
    _cdb = load_data("crm_customers")
    _cust_opts = [""] + (sorted(_cdb["short_name"].dropna().astype(str).unique().tolist()) if not _cdb.empty and "short_name" in _cdb.columns else [])
    _is_gd = CURRENT_USER["role"] == "Giám đốc"
    _now_s = lambda: vn_now().strftime("%Y-%m-%d %H:%M")
    sec("DỰ ÁN · TỪ YÊU CẦU ĐẾN NGHIỆM THU", "Dự án",
        "Giai đoạn · bước tiếp theo (Telegram nhắc khi đến hạn) · nhật ký · hạng mục nháp → báo giá",
        help="Dự án sửa chữa / cải tiến / phần mềm thường chưa đủ data để báo giá: ghi nhật ký + đặt bước tiếp theo có hạn; "
             "khi đủ data thì Hạng mục nháp › Tạo báo giá. Báo giá / PO tự gắn ngược về dự án.")
    if st.session_state.get("_prj_msg"): st.success(st.session_state.pop("_prj_msg"))

    # --- Thanh công cụ: tìm · hiện dự án đã đóng · tạo dự án mới ---
    with toolbar():
        _q = search_box("prj_q", "Tìm mã, tên, khách, bước tiếp theo…", 280)
        _show_closed = st.toggle("Hiện dự án đã đóng", key="prj_closed")
        with st.popover("➕ Dự án mới"):
            with st.form("f_new_prj", clear_on_submit=True):
                n_name = st.text_input("Tên dự án *")
                a1, a2 = st.columns(2)
                n_code = a1.text_input("Mã dự án", placeholder="để trống = tự tạo PRJ-yymm-NN")
                n_cust = a2.selectbox("Khách hàng", _cust_opts, accept_new_options=True)
                a3, a4, a5 = st.columns(3)
                n_type = a3.selectbox("Loại", PRJ_TYPES)
                n_stage = a4.selectbox("Giai đoạn", PRJ_STAGES[:7])
                n_owner = a5.selectbox("Phụ trách", _people, accept_new_options=True)
                a6, a7 = st.columns([2, 1])
                n_next = a6.text_input("Bước tiếp theo", placeholder="vd: Khảo sát hiện trạng máy")
                n_due = a7.date_input("Hạn", value=None, format="DD/MM/YYYY")
                n_img = st.file_uploader("Ảnh dự án", type=["png", "jpg", "jpeg", "webp"])
                n_docs = st.file_uploader("Tài liệu (bản vẽ, ảnh hiện trạng, yêu cầu KH…)", accept_multiple_files=True)
                n_watch = st.checkbox("📌 Cả team theo dõi")
                if st.form_submit_button("💾 Tạo dự án", type="primary"):
                    codes = [safe_str(p.get("project_code")).upper() for p in _prj_all]
                    code = safe_str(n_code).strip().upper() or prj_next_code(codes, _today)
                    if not n_name.strip(): st.error("Chưa nhập tên dự án.")
                    elif code in codes: st.error(f"Mã dự án {code} đã có.")
                    else:
                        img = ""
                        if n_img:
                            img, _ = upload_to_drive_simple(io.BytesIO(n_img.getvalue()), "CRM_PROJECT_IMAGES", f"PRJ_{safe_fname(code)}_{n_img.name}")
                        folder = prj_upload_files(code, n_docs)
                        rec = {"project_code": code, "project_name": n_name.strip(), "customer_name": safe_str(n_cust), "ptype": n_type,
                               "stage": n_stage, "status": "In Progress", "owner": safe_str(n_owner), "next_action": n_next.strip(),
                               "next_due": n_due.isoformat() if n_due else "", "project_image": img, "project_docs": folder,
                               "start_date": _today.isoformat(), "watch": bool(n_watch), "updated_at": _now_s()}
                        db_insert("crm_projects", [rec])
                        prj_log(code, f"Tạo dự án · {n_type} · {n_stage}" + (f" · bước tiếp theo: {n_next.strip()}" if n_next.strip() else ""), "system", folder)
                        tg_event(f"prj:new:{code}", f"🆕 Dự án mới <b>{tg_esc(n_name.strip())}</b> ({tg_esc(code)}) · {tg_esc(n_type)} · "
                                 f"KH {tg_esc(n_cust) or '-'} · PIC {tg_esc(n_owner) or '-'}" + (" · 📌" if n_watch else ""), "project")
                        st.session_state["_prj_msg"] = f"Đã tạo dự án {code}."; st.session_state["prj_sel"] = code; st.rerun()

    # --- Tổng quan: số dự án theo giai đoạn + bước tiếp theo quá hạn ---
    _open = [p for p in _prj_all if prj_is_open(p)]
    _late = [p for p in _open if parse_date(p.get("next_due")) and parse_date(p.get("next_due")) < _today]
    _chips = "".join(f'<span class="crm-chip info">{s.split(". ", 1)[-1]}: {n}</span>'
                     for s in PRJ_STAGES[:7] for n in [sum(1 for p in _open if prj_stage(p) == s)] if n)
    st.markdown(f'<div class="crm-chips"><span class="crm-chip warn">Đang mở: {len(_open)}</span>{_chips}'
                f'<span class="crm-chip {"bad" if _late else "ok"}">Bước tiếp theo QUÁ HẠN: {len(_late)}</span></div>', unsafe_allow_html=True)

    _view = [p for p in _prj_all if (_show_closed or prj_is_open(p))
             and (not _q or norm_key(_q) in norm_key(" ".join(safe_str(p.get(c)) for c in
                  ("project_code", "project_name", "customer_name", "next_action", "owner", "ptype", "quote_refs", "po_refs"))))]
    _view.sort(key=lambda p: (parse_date(p.get("next_due")) or datetime(2100, 1, 1).date(), safe_str(p.get("project_code"))))
    if not _view:
        st.caption("Chưa có dự án nào." if not _prj_all else "Không có dự án khớp bộ lọc.")
    else:
        def _due_lbl(p):
            d = parse_date(p.get("next_due"))
            if not d: return ""
            n = (d - _today).days
            return f"⛔ Quá {-n} ngày" if n < 0 else ("🔴 Hôm nay" if n == 0 else f"{'🟠' if n <= 3 else '🟢'} {d:%d/%m}")
        df_p = pd.DataFrame([{"Ảnh": drive_img_url(p.get("project_image"), 200) or None, "Mã": safe_str(p.get("project_code")),
                              "Dự án": safe_str(p.get("project_name")), "Khách": safe_str(p.get("customer_name")), "Loại": safe_str(p.get("ptype")),
                              "Giai đoạn": prj_stage(p), "Bước tiếp theo": safe_str(p.get("next_action")), "Hạn": _due_lbl(p),
                              "PIC": safe_str(p.get("owner")), "📌": "📌" if p.get("watch") in (True, "true", 1) else ""} for p in _view])
        st.dataframe(df_p, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(df_p)),
                     column_config={"Ảnh": st.column_config.ImageColumn("Ảnh", width="small"),
                                    "Dự án": st.column_config.TextColumn("Dự án", width="medium"),
                                    "Bước tiếp theo": st.column_config.TextColumn("Bước tiếp theo", width="medium")},
                     column_order=[c for c in df_p.columns if c != "Ảnh" or not IS_MOBILE])
        _codes = [safe_str(p.get("project_code")) for p in _view]
        if st.session_state.get("prj_sel") not in _codes: st.session_state["prj_sel"] = _codes[0]
        _names = {safe_str(p.get("project_code")): safe_str(p.get("project_name")) for p in _view}
        sel = st.selectbox("Mở dự án", _codes, key="prj_sel", format_func=lambda c: f"{c} · {_names.get(c, '')}")
        P = next(p for p in _view if safe_str(p.get("project_code")) == sel)
        _folder = safe_str(P.get("project_docs"))
        st.markdown(f"#### {safe_str(P.get('project_name'))} <span style='font-size:.8em;opacity:.7'>({sel} · {prj_stage(P)})</span>", unsafe_allow_html=True)
        _tabs = ["📋 Tổng quan", "📝 Nhật ký", "🧩 Hạng mục nháp", "⏳ Thực hiện"] + (["💸 Chi phí"] if _is_gd else [])
        T_ = st.tabs(_tabs)

        # ---------- TỔNG QUAN ----------
        with T_[0]:
            l, r = st.columns([1, 3])
            with l:
                if safe_str(P.get("project_image")).startswith("http"): st.image(drive_img_url(P.get("project_image"), 600), width="stretch")
                if _folder.startswith("http"): st.link_button("📂 Thư mục tài liệu (Drive)", _folder, width="stretch")
                if safe_str(P.get("quote_refs")): st.caption(f"🧾 Báo giá: {safe_str(P.get('quote_refs'))}")
                if safe_str(P.get("po_refs")): st.caption(f"📦 PO: {safe_str(P.get('po_refs'))}")
            with r, st.form(f"f_prj_edit_{sel}"):
                b1, b2 = st.columns([2, 1])
                e_name = b1.text_input("Tên dự án", safe_str(P.get("project_name")))
                _co = _cust_opts if safe_str(P.get("customer_name")) in _cust_opts else _cust_opts + [safe_str(P.get("customer_name"))]
                e_cust = b2.selectbox("Khách hàng", _co, index=_co.index(safe_str(P.get("customer_name"))), accept_new_options=True)
                b3, b4, b5 = st.columns(3)
                _t = safe_str(P.get("ptype"))
                e_type = b3.selectbox("Loại", PRJ_TYPES, index=PRJ_TYPES.index(_t) if _t in PRJ_TYPES else len(PRJ_TYPES) - 1)
                e_stage = b4.selectbox("Giai đoạn", PRJ_STAGES, index=PRJ_STAGES.index(prj_stage(P)))
                _po = _people if safe_str(P.get("owner")) in _people else _people + [safe_str(P.get("owner"))]
                e_owner = b5.selectbox("Phụ trách", _po, index=_po.index(safe_str(P.get("owner"))), accept_new_options=True)
                b6, b7 = st.columns([2, 1])
                e_next = b6.text_input("Bước tiếp theo", safe_str(P.get("next_action")))
                e_due = b7.date_input("Hạn", value=parse_date(P.get("next_due")), format="DD/MM/YYYY")
                e_close = st.text_input("Kết quả / lý do đóng (khi Thắng / Thua / Hoãn)", safe_str(P.get("close_note")))
                e_watch = st.checkbox("📌 Cả team theo dõi", value=P.get("watch") in (True, "true", 1))
                e_img = st.file_uploader("Đổi ảnh dự án", type=["png", "jpg", "jpeg", "webp"])
                e_docs = st.file_uploader("Thêm tài liệu", accept_multiple_files=True)
                if st.form_submit_button("💾 Lưu", type="primary"):
                    new = {"project_name": e_name.strip(), "customer_name": safe_str(e_cust), "ptype": e_type, "stage": e_stage,
                           "owner": safe_str(e_owner), "next_action": e_next.strip(), "next_due": e_due.isoformat() if e_due else "",
                           "close_note": e_close.strip(), "watch": bool(e_watch)}
                    old = {k: (prj_stage(P) if k == "stage" else (P.get("watch") in (True, "true", 1) if k == "watch" else safe_str(P.get(k)))) for k in new}
                    pay = {k: v for k, v in new.items() if v != old[k]}
                    if e_img:
                        pay["project_image"], _ = upload_to_drive_simple(io.BytesIO(e_img.getvalue()), "CRM_PROJECT_IMAGES", f"PRJ_{safe_fname(sel)}_{e_img.name}")
                    if e_docs:
                        lk = prj_upload_files(sel, e_docs)
                        if lk: pay["project_docs"] = lk
                    if pay:
                        if "stage" in pay: pay["status"] = {"Đóng – Thắng": "Completed", "Đóng – Thua": "Cancelled", "Đóng – Hoãn": "On Hold"}.get(e_stage, "In Progress")
                        pay["updated_at"] = _now_s()
                        db_update("crm_projects", pay, "project_code", sel)
                        notes = []
                        if "stage" in pay: notes.append(f"Giai đoạn: {old['stage']} → {e_stage}")
                        if "next_action" in pay or "next_due" in pay:
                            notes.append(f"Bước tiếp theo: {e_next.strip() or '(trống)'}" + (f" – hạn {e_due:%d/%m/%Y}" if e_due else ""))
                        if "owner" in pay: notes.append(f"Phụ trách: {safe_str(e_owner)}")
                        if "close_note" in pay and e_close.strip(): notes.append(f"Kết quả: {e_close.strip()}")
                        if e_docs: notes.append(f"Thêm {len(e_docs)} tài liệu")
                        prj_log(sel, " · ".join(notes) or "Cập nhật thông tin dự án", "system", pay.get("project_docs", ""))
                        if notes:
                            tg_event(f"prj:upd:{sel}", f"🛠 <b>{tg_esc(e_name.strip())}</b>: " + tg_esc(" · ".join(notes)), "project")
                        st.session_state["_prj_msg"] = "Đã lưu dự án."
                    st.rerun()
            if can("danger"):
                with st.popover("🗑 Xoá dự án"):
                    st.warning("Xoá VĨNH VIỄN dự án + nhật ký + hạng mục + task + chi phí. Thường chỉ cần chuyển giai đoạn sang Đóng.")
                    _pw = st.text_input("Mật khẩu của bạn", type="password", key=f"prj_del_pw_{sel}")
                    if st.button("Xoá vĩnh viễn", key=f"btn_prj_del_{sel}", type="primary"):
                        if not verify_password(_pw): st.error("Sai mật khẩu – chưa xoá.")
                        else:
                            for t in ("crm_project_tasks", "crm_project_costs", "crm_project_logs", "crm_project_items", "crm_projects"):
                                try: supabase.table(t).delete().eq("project_code", sel).execute()
                                except Exception: pass
                            audit("xoá dự án", "crm_projects", sel)
                            st.session_state["_prj_msg"] = f"Đã xoá dự án {sel}."; st.session_state.pop("prj_sel", None); st.rerun()

        # ---------- NHẬT KÝ ----------
        with T_[1]:
            with st.form(f"f_prj_log_{sel}", clear_on_submit=True):
                lg_note = st.text_area("Hôm nay làm gì / khách phản hồi gì?", height=80)
                lg_files = st.file_uploader("Ảnh / file đính kèm (lưu vào thư mục Drive của dự án)", accept_multiple_files=True)
                c1, c2 = st.columns([2, 1])
                lg_next = c1.text_input("Bước tiếp theo (để trống = giữ nguyên)", placeholder=safe_str(P.get("next_action")))
                lg_due = c2.date_input("Hạn bước tiếp theo", value=None, format="DD/MM/YYYY")
                if st.form_submit_button("➕ Ghi nhật ký", type="primary"):
                    if not (lg_note.strip() or lg_files or lg_next.strip()): st.error("Chưa nhập nội dung.")
                    else:
                        lk = prj_upload_files(sel, lg_files, "NHAT_KY") if lg_files else ""
                        prj_log(sel, lg_note.strip() or "(đính kèm file)", "log", lk)
                        pay = {"updated_at": _now_s()}
                        if lg_next.strip(): pay["next_action"] = lg_next.strip()
                        if lg_due: pay["next_due"] = lg_due.isoformat()
                        db_update("crm_projects", pay, "project_code", sel)
                        tg_event(f"prj:log:{sel}:{_now_s()}", f"📝 <b>{tg_esc(P.get('project_name'))}</b>: {tg_esc(lg_note.strip()[:200])}"
                                 + (f" · ➡️ {tg_esc(lg_next.strip())}" if lg_next.strip() else "") + (f" (hạn {lg_due:%d/%m})" if lg_due else ""), "project")
                        st.session_state["_prj_msg"] = "Đã ghi nhật ký."; st.rerun()
            _logs = sorted([x for x in fetch_all_rows("crm_project_logs") if safe_str(x.get("project_code")) == sel],
                           key=lambda x: (safe_str(x.get("ts")), x.get("id") or 0), reverse=True)
            if not _logs: st.caption("Chưa có nhật ký.")
            for x in _logs[:200]:
                d = safe_str(x.get("ts"))
                when = f"{d[8:10]}/{d[5:7]} {d[11:16]}" if len(d) >= 16 else d
                body = _esc(safe_str(x.get("note")))
                body = f"<i>{body}</i>" if x.get("kind") == "system" else body
                att = f' · <a href="{_esc(x["files"])}" target="_blank">📎 file</a>' if safe_str(x.get("files")).startswith("http") else ""
                st.markdown(f'<div class="crm-notice"><span class="crm-ndot {"info" if x.get("kind") == "system" else "ok"}"></span>'
                            f'<span><b>{when} · {_esc(safe_str(x.get("username")))}</b> — {body}{att}</span></div>', unsafe_allow_html=True)

        # ---------- HẠNG MỤC NHÁP -> BÁO GIÁ ----------
        with T_[2]:
            st.caption("Hạng mục chưa đủ data để báo giá: ghi dần mô tả, SL ước tính, NCC đã hỏi, giá ước tính. Đủ data → **📤 Tạo báo giá từ dự án**.")
            _items = [x for x in fetch_all_rows("crm_project_items") if safe_str(x.get("project_code")) == sel]
            _cols = ["id"] + PRJ_ITEM_COLS + ["status", "quote_no", "image_link"]
            df_it = pd.DataFrame([{c: x.get(c) for c in _cols} for x in _items], columns=_cols)
            for c in ("item_code", "description", "specs", "unit", "supplier_asked", "note", "quote_no", "image_link"): df_it[c] = df_it[c].apply(safe_str)
            for c in ("qty", "est_price"): df_it[c] = df_it[c].apply(lambda v: to_float(v) if safe_str(v) else None)
            df_it["status"] = df_it["status"].apply(lambda v: "Đã báo giá" if safe_str(v) == "quoted" else "Nháp")
            ed_it = st.data_editor(df_it, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_items_{sel}",
                                   disabled=["id", "status", "quote_no"], column_order=[c for c in _cols if c != "id"],
                                   column_config={"item_code": st.column_config.TextColumn("Mã / P/N"),
                                                  "description": st.column_config.TextColumn("Mô tả hạng mục", width="large"),
                                                  "specs": "Specs", "qty": st.column_config.NumberColumn("SL ước tính", min_value=0),
                                                  "unit": st.column_config.SelectboxColumn("ĐVT", options=UNIT_OPTS),
                                                  "supplier_asked": st.column_config.TextColumn("NCC đã hỏi"),
                                                  "est_price": st.column_config.NumberColumn("Giá vốn ước tính (VND)", format="localized", min_value=0),
                                                  "note": "Ghi chú", "status": "Trạng thái", "quote_no": "Số BG",
                                                  "image_link": st.column_config.LinkColumn("Ảnh", display_text="🖼")})
            c1, c2, c3 = st.columns([1, 1, 2])
            _ok_it = del_ok(f"it_{sel}", gone(_items, ed_it.to_dict("records")) + cleared(f"ed_prj_items_{sel}", df_it), "dòng / ô dữ liệu")
            if c1.button("💾 Lưu hạng mục", key=f"btn_it_save_{sel}", type="primary") and del_pass(_ok_it):
                ins, upd, dels = diff_rows(_items, ed_it.to_dict("records"), PRJ_ITEM_COLS)
                if ins: db_insert("crm_project_items", [dict(x, project_code=sel, status="draft") for x in ins])
                for rid, pay in upd: db_update("crm_project_items", pay, "id", rid)
                if dels: supabase.table("crm_project_items").delete().in_("id", dels).execute()
                if ins or upd or dels: prj_log(sel, f"Hạng mục nháp: +{len(ins)} · sửa {len(upd)} · xoá {len(dels)}", "system")
                st.session_state["_prj_msg"] = "Đã lưu hạng mục." if (ins or upd or dels) else "Không có thay đổi."; st.rerun()
            _to_q = prj_items_to_quote(_items)
            if c2.button(f"📤 Tạo báo giá ({len(_to_q)} dòng)", key=f"btn_it_quote_{sel}", disabled=not _to_q,
                         help="Đưa các hạng mục CHƯA báo giá sang trang Báo giá (khách = khách của dự án). Lưu báo giá xong, dự án tự gắn số BG."):
                st.session_state["_prj_to_quote"] = {"project": sel, "customer": safe_str(P.get("customer_name")), "lines": _to_q}
                if safe_str(P.get("customer_name")) in _cust_opts: st.session_state["_pending_q_cust"] = safe_str(P.get("customer_name"))
                st.session_state["_pending_nav"] = "Báo giá"; st.rerun()
            with c3.popover("🖼 Gắn ảnh cho hạng mục"):
                _opts = {x.get("id"): f"{safe_str(x.get('item_code'))} {safe_str(x.get('description'))[:50]}" for x in _items}
                if not _opts: st.caption("Lưu hạng mục trước.")
                else:
                    pid = st.selectbox("Hạng mục", list(_opts), format_func=lambda i: _opts[i], key=f"it_img_sel_{sel}")
                    fimg = st.file_uploader("Ảnh", type=["png", "jpg", "jpeg", "webp"], key=f"it_img_up_{sel}")
                    if fimg and st.button("Lưu ảnh", key=f"btn_it_img_{sel}"):
                        lk, _ = upload_to_drive_simple(io.BytesIO(fimg.getvalue()), "CRM_PROJECT_IMAGES", f"ITEM_{safe_fname(sel)}_{pid}_{fimg.name}")
                        if lk: db_update("crm_project_items", {"image_link": lk}, "id", pid); st.session_state["_prj_msg"] = "Đã gắn ảnh."; st.rerun()
                        else: st.error("☁️ Chưa lưu được lên Google Drive.")

        # ---------- THỰC HIỆN: task + Gantt (lưu từng dòng) ----------
        with T_[3]:
            _tasks = [x for x in fetch_all_rows("crm_project_tasks") if safe_str(x.get("project_code")) == sel]
            _tc = ["id", "task_name", "assignee", "start_date", "end_date", "progress_pct", "status"]
            df_t = pd.DataFrame([{c: x.get(c) for c in _tc} for x in _tasks], columns=_tc)
            df_t["start_date"] = df_t["start_date"].apply(parse_date); df_t["end_date"] = df_t["end_date"].apply(parse_date)
            df_t["progress_pct"] = df_t["progress_pct"].apply(_task_pct)
            for c in ("task_name", "assignee", "status"): df_t[c] = df_t[c].apply(safe_str)
            g = df_t.dropna(subset=["start_date", "end_date"])
            if not g.empty:
                st.altair_chart(alt.Chart(g.assign(start_date=pd.to_datetime(g["start_date"]), end_date=pd.to_datetime(g["end_date"]))).mark_bar(cornerRadius=4, height=16).encode(
                    x=alt.X("start_date", title=None), x2="end_date", y=alt.Y("task_name", sort=None, title=None),
                    color=alt.Color("status", scale=alt.Scale(domain=TASK_STATUS, range=["#B0B7C3", "#F59E0B", "#3B82F6", "#22C55E"]), legend=None),
                    tooltip=["task_name", "assignee", "progress_pct", "status"]).properties(height=max(120, 28 * len(g))), width="stretch")
            ed_t = st.data_editor(df_t, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_tasks_{sel}", disabled=["id"],
                                  column_order=[c for c in _tc if c != "id"],
                                  column_config={"task_name": st.column_config.TextColumn("Công việc", width="large"),
                                                 "assignee": st.column_config.SelectboxColumn("Người làm", options=_people),
                                                 "start_date": st.column_config.DateColumn("Bắt đầu", format="DD/MM/YYYY"),
                                                 "end_date": st.column_config.DateColumn("Hạn", format="DD/MM/YYYY"),
                                                 "progress_pct": st.column_config.NumberColumn("Tiến độ %", min_value=0, max_value=100, step=10),
                                                 "status": st.column_config.SelectboxColumn("Trạng thái", options=TASK_STATUS)})
            _ok_t = del_ok(f"task_{sel}", gone(_tasks, ed_t.to_dict("records")) + cleared(f"ed_prj_tasks_{sel}", df_t), "dòng / ô dữ liệu")
            if st.button("💾 Lưu công việc", key=f"btn_task_save_{sel}", type="primary") and del_pass(_ok_t):
                recs = [dict(r, start_date=r["start_date"].isoformat() if hasattr(r.get("start_date"), "isoformat") else safe_str(r.get("start_date")),
                             end_date=r["end_date"].isoformat() if hasattr(r.get("end_date"), "isoformat") else safe_str(r.get("end_date")),
                             progress_pct=f"{int(to_float(r.get('progress_pct')))}%", status=safe_str(r.get("status")) or "To-do")
                        for r in ed_t.to_dict("records")]
                ins, upd, dels = diff_rows(_tasks, recs, _tc[1:])
                for _k, _tx in tg_task_changes(safe_str(P.get("project_name")) or sel, _tasks, [r for r in recs if safe_str(r.get("task_name"))]):
                    tg_event(_k, _tx, "project")
                if ins: db_insert("crm_project_tasks", [dict(x, project_code=sel) for x in ins if safe_str(x.get("task_name"))])
                for rid, pay in upd: db_update("crm_project_tasks", pay, "id", rid)
                if dels: supabase.table("crm_project_tasks").delete().in_("id", dels).execute()
                if ins or upd or dels: db_update("crm_projects", {"updated_at": _now_s()}, "project_code", sel)
                st.session_state["_prj_msg"] = "Đã lưu công việc." if (ins or upd or dels) else "Không có thay đổi."; st.rerun()

        # ---------- CHI PHÍ (chỉ Giám đốc) ----------
        if _is_gd:
            with T_[4]:
                _costs = [x for x in fetch_all_rows("crm_project_costs") if safe_str(x.get("project_code")) == sel]
                _cc = ["id", "cost_type", "amount_vnd", "ref_po", "description"]
                df_c = pd.DataFrame([{c: x.get(c) for c in _cc} for x in _costs], columns=_cc)
                df_c["amount_vnd"] = df_c["amount_vnd"].apply(lambda v: to_float(v) if safe_str(v) else None)
                for c in ("cost_type", "ref_po", "description"): df_c[c] = df_c[c].apply(safe_str)
                bud = to_float(P.get("budget_vnd")); tot = sum(to_float(x.get("amount_vnd")) for x in _costs)
                k1, k2, k3 = st.columns(3)
                k1.metric("Giá trị / ngân sách", fmt_num(bud)); k2.metric("Chi phí thực tế", fmt_num(tot))
                k3.metric("Lãi dự kiến", fmt_num(bud - tot), f"{(bud - tot) / bud * 100:.1f}%" if bud else None)
                n_bud = st.number_input("Giá trị / ngân sách dự án (VND)", min_value=0.0, value=bud, step=1_000_000.0, format="%.0f", key=f"prj_bud_{sel}")
                ed_c = st.data_editor(df_c, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_prj_costs_{sel}", disabled=["id"],
                                      column_order=_cc[1:], column_config={"cost_type": "Loại chi phí",
                                      "amount_vnd": st.column_config.NumberColumn("Số tiền (VND)", format="localized"), "ref_po": "PO / chứng từ",
                                      "description": st.column_config.TextColumn("Diễn giải", width="large")})
                _ok_c = del_ok(f"cost_{sel}", gone(_costs, ed_c.to_dict("records")) + cleared(f"ed_prj_costs_{sel}", df_c), "dòng / ô dữ liệu")
                if st.button("💾 Lưu chi phí", key=f"btn_cost_save_{sel}", type="primary") and del_pass(_ok_c):
                    ins, upd, dels = diff_rows(_costs, ed_c.to_dict("records"), _cc[1:])
                    if ins: db_insert("crm_project_costs", [dict(x, project_code=sel, amount_vnd=to_float(x.get("amount_vnd"))) for x in ins])
                    for rid, pay in upd: db_update("crm_project_costs", pay, "id", rid)
                    if dels: supabase.table("crm_project_costs").delete().in_("id", dels).execute()
                    if n_bud != bud: db_update("crm_projects", {"budget_vnd": n_bud}, "project_code", sel)
                    st.session_state["_prj_msg"] = "Đã lưu chi phí."; st.rerun()


# =============================================================================
# TRANG ISSUE (sự cố / vấn đề): ai cũng thêm & cập nhật; 📌 = cả team cùng theo dõi; thay đổi gửi Telegram (gộp tin)
# =============================================================================
ISSUE_STATUS = ["Open", "In Progress", "Resolved", "Closed"]
ISSUE_EDIT = ["watch", "description", "customer_name", "assignee", "status", "progress_pct", "resolution_note"]

def issue_changes(old, new):
    """1 issue trước/sau sửa -> (payload ghi DB, dòng Telegram hoặc ''). Chỉ thay đổi THẬT."""
    pay, ch = {}, []
    for c in ISSUE_EDIT:
        a, b = old.get(c), new.get(c)
        if c == "progress_pct": a, b = int(to_float(a)), int(to_float(b))
        elif c == "watch": a, b = bool(a) if a == a else False, bool(b) if b == b else False
        else: a, b = safe_str(a), safe_str(b)
        if a != b: pay[c] = b
    if not pay: return {}, ""
    if "status" in pay: ch.append(f"{tg_esc(old.get('status'))} → <b>{tg_esc(pay['status'])}</b>")
    if "progress_pct" in pay: ch.append(f"{int(to_float(old.get('progress_pct')))}% → <b>{pay['progress_pct']}%</b>")
    if "assignee" in pay: ch.append(f"giao cho <b>{tg_esc(pay['assignee'])}</b>")
    if "resolution_note" in pay and pay["resolution_note"]: ch.append(f"xử lý: <i>{tg_esc(pay['resolution_note'][:120])}</i>")
    if "watch" in pay: ch.append("📌 team theo dõi" if pay["watch"] else "bỏ theo dõi")
    icon = "✅" if pay.get("status") in ("Resolved", "Closed") else "🔄"
    line = (f"{icon} Issue <b>{tg_esc(safe_str(new.get('description'))[:80])}</b> ({tg_esc(new.get('customer_name')) or '-'}): " + ", ".join(ch)) if ch else ""
    return pay, line

if t_issue:
    sec("ISSUE · SỰ CỐ / VẤN ĐỀ", "Theo dõi issue", "Ai cũng thêm / cập nhật được. 📌 = cả team cùng theo dõi (có trong tin Telegram tổng hợp mỗi sáng).")
    _iss = fetch_all_rows("crm_issues")
    _has_watch = not _iss or "watch" in _iss[0]
    _people = [""] + sorted({safe_str(u.get("full_name")) or safe_str(u.get("username")) for u in (load_users() or [])} - {""})
    _custs = load_data("crm_customers")
    _cust_opts = [""] + (sorted(_custs["short_name"].dropna().astype(str).unique().tolist()) if not _custs.empty and "short_name" in _custs.columns else [])
    if st.session_state.get("_iss_msg"): st.success(st.session_state.pop("_iss_msg"))
    _today = vn_now().date()
    _open = [i for i in _iss if safe_str(i.get("status")) not in ("Resolved", "Closed")]
    _stale = [i for i in _open if (parse_date(safe_str(i.get("last_updated"))[:10]) or _today) <= _today - timedelta(days=2)]
    with toolbar():
        st.markdown(f'<div class="crm-chips"><span class="crm-chip warn">Đang mở: {len(_open)}</span>'
                    f'<span class="crm-chip {"bad" if _stale else "ok"}">≥ 2 ngày chưa cập nhật: {len(_stale)}</span></div>', unsafe_allow_html=True)
        _show_all = st.toggle("Hiện cả issue đã xong", key="iss_all")
        with st.popover("➕ Issue mới"):
            with st.form("f_new_issue", clear_on_submit=True):
                n_desc = st.text_area("Mô tả vấn đề *")
                n_cust = st.selectbox("Khách hàng", _cust_opts, accept_new_options=True)
                n_pic = st.selectbox("Người phụ trách (PIC)", _people, accept_new_options=True)
                n_watch = st.checkbox("📌 Cả team cùng theo dõi", disabled=not _has_watch,
                                      help=None if _has_watch else "Chạy SUPABASE_MIGRATION.sql để bật cột 📌")
                if st.form_submit_button("💾 Tạo issue", type="primary"):
                    if not n_desc.strip(): st.error("Chưa nhập mô tả.")
                    else:
                        rec = {"description": n_desc.strip(), "customer_name": safe_str(n_cust), "assignee": safe_str(n_pic), "status": "Open",
                               "progress_pct": 0, "date_reported": _today.isoformat(), "last_updated": datetime.utcnow().isoformat()}
                        if _has_watch: rec["watch"] = bool(n_watch)
                        db_insert("crm_issues", [rec])
                        tg_event(f"issue:new:{n_desc.strip()[:60]}", f"🆕 Issue mới <b>{tg_esc(n_desc.strip()[:100])}</b> · KH {tg_esc(n_cust) or '-'} · "
                                 f"PIC {tg_esc(n_pic) or 'chưa giao'}" + (" · 📌" if n_watch else ""), "issue")
                        st.session_state["_iss_msg"] = "Đã tạo issue."; st.rerun()
    _view = _iss if _show_all else _open
    if not _view: st.caption("Không có issue đang mở. Bấm ➕ Issue mới để thêm.")
    else:
        _cols = ["id"] + [c for c in ISSUE_EDIT if c != "watch" or _has_watch] + ["date_reported", "last_updated"]
        df_iss = pd.DataFrame([{c: r.get(c) for c in _cols} for r in _view])
        df_iss["progress_pct"] = df_iss["progress_pct"].apply(lambda v: int(to_float(v)))
        if _has_watch: df_iss["watch"] = df_iss["watch"].apply(lambda v: bool(v) if v == v and v is not None else False)
        def _vn_ts(v):      # last_updated lưu giờ UTC dạng ISO (…T…) -> hiện giờ VN cho khớp 'Ngày báo'
            v = safe_str(v)
            try: return (datetime.fromisoformat(v[:19]) + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M") if "T" in v else v[:16]
            except ValueError: return v[:16].replace("T", " ")
        df_iss["last_updated"] = df_iss["last_updated"].apply(_vn_ts)
        for c in ("description", "customer_name", "assignee", "resolution_note", "status", "date_reported"):
            df_iss[c] = df_iss[c].apply(safe_str)
        df_iss.insert(0, DEL_COL, False)
        ed_iss = st.data_editor(df_iss, hide_index=True, width="stretch", key="ed_issues", disabled=["id", "date_reported", "last_updated"],
                                column_order=[DEL_COL] + [c for c in _cols if c != "id"],
                                column_config={DEL_COL: st.column_config.CheckboxColumn("🗑 Xoá", help="Tick rồi bấm Lưu để xoá issue", width="small"),
                                               "watch": st.column_config.CheckboxColumn("📌", help="Cả team cùng theo dõi", width="small"),
                                               "description": st.column_config.TextColumn("Vấn đề", width="large"),
                                               "customer_name": st.column_config.TextColumn("Khách hàng"),
                                               "assignee": st.column_config.SelectboxColumn("PIC", options=_people),
                                               "status": st.column_config.SelectboxColumn("Trạng thái", options=ISSUE_STATUS, required=True),
                                               "progress_pct": st.column_config.NumberColumn("Tiến độ %", min_value=0, max_value=100, step=10),
                                               "resolution_note": st.column_config.TextColumn("Cách xử lý / ghi chú", width="medium"),
                                               "date_reported": st.column_config.TextColumn("Ngày báo"),
                                               "last_updated": st.column_config.TextColumn("Cập nhật lúc")})
        _ok_iss = del_ok("iss", sum(is_true(r.get(DEL_COL)) for r in ed_iss.to_dict("records")) + cleared("ed_issues", df_iss), "dòng / ô dữ liệu")
        if st.button("💾 Lưu thay đổi", key="btn_iss_save", type="primary") and del_pass(_ok_iss):
            old_by = {r.get("id"): r for r in _view}
            n_ch = 0
            _del = [r for r in ed_iss.to_dict("records") if is_true(r.get(DEL_COL))]
            if _del:
                supabase.table("crm_issues").delete().in_("id", [r["id"] for r in _del]).execute()
                audit("xoá issue", "crm_issues", ", ".join(safe_str(r.get("description"))[:40] for r in _del))
            for r in ed_iss.to_dict("records"):
                if is_true(r.get(DEL_COL)): continue
                pay, line = issue_changes(old_by.get(r["id"], {}), r)
                if not pay: continue
                pay["last_updated"] = datetime.utcnow().isoformat()
                if pay.get("status") in ("Resolved", "Closed") and not old_by[r["id"]].get("date_resolved"): pay["date_resolved"] = _today.isoformat()
                db_update("crm_issues", pay, "id", r["id"]); n_ch += 1
                if line: tg_event(f"issue:{r['id']}", line, "issue")
            st.session_state["_iss_msg"] = (" · ".join(x for x in (f"Đã lưu {n_ch} issue" if n_ch else "", f"đã xoá {len(_del)} issue" if _del else "") if x).capitalize() + "."
                                            if (n_ch or _del) else "Không có thay đổi."); st.rerun()

# =============================================================================
# TRANG HOÁ ĐƠN & CHỨNG TỪ: thêm (gắn PN / khách / PO) · tra cứu, sửa, tải về · 🗑 thùng rác · 📦 sao lưu ZIP
# =============================================================================
if t_docs:
    sec("HOÁ ĐƠN · CHỨNG TỪ", "Hóa đơn & chứng từ",
        f"File gốc ở Google Drive › {DOC_ROOT}/Pháp nhân/Năm/Khách/PO (riêng tư, không ghi đè). Xoá = vào 🗑 Thùng rác, khôi phục được.",
        help="Hoá đơn GTGT, biên bản nghiệm thu, biên bản giao hàng, hợp đồng… Mỗi file có mã SHA-256 để chặn tải trùng và kiểm bản sao lưu.")
    try:
        _docs = [dict(r) for r in _read_table(DOC_TABLE)]; _docs_ok = True
    except Exception as e:
        _docs, _docs_ok = [], False
        st.warning(f"Chưa có bảng `{DOC_TABLE}` – chạy **CRM_DOCUMENTS.sql** (hoặc SUPABASE_MIGRATION.sql) trong Supabase SQL Editor rồi tải lại trang. "
                   f"Chi tiết: {str(e)[:150]}")
    if _drive_err: st.error(f"Google Drive đang lỗi ({_drive_err}) – chưa tải lên / tải về chứng từ được.")
    if st.session_state.get("_doc_msg"): st.success(st.session_state.pop("_doc_msg"))
    _live = [r for r in _docs if not is_true(r.get("deleted"))]
    _bin = [r for r in _docs if is_true(r.get("deleted")) and not is_true(r.get("purged"))]
    _docs_kept = [r for r in _docs if not is_true(r.get("purged"))]
    _pays = fetch_all_rows("crm_payments")
    _inv_by_po = {po_key(p.get("po_no")): p for p in _pays if safe_str(p.get("po_no"))}
    _po_opts = [""] + sorted({safe_str(p.get("po_no")).strip() for p in _pays} | {safe_str(o.get("po_number")).strip() for o in fetch_all_rows("db_customer_orders")} - {""})
    _custs = load_data("crm_customers")
    _cust_opts = [""] + (sorted(_custs["short_name"].dropna().astype(str).unique().tolist()) if not _custs.empty and "short_name" in _custs.columns else [])
    _by_po = docs_by_po(_docs)
    _po_chk = []                       # PO đã giao (có phiếu thanh toán): đủ biên bản giao hàng + file hoá đơn chưa?
    for p in _pays:
        k = po_key(p.get("po_no")); ds = _by_po.get(k, [])
        bb = sum(d.get("doc_type") == "Biên bản giao hàng" for d in ds)
        inv_no = safe_str(p.get("invoice_no")).strip()
        hd = sum(d.get("doc_type") == "Hóa đơn GTGT" and (not inv_no or safe_str(d.get("doc_no")).strip() == inv_no) for d in ds)
        miss = (["biên bản giao hàng"] if not bb else []) + (["file hoá đơn"] if inv_no and not hd else [])
        _po_chk.append({"PO": safe_str(p.get("po_no")), "Khách": safe_str(p.get("partner")), "Ngày giao": safe_str(p.get("delivered_date")),
                        "Thanh toán": safe_str(p.get("payment_status")), "Số HĐ": inv_no, "🚚 BB giao": bb, "🧾 File HĐ": hd,
                        "Chứng từ khác": len(ds) - bb - hd, "Còn thiếu": ", ".join(miss) or "✅ Đủ"})
    _n_miss = sum(r["Còn thiếu"] != "✅ Đủ" for r in _po_chk)
    d_po, d_pay, d_bb, d_add, d_find, d_bin, d_bak = st.tabs([f"📋 Theo PO ({_n_miss} thiếu)", "💸 Thanh toán & xuất HĐ", "🚚 Tạo biên bản giao hàng", "📤 Thêm chứng từ", f"🔎 Tra cứu & tải về ({len(_live)})",
                                                 f"🗑 Thùng rác ({len(_bin)})", "📦 Sao lưu"])

    with d_pay: render_payments()
    with d_po:
        st.caption("Luồng PO: hàng về → GIAO (file bằng chứng tự lưu thành 🚚 Biên bản giao hàng) → XUẤT HOÁ ĐƠN ở Hóa đơn & Chứng từ › Thanh toán "
                   "(bắt buộc file HĐ, tự lưu 🧾) → thu tiền. Bảng dưới kiểm từng PO đã đủ chứng từ chưa; thiếu thì thêm ở tab 📤.")
        if not _po_chk: st.caption("Chưa có PO nào giao xong.")
        else:
            _only = st.toggle("Chỉ PO còn thiếu", value=bool(_n_miss), key="doc_po_miss")
            st.dataframe(pd.DataFrame([r for r in _po_chk if not _only or r["Còn thiếu"] != "✅ Đủ"]), hide_index=True, width="stretch")

    with d_bb:
        st.caption("Tạo biên bản để IN cho khách ký (lưu kho loại 'Biên bản giao hàng (bản in)'). Giao xong: chụp / scan bản đã ký, nộp ở "
                   "Tracking › Đếm ngược › 🚚 Giao hàng (PO) hoặc tab 📤 (chưa có PO) với loại 'Biên bản giao hàng'.")
        _follow, _orders = fetch_all_rows("crm_po_follow"), fetch_all_rows("db_customer_orders")
        _cust_rows = {safe_str(c.get("short_name")): c for c in (_custs.to_dict("records") if not _custs.empty else [])}
        bb_mode = st.radio("Tạo theo", ["Theo PO", "Khách cũ – chưa có PO", "Khách mới"], horizontal=True, key="bb_mode")
        bb_po, bb_cus, bb_new = "", "", {}
        if bb_mode == "Theo PO":
            _open_po = list(dict.fromkeys(safe_str(r.get("po_no")).strip() for r in _follow if safe_str(r.get("status")) != "delivered" and safe_str(r.get("po_no"))))
            _all_po = list(dict.fromkeys(_open_po + _po_opts[1:]))
            bb_po = st.selectbox("PO (chưa giao lên trước)", [""] + _all_po, key="bb_po", accept_new_options=True,
                                 format_func=lambda p: p and (p + ("" if p in _open_po else " · đã giao / không có trong đếm ngược")))
            if bb_po:
                bb_cus = next((safe_str(r.get("customer")) for r in _follow if po_key(r.get("po_no")) == po_key(bb_po)), "") or \
                         next((safe_str(o.get("customer")) for o in _orders if po_key(o.get("po_number")) == po_key(bb_po)), "") or \
                         safe_str(_inv_by_po.get(po_key(bb_po), {}).get("partner"))
                st.caption(f"Khách của PO: **{bb_cus or 'chưa rõ'}**")
        elif bb_mode == "Khách cũ – chưa có PO":
            bb_cus = st.selectbox("Khách hàng", _cust_opts, key="bb_cus")
        else:
            n1, n2 = st.columns([1, 2])
            bb_new = {"short_name": n1.text_input("Tên viết tắt *", key="bb_new_short").strip(), "vn_name": n2.text_input("Tên công ty *", key="bb_new_name").strip(),
                      "address_1": st.text_input("Địa chỉ", key="bb_new_addr").strip()}
            bb_new["eng_name"] = bb_new["vn_name"]
            bb_save_cus = st.checkbox("Thêm khách này vào Master data › Khách hàng", value=True, key="bb_new_save")
            bb_cus = bb_new["short_name"]
        _cr = _cust_rows.get(bb_cus, {}) if bb_mode != "Khách mới" else bb_new
        _src = f"{bb_mode}|{bb_po}|{bb_cus if bb_mode != 'Khách mới' else ''}"     # khách mới: gõ tên không làm mất bảng hàng đã nhập
        if st.session_state.get("_bb_src") != _src:            # đổi nguồn -> nạp lại bảng hàng + pháp nhân của PO
            st.session_state["_bb_src"] = _src; st.session_state["bb_ver"] = st.session_state.get("bb_ver", 0) + 1
            if po_entity(bb_po, _orders): st.session_state["bb_ent"] = po_entity(bb_po, _orders)
            st.session_state["_bb_lines"] = bbgh_lines_from_po(bb_po, _follow, _orders) if bb_po else [dict.fromkeys(BBGH_COLS, "") | {"SL": 0.0}]
        e1, e2, e3 = st.columns(3)
        bb_ent = e1.selectbox("Pháp nhân giao *", [""] + ENTITIES, key="bb_ent")
        bb_date = e2.date_input("Ngày giao", value=vn_now().date(), format="DD/MM/YYYY", key="bb_date")
        bb_rcv = e3.text_input("Người nhận", value=safe_str(_cr.get("contact_person")), key=f"bb_rcv_{_src}")
        f1, f2, f3 = st.columns([1.2, 1, 1.5])
        bb_seller = f1.text_input("Tên công ty bên giao", value=st.session_state.get(f"_bb_seller_{bb_ent}", bb_ent), key=f"bb_seller_{bb_ent}",
                                  help="App nhớ theo pháp nhân trong phiên làm việc")
        bb_seller_addr = f2.text_input("Địa chỉ bên giao", value=st.session_state.get(f"_bb_saddr_{bb_ent}", ""), key=f"bb_saddr_{bb_ent}")
        bb_place = f3.text_input("Địa điểm giao", value=safe_str(_cr.get("address_1")), key=f"bb_place_{_src}")
        g1, g2 = st.columns([1, 2])
        bb_phone = g1.text_input("Điện thoại người nhận", value=safe_str(_cr.get("phone")), key=f"bb_phone_{_src}")
        bb_note = g2.text_input("Ghi chú (tình trạng hàng, giao 1 phần…)", key="bb_note")
        ed_bb = st.data_editor(pd.DataFrame(st.session_state["_bb_lines"], columns=BBGH_COLS), num_rows="dynamic", hide_index=True, width="stretch",
                               key=f"ed_bbgh_{st.session_state.get('bb_ver', 0)}",
                               column_config={"SL": st.column_config.NumberColumn("SL", min_value=0.0, format="%.2f"),
                                              "Tên hàng": st.column_config.TextColumn("Tên hàng", width="large")})
        if st.button("🚚 Tạo biên bản giao hàng", key="btn_bbgh", type="primary", disabled=not _docs_ok):
            lines = [r for r in ed_bb.to_dict("records") if (safe_str(r.get("Tên hàng")) or safe_str(r.get("Mã hàng"))) and to_float(r.get("SL")) > 0]
            miss = [x for x, v in (("pháp nhân", bb_ent), ("khách hàng", bb_cus), ("dòng hàng có SL > 0", lines)) if not v]
            if bb_mode == "Khách mới" and not bb_new.get("vn_name"): miss.append("tên công ty")
            if bb_mode == "Khách mới" and bb_cus.upper() in {c.upper() for c in _cust_opts if c}: miss.append(f"tên viết tắt khác ('{bb_cus}' đã có – chọn Khách cũ)")
            if miss: st.error("Thiếu: " + ", ".join(miss) + ". Chưa tạo.")
            else:
                if bb_mode == "Khách mới" and bb_save_cus:
                    db_insert("crm_customers", [{k: v for k, v in bb_new.items() if v}])
                st.session_state[f"_bb_seller_{bb_ent}"], st.session_state[f"_bb_saddr_{bb_ent}"] = bb_seller, bb_seller_addr
                no = bbgh_number(bb_ent, bb_date, _docs)
                info = {"no": no, "date": bb_date, "entity": bb_ent, "seller": bb_seller, "seller_addr": bb_seller_addr,
                        "customer": safe_str(_cr.get("vn_name")) or safe_str(_cr.get("eng_name")) or bb_cus, "cust_addr": safe_str(_cr.get("address_1")),
                        "receiver": bb_rcv, "phone": bb_phone, "place": bb_place, "po": bb_po, "note": bb_note}
                xb = build_bbgh_wb(info, lines); pdf = xlsx_to_pdf(xb)
                files = [type("F", (), {"name": f"{no}.xlsx", "getvalue": lambda self, b=xb: b})()]
                if pdf: files.append(type("F", (), {"name": f"{no}.pdf", "getvalue": lambda self, b=pdf: b})())
                ok, err = doc_link_po([bb_po] if bb_po else [], files, "Biên bản giao hàng (bản in)", bb_cus, no, bb_date, entity=bb_ent,
                                      note=f"Bản in chưa ký · {len(lines)} dòng hàng" + (f" · {bb_note}" if bb_note else ""))
                if not ok: st.error(f"☁️ {err} – chưa tạo, thử lại.")
                else:
                    audit("tạo biên bản giao hàng", DOC_TABLE, f"{no} · {bb_cus} · PO {bb_po or '-'}")
                    st.session_state["_bb_out"] = (no, xb, pdf)
                    st.session_state["_doc_msg"] = f"Đã tạo {no} và lưu vào kho chứng từ (bản in chưa ký)."; st.rerun()
        if st.session_state.get("_bb_out"):
            no, xb, pdf = st.session_state["_bb_out"]
            with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
                if pdf: st.download_button(f"📄 Tải {no}.pdf (in ký)", pdf, file_name=f"{no}.pdf", key="dl_bb_pdf", type="primary")
                st.download_button(f"📊 Tải {no}.xlsx", xb, file_name=f"{no}.xlsx", key="dl_bb_xlsx")

    with d_add:
        with st.form("f_doc_add", clear_on_submit=True):
            a1, a2, a3 = st.columns(3)
            n_type = a1.selectbox("Loại chứng từ *", list(DOC_TYPES))
            n_no = a2.text_input("Số chứng từ / số hoá đơn", help="Hoá đơn: bỏ trống -> lấy số HĐ đã nhập ở Hóa đơn & Chứng từ › Thanh toán của PO")
            n_date = a3.date_input("Ngày chứng từ *", value=vn_now().date(), format="DD/MM/YYYY")
            b1, b2, b3 = st.columns(3)
            n_ent = b1.selectbox("Pháp nhân *", [""] + ENTITIES)
            n_cus = b2.selectbox("Khách hàng *", _cust_opts, accept_new_options=True, help="Bỏ trống -> lấy khách của PO")
            n_po = b3.selectbox("PO", _po_opts, accept_new_options=True)
            c1, c2 = st.columns([1, 2])
            n_amt = c1.number_input("Số tiền (VND)", min_value=0.0, step=1000.0, format="%.0f")
            n_note = c2.text_input("Ghi chú")
            n_files = st.file_uploader("File (PDF, ảnh, Word, Excel, XML hoá đơn điện tử…) *", accept_multiple_files=True, key="doc_up")
            if st.form_submit_button("💾 Lưu chứng từ", type="primary", disabled=not _docs_ok):
                _p = _inv_by_po.get(po_key(n_po), {})
                cus = safe_str(n_cus) or safe_str(_p.get("partner"))
                no = n_no.strip() or (safe_str(_p.get("invoice_no")) if n_type == "Hóa đơn GTGT" else "")
                miss = [x for x, v in (("file", n_files), ("pháp nhân", n_ent), ("khách hàng", cus)) if not v]
                if n_type == "Hóa đơn GTGT" and not no: miss.append("số hoá đơn")
                if miss: st.error("Thiếu: " + ", ".join(miss) + ". Chưa lưu gì.")
                else:
                    meta = {"doc_type": n_type, "doc_no": no, "doc_date": n_date.strftime("%d/%m/%Y"), "entity": n_ent, "customer": cus,
                            "po_no": safe_str(n_po).strip(), "amount": float(n_amt or 0), "note": n_note.strip()}
                    saved, dups, errs = doc_save(n_files, meta, _docs)
                    if dups: st.warning("Đã có sẵn, không lưu lại: " + "; ".join(f"**{n}** = {w}" for n, w in dups))
                    if errs: st.error(f"Không tải lên Drive được: {', '.join(errs)} – chưa lưu các file này, thử lại.")
                    if saved:
                        st.session_state["_doc_msg"] = f"Đã lưu {len(saved)} file vào {'/'.join(doc_folder(n_ent, cus, n_po, meta['doc_date']))}."
                        if not dups and not errs: st.rerun()
                        st.success(st.session_state.pop("_doc_msg"))

    with d_find:
        with toolbar():
            f_q = search_box("doc_q", "Số HĐ, PO, khách, ghi chú…", width=260)
            f_t = st.multiselect("Loại", list(DOC_TYPES), key="doc_f_type", placeholder="Mọi loại", label_visibility="collapsed", width=260)
            f_e = st.selectbox("Pháp nhân", [""] + ENTITIES, key="doc_f_ent", format_func=lambda x: x or "Mọi pháp nhân", label_visibility="collapsed", width=160)
            _years = sorted({str(d.year) for d in (parse_date(r.get("doc_date")) for r in _live) if d}, reverse=True)
            f_y = st.selectbox("Năm", [""] + _years, key="doc_f_year", format_func=lambda x: x or "Mọi năm", label_visibility="collapsed", width=130)
        _view = doc_filter(_live, f_q, f_t, f_e, f_y)
        if not _view: st.caption("Chưa có chứng từ nào khớp." if _live else "Chưa có chứng từ. Thêm ở tab 📤 Thêm chứng từ.")
        else:
            _ec = ["doc_type", "doc_no", "doc_date", "entity", "customer", "po_no", "amount", "note"]
            df_d = pd.DataFrame([{"id": r["id"], "pick": False, **{c: r.get(c) for c in _ec},
                                  "file_name": r.get("file_name"), "size_kb": r.get("size_kb"), "uploaded_by": r.get("uploaded_by"), "uploaded_at": r.get("uploaded_at")}
                                 for r in _view])
            for c in _ec:
                if c != "amount": df_d[c] = df_d[c].apply(safe_str)
            df_d["amount"] = df_d["amount"].apply(to_float)
            _ver = st.session_state.get("doc_ed_ver", 0)
            ed_d = st.data_editor(df_d, hide_index=True, width="stretch", key=f"ed_docs_{_ver}",
                                  disabled=["id", "file_name", "size_kb", "uploaded_by", "uploaded_at"], column_order=["pick"] + [c for c in df_d.columns if c not in ("id", "pick")],
                                  column_config={"pick": st.column_config.CheckboxColumn("☑", width="small", help="Tick để tải về / cho vào thùng rác"),
                                                 "doc_type": st.column_config.SelectboxColumn("Loại", options=list(DOC_TYPES), required=True),
                                                 "doc_no": "Số CT", "doc_date": st.column_config.TextColumn("Ngày (dd/mm/yyyy)"),
                                                 "entity": st.column_config.SelectboxColumn("Pháp nhân", options=ENTITIES, required=True), "customer": "Khách", "po_no": "PO",
                                                 "amount": st.column_config.NumberColumn("Số tiền", format="localized"), "note": st.column_config.TextColumn("Ghi chú", width="medium"),
                                                 "file_name": st.column_config.TextColumn("File", width="medium"), "size_kb": st.column_config.NumberColumn("KB"),
                                                 "uploaded_by": "Người tải", "uploaded_at": "Lúc tải"})
            _recs = ed_d.to_dict("records"); _old = {r["id"]: r for r in _view}
            _pick = [_old[r["id"]] for r in _recs if is_true(r.get("pick"))]
            with st.expander("⋯ Chức năng",expanded=False).container(horizontal=True, vertical_alignment="center", gap="small"):
                if st.button("💾 Lưu sửa thông tin", key="btn_doc_save"):
                    n_ch, bad = 0, []
                    for r in _recs:
                        o = _old[r["id"]]
                        pay = {c: (to_float(r[c]) if c == "amount" else safe_str(r[c]).strip()) for c in _ec
                               if (to_float(r[c]) != to_float(o.get(c)) if c == "amount" else safe_str(r[c]).strip() != safe_str(o.get(c)))}
                        if not pay: continue
                        if "doc_date" in pay and not parse_date(pay["doc_date"]): bad.append(safe_str(o.get("file_name"))); continue
                        if any(c in pay for c in DOC_MOVE_COLS):
                            nf = doc_move({**o, **pay})
                            if nf: pay["folder_id"] = nf
                        db_update(DOC_TABLE, pay, "id", r["id"]); n_ch += 1
                    if n_ch: audit("sửa chứng từ", DOC_TABLE, f"{n_ch} dòng")
                    if bad: st.error(f"Ngày không đúng dạng dd/mm/yyyy, chưa lưu: {', '.join(bad)}")
                    else:
                        st.session_state["_doc_msg"] = f"Đã lưu {n_ch} chứng từ." if n_ch else "Không có thay đổi."
                        st.session_state["doc_ed_ver"] = _ver + 1; st.rerun()
                if _pick:
                    if st.button(f"⬇️ Chuẩn bị tải {len(_pick)} file", key="btn_doc_dl"):
                        if len(_pick) == 1:
                            _b, _src = doc_get(_pick[0])
                            st.session_state["_doc_dl"] = (_b, _pick[0].get("file_name")) if _b is not None else None
                            if _src == "SAI MÃ": st.warning("File không khớp mã SHA-256 lúc tải lên (đã bị sửa?) – kiểm tra kỹ.")
                        else:
                            z, nbad = doc_zip(_pick)
                            st.session_state["_doc_dl"] = (z, f"CHUNG_TU_{vn_now():%Y%m%d_%H%M}.zip")
                            if nbad: st.warning(f"{nbad} file thiếu / sai mã – xem cột Kiểm tra trong DANH_MUC.xlsx")
                        if not st.session_state["_doc_dl"]: st.error("Không tải được file từ Drive.")
                    if pw_button(f"🗑 Cho {len(_pick)} chứng từ vào thùng rác", "btn_doc_trash"):
                        doc_trash(_pick); st.session_state["_doc_msg"] = f"Đã cho {len(_pick)} chứng từ vào 🗑 Thùng rác (khôi phục được)."
                        st.session_state["doc_ed_ver"] = _ver + 1; st.rerun()
                if st.session_state.get("_doc_dl"):
                    _b, _n = st.session_state["_doc_dl"]
                    st.download_button(f"💾 Tải về: {_n}", _b, file_name=_n, key="btn_doc_dl_get", type="primary")

    with d_bin:
        st.caption("Chứng từ ở đây vẫn còn nguyên file trên Drive, khôi phục được. Xoá hẳn: chỉ Giám đốc, BẮT BUỘC tải ZIP sao lưu trước; "
                   "bản trên Mega không bị xoá.")
        if _bin:
            df_b = pd.DataFrame([{"id": r["id"], "pick": False, "doc_type": r.get("doc_type"), "doc_no": r.get("doc_no"), "customer": r.get("customer"),
                                  "po_no": r.get("po_no"), "file_name": r.get("file_name"), "deleted_by": r.get("deleted_by"), "deleted_at": r.get("deleted_at")} for r in _bin])
            ed_b = st.data_editor(df_b, hide_index=True, width="stretch", key=f"ed_docbin_{st.session_state.get('doc_ed_ver', 0)}",
                                  disabled=[c for c in df_b.columns if c != "pick"], column_order=[c for c in df_b.columns if c != "id"],
                                  column_config={"pick": st.column_config.CheckboxColumn("☑", width="small"), "doc_type": "Loại", "doc_no": "Số CT", "customer": "Khách",
                                                 "po_no": "PO", "file_name": "File", "deleted_by": "Người xoá", "deleted_at": "Lúc xoá"})
            _rb = [r for r in _bin if r["id"] in {x["id"] for x in ed_b.to_dict("records") if is_true(x.get("pick"))}]
            if st.button(f"♻️ Khôi phục {len(_rb)} chứng từ", key="btn_doc_restore", disabled=not _rb):
                doc_trash(_rb, restore=True); st.session_state["_doc_msg"] = f"Đã khôi phục {len(_rb)} chứng từ."
                st.session_state["doc_ed_ver"] = st.session_state.get("doc_ed_ver", 0) + 1; st.rerun()
            if _rb and can("danger"):
                with st.expander(f"🔥 Xoá hẳn {len(_rb)} chứng từ (phải sao lưu trước)"):
                    _ids = sorted(r["id"] for r in _rb)
                    if st.button(f"📦 Bước 1: Tạo ZIP sao lưu {len(_rb)} file", key="btn_doc_purge_zip"):
                        z, nbad = doc_zip(_rb)
                        st.session_state["_doc_purge"] = (z, f"TRUOC_KHI_XOA_{vn_now():%Y%m%d_%H%M}.zip", _ids, nbad)
                    _pz = st.session_state.get("_doc_purge")
                    if _pz and _pz[2] == _ids:
                        if _pz[3]: st.warning(f"{_pz[3]} file thiếu / sai mã trên Drive – xem DANH_MUC.xlsx trong ZIP.")
                        st.download_button(f"💾 Bước 2: Tải {_pz[1]} về máy", _pz[0], file_name=_pz[1], key="btn_doc_purge_get", type="primary")
                        _got = st.checkbox("Tôi đã tải và cất file ZIP này", key="doc_purge_ok")
                        if _got and pw_button(f"🔥 Bước 3: Xoá hẳn {len(_rb)} chứng từ", "btn_doc_purge"):
                            doc_purge(_rb, _pz[1]); st.session_state.pop("_doc_purge", None)
                            st.session_state["_doc_msg"] = f"Đã xoá hẳn {len(_rb)} chứng từ (sao lưu: {_pz[1]}; Drive giữ trong thùng rác 30 ngày, Mega vẫn còn)."
                            st.session_state["doc_ed_ver"] = st.session_state.get("doc_ed_ver", 0) + 1; st.rerun()
                    else: st.caption("Bấm Bước 1 để tạo bản sao lưu đúng các chứng từ đang tick.")

    with d_bak:
        _kb = sum(to_float(r.get("size_kb")) for r in _docs_kept)
        st.markdown(f"**{len(_live)}** chứng từ đang dùng · **{len(_bin)}** trong thùng rác · tổng **{_kb / 1024:,.1f} MB**")
        st.caption(f"Sao lưu: ① file gốc Google Drive › {DOC_ROOT} (thùng rác 30 ngày + lịch sử phiên bản) · ② Mega: máy văn phòng chạy DONG_BO_MEGA.bat "
                   "mỗi ngày – chép 1 chiều Drive → Mega, KHÔNG xoá bên nào · ③ danh mục ở bảng crm_documents (DB chặn xoá; có trong SAO_LUU_HANG_NGAY.bat) "
                   "· ④ ZIP dưới đây – có DANH_MUC.xlsx kiểm từng file bằng SHA-256.")
        _by = st.selectbox("Năm chứng từ", ["Tất cả"] + sorted({str(d.year) for d in (parse_date(r.get("doc_date")) for r in _docs_kept) if d}, reverse=True), key="doc_bak_year")
        _bak_bin = st.checkbox("Gồm cả chứng từ trong thùng rác", value=True, key="doc_bak_bin")
        if st.button("📦 Tạo bản sao lưu ZIP", key="btn_doc_bak", disabled=not _docs_kept):
            _src = doc_filter(_docs_kept if _bak_bin else _live, year="" if _by == "Tất cả" else _by)
            with st.spinner(f"Đang tải {len(_src)} file từ Drive…"):
                z, nbad = doc_zip(_src)
            st.session_state["_doc_bak"] = (z, f"SAO_LUU_CHUNG_TU_{_by}_{vn_now():%Y%m%d_%H%M}.zip", len(_src), nbad)
            audit("sao lưu chứng từ", DOC_TABLE, f"{len(_src)} file, lỗi {nbad}")
        if st.session_state.get("_doc_bak"):
            z, n, cnt, nbad = st.session_state["_doc_bak"]
            (st.error if nbad else st.success)(f"{cnt} file · {len(z) / 1048576:,.1f} MB · " + (f"⚠️ {nbad} file thiếu / sai mã (xem DANH_MUC.xlsx)" if nbad else "tất cả khớp SHA-256 ✅"))
            st.download_button(f"💾 Tải {n}", z, file_name=n, key="btn_doc_bak_get", type="primary")

# =============================================================================
# TRANG NGƯỜI DÙNG (Giám đốc / Admin): tài khoản, phân quyền, nhật ký, sao lưu
# =============================================================================
if t_users:
    sec("HỆ THỐNG · NGƯỜI DÙNG", "Tài khoản & phân quyền", "Giám đốc và Admin quản lý; chỉ Giám đốc cấp được vai trò Giám đốc")
    users = load_users()
    if users is None:
        st.warning("Chưa có bảng tài khoản – chạy **SUPABASE_MIGRATION.sql** trong Supabase SQL Editor rồi tải lại trang.")
        st.stop()
    is_gd = CURRENT_USER["role"] == "Giám đốc"
    grant = ROLES if is_gd else [r for r in ROLES if r != "Giám đốc"]
    tab_u, tab_r, tab_a, tab_b, tab_tg = st.tabs(["Tài khoản", "Phân quyền", "Nhật ký thao tác", "Sao lưu dữ liệu", "📣 Thông báo"])
    with tab_tg:
        # ---------- EMAIL cảnh báo quá hạn ----------
        st.markdown('<span class="crm-eyebrow">EMAIL · CẢNH BÁO QUÁ HẠN</span>', unsafe_allow_html=True)
        _ecfg = email_cfg()
        try: _rcp = supabase.table("crm_notify_recipients").select("*").execute().data or []; _rcp_ok = True
        except Exception: _rcp, _rcp_ok = [], False
        if not _ecfg:
            st.info("Chưa bật email. Tạo **App Password** cho Gmail gửi (myaccount.google.com › Bảo mật › Xác minh 2 bước › Mật khẩu ứng dụng), "
                    "rồi trên Streamlit Cloud › Settings › Secrets thêm:\n\n```toml\n[email]\nsmtp_user = \"tencongty@gmail.com\"\n"
                    "smtp_password = \"<16 ký tự App Password>\"\n```\nMật khẩu để trong Secrets – KHÔNG ghi vào code.")
        else:
            _to = email_recipients(_rcp, _ecfg["to"])
            _via = "qua **Google Apps Script**" if _ecfg.get("webhook") else f"từ **{_ecfg['user']}** (`{_ecfg['host']}:{_ecfg['port']}`)"
            st.markdown(f"Gửi {_via} tới **{len(_to)}** người · gửi khi có việc **MỚI quá hạn** (đặt hàng NCC, giao hàng, "
                        "thanh toán, dự án, issue) + bản tổng hợp sáng khi đang có việc quá hạn.")
            if _shared().get("mail_err"): st.warning(f"Lần gửi gần nhất bị lỗi: {_shared()['mail_err']}")
            if st.button("📧 Gửi email thử", key="btn_mail_test", disabled=not _to):
                ok = email_send("[CRM] Email thử", f"✅ CRM gửi email OK · {vn_now():%H:%M %d/%m/%Y} · bởi {tg_esc(CURRENT_USER['full_name'])}", _to, _ecfg)
                (st.success if ok else st.error)(f"Đã gửi tới {len(_to)} người." if ok else f"Gửi KHÔNG được: {_shared().get('mail_err', '')}")
        if not _rcp_ok: st.warning("Chưa có bảng `crm_notify_recipients` – chạy SUPABASE_MIGRATION.sql để lưu danh sách email.")
        else:
            st.caption("Danh sách nhận email: thêm dòng ở cuối bảng · Nhận = N để tạm ngừng · tick 🗑 Xoá rồi bấm Lưu để xoá:")
            df_r = pd.DataFrame([{"id": r.get("id"), "name": safe_str(r.get("name")), "email": safe_str(r.get("email")),
                                  "active": safe_str(r.get("active")) or "Y"} for r in _rcp], columns=["id", "name", "email", "active"])
            ed_r = st.data_editor(df_r, num_rows="dynamic", hide_index=True, width="stretch", key="ed_recipients", disabled=["id"],
                                  column_order=["name", "email", "active"],
                                  column_config={"name": "Họ tên", "email": st.column_config.TextColumn("Email", width="medium"),
                                                 "active": st.column_config.SelectboxColumn("Nhận", options=["Y", "N"], width="small")})
            _ok_r = del_ok("rcp", gone(_rcp, ed_r.to_dict("records")), "người nhận")
            if st.button("💾 Lưu danh sách email", key="btn_rcp_save") and del_pass(_ok_r):
                recs = [r for r in ed_r.to_dict("records") if safe_str(r.get("name")) or safe_str(r.get("email"))]   # dòng trống: bỏ qua
                bad = [safe_str(r.get("email")) for r in recs if safe_str(r.get("email")) and not EMAIL_RE.match(safe_str(r.get("email")))]
                miss = [safe_str(r.get("name")) for r in recs if not safe_str(r.get("email"))]
                if bad: st.error(f"Email sai định dạng: {', '.join(bad)}")
                elif miss: st.error(f"Thiếu email cho: {', '.join(miss)} – nhập email hoặc tick 🗑 Xoá dòng đó.")
                else:
                    ins, upd, dels = diff_rows(_rcp, recs, ["name", "email", "active"])
                    if ins: db_insert("crm_notify_recipients", [dict(x, email=safe_str(x.get("email")).lower(), active=safe_str(x.get("active")) or "Y") for x in ins])
                    for rid, pay in upd: db_update("crm_notify_recipients", pay, "id", rid)
                    if dels: supabase.table("crm_notify_recipients").delete().in_("id", dels).execute()
                    st.session_state["_msg_users"] = "Đã lưu danh sách email."; st.rerun()
        st.divider()
        st.markdown('<span class="crm-eyebrow">TELEGRAM</span>', unsafe_allow_html=True)
        _cfg = tg_cfg(); _sh = _shared()
        if not _cfg:
            st.info("Chưa bật Telegram. Trên Streamlit Cloud › Settings › Secrets thêm:\n\n"
                    "```toml\n[telegram]\nbot_token = \"<token bot từ @BotFather>\"\nchat_id = \"<ID nhóm, dạng -100…>\"\n"
                    "digest_hour = 8        # giờ gửi bản tổng hợp mỗi sáng\nquiet = \"21-7\"         # không gửi từ 21h đến 7h\n```\n"
                    "Thêm bot vào nhóm Telegram của team trước. Token để trong Secrets – KHÔNG ghi vào code.")
        else:
            _t = _sh.get("tg_thread")
            st.markdown(f"Nhóm nhận tin: **…{_cfg[1][-4:]}** · Tổng hợp mỗi sáng lúc **{_cfg[2]}h** · Không gửi **{_cfg[3][0]}h–{_cfg[3][1]}h** · "
                        f"Luồng gửi: **{'đang chạy' if _t and _t.is_alive() else 'chưa chạy'}** · "
                        f"Đang chờ gộp: **{len(_sh.get('tg_q', {}))}** cập nhật")
            st.caption(f"Token trong Secrets: {tg_token_shape(_cfg[0])}")
            if _sh.get("tg_err"): st.warning(f"Lần gửi Telegram gần nhất bị lỗi: {_sh['tg_err']}")
            if _sh.get("tg_db") is False:
                st.warning("Chưa có bảng `crm_notify_log` – chống gửi trùng chỉ nhớ đến khi khởi động lại server. Chạy SUPABASE_MIGRATION.sql.")
            st.caption("Cách gửi: mọi thay đổi (PO mới, đổi trạng thái giao, dự án, issue) được GỘP thành 1 tin sau 2 phút yên (chậm nhất 10 phút). "
                       "Việc quá hạn báo 1 lần lúc mới quá hạn; sáng nào cũng có 1 tin tổng hợp. Mở app bao nhiêu lần cũng không gửi thêm.")
            c1, c2, c3 = st.columns(3)
            if c1.button("📨 Gửi tin thử", key="btn_tg_test", width="stretch"):
                ok = tg_send(f"✅ CRM kết nối Telegram OK · {vn_now():%H:%M %d/%m/%Y} · gửi bởi {tg_esc(CURRENT_USER['full_name'])}", _cfg)
                (st.success if ok else st.error)("Đã gửi – xem nhóm Telegram." if ok else f"Gửi KHÔNG được: {_shared().get('tg_err', '')}")
            _dg = tg_digest(_tg_load(_raw_supabase), vn_now().date())[0]
            if c2.button("☀️ Gửi bản tổng hợp ngay", key="btn_tg_digest", width="stretch"):
                ok = tg_send(_dg, _cfg)
                (st.success if ok else st.error)("Đã gửi bản tổng hợp." if ok else "Gửi KHÔNG được.")
            with c3.popover("👁 Xem trước bản tổng hợp", width="stretch"):
                st.markdown(re.sub(r"</?i>", "_", re.sub(r"</?b>", "**", _dg)).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("\n", "  \n"))
    with tab_u:
        if st.session_state.get("_msg_users"): st.success(st.session_state.pop("_msg_users"))
        df_u = pd.DataFrame([{"Tên đăng nhập": u.get("username"), "Họ tên": safe_str(u.get("full_name")), "Vai trò": u.get("role"),
                              "Hoạt động": safe_str(u.get("active")) != "N", "Đăng nhập gần nhất": safe_str(u.get("last_login"))} for u in users],
                            columns=["Tên đăng nhập", "Họ tên", "Vai trò", "Hoạt động", "Đăng nhập gần nhất"])
        df_u.insert(0, DEL_COL, False)
        ed_u = st.data_editor(df_u, hide_index=True, width="stretch", key=f"ed_users_{st.session_state.get('ver_users', 0)}",
                              disabled=["Tên đăng nhập", "Đăng nhập gần nhất"],
                              column_config={DEL_COL: st.column_config.CheckboxColumn("🗑 Xoá", width="small",
                                                 help="Xoá hẳn tài khoản (nhật ký cũ vẫn giữ tên). Muốn tạm ngừng thì bỏ tick 'Hoạt động'."),
                                             "Vai trò": st.column_config.SelectboxColumn(options=ROLES, required=True),
                                             "Hoạt động": st.column_config.CheckboxColumn(help="Bỏ tick = khóa tài khoản (không xóa để giữ nhật ký)")})
        _ok_u = del_ok("users", sum(is_true(r.get(DEL_COL)) for r in ed_u.to_dict("records")), "tài khoản")
        if st.button("💾 Lưu thay đổi tài khoản", key="btn_save_users") and del_pass(_ok_u):
            old = {u["username"]: u for u in users}; errs, changes, dels = [], [], []
            for r in ed_u.to_dict("records"):
                o = old.get(r["Tên đăng nhập"])
                if not o: continue
                if is_true(r.get(DEL_COL)):
                    if o["username"] == CURRENT_USER["username"]: errs.append("Không tự xoá tài khoản của chính mình")
                    elif not is_gd and o.get("role") == "Giám đốc": errs.append(f"{o['username']}: chỉ Giám đốc xoá được Giám đốc")
                    else: dels.append(o["username"])
                    continue
                pay = {}
                if safe_str(r["Họ tên"]) != safe_str(o.get("full_name")): pay["full_name"] = safe_str(r["Họ tên"])
                if r["Vai trò"] != o.get("role"):
                    if not is_gd and "Giám đốc" in (r["Vai trò"], o.get("role")): errs.append(f"{o['username']}: chỉ Giám đốc đổi được vai trò Giám đốc")
                    else: pay["role"] = r["Vai trò"]
                act = "Y" if is_true(r["Hoạt động"]) else "N"
                if act != ("N" if safe_str(o.get("active")) == "N" else "Y"):
                    if o["username"] == CURRENT_USER["username"]: errs.append("Không tự khóa tài khoản của chính mình")
                    elif not is_gd and o.get("role") == "Giám đốc": errs.append(f"{o['username']}: chỉ Giám đốc khóa được Giám đốc")
                    else: pay["active"] = act
                if pay: changes.append((o["username"], pay))
            after = {u["username"]: dict(u, **dict(changes).get(u["username"], {})) for u in users if u["username"] not in dels}
            if not any(a.get("role") == "Giám đốc" and safe_str(a.get("active")) != "N" for a in after.values()):
                errs.append("Phải còn ít nhất 1 Giám đốc đang hoạt động")
            if errs: st.error("Chưa lưu:\n\n" + "\n".join(f"- {e}" for e in errs))
            else:
                for un in dels:
                    supabase.table("crm_users").delete().eq("username", un).execute()
                    try: supabase.table("crm_sessions").delete().eq("username", un).execute()
                    except Exception: pass
                    audit("xoá tài khoản", "crm_users", un)
                for un, pay in changes:
                    db_update("crm_users", pay, "username", un)
                    if pay.get("active") == "N":   # khóa -> đăng xuất mọi phiên của người đó
                        try: supabase.table("crm_sessions").delete().eq("username", un).execute()
                        except Exception: pass
                st.session_state["_msg_users"] = f"Đã lưu {len(changes)} tài khoản" + (f", xoá {len(dels)}: {', '.join(dels)}." if dels else ".")
                st.session_state["ver_users"] = st.session_state.get("ver_users", 0) + 1; st.rerun()
        c_new, c_rs = st.columns(2, gap="large")
        with c_new:
            st.markdown('<span class="crm-eyebrow">THÊM TÀI KHOẢN</span>', unsafe_allow_html=True)
            with st.form("f_new_user", clear_on_submit=True):
                un = st.text_input("Tên đăng nhập (chữ thường không dấu)").strip().lower()
                fn = st.text_input("Họ tên"); rl = st.selectbox("Vai trò", grant, index=grant.index("Sales"))
                p1 = st.text_input("Mật khẩu ban đầu (≥ 8 ký tự)", type="password")
                if st.form_submit_button("Tạo tài khoản", type="primary"):
                    if not re.fullmatch(r"[a-z0-9._-]{3,30}", un): st.error("Tên đăng nhập 3–30 ký tự: chữ thường không dấu, số, . _ -")
                    elif any(safe_str(u.get("username")).lower() == un for u in users): st.error(f"'{un}' đã có.")
                    elif len(p1) < 8: st.error("Mật khẩu cần ít nhất 8 ký tự.")
                    else:
                        db_insert("crm_users", [{"username": un, "full_name": fn or un, "role": rl, "pw_hash": hash_pw(p1), "active": "Y"}])
                        st.session_state["_msg_users"] = f"Đã tạo {un} ({rl}). Gửi tên đăng nhập + mật khẩu ban đầu cho người dùng, nhắc đổi mật khẩu."
                        st.session_state["ver_users"] = st.session_state.get("ver_users", 0) + 1; st.rerun()
        with c_rs:
            st.markdown('<span class="crm-eyebrow">ĐẶT LẠI MẬT KHẨU</span>', unsafe_allow_html=True)
            with st.form("f_reset_pw", clear_on_submit=True):
                who = st.selectbox("Tài khoản", [u["username"] for u in users if is_gd or u.get("role") != "Giám đốc"])
                p2 = st.text_input("Mật khẩu mới (≥ 8 ký tự)", type="password")
                if st.form_submit_button("Đặt lại mật khẩu"):
                    if len(p2) < 8: st.error("Mật khẩu cần ít nhất 8 ký tự.")
                    else:
                        db_update("crm_users", {"pw_hash": hash_pw(p2)}, "username", who)
                        try: supabase.table("crm_sessions").delete().eq("username", who).execute()
                        except Exception: pass
                        st.success(f"Đã đặt lại mật khẩu cho {who} (các phiên đang mở của {who} bị đăng xuất).")
    with tab_r:
        st.dataframe(pd.DataFrame([{"Vai trò": r, "Được vào trang": ", ".join(ROLE_PAGES[r]),
                                    "Thấy giá vốn": "✓" if can("see_cost", r) else "—", "Thấy giá bán / doanh số": "✓" if can("see_price", r) else "—",
                                    "Quản lý người dùng": "✓" if can("manage_users", r) else "—", "Xóa / reset dữ liệu": "✓" if can("danger", r) else "—"}
                                   for r in ROLES]), hide_index=True, width="stretch")
        st.caption("Lãi / biên lãi / GAP suy ra được giá vốn và giá bán → ẩn cùng: Kế toán không thấy lãi, Admin không thấy doanh số, lãi, GAP.")
    with tab_a:
        audit_flush()
        try: logs = supabase.table("crm_audit").select("*").order("id", desc=True).limit(2000).execute().data or []
        except Exception: logs = []
        f1, f2, f3 = st.columns(3)
        fu = f1.selectbox("Người dùng", ["Tất cả"] + sorted({safe_str(l.get("username")) for l in logs}), key="aud_user")
        ft = f2.selectbox("Bảng", ["Tất cả"] + sorted({safe_str(l.get("tbl")) for l in logs if safe_str(l.get("tbl"))}), key="aud_tbl")
        fq = f3.text_input("Tìm trong nội dung", key="aud_q")
        rows = [l for l in logs if (fu == "Tất cả" or safe_str(l.get("username")) == fu) and (ft == "Tất cả" or safe_str(l.get("tbl")) == ft)
                and (not fq or norm_key(fq) in norm_key(f"{l.get('action')} {l.get('detail')}"))]
        st.dataframe(pd.DataFrame([{"Lúc": l.get("ts"), "Người": l.get("username"), "Vai trò": l.get("role"), "Thao tác": l.get("action"),
                                    "Bảng": l.get("tbl"), "Chi tiết": l.get("detail")} for l in rows[:500]]), hide_index=True, width="stretch", height=420)
        st.caption(f"{len(rows)} dòng (hiện 500 gần nhất). Nhật ký ghi tự động mọi lệnh thêm / sửa / xóa dữ liệu, đăng nhập, đăng xuất.")
    with tab_b:
        st.caption("Supabase gói Free KHÔNG tự sao lưu. Nên tải bản sao lưu ít nhất 1 lần/tuần và cất ở nơi an toàn (Drive / ổ cứng ngoài).")
        BK_TABLES = ["crm_customers", "crm_suppliers", "crm_items", "crm_item_aliases", "crm_purchases", "crm_quotations_log", "db_customer_orders",
                     "db_supplier_orders", "crm_shared_history", "crm_tracking", "crm_payments", "crm_code_registry", "crm_sales_targets",
                     "crm_projects", "crm_project_tasks", "crm_project_costs", "crm_issues", "crm_sales_assignments", "crm_misa_stock",
                     "crm_templates", "crm_users", "crm_audit", "crm_project_items", "crm_project_logs", "crm_po_follow", "crm_quote_outcomes",
                     "crm_notify_recipients", "crm_import_data", "crm_repair_jobs", "crm_po_files", "crm_po_archive", "crm_progress_events", "crm_shipments", "crm_shipment_lines"]
        if st.button("📦 Tạo file sao lưu (Excel, mỗi bảng 1 sheet)", key="btn_backup", type="primary"):
            out, n_rows = io.BytesIO(), 0
            with pd.ExcelWriter(out) as xw:
                for t in BK_TABLES:
                    try: rows = _read_table(t)
                    except Exception: continue
                    df_b = pd.DataFrame(rows)
                    if t == "crm_users" and "pw_hash" in df_b.columns: df_b = df_b.drop(columns=["pw_hash"])   # không xuất mật khẩu băm
                    df_b.to_excel(xw, sheet_name=t[:31], index=False); n_rows += len(df_b)
            audit("sao lưu dữ liệu", "", f"{n_rows} dòng")
            st.download_button(f"⬇️ Tải bản sao lưu ({n_rows:,} dòng)", out.getvalue(), f"CRM_BACKUP_{datetime.now():%Y%m%d_%H%M}.xlsx", key="dl_backup")
