"""27/11 Dải tab viên thuốc kiểu Brave/Chrome ở đáy màn hình (anh Alex, bản 2).
CHỈ trạng thái giao diện trong st.session_state; không ghi DB, không đổi logic tính toán.
- Trang đang xem = main_nav (giữ nguyên). active_tab là bản sao để đọc.
- open_tabs: các trang đã mở (≤5). Mỗi lần chạy CHỈ vẽ 1 trang (main_nav) – trang khác không chạy, không đọc DB.
- Dữ liệu nháp lưu ở session_state của từng trang (quote_df, crm_grid_drafts…) giữ nguyên khi đổi tab như khi đổi trang ở menu trái."""
import streamlit as st

MAX_TABS = 5
K_TABS, K_ACT = "open_tabs", "active_tab"


def _tabs():
    s = st.session_state
    if not isinstance(s.get(K_TABS), list): s[K_TABS] = []
    return s[K_TABS]


def nav_click(page):
    """Callback menu trái: mở/chuyển sang trang (thành tab active) + thu menu trái trên điện thoại."""
    st.session_state["main_nav"] = page
    st.session_state["_tabs_fold_sidebar"] = True


def go(page): st.session_state["main_nav"] = page


def close(page):
    """× : đóng tab; đang xem tab đó thì lùi về tab liền kề trước (hết tab -> trang mặc định)."""
    tabs = _tabs()
    if page not in tabs: return
    i = tabs.index(page); tabs.remove(page)
    if st.session_state.get("main_nav") == page:
        st.session_state["main_nav"] = tabs[max(i - 1, 0)] if tabs else st.session_state.get("_tabs_home")


def sanitize(nav, nav_pages, home=None):
    """Mỗi lần chạy: trang đang xem luôn có trong open_tabs (thêm cuối), bỏ trùng / không có quyền, tối đa 5."""
    s = st.session_state
    if K_TABS not in s:   # F5 / phiên mới: lấy lại dải tab từ URL (?tabs=)
        s[K_TABS] = [t for t in (st.query_params.get("tabs") or "").split("~") if t]
    tabs = [t for i, t in enumerate(_tabs()) if t in nav_pages and t not in s[K_TABS][:i]]
    if nav not in tabs: tabs.append(nav)
    while len(tabs) > MAX_TABS: tabs.remove(next(t for t in tabs if t != nav))   # bỏ tab cũ nhất
    s[K_TABS], s[K_ACT], s["_tabs_home"] = tabs, nav, home or nav
    want = "~".join(tabs)
    if (st.query_params.get("tabs") or "") != want: st.query_params["tabs"] = want
    return tabs


def page_slot(page, nav):
    """`for _ in page_slot(trang, nav):` = `if trang == nav:` (giữ thân khối nguyên thụt lề)."""
    if page == nav: yield


CSS = """<style>
.st-key-apl_tab_strip{position:fixed;left:var(--apl-left,0px);right:0;bottom:0;z-index:1000;margin:0!important;width:auto!important;max-width:none!important;
 box-sizing:border-box;padding:8px 12px calc(8px + env(safe-area-inset-bottom,0px));gap:8px!important;flex-wrap:nowrap!important;
 background:linear-gradient(var(--crm-glass-solid),var(--crm-glass-solid)),var(--apl-bg);border-top:1px solid var(--crm-edge);
 box-shadow:0 -6px 18px rgba(0,0,0,.28);overflow-x:auto;overflow-y:visible;white-space:nowrap;-webkit-overflow-scrolling:touch;scrollbar-width:none}
.st-key-apl_tab_strip::-webkit-scrollbar{display:none}
.st-key-apl_tab_strip>div{flex:0 0 auto!important;width:auto!important}
[class*="st-key-apl_pill_"]{position:relative;flex:0 0 auto!important;width:auto!important;padding-top:4px}
[class*="st-key-tabgo_"] button{border-radius:999px!important;min-height:36px;height:auto;padding:6px 14px!important;max-width:200px;
 background:var(--crm-glass2)!important;border:1px solid var(--crm-edge)!important;opacity:.78;box-shadow:none!important}
[class*="st-key-tabgo_"] button p{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px!important}
[class*="st-key-tabgo_"] button:hover{opacity:1}
[class*="st-key-tabx_"]{position:absolute!important;top:-3px;right:-6px;z-index:2;width:auto!important}
[class*="st-key-tabx_"] button{min-width:22px;width:22px;min-height:22px;height:22px;padding:0!important;border-radius:50%!important;
 font-size:14px;font-weight:700;line-height:1;background:var(--apl-bg)!important;border:1px solid var(--apl-acc)!important}
/* trải đúng bề ngang vùng nội dung: neo theo stMain (Chrome/Edge/Brave/Safari 26); trình duyệt cũ dùng --apl-left */
[data-testid="stMain"]{anchor-name:--apl-main}
/* nút Manage app của Streamlit Cloud nằm ngoài app, đè góc phải đáy -> viên thuốc không chạy xuống dưới nó */
@media (min-width:769px){.st-key-apl_tab_strip{padding-right:176px!important}}
@supports (anchor-name:--a){.st-key-apl_tab_strip{position-anchor:--apl-main;left:anchor(--apl-main left)!important;right:anchor(--apl-main right)!important}}
/* chừa chỗ menu trái máy tính (cùng bề rộng CSS menu trái của app) */
.stApp:has([data-testid="stSidebar"][aria-expanded="true"]){--apl-left:248px}
@media (min-width:1200px){.stApp:has([data-testid="stSidebar"][aria-expanded="true"]){--apl-left:clamp(220px,15.3vw,420px)}}
/* chừa đáy = chiều cao dải tab; mạnh hơn luật padding:0 1.1vw 10px của erp_v4_style (nút cuối trang không bị che) */
html body .stApp.stApp .block-container,html body .stApp.stApp .stMainBlockContainer{padding-bottom:calc(76px + env(safe-area-inset-bottom,0px))!important}
.st-key-crm_ask_fab{bottom:calc(72px + env(safe-area-inset-bottom,0px))!important}
[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"]{z-index:1001!important;visibility:visible!important;opacity:1!important}
/* ẩn nút Manage app / Deploy / footer của Streamlit Cloud (dải tab chiếm trọn đáy) */
[data-testid="manage-app-button"],.stAppDeployButton,footer{display:none!important}
@media (max-width:768px){
 /* điện thoại: menu trái trượt đè lên nội dung (không đẩy lệch), nội dung + dải tab tràn 100% ngang */
 section[data-testid="stSidebar"]{position:fixed!important;top:0;left:0;bottom:0;z-index:999999!important;height:100dvh!important}
 [data-testid="stMain"]{margin-left:0!important;width:100%!important}
 html body .stApp .block-container,html body .stApp .stMainBlockContainer{padding-left:0!important;padding-right:0!important;max-width:100%!important;width:100%!important}
 html body .stApp .st-key-apl_tab_strip{left:0!important;right:0!important;width:100vw!important;z-index:999998!important;
  padding:6px 8px calc(6px + env(safe-area-inset-bottom,0px))}
 [class*="st-key-tabgo_"] button{max-width:150px;min-height:42px;padding:6px 14px!important}
 [class*="st-key-tabx_"]{top:-6px;right:-6px}
 [class*="st-key-tabx_"] button{min-width:30px;width:30px;min-height:30px;height:30px;font-size:17px}
}
</style>"""

# Điện thoại: chọn mục ở menu trái xong thì tự thu menu (Streamlit không có lệnh Python cho việc này). Chỉ chạy 1 lần sau khi bấm.
_FOLD_JS = """<script>(()=>{const w=window.parent;if(w.innerWidth>768)return;
const b=w.document.querySelector('[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] button');if(b)b.click();})()</script>"""


def render_strip(tabs, nav, labels, key_of, bg, accent):
    st.html(CSS.replace("</style>", f":root{{--apl-bg:{bg};--apl-acc:{accent}}}"
                        f".st-key-tabgo_{key_of(nav)} button{{opacity:1;border:1.5px solid {accent}!important;"
                        f"box-shadow:0 0 0 1px {accent}55,0 0 14px {accent}55!important;font-weight:700}}</style>"))
    with st.container(horizontal=True, key="apl_tab_strip", gap="small"):
        for t in tabs:
            k = key_of(t)
            with st.container(key=f"apl_pill_{k}"):
                st.button(labels.get(t, t), key=f"tabgo_{k}", on_click=go, args=(t,))
                if t == nav and len(tabs) > 1: st.button("×", key=f"tabx_{k}", on_click=close, args=(t,), help="Đóng tab")
    if st.session_state.pop("_tabs_fold_sidebar", False):
        import streamlit.components.v1 as components
        n = st.session_state["_tabs_fold_n"] = st.session_state.get("_tabs_fold_n", 0) + 1
        components.html(_FOLD_JS + f"<!--{n}-->", height=0)   # số lần bấm -> mỗi lần là script mới (Streamlit không chạy lại script giống hệt)


def setup(nav, nav_pages, labels, all_pages, bg, accent, home=None):
    """Gọi 1 lần sau menu trái, trước nội dung trang. Trả về slot(page) cho `for _ in slot(page):`."""
    tabs = sanitize(nav, nav_pages, home)
    key_of = lambda p: all_pages.index(p) if p in all_pages else 900 + list(nav_pages).index(p)
    render_strip(tabs, nav, labels, key_of, bg, accent)
    return lambda page: page_slot(page, nav)
