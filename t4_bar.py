"""Màn lối vào + thanh mỏng dùng riêng cho tab Hóa đơn & Chứng từ + Chi phí (thread T4), theo MẪU LỐI VÀO CHUNG của T0
(demo/tab-loi-vao.html, anh duyệt 05/12): mở tab = lối vào gọn kiểu Báo giá (tiêu đề mỏng · 1 nút Tạo mới · 2–4 ô · Gần đây);
bấm ô -> bảng/chi tiết với thanh mỏng: ← về lối vào · nhãn "TAB · LỐI VÀO" + tên · (phải) phụ → ⋯ → chính.
T0 chưa có entry_hub chung -> vẽ tạm ở đây, CSS scope .st-key-t4*. Khi T0 thêm entry_hub thì thay bằng hàm đó."""
import html

_CSS = """<style>
[class*="st-key-t4head_"]{min-height:52px;padding:4px 0 8px!important;flex-wrap:wrap!important;gap:8px 12px!important}
[class*="st-key-t4head_"] .t4tt{display:flex;flex-direction:column;line-height:1.15;white-space:nowrap;padding-right:12px;border-right:1px solid rgba(143,166,193,.22)}
[class*="st-key-t4head_"] .t4tt.nob{border-right:0}
[class*="st-key-t4head_"] .t4tt small{font:600 10.5px/1 "JetBrains Mono",Consolas,monospace;letter-spacing:.7px;color:#7FB6EA;text-transform:uppercase}
[class*="st-key-t4head_"] .t4tt b{font-size:16px;font-weight:600;margin-top:3px;color:#EAF2FB}
[class*="st-key-t4head_"] .t4tt b em{font-style:normal;font-size:12px;color:#9FB4CB;font-weight:400;margin-left:8px}
[class*="st-key-t4back_"] button{width:32px!important;min-width:32px!important;height:32px!important;min-height:32px!important;padding:0!important;border-radius:8px!important}
[class*="st-key-t4barr_"]{flex-wrap:nowrap!important;margin-left:auto}
[class*="st-key-t4barr_"] button{min-height:32px!important;height:32px!important;border-radius:8px!important;font-size:13px!important;white-space:nowrap}
[class*="st-key-t4barr_"] [data-testid=stPopoverButton]{width:32px!important;min-width:32px!important;padding:0!important;justify-content:center}
[class*="st-key-t4barr_"] [data-testid=stPopoverButton] > div > div:not(:first-child){display:none!important}
[class*="st-key-t4hub_"]{max-width:880px;margin:14px auto 0!important;width:100%}
[class*="st-key-t4new_"] button{min-height:56px!important;border-radius:12px!important;font-size:15px!important;font-weight:600!important;
  background:linear-gradient(150deg,#3A8DFF,#2F6FE0)!important;border:0!important;box-shadow:0 8px 24px rgba(47,111,224,.30)}
[class*="st-key-t4tile_"] button{min-height:76px!important;border-radius:12px!important;justify-content:flex-start!important;text-align:left!important;padding:10px 14px!important}
[class*="st-key-t4tile_"] button > div,[class*="st-key-t4tile_"] button > div > span,[class*="st-key-t4rc_"] button > div,[class*="st-key-t4rc_"] button > div > span{justify-content:flex-start!important;width:100%}
[class*="st-key-t4rc_"] button p{text-align:left!important}
[class*="st-key-t4tile_"] button p{text-align:left!important;white-space:normal!important;line-height:1.45!important}
[class*="st-key-t4tile_"] button code{color:#8FC4FF;background:rgba(56,118,210,.18);border-radius:999px;padding:2px 9px;font-family:inherit;font-size:12px}
[class*="st-key-t4tile_"] button em{font-style:normal;color:#9FB4CB;font-size:12px}
[class*="st-key-t4recent_"]{border:1px solid rgba(187,231,255,.14);border-radius:12px;padding:6px!important;gap:0!important}
[class*="st-key-t4recent_"] .t4rh{font:600 10.5px Inter,"Segoe UI",sans-serif;letter-spacing:.7px;color:#6F8AA8;text-transform:uppercase;margin:4px 8px 6px}
[class*="st-key-t4recent_"] button{min-height:34px!important;height:34px!important;justify-content:flex-start!important;border:0!important;background:transparent!important;width:100%}
[class*="st-key-t4recent_"] button:hover{background:rgba(47,155,255,.10)!important}
[class*="st-key-t4recent_"] button p{font-size:13px!important}
</style>"""


def _title(st, eyebrow, title, sub="", help="", sep=True):
    tip = f' title="{html.escape(help)}"' if help else ""
    em = f"<em>{html.escape(sub)}</em>" if sub else ""
    st.markdown(f'<div class="t4tt{"" if sep else " nob"}"{tip}><small>{html.escape(eyebrow)}</small><b>{html.escape(title)}{em}</b></div>',
                unsafe_allow_html=True, width="content")


def t4_bar(st, key, eyebrow, title, mode_key, views, labels, help="", entry=None):
    """mode_key giữ màn đang mở; giá trị không thuộc views (vd 'hub' – app tự đặt khi rời tab) = MÀN LỐI VÀO.
    Màn lối vào: vẽ theo entry rồi trả (None, 'hub') -> nơi gọi return.
    entry = {sub, new: (nhãn, on_click, args, disabled), tiles: [(view, icon, tên, gợi ý, số_hoặc_chip)], recent: [(nhãn, view)], recent_title}
    Màn bảng: thanh mỏng ← · nhãn · tên; trả (container nhóm PHẢI, view)."""
    state = st.session_state
    st.html(_CSS)
    mode = state.get(mode_key)
    entry = entry or {}
    if mode not in views:
        state[mode_key] = "hub"
        with st.container(key=f"t4head_{key}", horizontal=True, vertical_alignment="center", gap="small"):
            _title(st, eyebrow, title, entry.get("sub", ""), help, sep=False)
        if entry.get("warn"): st.warning(entry["warn"])
        with st.container(key=f"t4hub_{key}", gap="small"):
            new = entry.get("new")
            if new:
                label, cb, args, dis = (tuple(new) + (None, (), False))[:4]
                st.button(label, key=f"t4new_{key}", type="primary", width="stretch", on_click=cb, args=args, disabled=dis)
            tiles = [t for t in entry.get("tiles", []) if t[0] in views]
            for i in range(0, len(tiles), 2):
                for col, (view, icon, name, hint, count) in zip(st.columns(2, gap="small"), tiles[i:i + 2]):
                    lab = f"{icon}  **{name}**" + (f"  `{count}`" if count not in (None, "", 0) else "") + f"  \n*{hint}*"
                    col.button(lab, key=f"t4tile_{key}_{view}", width="stretch", on_click=state.__setitem__, args=(mode_key, view))
            recent = [r for r in entry.get("recent", []) if r[1] in views][:5]
            if recent:
                with st.container(key=f"t4recent_{key}", border=False, gap=None):
                    st.markdown(f'<div class="t4rh">{html.escape(entry.get("recent_title", "Gần đây"))}</div>', unsafe_allow_html=True)
                    for j, (lab, view) in enumerate(recent):
                        st.button(lab, key=f"t4rc_{key}_{j}", width="stretch", on_click=state.__setitem__, args=(mode_key, view))
        return None, "hub"
    with st.container(key=f"t4head_{key}", horizontal=True, vertical_alignment="center", gap="small"):
        st.button("←", key=f"t4back_{key}", help="Về màn lối vào", on_click=state.__setitem__, args=(mode_key, "hub"))
        _title(st, f"{eyebrow.split('·')[0].strip()} · {entry.get('short', {}).get(mode, labels.get(mode, mode))}", labels.get(mode, mode), entry.get("detail_sub", {}).get(mode, ""), help)
        right = st.container(key=f"t4barr_{key}", horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small")
    return right, mode
