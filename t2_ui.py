"""Khung giao diện riêng thread T2 (Việc của tôi · Issue · Trung tâm công việc) – chỉ vẽ, không logic nghiệp vụ.
Theo mẫu lối vào chung T0 (BAN_GIAO_CAC_TAB.md mục Nhật ký 05/12): mở tab = màn lối vào; bấm ô -> bảng/chi tiết có nút ←.
Trạng thái lưu st.session_state[f"hub_{key}"] (None = màn lối vào) để sau đổi sang entry_hub() của T0 chỉ 1 dòng.
CSS scope theo .st-key-t2*."""
import html

CSS = """<style id="apl-t2-ui">
/* ---- thanh mỏng 1 hàng ---- */
[class*="st-key-t2bar_"]{min-height:52px;padding:6px 8px 6px 12px!important;flex-wrap:wrap!important;gap:8px 10px!important;
 background:var(--crm-glass-solid,rgba(16,30,48,.82));border:1px solid rgba(143,166,193,.16);border-radius:12px;margin-bottom:2px}
[class*="st-key-t2bar_"] .t2tt{display:flex;align-items:baseline;gap:8px;white-space:nowrap;padding-right:10px;border-right:1px solid rgba(143,166,193,.22)}
[class*="st-key-t2bar_"] .t2tt b{font-size:15px;font-weight:600;color:#EAF2FB}
[class*="st-key-t2bar_"] .t2tt span{font-size:12px;color:#8FA6C1}
[class*="st-key-t2bar_"] .t2tt i{font-style:normal;width:16px;height:16px;border-radius:50%;border:1px solid #8FA6C1;color:#8FA6C1;font-size:10px;display:inline-grid;place-items:center;align-self:center;cursor:help}
[class*="st-key-t2bar_"] button{min-height:32px!important;height:32px!important;border-radius:9px!important;font-size:13px!important;white-space:nowrap}
[class*="st-key-t2bar_"] [data-testid=stButtonGroup] button{min-height:28px!important;height:28px!important;padding:0 11px!important;font-size:12.5px!important}
[class*="st-key-t2back_"] button{width:32px!important;min-width:32px!important;padding:0!important}
[class*="st-key-t2barr_"]{flex-wrap:nowrap!important;margin-left:auto;width:auto!important}
[class*="st-key-t2barr_"] [data-testid=stPopover] > div > button{padding:0 12px!important}
.t2muted{color:#8FA6C1;font-size:12.5px;white-space:nowrap}
/* ---- màn lối vào ---- */
[class*="st-key-t2entry_"]{max-width:880px;margin:32px auto 0!important;gap:16px!important}
.t2hello{font-size:18px;color:#8FA6C1;text-align:center}.t2hello b{color:#EAF2FB}
[class*="st-key-t2tiles_"] [data-testid=stHorizontalBlock]{gap:12px!important}
[class*="st-key-t2tile_"] button{min-height:76px!important;height:auto!important;justify-content:flex-start!important;text-align:left!important;
 border-radius:14px!important;padding:12px 16px!important;border:1px solid rgba(143,166,193,.18)!important;background:var(--crm-glass-solid,rgba(16,30,48,.82))!important;
 box-shadow:inset 0 3px #2F9BFF}
[class*="st-key-t2tile_"] button:hover{border-color:#2F9BFF!important}
[class*="st-key-t2tile_"] button > div{justify-content:flex-start!important;width:100%}
[class*="st-key-t2tile_"] button [data-testid=stMarkdownContainer]{text-align:left!important;width:100%}
[class*="st-key-t2tiles_"] > div{gap:12px!important}
.t2hello{margin-bottom:4px}
[class*="st-key-t2tile_"] button p{white-space:pre-line!important;text-align:left!important;line-height:1.35!important;font-size:12.5px!important;color:#8FA6C1!important}
[class*="st-key-t2tile_"] button p strong{font-size:22px;color:#EAF2FB;font-weight:700}
[class*="st-key-t2tile_bad"] button{box-shadow:inset 0 3px #F45D67}[class*="st-key-t2tile_warn"] button{box-shadow:inset 0 3px #FFB547}
[class*="st-key-t2tile_issue"] button{box-shadow:inset 0 3px #A78BFA}[class*="st-key-t2tile_good"] button{box-shadow:inset 0 3px #26D991}
/* ---- khung LÀM NGAY ---- */
.st-key-t2_hero{padding:14px 18px!important;border-radius:12px;border:1px solid rgba(47,155,255,.35);
 background:linear-gradient(100deg,rgba(47,155,255,.20),rgba(16,30,48,.86) 55%)!important;gap:16px!important}
.t2tag{font-size:11px;font-weight:700;letter-spacing:.12em;color:#8FD0FF}
.t2ht{display:flex;align-items:center;gap:12px;margin:4px 0}.t2ht code{font-family:Consolas,monospace;font-size:19px;font-weight:700;color:#EAF2FB;background:none;padding:0}
.t2ht span{color:#8FA6C1}.t2hw{font-size:15px;color:#EAF2FB}
.st-key-t2_hero_go button{height:44px!important;min-height:44px!important;padding:0 22px!important;font-size:15px!important;font-weight:600!important;border-radius:11px!important}
/* ---- 3 cột theo hạn ---- */
.st-key-t2_lanes [data-testid=stHorizontalBlock]{gap:8px!important;align-items:stretch!important}
[class*="st-key-t2_lane_"]{background:var(--crm-glass-solid,rgba(16,30,48,.82));border:1px solid rgba(143,166,193,.16);border-radius:12px;
 padding:0 8px 8px!important;gap:8px!important;height:calc(100vh - 292px)!important;max-height:calc(100vh - 292px)!important;min-height:320px;overflow-y:auto!important;flex:0 0 auto!important;flex-wrap:nowrap!important;scrollbar-width:thin}
.t2lh{display:flex;align-items:center;gap:8px;padding:12px 6px;border-bottom:1px solid rgba(143,166,193,.16);position:sticky;top:0;background:inherit;z-index:1}
.t2lh b{font-weight:600;color:#EAF2FB}.t2lh span{margin-left:auto;color:#8FA6C1;font-size:12px}
.t2dot{width:7px;height:7px;border-radius:50%;display:inline-block;background:#2F9BFF}.t2dot.bad{background:#F45D67}.t2dot.warn{background:#FFB547}
[class*="st-key-t2card_"]{padding:8px 10px!important;border-radius:10px;background:rgba(10,22,38,.45);border:1px solid rgba(143,166,193,.16);gap:2px!important}
[class*="st-key-t2card_"]:hover{border-color:#3A5F8A}
[class*="st-key-t2card_bad"]{box-shadow:inset 3px 0 #F45D67}[class*="st-key-t2card_warn"]{box-shadow:inset 3px 0 #FFB547}
[class*="st-key-t2card_"] [data-testid=stHorizontalBlock],[class*="st-key-t2card_"] > div{gap:8px!important}
[class*="st-key-t2card_"] [data-testid=stElementContainer]{margin:0!important}
[class*="st-key-t2card_"] [data-testid=stMarkdownContainer] p,[class*="st-key-t2card_"] .stMarkdown{margin:0!important;line-height:22px}
[class*="st-key-t2card_"] [data-testid=stMarkdownContainer]{display:flex;align-items:center;min-height:22px}
[class*="st-key-t2pick_"] button{min-height:22px!important;height:22px!important;padding:0!important}
[class*="st-key-t2pick_"]{height:22px;display:flex;align-items:center}[class*="st-key-t2pick_"] button p{line-height:22px!important;margin:0!important}[class*="st-key-t2pick_"] button > div{height:22px;align-items:center}
[class*="st-key-t2pick_"] button p{font-family:Consolas,monospace!important;font-weight:700!important;font-size:12.5px!important;color:#EAF2FB!important}
[class*="st-key-t2pick_"] button:hover p{color:#8FD0FF!important;text-decoration:underline}
.t2w{color:#8FA6C1;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.t2pill{display:inline-block;height:20px;line-height:20px;padding:0 8px;border-radius:10px;font-size:11.5px;font-weight:500;background:rgba(47,155,255,.12);color:#8FD0FF;white-space:nowrap}
.t2pill.bad{background:rgba(244,93,103,.14);color:#FF9AA1}.t2pill.warn{background:rgba(255,181,71,.13);color:#FFB547}
.t2what{font-size:13px;color:#EAF2FB;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[class*="st-key-mw_action_"] button,[class*="st-key-today_quote_review_"] button{min-height:28px!important;height:28px!important;padding:0 12px!important;border-radius:8px!important;
 border:1px solid rgba(47,155,255,.45)!important;background:rgba(47,155,255,.10)!important}
[class*="st-key-mw_action_"] button p,[class*="st-key-today_quote_review_"] button p{color:#8FD0FF!important;font-size:12.5px!important;font-weight:600!important;white-space:nowrap}
[class*="st-key-mw_action_"] button:hover,[class*="st-key-today_quote_review_"] button:hover{background:#2F9BFF!important}
[class*="st-key-mw_action_"] button:hover p,[class*="st-key-today_quote_review_"] button:hover p{color:#fff!important}
[class*="st-key-t2more_"] button{min-height:30px!important;border:1px dashed rgba(143,166,193,.3)!important;background:none!important}
[class*="st-key-t2more_"] button p{color:#8FA6C1!important;font-size:12.5px!important}
.t2empty{color:#8FA6C1;font-size:12.5px;padding:10px 6px}
@media(max-width:900px){[class*="st-key-t2_lane_"]{height:auto;max-height:none}}
</style>"""


def esc(v):
    return html.escape(str(v if v is not None else ""), quote=True)


def hub(st, key):
    """Lối vào đang mở (None = màn lối vào)."""
    return st.session_state.get(f"hub_{key}")


def go(st, key, value):
    st.session_state[f"hub_{key}"] = value


def bar(st, key, title, sub="", help="", back=None):
    """Thanh mỏng 1 hàng: [←] tiêu đề · (trái: caller thêm widget) … trả (bar, right). back = key hub để nút ← về lối vào."""
    st.html(CSS)
    b = st.container(key=f"t2bar_{key}", horizontal=True, vertical_alignment="center", gap="small")
    with b:
        if back:
            st.button("←", key=f"t2back_{key}", help="Về màn lối vào", on_click=go, args=(st, back, None))
        tip = f'<i title="{esc(help)}">i</i>' if help else ""
        st.markdown(f'<div class="t2tt"><b>{esc(title)}</b><span>{esc(sub)}</span>{tip}</div>', unsafe_allow_html=True, width="content")
        left = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content")
        right = st.container(key=f"t2barr_{key}", horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
    return left, right


def entry(st, key, hello, tiles, cols=2, before=None):
    """Màn lối vào: dòng chào + (before: hàm vẽ khung nổi bật) + ô lối vào.
    tiles = [(id, icon, tên, số, gợi ý, tone)]; bấm ô -> hub_<key> = id, trả id vừa bấm (hoặc None)."""
    st.html(CSS)
    picked = None
    with st.container(key=f"t2entry_{key}"):
        st.markdown(f'<div class="t2hello">{hello}</div>', unsafe_allow_html=True)
        if before:
            before()
        with st.container(key=f"t2tiles_{key}"):
            for start in range(0, len(tiles), cols):
                row = st.columns(cols, gap="small")
                for col, (tid, icon, name, num, hint, tone) in zip(row, tiles[start:start + cols]):
                    with col.container(key=f"t2tile_{tone}_{key}_{tid}"):
                        if st.button(f"{icon}  {name.upper()}\n**{num}**\n{hint}", key=f"t2tilebtn_{key}_{tid}", width="stretch"):
                            go(st, key, tid)
                            picked = tid
    return picked
