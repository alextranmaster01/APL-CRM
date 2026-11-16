"""Lưới chuẩn ô nhập (anh Alex 16/11): mọi hàng trong 1 form chia cùng n cột đều -> mép ô thẳng hàng trên/dưới.
st.columns tự chia theo tỉ lệ nên hàng có ô rộng 2 cột bị lệch mép vài px; ở đây đặt bề rộng từng cột bằng CSS theo đúng lưới n cột."""
import streamlit as st

G = "14px"   # khoảng cách cột (bằng gap mặc định của theme)


def _w(s, n):
    return f"calc((100% - {n - 1} * {G}) * {s} / {n} + {s - 1} * {G})"


def grid_row(*spans, n=4, valign="top", st=st):
    """Trả về các cột cho 1 hàng ô nhập. spans = số cột lưới mỗi ô chiếm (mặc định 1); thiếu thì chừa trống bên phải.
    Vd lưới 4: grid_row(1,1,1,1) · grid_row(2,1,1) · grid_row(1,1) (nửa trái)."""
    spans = spans or (1,) * n
    if sum(spans) > n: raise ValueError(f"grid_row: tổng {sum(spans)} > {n} cột")
    cols = st.columns(len(spans), gap="small", vertical_alignment=valign)
    sig = f"grm-{n}-{'-'.join(map(str, spans))}"
    hb = f'[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .{sig})'
    css = "".join(f'{hb} > [data-testid="stColumn"]:nth-child({i + 1}){{flex:0 0 {_w(s, n)}!important;width:{_w(s, n)}!important;min-width:0}}'
                  for i, s in enumerate(spans))
    cols[0].markdown(f'<span class="grm {sig}"></span><style>@media (min-width:640px){{{hb}{{gap:{G}!important;justify-content:flex-start}}{css}}}'
                     f'[data-testid="stElementContainer"]:has(.grm){{display:none}}</style>', unsafe_allow_html=True)
    return cols
