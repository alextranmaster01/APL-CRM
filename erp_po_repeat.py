"""23/12 anh Alex: Repeat order – từ PO khách đã lưu, chọn cả PO hoặc vài dòng, điền số PO mới (hoặc số tạm) là tạo xong PO mới.

Giá mua, giá bán, NCC, % chi phí, nhãn Original / Copy lấy đúng PO cũ; đổi số lượng thì tiền tính lại theo SL, ĐƠN GIÁ giữ nguyên.
Việc lưu dùng chung nút "Lưu PO (đầy đủ)" của Quản lý PO, file này chỉ dựng bảng hàng. Hàm thuần, không phụ thuộc Streamlit.
"""
import json
import re
import unicodedata

TEMP_PREFIX = "TAM-"
BUY_VND, BUY_RMB, RATE = "Buying price(VND)", "Buying price(RMB)", "Exchange rate"
UNIT, QTY = "Unit price(VND)", "Q'ty"
# Tiền của cả dòng: đổi theo số lượng. Dòng có % (_hidden_cfg) sẽ được bảng PO tính lại đúng công thức, dòng cũ giữ theo tỷ lệ.
LINE_AMOUNTS = ("End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)")
PRICES = (BUY_VND, "AP price(VND)", UNIT)


def _s(v):
    if v is None or (isinstance(v, float) and v != v): return ""
    t = str(v).strip()
    return "" if t.lower() in ("nan", "none", "null", "nat") else t


def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool): return 0.0 if v != v else float(v)
    try: return float(_s(v).replace(",", "") or 0)
    except ValueError: return 0.0


def _k(*parts):
    t = unicodedata.normalize("NFKC", "|".join(_s(p) for p in parts)).casefold()
    return re.sub(r"\s+", " ", t)


def _json(v, default):
    if isinstance(v, type(default)): return v
    try: got = json.loads(_s(v) or "null")
    except ValueError: return default
    return got if isinstance(got, type(default)) else default


def _take(pool, key, qty, qty_col):
    """Lấy (và bỏ khỏi pool) dòng cùng mã + tên + quy cách; nhiều dòng trùng thì ưu tiên cùng số lượng."""
    rows = pool.get(key) or []
    if not rows: return None
    i = next((i for i, r in enumerate(rows) if num(r.get(qty_col)) == qty), 0)
    return rows.pop(i)


def source_lines(orders, full_data, suppliers, *, logo_col, decl_col, cat_col):
    """Dòng bảng PO dựng từ PO đã lưu. Hàng, SL, giá bán theo PO khách; giá mua, NCC, chi phí theo bảng PO lúc lưu, thiếu thì theo PO NCC."""
    full, sup = {}, {}
    for r in full_data or []:
        if isinstance(r, dict): full.setdefault(_k(r.get("Item code"), r.get("Item name"), r.get("SPECS")), []).append(r)
    for r in suppliers or []: sup.setdefault(_k(r.get("item_code"), r.get("item_name"), r.get("specs")), []).append(r)
    out = []
    for o in orders:
        key, qty = _k(o.get("item_code"), o.get("item_name"), o.get("specs")), num(o.get("qty"))
        saved, placed = _take(full, key, qty, QTY), _take(sup, key, qty, "qty")
        row = dict(saved or {})
        if saved and num(row.get(QTY)) != qty: row = scaled(row, qty)
        row.update({"Item code": _s(o.get("item_code")), "Item name": _s(o.get("item_name")), "SPECS": _s(o.get("specs")), QTY: qty,
                    logo_col: _s(o.get("has_logo")) or _s(row.get(logo_col)), decl_col: _s(o.get("customs_method")) or _s(row.get(decl_col)),
                    cat_col: _s(o.get("category")) or _s(row.get(cat_col)),
                    "_quote_no": _s(o.get("quote_ref")) or _s(row.get("_quote_no"))})
        if o.get("unit_price") is not None: row[UNIT] = num(o.get("unit_price"))
        if placed:
            if num(row.get(BUY_VND)) <= 0 and num(row.get(BUY_RMB)) <= 0:
                row.update({BUY_RMB: num(placed.get("buying_price_rmb")), RATE: num(placed.get("exchange_rate")),
                            BUY_VND: num(placed.get("buying_price_vnd"))})
            row["Supplier"] = _s(row.get("Supplier")) or _s(placed.get("supplier"))
            row["Leadtime"] = _s(row.get("Leadtime")) or _s(placed.get("leadtime"))
        if num(row.get(BUY_VND)) <= 0 and num(row.get(BUY_RMB)) > 0: row[BUY_VND] = round(num(row.get(BUY_RMB)) * num(row.get(RATE)), 0)
        out.append(row)
    return out


def scaled(row, qty):
    """Đổi số lượng: các khoản tiền của cả dòng đổi theo tỷ lệ."""
    old, new = num(row.get(QTY)), dict(row)
    if old > 0:
        for c in LINE_AMOUNTS:
            if c in new: new[c] = round(num(new[c]) * qty / old, 0)
    new[QTY] = qty
    return new


def new_line(row, no, old_po, qty, buy_vnd=None, **values):
    """1 dòng của PO mới. buy_vnd khác giá mua đang có = người dùng gõ giá VND."""
    new = scaled(row, qty)
    if buy_vnd is not None and abs(buy_vnd - num(row.get(BUY_VND))) > 0.5: new.update({BUY_VND: buy_vnd, BUY_RMB: 0.0, RATE: 0.0})
    new.update(values)
    # Khóa đơn giá: bỏ công thức giá để SL mới không làm đổi giá mua / AP / giá bán đã chốt ở PO cũ
    new["__formulas"] = json.dumps({k: v for k, v in _json(row.get("__formulas"), {}).items() if k not in PRICES}, ensure_ascii=False)
    new.update({"✅": False, "No": no, "Cảnh báo": f"↻ Repeat order · {old_po}"})
    if qty != num(row.get(QTY)) and "_bg_qty" in new: new["_bg_qty"] = 0.0   # đặt thêm: không báo lệch SL với báo giá cũ
    return new


def problems(lines, *, logo_opts, decl_opts, logo_col, decl_col, free=lambda r: False):
    """Điều còn thiếu của các dòng đã chọn (gom theo loại). Không bao giờ để giá mua = 0 lọt vào PO mới."""
    names = {"SL phải lớn hơn 0": lambda r: num(r.get(QTY)) <= 0,
             "thiếu giá mua": lambda r: num(r.get(BUY_VND)) <= 0 and not free(r),
             "thiếu nhà cung cấp": lambda r: _s(r.get("Supplier")).upper() in ("", "UNKNOWN"),
             "chưa chọn Logo": lambda r: _s(r.get(logo_col)) not in logo_opts,
             "chưa chọn Khai báo": lambda r: _s(r.get(decl_col)) not in decl_opts}
    out = []
    for text, bad in names.items():
        hit = [_s(r.get("Item code")) or _s(r.get("Item name")) or str(r.get("No")) for r in lines if bad(r)]
        if hit: out.append(f"{text}: {', '.join(hit[:8])}" + (f" và {len(hit) - 8} dòng khác" if len(hit) > 8 else ""))
    return out


def is_temp(po_no):
    return _s(po_no).upper().startswith(TEMP_PREFIX)


def own_temp(po_no, creators, username):
    """Số tạm do chính người này tạo (mọi dòng) -> được tự thay bằng số PO chính thức."""
    me, who = _s(username).casefold(), {_s(c).casefold() for c in creators}
    return bool(me) and is_temp(po_no) and who == {me}
