"""T6 (Kho hàng + Master data) – màn lối vào + đầu thanh mỏng, anh Alex duyệt 05/12/2026.

Theo mẫu lối vào chung của T0 (BAN_GIAO_CAC_TAB.md mục 7): khung giữa ≤880px, 1 nút chính xanh 56px,
các ô lối vào 76px chia 3 cột; bấm ô mới hiện bảng. Vào bảng: thanh mỏng có nút ← về lối vào + nhãn + tên.
Khi T0 thêm `entry_hub` / `page_head(back=)` dùng chung thì thay 2 hàm dưới bằng hàm đó.
CSS chỉ scope theo .st-key-t6* (không đụng CSS chung, không đụng màu lưới).
"""
from html import escape as _esc

T6_CSS = """<style>
[class*="st-key-t6hub_"]{max-width:880px;margin:20px auto 0}
.t6-hd{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 2px 2px}
.t6-hd i{font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace;letter-spacing:.8px;color:#7FB6EA;font-style:normal;text-transform:uppercase}
.t6-hd b{font-size:18px;font-weight:600}.t6-hd em{font-style:normal;color:#9FB4CB;font-size:12.5px}
[class*="st-key-t6hub_"] [class*="st-key-t6tile_"] button{min-height:76px!important;height:76px!important;border-radius:16px;font-weight:600;justify-content:flex-start;
  padding-inline:16px;text-align:left;background:var(--crm-glass,rgba(16,30,48,.78));border:1px solid var(--crm-edge,rgba(187,231,255,.22))}
[class*="st-key-t6hub_"] [class*="st-key-t6tile_"] button:hover{border-color:#2F9BFF}
[class*="st-key-t6hub_"] [class*="st-key-t6go_"] button{min-height:56px!important;height:56px!important;border-radius:16px;font-size:16px;font-weight:650;
  background:linear-gradient(150deg,#306cec,#2056d6)!important;color:#fff!important;border:0;box-shadow:0 12px 32px #2056d655}
[class*="st-key-t6hub_"] code{color:#7ab4ff;background:#3876d22e;border-radius:8px;padding:2px 9px}
[class*="st-key-t6go_"] code{color:#fff!important;background:rgba(255,255,255,.18)!important}
.t6-hint{text-align:center;color:#9FB4CB;font-size:12px}
/* đầu thanh mỏng: ← + nhãn/tên (nằm trong nhóm TRÁI của action_bar) */
[class*="st-key-t6back_"] button{width:32px;min-width:32px;height:32px;min-height:32px;padding:0;border-radius:8px}
.t6-ttl{display:flex;flex-direction:column;justify-content:center;white-space:nowrap;padding:0 6px 0 2px;border-right:1px solid rgba(187,231,255,.14);margin-right:4px}
.t6-ttl i{font:600 10.5px/1 "IBM Plex Mono",Consolas,monospace;letter-spacing:.8px;color:#7FB6EA;font-style:normal;text-transform:uppercase}
.t6-ttl b{font-size:16px;font-weight:600;line-height:20px;margin-top:3px}
.t6-ttl b em{font-style:normal;font-size:12px;color:#9FB4CB;font-weight:400;margin-left:6px}
.t6-ttl b em.w{color:#F2C46B;margin-left:4px}
[class*="st-key-t6hide_"]{display:none!important}
[class*="st-key-crm_bar_md_head"] button:disabled,[class*="st-key-crm_bar_kho"] button:disabled{opacity:.42}
[class*="st-key-t6tile_"] button p{white-space:normal;line-height:1.35}
</style>"""


def _sub_html(sub, warn=""):
    s = f"<em>{_esc(sub)}</em>" if sub else ""
    return s + (f'<em class="w">· {_esc(warn)}</em>' if warn else "")


def t6_hub(st, key, eyebrow, title, sub, go, tiles, hint=""):
    """Màn lối vào. go = (nhãn, on_click); tiles = [(id, nhãn, on_click)] – 3 cột; hint = 1 dòng nhỏ dưới cùng."""
    st.html(T6_CSS)
    with st.container(key=f"t6hub_{key}", gap="medium"):
        st.markdown(f'<div class="t6-hd"><i>{_esc(eyebrow)}</i><b>{_esc(title)}</b>{_sub_html(sub)}</div>', unsafe_allow_html=True)
        with st.container(key=f"t6go_{key}"):
            st.button(go[0], key=f"t6go_btn_{key}", type="primary", on_click=go[1], width="stretch")
        for start in range(0, len(tiles), 3):
            for col, (tid, label, cb) in zip(st.columns(3, gap="medium"), tiles[start:start + 3]):
                with col.container(key=f"t6tile_{key}_{tid}"):
                    st.button(label, key=f"t6tile_btn_{key}_{tid}", on_click=cb, width="stretch")
        if hint: st.markdown(f'<div class="t6-hint">{_esc(hint)}</div>', unsafe_allow_html=True)


def t6_head(st, box, key, eyebrow, title, sub="", warn="", on_back=None, help="Về màn lối vào"):
    """Đầu thanh mỏng trong nhóm TRÁI `box` của action_bar: nút ← (về lối vào) + nhãn mono + tên 16px."""
    st.html(T6_CSS)
    with box:
        if on_back:
            with st.container(key=f"t6back_{key}", width="content"):
                st.button("←", key=f"t6back_btn_{key}", help=help, on_click=on_back)
        st.markdown(f'<div class="t6-ttl"><i>{_esc(eyebrow)}</i><b>{_esc(title)}{_sub_html(sub, warn)}</b></div>', unsafe_allow_html=True)


def t6_box(st, key, show):
    """Container hiện/ẩn mà vẫn chạy thân (giống st.tabs/expander: widget giữ trạng thái khi chuyển)."""
    return st.container(key=(f"t6show_{key}" if show else f"t6hide_{key}"))
