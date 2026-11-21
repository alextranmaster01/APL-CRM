"""Bound Streamlit widget reruns to one active CRM page.

Explicit navigation, permissions and app refresh still use a full rerun.

21/11/2026 (anh Alex: "ấn không nhận số"): TẮT mặc định. Chạy trong st.fragment làm mất lựa chọn của ô
(vd chọn VAT % lần đầu sau khi dán hàng vào bảng -> ô tự về 0, phải chọn lại). Main chạy lại cả trang
và không lỗi -> staging theo main. Chỉ bật lại để thử nghiệm: biến môi trường CRM_TAB_FRAGMENT=1.
"""
import os
from functools import wraps
from inspect import signature
from time import monotonic


def crm_tab_fragment(render):
    if os.environ.get("CRM_TAB_FRAGMENT") != "1":
        return render
    sig = signature(render)

    @wraps(render)
    def wrapped(*args, **kwargs):
        bound = sig.bind_partial(*args, **kwargs).arguments
        namespace = bound.get("app_globals", {})
        st = bound.get("st") or namespace.get("st")
        if st is None or not hasattr(st, "fragment"):
            return render(*args, **kwargs)
        fetch = bound.get("fetch_all_rows") or namespace.get("fetch_all_rows")
        app = namespace or getattr(fetch, "__globals__", {})
        cache = bound.get("_RUN_CACHE")
        if cache is None:
            cache = getattr(fetch, "__globals__", {}).get("_RUN_CACHE")
        if cache is None:
            cache = namespace.get("_RUN_CACHE")

        def run_page():
            # A callback can request navigation before the fragment body runs.
            if st.session_state.get("_pending_nav"):
                st.rerun()
            # Never bypass the entry point's 60s role/account revalidation.
            if "auth_user" in st.session_state and (
                monotonic() - st.session_state.get("_auth_checked_at", 0) >= 60
            ):
                st.rerun()
            # A recovery/reset from another session invalidates every editor.
            generation = app.get("recovery_generation_now")
            if generation and "_recovery_generation" in st.session_state:
                try:
                    current = generation()
                except Exception:
                    st.rerun()
                else:
                    if current != st.session_state["_recovery_generation"]:
                        st.rerun()
            # A fragment is a separate run: do not reuse the previous run's
            # table snapshots. Shared versioned caches remain available.
            if isinstance(cache, dict):
                cache.clear()
            result = render(*args, **kwargs)
            if st.session_state.get("_pending_nav"):
                st.rerun()
            return result

        host = bound.get("_iss_tab")
        if host is not None:
            with host:
                return st.fragment(run_page)()
        return st.fragment(run_page)()

    return wrapped


def rerun_local(st):
    """Refresh the page fragment, falling back for initial/full runs."""
    from streamlit.errors import StreamlitAPIException
    if st.session_state.get("_pending_nav") or os.environ.get("CRM_TAB_FRAGMENT") != "1":
        st.rerun()
    try:
        st.rerun(scope="fragment")
    except StreamlitAPIException:
        st.rerun()
