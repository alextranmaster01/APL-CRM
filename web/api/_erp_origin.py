"""23/12 anh Alex: hàng ORIGINAL và hàng COPY cùng thông số nhưng giá khác nhau nhiều -> phải đánh dấu để không lẫn / ghi đè giá.

Nhãn lưu ở CUỐI ô Specs: "DN20 [Copy]" / "DN20 [Original]" (không thêm cột database) nên tự đi theo báo giá -> PO -> PO NCC -> Kho.
Hai dòng khác nhãn KHÔNG BAO GIỜ là một hàng, kể cả cùng mã. Dòng chưa ghi nhãn: không đoán, chỉ gợi ý.
Nhãn chỉ dùng nội bộ: file gửi khách / khai hải quan bỏ nhãn (printed); PO gửi NCC giữ nhãn.
Cùng quy tắc với app Rust (src/origin.rs). Hàm thuần, không phụ thuộc Streamlit.
"""
import re
import unicodedata

COL = "Original / Copy"
OPTIONS = ["Original", "Copy"]
_TAG = re.compile(r"\s*\[(original|copy)\]\s*$", re.I)
_WORDS = {**dict.fromkeys(("original", "o", "org", "orig", "ori", "genuine", "chinhhang", "hangchinhhang", "hanghang", "hanggoc"), "Original"),
          **dict.fromkeys(("copy", "c", "cp", "hangcopy", "replica", "hangnhai", "nhai"), "Copy")}


def _s(v):
    if v is None or (isinstance(v, float) and v != v): return ""
    t = str(v)
    return "" if t.strip().lower() in ("nan", "none", "null") else t


def label(*texts):
    """'Original' / 'Copy' / '' – nhãn ở cuối 1 trong các ô chữ (ô sau cùng thắng)."""
    for t in reversed(texts):
        m = _TAG.search(_s(t))
        if m: return m.group(1).capitalize()
    return ""


def printed(text):
    """Chữ bỏ nhãn (để in cho khách, so tên)."""
    return _TAG.sub("", _s(text))


def parse(value):
    """Chữ gõ / dán vào cột nhãn -> 'Original' / 'Copy' / ''. Không hiểu -> None."""
    t = unicodedata.normalize("NFD", _s(value).lower().replace("đ", "d"))
    k = re.sub(r"[^a-z]", "", "".join(c for c in t if unicodedata.category(c) != "Mn"))
    return "" if not k else _WORDS.get(k)


def put(specs, value):
    base = printed(specs)
    return f"{base} [{value}]".strip() if value else base


def conflict(a, b):
    """Một bên Original, một bên Copy."""
    return bool(a and b and a != b)


def suffix(*texts):
    """Đuôi thêm vào khóa so theo mã: hàng có nhãn chỉ khớp hàng cùng nhãn."""
    v = label(*texts)
    return "|" + v.lower() if v else ""


def best_first(rows, mine, name="item_name", specs="specs"):
    """Bỏ dòng khác nhãn; có dòng đúng nhãn thì chỉ dùng dòng đúng nhãn. -> (dòng, True nếu nhãn chưa chắc)."""
    of = lambda r: label(r.get(name), r.get(specs))
    rows = [r for r in rows if not conflict(mine, of(r))]
    same = [r for r in rows if of(r) == mine]
    if mine and same: return same, False
    return rows, any(of(r) != mine for r in rows)


UNSURE = "🏷️ Kho chưa ghi rõ Original/Copy – kiểm tra trước khi lấy giá"


def fill_remarks(rows, seen, every=False):
    """Remark bật: ô Remark trống nhận nhãn Original / Copy của dòng (every = vừa bật nút: mọi dòng; sau đó chỉ dòng có nhãn mới),
    Remark đang đúng bằng nhãn cũ thì đổi theo nhãn mới. Chữ người dùng gõ hoặc cố ý xoá trống được giữ.
    seen: {__row_id: nhãn} lần trước, None = báo giá vừa mở (không đổi gì). -> ({vị trí: Remark mới}, seen mới)"""
    out, now = {}, {}
    for i, r in enumerate(rows):
        rid, mine, remark = _s(r.get("__row_id")) or f"#{i}", label(r.get("Item name"), r.get("Specs")), _s(r.get("Remark"))
        old = None if seen is None else seen.get(rid, "")
        now[rid] = mine
        if remark: change = bool(old) and old != mine and remark == old
        else: change = bool(mine) and (every or (old is not None and old != mine))
        if change: out[i] = mine
    return out, now


def remark_frame(df, state, every=False, col="Remark"):
    """Như fill_remarks cho bảng báo giá; nhớ nhãn từng dòng trong state. -> (bảng, True nếu có ô vừa điền)."""
    fill, state["_q_remark_seen"] = fill_remarks(df.to_dict("records"), state.get("_q_remark_seen"), every)
    if not fill: return df, False
    values = list(df[col]) if col in df else [""] * len(df)
    for i, v in fill.items(): values[i] = v
    df = df.copy(); df[col] = values
    return df, True


def edited_specs(old_specs, new_specs, cell):
    """Specs sau khi sửa bảng: đổi cột nhãn thì theo cột; sửa Specs thì giữ nhãn cũ (trừ khi gõ thẳng nhãn mới)."""
    old, typed, want = label(old_specs), label(new_specs), parse(cell)
    if want is not None and want != old: return put(new_specs, want)
    return put(new_specs, typed or old)
