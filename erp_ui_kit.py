"""UI kit dùng chung cho các tab làm mới (22/11, anh Alex duyệt mô phỏng v2).
CHỈ HIỂN THỊ: nhận dữ liệu đã tính sẵn, trả HTML. Không đọc DB, không tính lại số, không tạo widget key mới.
Màu lấy theo biến theme hiện có (--crm-glass, --crm-edge) -> giữ nguyên bảng màu Ambient."""
from html import escape as _e

_CSS = """<style id="apl-ui-kit-20261122">
.apl-tl{background:var(--crm-glass,rgba(29,65,83,.91));border:1px solid var(--crm-edge,rgba(123,174,195,.42));border-radius:14px;
 box-shadow:inset 0 1px 0 var(--crm-hi,rgba(197,225,237,.22));padding:12px 14px 4px;margin-bottom:10px}
.apl-tl h4{font-size:15px!important;font-weight:600!important;margin:0 0 10px!important;padding:0!important;color:#E6EEF5}
.apl-tl ol{list-style:none;margin:0 0 0 6px!important;padding:0 0 0 14px!important;border-left:2px solid rgba(123,174,195,.35)}
.apl-tl li{position:relative;margin:0 0 10px!important;padding:0!important;font-size:13.5px;line-height:1.3;color:#E6EEF5}
.apl-tl li:before{content:'';position:absolute;left:-21px;top:3px;width:10px;height:10px;border-radius:50%;background:#5B6170}
.apl-tl li small{display:block;color:#9FB0C3;font-size:12px;margin-top:1px}
.apl-tl li.done:before{background:#26D991}.apl-tl li.doing:before{background:#FFC861}.apl-tl li.bad:before{background:#F45D67}
.apl-tl li.skip:before{background:#A855F7}.apl-tl li.todo{color:#9FB0C3}.apl-tl li.na{color:#6f7f8f}
.apl-tl li.cur{font-weight:600}
.apl-tl.h ol{display:flex;border-left:0;margin:0!important;padding:10px 0 0!important;border-top:2px solid rgba(123,174,195,.35)}
.apl-tl.h li{flex:1;margin:0 8px 8px 0!important;padding-top:2px!important}
.apl-tl.h li:before{left:0;top:-16px}
</style>"""


def css(st):
    """Chèn CSS 1 lần mỗi lần chạy (st.markdown trùng id vô hại)."""
    st.markdown(_CSS, unsafe_allow_html=True)


def timeline_html(title, steps, horizontal=False):
    """steps: [(tên bước, dòng phụ, mức)] mức ∈ done/doing/bad/todo/skip/na. Bước dở đầu tiên được tô đậm."""
    cur = next((i for i, (_, _, lv) in enumerate(steps) if lv in ("doing", "bad")), None)
    if cur is None: cur = next((i for i, (_, _, lv) in enumerate(steps) if lv == "todo"), None)
    li = "".join(f'<li class="{_e(lv)}{" cur" if i == cur else ""}">{_e(n)}' + (f"<small>{_e(sub)}</small>" if sub else "") + "</li>"
                 for i, (n, sub, lv) in enumerate(steps))
    return f'<div class="apl-tl{" h" if horizontal else ""}"><h4>{_e(title)}</h4><ol>{li}</ol></div>'


def timeline(st, title, steps, horizontal=False):
    """horizontal=True: các bước xếp ngang (màn rộng, tiết kiệm chiều cao); mặc định dọc như mẫu anh Alex chọn."""
    css(st); st.markdown(timeline_html(title, steps, horizontal), unsafe_allow_html=True)


def flow_steps(fs):
    """Chuyển kết quả PF.build (thanh 8 bước PO) sang dòng timeline – chỉ đổi cách hiển thị."""
    return [(s["name"], " · ".join(x for x in (s.get("text") if s.get("level") != "todo" or s.get("text") != "Chưa có dữ liệu" else "", s.get("note")) if x),
             s.get("level", "todo")) for s in fs]
