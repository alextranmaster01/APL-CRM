"""29/11 anh Alex: "Vỏ Streamlit – ruột Web Grid". Tab Báo giá / Quản lý PO nhúng lưới Web Grid (FastAPI cổng 8000, ?embed=1).

URL lưới tính theo host trình duyệt đang mở app (Host / X-Forwarded-* của request):
  - http://<máy chủ hoặc IP LAN>:8501  -> http://<cùng host>:8000/grid/
  - https://<máy>.ts.net (Tailscale)    -> https://<cùng host>:8443/grid/  (tailscale serve --https=8443 -> 127.0.0.1:8000)
Ghi đè: biến môi trường APL_WEB_GRID_URL hoặc secrets `web_grid_url` (vd http://192.168.1.10:8000/grid/).
Nút "Bản cũ" giữ nguyên tab Streamlit gốc (Lưu báo giá / Lưu chi phí PO… vẫn làm ở đây cho tới khi Web Grid có chức năng lưu).
"""
import os

WEB_GRID_HTTP_PORT = int(os.environ.get("APL_WEB_GRID_PORT", 8000))
WEB_GRID_HTTPS_PORT = int(os.environ.get("APL_WEB_GRID_HTTPS_PORT", 8443))
MODES = ["⚡ Web Grid", "Bản cũ (lưu dữ liệu)"]


def web_grid_base(st):
    try:
        fixed = os.environ.get("APL_WEB_GRID_URL") or st.secrets.get("web_grid_url", "")
    except Exception:
        fixed = os.environ.get("APL_WEB_GRID_URL", "")
    if fixed: return fixed.rstrip("/") + "/"
    h = {}
    try: h = {k.lower(): v for k, v in (st.context.headers or {}).items()}
    except Exception: pass
    host = (h.get("x-forwarded-host") or h.get("host") or "localhost").split(",")[0].strip()
    hostname = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
    proto = (h.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    https = proto == "https" or hostname.endswith(".ts.net")
    if https: return f"https://{hostname}:{WEB_GRID_HTTPS_PORT}/grid/"
    return f"http://{hostname}:{WEB_GRID_HTTP_PORT}/grid/"


_BRIDGE = None


def _bridge():
    """Component vô hình nhận lệnh 'Bản cũ' từ lưới qua postMessage -> Streamlit chạy lại tại chỗ (không tải lại trang)."""
    global _BRIDGE
    if _BRIDGE is None:
        import streamlit.components.v1 as components
        _BRIDGE = components.declare_component("apl_wg_bridge", path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "erp_web_grid_bridge"))
    return _BRIDGE


def web_grid_enabled(st):
    """Chỉ bật Web Grid ở bản ERP Offline (có FastAPI backend_api cạnh thư mục frontend), hoặc khi cấu hình rõ.
    Trên Streamlit Cloud (Main) không có backend -> tắt, giữ nguyên tab Streamlit gốc.
    APL_WEB_GRID=0/1 ép tắt/bật; APL_WEB_GRID_URL hoặc secrets `web_grid_url` cũng bật."""
    flag = os.environ.get("APL_WEB_GRID", "").strip().lower()
    if flag in ("0", "false", "off", "no"): return False
    if flag in ("1", "true", "on", "yes"): return True
    try:
        if os.environ.get("APL_WEB_GRID_URL") or st.secrets.get("web_grid_url", ""): return True
    except Exception:
        if os.environ.get("APL_WEB_GRID_URL"): return True
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.isfile(os.path.join(os.path.dirname(here), "backend_api", "main.py"))


def render(st, tab, key):
    """Hiện lưới Web Grid cho tab ('quote' | 'po'). Trả True nếu đang dùng Web Grid (không vẽ tab cũ).
    29/11 Gate 1: nút '↩ Bản cũ' nằm trong menu ⋯ của lưới (gửi postMessage); ở Bản cũ có nút '⚡ Quay lại Web Grid'."""
    if not web_grid_enabled(st):
        return False
    import streamlit.components.v1 as components
    mk = f"wg_mode_{key}"
    if st.session_state.get(mk) == MODES[1]:
        if st.button("⚡ Quay lại Web Grid", key=f"wg_back_{key}", help="Lưới Web Grid tự khôi phục bảng đang làm dở (nháp trình duyệt)"):
            if tab == "master":
                st.session_state.pop("wg_master_add_view", None)
            st.session_state[mk] = MODES[0]; st.rerun()
        return False
    try:
        ev = _bridge()(key=f"wg_bridge_{key}", default=None)
        seen = st.session_state.get(f"wg_bridge_seen_{key}")
        if isinstance(ev, dict) and ev.get("cmd") == "old" and ev.get("t") != seen:
            st.session_state[f"wg_bridge_seen_{key}"] = ev.get("t")
            if ev.get("tab") == tab:
                destination = ev.get("destination")
                if tab == "inventory":
                    if destination == "movement":
                        st.session_state["_inv_workflow"] = "Nhập/Xuất"
                        st.session_state["ondemand_stock_open"] = True
                    elif destination == "import":
                        st.session_state["_panel_inv"] = "import"
                elif tab == "master" and destination in ("skus", "customers", "suppliers"):
                    st.session_state["master_view_mode"] = destination
                    st.session_state["wg_master_add_view"] = destination
            if ev.get("tab") == tab:
                if tab == "tracking" and destination in ("active", "countdown", "customs"):
                    st.session_state["tracking_view_mode"] = destination
                elif tab == "repair" and destination in ("create", "list"):
                    st.session_state["repair_view_mode"] = destination
                st.session_state[mk] = MODES[1]; st.rerun()
    except Exception:
        pass
    from urllib.parse import quote as _q
    phase_one = tab in ("inventory", "master")
    authenticated_grid = phase_one or tab in ('tracking', 'repair')
    base = web_grid_base(st)
    if authenticated_grid:
        session = st.query_params.get("s")
        if not session:
            return False
        folder = 'phase-one' if phase_one else 'phase-two'
        url = base + f"{folder}/?embed=1&tab={tab}#session={_q(str(session), safe='')}"
    else:
        user = ((st.session_state.get("auth_user") or {}).get("username") or "")
        url = base + f"?embed=1&tab={tab}" + (f"&user={_q(str(user))}" if user else "")
        # 01/12: thêm số phiên bản = giờ sửa index.html -> sửa giao diện Web Grid là iframe nạp trang mới ngay (không dính cache trình duyệt)
        try:
            _ix = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web_grid", "index.html")
            url += f"&v={int(os.path.getmtime(_ix))}"
        except Exception:
            pass
    # Khung lưới cao theo màn hình; khối chứa iframe cũng phải cao theo (không thì chữ phía dưới đè lên lưới)
    # 29/11: khép kín mép – bỏ padding thừa của vùng nội dung CHỈ khi đang ở tab có lưới (CSS chỉ được chèn trong lượt vẽ tab này)
    # 29/11 (ảnh anh Alex, 3 mũi tên đỏ): khép kín TRÊN / TRÁI / PHẢI. Bộ chọn phải mạnh hơn luật chung của erp_v4_style
    # (`html body .stApp .block-container{padding:0 1.1vw …}`) nên dùng cùng tiền tố + :has(lưới) -> chỉ áp ở tab có lưới.
    # Phần tử cao 0 (bộ thu postMessage, khối <style>) bị ẩn để không tạo khe; <style> trong khối ẩn vẫn có hiệu lực.
    st.html("""<style>
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s){padding:0 0 0 0!important;max-width:100%%!important}
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s) [data-testid=stVerticalBlock]:has(> .st-key-wg_wrap_%(k)s){gap:4px!important}
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s) .st-key-crm_header{margin:0!important;border-radius:0 0 10px 10px!important}
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s) [data-testid=stElementContainer]:has(> iframe[height="0"]),
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s) [data-testid=stElementContainer]:has(iframe[title*=apl_wg_bridge]),
      html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s) [data-testid=stElementContainer]:has(> [data-testid=stHtml] > style:only-child){display:none!important}
      .st-key-wg_wrap_%(k)s{gap:0!important;margin:0!important}
      .st-key-wg_wrap_%(k)s iframe{width:100%%;height:calc(100vh - 112px)!important;min-height:560px;border:0!important;border-radius:0!important;background:transparent;display:block}
      .st-key-wg_wrap_%(k)s [data-testid=stElementContainer],.st-key-wg_wrap_%(k)s [data-testid=stIFrame]{height:auto!important;min-height:calc(100vh - 112px);margin:0!important}
    </style>""" % {"k": key})
    with st.container(key=f"wg_wrap_{key}"):
        if authenticated_grid:
            st.html("""<style>
                .stApp .st-key-wg_wrap_%(k)s iframe{height:calc(100dvh - 112px)!important;min-height:0!important}
                html body .stApp.stApp .block-container:has(.st-key-wg_wrap_%(k)s)
                [data-testid=stVerticalBlock]:has([data-testid=stLayoutWrapper] > .st-key-wg_wrap_%(k)s)
                > :is([data-testid=stElementContainer], [data-testid=stLayoutWrapper]:has(> .st-key-crm_header)){
                    margin-block:0!important
                }
                .stApp .block-container:has(.st-key-wg_wrap_%(k)s) .st-key-wg_bridge_%(k)s{
                    position:absolute!important;width:0!important;height:0!important;min-height:0!important;
                    overflow:hidden!important;pointer-events:none
                }
                html body .stApp .st-key-wg_wrap_%(k)s [data-testid=stElementContainer]:has(> iframe){
                    height:calc(100dvh - 112px)!important;min-height:0!important
                }                .st-key-wg_wrap_%(k)s [data-testid=stElementContainer],
                .st-key-wg_wrap_%(k)s [data-testid=stIFrame]{min-height:0!important}
                html body .stApp.stApp:has(.st-key-wg_wrap_%(k)s) [data-testid=stToolbar],
                html body .stApp.stApp .block-container:has(.st-key-wg_wrap_%(k)s)
                :is(.st-key-gs_results_slot:not(:has([data-testid=stElementContainer])),
                     [data-testid=stLayoutWrapper]:has(> .st-key-gs_results_slot:not(:has([data-testid=stElementContainer]))),
                     [data-testid=stElementContainer]:has(> [data-testid=stEmpty])){display:none!important}
                html body .stApp.stApp .block-container:has(.st-key-wg_wrap_%(k)s)
                [data-testid=stVerticalBlock]:has(.st-key-wg_wrap_%(k)s):not(.st-key-crm_header *){gap:0!important}
                html body .stApp .block-container:has(.st-key-wg_wrap_%(k)s)
                [data-testid=stVerticalBlock]:has(> .st-key-wg_wrap_%(k)s){gap:0!important}
            </style>""" % {"k": key})
        components.iframe(url, height=760, scrolling=False)
    return True
