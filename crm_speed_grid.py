"""SPEED-UI: lưới nhập kiểu Excel (Focus) thay cho st.data_editor ở bảng báo giá.

CHỈ là lớp hiển thị. Lưới gửi lên đúng định dạng thay đổi của st.data_editor
({edited_rows: {vị trí: {cột: giá trị}}, added_rows: [...], deleted_rows: []}, cộng dồn so với bảng gốc của lượt vẽ),
rồi app chạy lại NGUYÊN hàm cũ (commit_grid_delta -> apply_grid_edits -> quote_sync_editor ...). Không tính gì ở đây.
"""

import math
import re
from pathlib import Path

from streamlit.components.v1 import declare_component

from erp_origin import COL as ORIGIN_COL

_component = declare_component("crm_speed_grid", path=str(Path(__file__).with_name("crm_speed_grid_ui")))

_TYPES = {"text": "text", "number": "number", "checkbox": "check", "selectbox": "select", "image": "image", "link": "text"}
_NUMERIC_TEXT = re.compile(r"^\s*[-(]?\s*[\d.,\s]+\)?\s*$")


def cell(value):
    """Giá trị gửi xuống trình duyệt (JSON). Số giữ nguyên độ chính xác (json của Python ghi đủ chữ số)."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if hasattr(value, "item") and not isinstance(value, (list, dict)):
        try:
            value = value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    try:
        import pandas as pd
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return str(value)


def grid_columns(data, cfg, order):
    """column_config của Streamlit (đã qua _wrap_rows: độ rộng, ghim, ẩn cột chi phí) -> cột của lưới."""
    cols = []
    for key in order or list(data.columns):
        conf = cfg.get(key, {}) if key in cfg else {}
        if conf is None or key not in data.columns or key == "__row_id":
            continue
        tc = conf.get("type_config") or {}
        kind = _TYPES.get(tc.get("type"), "text")
        editable = not conf.get("disabled") and kind != "image"
        col = {"key": key, "label": str(conf.get("label") or key), "type": kind, "editable": bool(editable),
               "width": int(conf.get("width") or 120) if isinstance(conf.get("width"), (int, float)) else 120,
               "pinned": bool(conf.get("pinned")), "help": str(conf.get("help") or "")}
        if key == ORIGIN_COL:   # dán khối từ Excel ngoài (không có cột nhãn này) thì nhảy qua
            col["aux"] = True
        if kind == "image":   # FOCUS: ô ảnh đủ rộng để xem đúng ảnh / thấy nút "＋ Ảnh"
            col["width"] = max(col["width"], 92)
        if kind == "select":
            col["options"] = [o for o in (tc.get("options") or []) if o is not None]
            col["blank"] = " " if " " in col["options"] else ""
        elif kind == "number":
            step = tc.get("step")
            col["digits"] = 2 if (tc.get("format") == "dollar" or (isinstance(step, float) and 0 < step < 1)) else 4
        elif kind == "text":
            vals = [v for v in data[key].tolist() if isinstance(v, str) and v.strip()]
            col["numeric"] = key not in ("Item code", "Item name", "Specs") and bool(vals) and all(_NUMERIC_TEXT.match(v) or v.lstrip().startswith("=") for v in vals[:400])
            col["digits"] = 4
            col["calc"] = not editable
        cols.append(col)
    return cols


def grid_rows(data, keys):
    keys = [k for k in dict.fromkeys([*keys, "__row_id"]) if k in data.columns]
    lists = [data[k].tolist() for k in keys]
    return [{k: cell(v) for k, v in zip(keys, vals)} for vals in zip(*lists)] if keys else []


def speed_editor(component_key, widget, on_change, *, ack=None, live=None, pos_ids=None, fx=None, prev=None, scope=None, editor=None, note=None, bar_pad=None, fin=None, quote_view=None):
    """Hàm thay st.data_editor (đặt vào _typed_editor(_wrap_rows(...)) như bản gốc để giữ nguyên dải chi phí, Tài chính,
    độ rộng, ghim cột, ô chọn trống " ", xem đủ nội dung dòng)."""

    def render(data, *_, column_config=None, column_order=None, num_rows="fixed", height=None, **__):
        cols = grid_columns(data, dict(column_config or {}), column_order)
        # FOCUS: lưới vẽ mọi dòng cao 32px (đầu bảng 36px) -> khung cao vừa đủ số dòng, không để khoảng trống thừa dưới bảng
        fit = 36 + 32 * (len(data) + (1 if num_rows == "dynamic" else 0)) + 14
        max_h = max(int(height or 420), 640)   # chữ dài tự xuống dòng: lưới được cao thêm tới mức này
        height = min(int(height or 420), fit)
        _component(rows=grid_rows(data, [c["key"] for c in cols]), columns=cols, widget=widget, ack=ack,
                   live=live or {}, pos_ids=pos_ids or {}, fx=fx or {}, prev=prev or {}, scope=scope, editor=editor, note=note, bar_pad=bar_pad, fin=fin or {}, quote_view=quote_view, dynamic=num_rows == "dynamic",
                   height=int(height or 420), max_h=max_h, row_height=32, key=component_key, on_change=on_change, default=None)
        return None

    return render
