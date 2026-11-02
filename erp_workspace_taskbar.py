"""Staging-only workspace taskbar. UI state only; no database writes."""
import hashlib
import streamlit as st

def _id(page, customer="", po=""):
    raw = "\x1f".join((str(page), str(customer), str(po)))
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

def open_workspace(page, customer="", po=""):
    """Register a workspace; PO identity includes customer to prevent collisions."""
    if page not in st.session_state.get("_workspace_allowed_pages", []):
        return False
    wid = _id(page, customer, po)
    items = st.session_state.setdefault("_workspace_items", {})
    items.setdefault(wid, {"page": page, "customer": customer, "po": po})
    st.session_state["_workspace_active"] = wid
    return True

def render_taskbar(allowed_pages, current_page):
    st.session_state["_workspace_allowed_pages"] = list(allowed_pages)
    items = st.session_state.setdefault("_workspace_items", {})
    # The app may navigate through the sidebar, header or workflow actions.
    # Track the page without overriding a previously focused PO workspace.
    active = st.session_state.get("_workspace_active")
    if not active or items.get(active, {}).get("page") != current_page:
        open_workspace(current_page)
    items = st.session_state["_workspace_items"]
    st.markdown("""<style>
    .st-key-apl_workspace_taskbar {
        position:fixed;bottom:0;left:0;right:0;z-index:999;
        padding:7px 16px;background:rgba(15,23,42,.93);
        border-top:1px solid rgba(148,163,184,.35);
        backdrop-filter:blur(18px);max-height:90px;overflow-x:auto;
    }
    .st-key-apl_workspace_taskbar [data-testid="stHorizontalBlock"] {flex-wrap:nowrap;min-width:max-content}
    .st-key-apl_workspace_taskbar button {white-space:nowrap}
    .stMainBlockContainer {padding-bottom:110px!important}
    </style>""", unsafe_allow_html=True)
    with st.container(key="apl_workspace_taskbar"):
        cols = st.columns(min(len(items)+1, 7))
        for idx, (wid, item) in enumerate(list(items.items())[:6]):
            with cols[idx]:
                title = item["page"]
                if item.get("po"):
                    title += " · " + str(item["po"])[:18]
                if st.button(title, key="workspace_switch_"+wid,
                             type="primary" if wid == st.session_state.get("_workspace_active") else "secondary"):
                    st.session_state["_workspace_active"] = wid
                    st.session_state["main_nav"] = item["page"]
                    st.rerun()
        with cols[-1]:
            with st.popover("⋯"):
                for wid, item in list(items.items()):
                    a,b = st.columns([5,1])
                    with a:
                        if st.button(item["page"] + (" · "+str(item["po"]) if item.get("po") else ""),key="workspace_menu_"+wid):
                            st.session_state["_workspace_active"] = wid
                            st.session_state["main_nav"] = item["page"]
                            st.rerun()
                    with b:
                        if st.button("×",key="workspace_close_"+wid,help="Đóng mục khỏi taskbar, không xóa dữ liệu"):
                            if st.session_state.get("_workspace_dirty",{}).get(wid):
                                st.warning("Workspace có dữ liệu chưa lưu. Hãy lưu trước khi đóng.")
                            else:
                                items.pop(wid,None)
                                if st.session_state.get("_workspace_active")==wid:
                                    st.session_state["_workspace_active"]=None
                                st.rerun()
                st.caption("Chỉ quản lý cửa sổ; không tự lưu hoặc thay đổi dữ liệu PO.")
