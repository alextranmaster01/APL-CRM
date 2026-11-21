"""Bound Streamlit widget reruns to an independent CRM section.

Explicit navigation, permissions and app refresh still use a full rerun.

Whole-page fragments remain experimental. Independent sections opt in
individually, and CRM_TAB_FRAGMENT=0 disables all fragment reruns.
"""
import os
from contextvars import ContextVar
from functools import partial, wraps
from inspect import signature
from time import monotonic


_fragment_rerun = ContextVar("crm_fragment_rerun", default=None)


def crm_tab_fragment(render=None, *, enabled_by_default=False):
    if render is None:
        return partial(crm_tab_fragment, enabled_by_default=enabled_by_default)
    sig = signature(render)

    @wraps(render)
    def wrapped(*args, **kwargs):
        setting = os.environ.get("CRM_TAB_FRAGMENT")
        enabled = setting == "1" or (enabled_by_default and setting != "0")
        if _fragment_rerun.get() is not None or not enabled:
            return render(*args, **kwargs)
        bound = sig.bind_partial(*args, **kwargs).arguments
        namespace = bound.get("app_globals", {})
        fetch = bound.get("fetch_all_rows") or namespace.get("fetch_all_rows")
        app = namespace or getattr(fetch, "__globals__", None) or render.__globals__
        st = bound.get("st") or app.get("st")
        if st is None or not hasattr(st, "fragment"):
            return render(*args, **kwargs)
        cache = bound.get("_RUN_CACHE")
        if cache is None:
            cache = app.get("_RUN_CACHE")

        first_run = True

        @wraps(render)
        def run_page():
            nonlocal first_run
            fragment_rerun = not first_run
            first_run = False
            # A callback can request navigation before the fragment body runs.
            if st.session_state.get("_pending_nav"):
                st.rerun()
            if fragment_rerun:
                _prepare_fragment_rerun(st, app, cache)
            token = _fragment_rerun.set(fragment_rerun)
            try:
                result = render(*args, **kwargs)
            finally:
                _fragment_rerun.reset(token)
            if st.session_state.get("_pending_nav"):
                st.rerun()
            sync_url = app.get("url_keep_sync")
            if fragment_rerun and sync_url and app.get("_nav"):
                sync_url(app["_nav"])
            return result

        host = bound.get("_iss_tab")
        if host is not None:
            with host:
                return st.fragment(run_page)()
        return st.fragment(run_page)()

    return wrapped


def _prepare_fragment_rerun(st, app, cache):
    # Never bypass the entry point's 60s role/account revalidation.
    if app.get("CURRENT_USER") and (
        "auth_user" not in st.session_state
        or monotonic() - st.session_state.get("_auth_checked_at", 0) >= 60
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


def is_fragment_rerun():
    return _fragment_rerun.get() is True


def rerun_local(st):
    """Refresh the active fragment, falling back for initial/full runs."""
    if is_fragment_rerun() and not st.session_state.get("_pending_nav"):
        st.rerun(scope="fragment")
    st.rerun()
