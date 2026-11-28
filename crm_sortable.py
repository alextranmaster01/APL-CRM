"""28/11 anh Alex: kéo thả đổi thứ tự dòng item (chuột + cảm ứng). Component nhỏ, không thêm thư viện ngoài."""
import hashlib
import json
from pathlib import Path

from streamlit.components.v1 import declare_component

_sortable = declare_component("crm_sortable", path=str(Path(__file__).with_name("crm_sortable")))


def sortable(st, items, key, heads=None):
    """items: [(id, nhãn hoặc [ô, ô…])], heads: tên cột. theo thứ tự hiện tại. Trả list id theo thứ tự mới ngay sau 1 lần thả, ngược lại None."""
    sig = hashlib.sha1(json.dumps(items, ensure_ascii=False, default=str).encode()).hexdigest()[:16]
    value = _sortable(items=[[i, t if isinstance(t, (list, tuple)) else [str(t)]] for i, t in items], heads=list(heads or []), sig=sig, key=key, default=None)
    if not isinstance(value, dict) or value.get("sig") != sig or st.session_state.get(f"_{key}_t") == value.get("t"):
        return None   # lần thả cũ / bảng đã đổi -> bỏ qua
    st.session_state[f"_{key}_t"] = value.get("t")
    ids = {i for i, _ in items}
    order = value.get("order") or []
    return order if sorted(order) == sorted(ids) else None
