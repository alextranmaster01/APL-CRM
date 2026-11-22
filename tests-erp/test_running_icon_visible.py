"""20/11 anh Alex: biểu tượng Running vàng phải hiện trên mọi tab khi lệnh đang chạy.
Streamlit toolbarMode=minimal chỉ vẽ thanh trên (chứa stStatusWidget) khi có mục menu -> set_page_config phải có menu_items."""
import pathlib, re, tomllib
R = pathlib.Path(__file__).resolve().parents[1]

def test_minimal_toolbar_has_menu_items():
    mode = tomllib.loads((R / ".streamlit/config.toml").read_text()).get("client", {}).get("toolbarMode", "auto")
    if mode != "minimal":
        return
    src = (R / "streamlit_app.py").read_text()
    m = re.search(r"st\.set_page_config\((.*?)\)\s", src, re.S)
    assert m and "menu_items" in m.group(1), "toolbarMode=minimal mà set_page_config thiếu menu_items -> mất biểu tượng Running"
