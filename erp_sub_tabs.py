"""27/11 Thanh tab phụ kiểu Chrome dưới đáy + khung phụ (staging).
CHỈ trạng thái giao diện trong st.session_state; không ghi DB, không đổi logic tính toán.
Tab chính = main_nav (giữ nguyên; primary_tab chỉ là bản sao để đọc). Tab phụ vẽ trong khung phụ khi mở,
thu gọn thì KHÔNG vẽ (không tốn thêm thời gian chạy)."""
from contextlib import nullcontext
import streamlit as st

MAX_SUB = 4
# Đang ở các trang nhập liệu này mà bấm menu trái -> mở trang mới thành tab phụ, KHÔNG rời trang chính
PRIMARY_WORK = ("Báo giá", "Quản lý PO", "Chi phí")
# "Việc hôm nay" dùng chung st.tabs với khối Issue -> không mở làm tab phụ
NO_SUB = ("Việc hôm nay", "Issue")
K_TABS, K_ACT, K_EXP = "sub_tabs", "active_sub_tab", "sub_drawer_expanded"


def init_state():
    s = st.session_state
    if not isinstance(s.get(K_TABS), list): s[K_TABS] = []
    if s.get(K_ACT) not in s[K_TABS]: s[K_ACT] = None
    if not isinstance(s.get(K_EXP), bool): s[K_EXP] = False
    return s


def open_sub(page):
    s = init_state(); tabs = s[K_TABS]
    if page not in tabs: tabs.append(page)
    while len(tabs) > MAX_SUB: tabs.remove(next(t for t in tabs if t != page))   # bỏ tab cũ nhất
    s[K_ACT], s[K_EXP] = page, True


def nav_click(page):
    """Callback nút menu trái (thay _go_page)."""
    s = init_state(); prim = s.get("main_nav")
    if page == prim: s[K_EXP] = False                       # bấm lại trang chính = xem trọn trang chính
    elif prim in PRIMARY_WORK and page not in NO_SUB: open_sub(page)
    else: s["main_nav"] = page                               # điều hướng bình thường
    st.session_state.pop("_subtab_close_ask", None)


def bar_click(page):
    s = init_state()
    if page == s[K_ACT]: s[K_EXP] = not s[K_EXP]
    else: s[K_ACT], s[K_EXP] = page, True


def close_sub(page):
    s = init_state(); tabs = s[K_TABS]
    if page not in tabs: return
    i = tabs.index(page); tabs.remove(page)
    if s[K_ACT] == page: s[K_ACT] = tabs[min(i, len(tabs) - 1)] if tabs else None
    if not tabs: s[K_ACT], s[K_EXP] = None, False


def promote(page):
    """⤢ Đưa tab phụ lên làm trang chính; trang chính cũ xuống thanh tab phụ (không mất)."""
    s = init_state(); tabs = s[K_TABS]; old = s.get("main_nav")
    if page not in tabs: return
    tabs[tabs.index(page)] = old
    if old in NO_SUB or old is None: tabs.remove(old)
    s["_sub_last_nav"] = page
    s["main_nav"], s[K_ACT], s[K_EXP] = page, (old if old in tabs else None), False


def collapse(): init_state()[K_EXP] = False


def sanitize(nav, nav_pages):
    """Mỗi lần chạy: bỏ tab trùng trang chính / không có quyền; trả về tab phụ đang mở (hoặc None)."""
    if K_TABS not in st.session_state:   # F5 / phiên mới: lấy lại thanh tab phụ từ URL (?sub=), khung phụ thu gọn
        st.session_state[K_TABS] = [t for t in (st.query_params.get("sub") or "").split("~") if t]
    s = init_state()
    last = s.get("_sub_last_nav")
    if last != nav and last in PRIMARY_WORK and last in nav_pages and last not in s[K_TABS]:
        s[K_TABS].append(last)   # nút chuyển trang bên trong app rời trang nhập liệu -> trang cũ xuống thanh tab phụ, không mất
    s["_sub_last_nav"] = nav
    s[K_TABS] = [t for i, t in enumerate(s[K_TABS]) if t != nav and t in nav_pages and t not in NO_SUB
                 and t not in s[K_TABS][:i]][-MAX_SUB:]
    if s[K_ACT] not in s[K_TABS]: s[K_ACT] = None
    if s[K_ACT] is None: s[K_EXP] = False
    s["primary_tab"] = nav
    want = "~".join(s[K_TABS])
    if (st.query_params.get("sub") or "") != want:
        if want: st.query_params["sub"] = want
        else: del st.query_params["sub"]
    return s[K_ACT] if s[K_EXP] else None


def page_slot(page, nav, sub, drawer):
    """Dùng: `for _ in page_slot(...):` thay `if _nav == page:` -> thân khối giữ nguyên thụt lề."""
    if page == nav:
        yield
    elif page == sub and drawer is not None:
        with drawer: yield


CSS = """<style>
.st-key-apl_subtab_bar{position:fixed;left:var(--apl-left,0px);right:0;width:auto!important;max-width:none!important;box-sizing:border-box;bottom:0;z-index:1000;margin:0!important;
 padding:4px 10px calc(4px + env(safe-area-inset-bottom,0px));background:linear-gradient(var(--crm-glass-solid),var(--crm-glass-solid)),var(--apl-bg);
 border-top:1px solid var(--crm-edge);box-shadow:0 -6px 18px rgba(0,0,0,.28);
 overflow-x:auto;overflow-y:hidden;white-space:nowrap;-webkit-overflow-scrolling:touch;scrollbar-width:none;
 flex-wrap:nowrap!important;gap:4px!important}
.st-key-apl_subtab_bar::-webkit-scrollbar{display:none}
.st-key-apl_subtab_bar>div{flex:0 0 auto!important;width:auto!important}
[class*="st-key-apl_subtab_t"]{flex-wrap:nowrap!important;gap:0!important;border:1px solid var(--crm-edge);
 border-bottom:none;border-radius:10px 10px 0 0;padding:0 2px}
[class*="st-key-apl_subtab_t"] button{min-height:34px;height:34px;border:none!important;background:transparent!important;
 box-shadow:none!important;padding:0 8px!important}
[class*="st-key-subtab_go_"] button{max-width:190px}
[class*="st-key-subtab_go_"] button p{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[class*="st-key-subtab_x_"] button{min-width:26px;padding:0 4px!important;opacity:.7}
[class*="st-key-subtab_x_"] button:hover{opacity:1}
.st-key-apl_sub_drawer{position:fixed;left:var(--apl-left,0px);right:0;width:auto!important;max-width:none!important;box-sizing:border-box;bottom:43px;z-index:999;
 height:min(56vh,56dvh);overflow:auto;margin:0!important;padding:6px 16px 12px;
 background:linear-gradient(var(--crm-glass-solid),var(--crm-glass-solid)),var(--apl-bg);border-top:2px solid var(--crm-edge);box-shadow:var(--crm-shadow-lg);border-radius:14px 14px 0 0}
.st-key-apl_sub_head{position:sticky;top:-6px;z-index:2;background:linear-gradient(var(--crm-glass-solid),var(--crm-glass-solid)),var(--apl-bg);padding:4px 0;border-bottom:1px solid var(--crm-edge)}
.st-key-apl_sub_head p{margin:0}
/* chừa chỗ menu trái (cùng bề rộng CSS menu trái của app) */
.stApp:has([data-testid="stSidebar"][aria-expanded="true"]){--apl-left:248px}
@media (min-width:1200px){.stApp:has([data-testid="stSidebar"][aria-expanded="true"]){--apl-left:clamp(220px,15.3vw,420px)}}
.stMainBlockContainer,.block-container{padding-bottom:calc(var(--apl-pad,0px) + 64px)!important}
.st-key-crm_ask_fab{bottom:calc(72px + var(--apl-fab-up,0px))!important}
@media (max-width:768px){
 .stApp:has([data-testid="stSidebar"]){--apl-left:0px}
 [data-testid="manage-app-button"]{display:none!important}
 .st-key-apl_subtab_bar{padding:3px 6px calc(3px + env(safe-area-inset-bottom,0px))}
 [class*="st-key-apl_subtab_t"] button{min-height:42px;height:42px}
 [class*="st-key-subtab_go_"] button{max-width:145px}
 [class*="st-key-subtab_x_"] button{min-width:28px;min-height:28px}
 .st-key-apl_sub_drawer{height:min(62vh,62dvh);bottom:calc(51px + env(safe-area-inset-bottom,0px));padding:6px 8px 10px}
}
</style>"""


def render_bar(labels, key_of, bg="#0A1626"):
    """Thanh tab phụ dưới đáy. labels: tên hiển thị; key_of(page) -> số cố định cho key widget; bg: màu nền gốc của app (UI)."""
    s = init_state(); tabs = s[K_TABS]
    if not tabs: return
    act, exp = s[K_ACT], s[K_EXP]
    pad = "58dvh" if exp else "0px"
    st.html(CSS.replace("</style>", f":root{{--apl-bg:{bg};--apl-pad:{pad};--apl-fab-up:{'56dvh' if exp else '0px'}}}"
                        + "".join(f".st-key-apl_subtab_t{key_of(t)}{{background:var(--crm-glass2);border-color:var(--crm-edge)}}"
                                  f".st-key-subtab_go_{key_of(t)} button p{{font-weight:700}}" for t in tabs if t == act)
                        + "</style>"))
    with st.container(horizontal=True, key="apl_subtab_bar", gap="small"):
        for t in tabs:
            k = key_of(t); lab = labels.get(t, t)
            with st.container(horizontal=True, key=f"apl_subtab_t{k}", gap=None):
                st.button(("▾ " if t == act and exp else "▴ " if t == act else "") + lab, key=f"subtab_go_{k}",
                          on_click=bar_click, args=(t,))
                st.button("×", key=f"subtab_x_{k}", on_click=close_sub, args=(t,))


def drawer(sub, labels, key_of):
    """Khung phụ (container) cho tab phụ đang mở; None nếu đang thu gọn."""
    if not sub: return None
    box = st.container(key="apl_sub_drawer")
    with box:
        with st.container(horizontal=True, key="apl_sub_head", vertical_alignment="center", gap="small"):
            st.markdown(f"**{labels.get(sub, sub)}** · tab phụ", width="content")
            st.space("stretch")
            st.button("⤢ Trang chính", key=f"subtab_up_{key_of(sub)}", on_click=promote, args=(sub,), help="Đưa tab này lên làm trang chính; trang đang làm xuống thanh tab phụ")
            st.button("▾ Thu gọn", key="subtab_fold", on_click=collapse)
    return box


def setup(nav, nav_pages, labels, all_pages, bg):
    """Gọi 1 lần sau menu trái, trước nội dung trang. Trả về slot(page) cho `for _ in slot(page):`."""
    sub = sanitize(nav, nav_pages)
    key_of = lambda p: all_pages.index(p) if p in all_pages else 900 + list(nav_pages).index(p)
    render_bar(labels, key_of, bg)
    box = drawer(sub, labels, key_of)
    return lambda page: page_slot(page, nav, sub, box)
