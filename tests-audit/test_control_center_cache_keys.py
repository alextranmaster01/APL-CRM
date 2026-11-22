from streamlit_tab_control_center import cache_errors


def test_tuple_cache_keys_do_not_break_control_center():
    cache = {"_err_crm_tracking": True, ("crm_po_follow", ("id",), ()): [], "crm_shipments": []}
    assert cache_errors(cache) == ("crm_tracking",)
