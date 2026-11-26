"""23/11 anh Alex: chữ giải thích cố định không hiện thẳng trên giao diện (rối mắt) -> gom vào nút ⓘ, bấm mới mở.
Dùng chung cho mọi tab: from erp_hint import hint; hint(st, "…"). Chỉ dùng cho chữ GIẢI THÍCH / hướng dẫn cố định;
thông báo trạng thái, dữ liệu trống, lỗi vẫn hiện bằng st.caption / st.info như cũ."""
import html
import re


def hint_html(text):
    h = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(text or ""), quote=False)).replace("\n", "<br>")
    return f'<details class="crm-hint"><summary title="Giải thích">ⓘ</summary><div>{h}</div></details>'


def hint(st, text):
    """Nút ⓘ nhỏ; bấm mở hộp giải thích nổi (không đẩy bố cục). st giả trong test không có markdown -> caption."""
    if not hasattr(st, "markdown"):
        return st.caption(text)
    return st.markdown(hint_html(text), unsafe_allow_html=True)
