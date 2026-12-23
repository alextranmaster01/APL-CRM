"""Reserve room for the native horizontal scrollbar in ERP data grids."""
from functools import wraps

GUTTER_PX = 18


def grid_with_scrollbar_room(data, options):
    """Account for the scrollbar band without adding an empty data row."""
    # Styler (bảng tô màu) cũng có .columns nhưng không có len(): phải lấy DataFrame bên trong, nếu không bảng mất chỗ thanh cuộn.
    original = data if hasattr(data, "iloc") else getattr(data, "data", data)
    cols = list(original) if isinstance(original, dict) else list(getattr(original, "columns", ()))
    shape = getattr(original, "shape", ())
    if not cols and isinstance(original, (list, tuple)) and original:
        if isinstance(original[0], dict):
            cols = list(original[0])
    config = options.get("column_config") or {}
    if cols:
        order = options.get("column_order")
        cols = [c for c in (cols if order is None else order) if config.get(c, True) is not None]
    ncols = len(cols) if cols or hasattr(original, "columns") else (shape[1] if len(shape) > 1 else 0)
    try:
        nrows = max((len(v) if hasattr(v, "__len__") and not isinstance(v, (str, bytes)) else 1
                     for v in original.values()), default=0) if isinstance(original, dict) else len(original)
    except TypeError:
        return options
    height = options.get("height", "auto")
    dynamic = options.get("num_rows") == "dynamic"
    if (not nrows and not dynamic) or not ncols or height == "stretch":
        return options
    if ncols == 1:
        cfg = config.get(cols[0], {}) if cols else {}
        width = cfg.get("width") if isinstance(cfg, dict) else None
        if width not in ("large",) and not (isinstance(width, int) and width >= 280):
            return options
    if isinstance(height, bool):
        return options
    if isinstance(height, int):
        if height <= 0:
            return options
        base = height
    elif height in ("auto", "content", None):
        row_height = options.get("row_height") or 32
        if not isinstance(row_height, int) or row_height <= 0:
            return options
        count = nrows + int(dynamic)
        base = min(720, 32 + row_height * count)
    else:
        return options
    return dict(options, height=base + GUTTER_PX)


def with_scrollbar_room(fn, *, method=False):
    """Support both st.data_editor and container.data_editor without double padding."""
    @wraps(fn)
    def wrapped(*args, **options):
        index = int(method)
        data = args[index] if len(args) > index else options.get("data")
        return fn(*args, **grid_with_scrollbar_room(data, options))

    wrapped._crm_orig = fn
    return wrapped
