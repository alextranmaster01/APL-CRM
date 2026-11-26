def set_view(st, key, view):
    st.session_state[key] = view


def show_hub(st, key, cards):
    """Render action buttons using the CRM theme and Streamlit callbacks."""
    st.html("""
    <style>
    .st-key-crm_hub {max-width: 880px; margin-inline: auto;}
    .st-key-crm_hub button {
        min-height: 78px; border-radius: 16px; font-weight: 650;
        background: var(--crm-glass); border: 1px solid var(--crm-edge);
        backdrop-filter: blur(18px) saturate(160%);
    }
    .st-key-crm_hub button[kind="primary"] {
        background: linear-gradient(150deg, #306cec, #2056d6) !important;
        color: white !important; box-shadow: 0 12px 32px #2056d655;
    }
    .st-key-crm_hub code {color: #7ab4ff; background: #3876d22e; padding: 4px 8px;}
    </style>
    """)
    with st.container(key="crm_hub", gap="medium"):
        for start in range(0, len(cards), 2):
            row = cards[start:start + 2]
            for col, (view, label, primary) in zip(st.columns(len(row)), row):
                col.button(label, key=f"{key}_{view}", type="primary" if primary else "secondary",
                           width="stretch", on_click=set_view, args=(st, key, view))


def route_focus(st, key, focus, target):
    """Open a routed workspace once for each incoming workflow focus."""
    marker = f"_{key}_focus"
    if target and st.session_state.get(marker) is not focus:
        st.session_state[key] = target
    if target:
        st.session_state[marker] = focus
    else:
        st.session_state.pop(marker, None)


# Data-tab-only UI helpers. Other hubs keep their original implementation.
def data_surface(st, key):
    st.html("""<style>
    [class*="st-key-ondemand_surface_"] {background:var(--crm-glass-solid)!important; padding:8px!important;}
    [class*="st-key-ondemand_surface_"] button {min-height:40px!important;max-width:100%;}
    [class*="st-key-ondemand_surface_"] button p {white-space:normal!important;overflow-wrap:anywhere!important;}
    @media(max-width:640px){
      [class*="st-key-ondemand_surface_"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(2)) {flex-wrap:wrap!important;}
      [class*="st-key-ondemand_surface_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex:1 1 45%!important;width:45%!important;min-width:0!important;}
      [class*="st-key-ondemand_surface_"] button {min-height:44px!important;}
    }
    </style>""")
    return st.container(border=True, key="ondemand_surface_"+key, gap="small")


def data_hub(st, key, title, cards, search=None, count=None, shortcuts=()):
    with data_surface(st, key):
        head, menu = st.columns([4, 1], vertical_alignment="center", gap="small")
        head.markdown("### "+title)
        if count is not None: head.caption(count)
        with menu.popover("⋯ Thao tác khác", width="stretch"):
            st.caption("Chọn chức năng để mở dữ liệu theo yêu cầu.")
            for view, label, _ in cards:
                st.button(label, key=f"ondemand_menu_{key}_{view}", on_click=set_view,
                          args=(st,key,view), width="stretch")
        for start in range(0,len(cards),2):
            for col,(view,label,primary) in zip(st.columns(2,gap="small"),cards[start:start+2]):
                col.button(label,key=f"{key}_{view}",type="primary" if primary else "secondary",
                           width="stretch",on_click=set_view,args=(st,key,view))
    with data_surface(st,key+"_quick"):
        if search is not None:
            options, callback = search
            with st.form("ondemand_search_"+key,border=False):
                target = st.selectbox("Tìm trong",list(options),key="ondemand_target_"+key) if len(options)>1 else next(iter(options))
                query = st.text_input("Tìm nhanh",key="ondemand_query_"+key,placeholder="Nhập từ khóa…")
                submitted = st.form_submit_button("Tìm nhanh",type="primary",width="stretch")
            if submitted and query.strip():
                if callback(options[target],query.strip()) is not False:
                    st.rerun()
        for start in range(0,len(shortcuts),2):
            for col,(view,label) in zip(st.columns(2,gap="small"),shortcuts[start:start+2]):
                col.button(label,key=f"ondemand_shortcut_{key}_{view}",width="stretch",on_click=set_view,args=(st,key,view))


def data_detail_head(st, key, title, back_key):
    with data_surface(st,key+"_detail"):
        left,right=st.columns([4,1.5],gap="small",vertical_alignment="center")
        left.markdown("### "+title)
        right.button("✕ Thu gọn",key=back_key,on_click=set_view,args=(st,key,"hub"),width="stretch")
