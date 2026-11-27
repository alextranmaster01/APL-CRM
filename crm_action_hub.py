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


# Detail screens already show "← Quay lại danh sách" (pick_view / _picked / project create).
_DETAIL_BACK = '[class*="st-key-pickv_"],[class*="__esc"],.st-key-prj_create_back'


def hub_back(st, key, on_click, args=(), where=None):
    """Back-to-hub button, hidden while a detail back button is on screen (one back button only)."""
    st.html(f"<style>body:has({_DETAIL_BACK}) .st-key-{key}{{display:none!important}}</style>")
    return (where or st).button("← Quay lại", key=key, on_click=on_click, args=args)
