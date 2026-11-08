"""Staging Streamlit: input-first, explicit search for PO / item (read-only).

No dropdown of thousands of PO. Never join cross-tab data by PO alone:
(customer, PO) is the identity. Financial values are not part of search text.
"""
import re
import unicodedata
import streamlit as st

FIELDS = ("customer", "customer_po", "po_no", "po_number", "supplier_po",
          "supplier", "supplier_name", "partner", "item_code", "item_name",
          "specs", "hev_code", "imv_code", "sku", "quote_no", "invoice_no",
          "doc_no", "doc_type", "file_name", "awb", "carrier", "note",
          "description", "status", "stage", "item_key", "history_id",
          "po_date", "order_date", "invoice_date", "created_at", "deadline",
          "eta", "delivered_on", "received_on", "serial_no", "part_number",
          "model", "lot_no", "awb_no", "tracking_no", "customer_code", "cust_code")


def fold(value):
    text = unicodedata.normalize("NFD", str(value or "")).casefold().replace("đ", "d")
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def match(query, content):
    text = fold(content)
    flat = re.sub(r"[^a-z0-9]", "", text)
    return all(token in text or (re.sub(r"[^a-z0-9]", "", token) in flat
               if re.sub(r"[^a-z0-9]", "", token) else False)
               for token in fold(query).split())


def rank(query, shown):
    """0: gõ đúng số PO/mã đang hiện (đứng đầu) · 1: khớp phần hiển thị · 2: chỉ khớp dữ liệu liên quan."""
    q, d = fold(query).strip(), fold(shown)
    if q and q in re.split(r"[\s·|,;()]+", d): return 0
    return 1 if match(query, shown) else 2


def row_text(row):
    return " ".join(str(row.get(k) or "") for k in FIELDS)


def group_text(group):
    parts = [str(group.get(k) or "") for k in (
        "number", "customer", "stage", "placing", "receiving", "delivery", "payment")]
    for field in ("rows", "suppliers", "follows", "payments", "costs", "tracking"):
        parts.extend(row_text(r) for r in group.get(field, []) if isinstance(r, dict))
    return " ".join(parts)


def _select_one(key, value):
    st.session_state[key] = value
    st.session_state[key + "__query"] = ""


def _clear_one(key):
    st.session_state[key] = None


def pick_one(label, options, *, key, display=str, index=None, limit=16, initial=None):
    """Return selected original option, or None; never accept unconfirmed typed text."""
    options = list(options)
    state = st.session_state
    if key not in state or state[key] not in options:
        state[key] = initial if initial in options else None
    q = st.text_input("🔎 " + label, key=key + "__query",
        placeholder="Nhập PO, item code, item name, Specs, khách hàng, NCC, bill…",
        help="Gõ bất kỳ thông tin liên quan, không cần dấu; chọn kết quả để thao tác.",
        on_change=_clear_one, args=(key,))
    if q.strip():
        hits = [v for v in options if match(q, str(display(v)) + " " + (str(index(v)) if index else ""))]
        hits.sort(key=lambda v: rank(q, str(display(v))))   # gõ đúng số PO thì PO đó lên đầu
        st.caption(f"Tìm thấy {len(hits)} kết quả — nhấn để chọn đúng PO:")
        for i, value in enumerate(hits[:limit]):
            st.button("↳ " + str(display(value))[:200], key=f"{key}__hit_{i}",
                use_container_width=True, on_click=_select_one, args=(key, value))
        if len(hits) > limit:
            st.caption(f"Hiển thị {limit}/{len(hits)} kết quả, nhập thêm từ khóa để lọc.")
        if not hits:
            st.warning("Không tìm thấy dữ liệu tương ứng.")
        return None  # do not allow saving old selection while new text is being searched
    chosen = state.get(key)
    if chosen is not None:
        st.caption("✅ Đã chọn: " + str(display(chosen))[:240])
    else:
        st.caption("Nhập từ khóa rồi chọn một kết quả; không tự lấy PO đầu danh sách.")
    return chosen


def _add_multi(key, value):
    selected = list(st.session_state.get(key) or [])
    if value not in selected:
        selected.append(value)
    st.session_state[key] = selected
    st.session_state[key + "__query"] = ""


def _remove_multi(key, value):
    st.session_state[key] = [x for x in st.session_state.get(key, []) if x != value]


def pick_many(label, options, *, key, display=str, index=None, limit=12):
    options = list(options)
    selected = [v for v in (st.session_state.get(key) or []) if v in options]
    st.session_state[key] = selected
    q = st.text_input("🔎 " + label, key=key + "__query",
        placeholder="Nhập PO / mã hàng / Specs, bấm ＋ để chọn nhiều PO")
    if q.strip():
        hits = [v for v in options if v not in selected and
                match(q, str(display(v)) + " " + (str(index(v)) if index else ""))]
        hits.sort(key=lambda v: rank(q, str(display(v))))
        st.caption(f"{len(hits)} kết quả mới")
        for i, value in enumerate(hits[:limit]):
            st.button("＋ " + str(display(value))[:190], key=f"{key}__add_{i}",
                use_container_width=True, on_click=_add_multi, args=(key, value))
        if len(hits) > limit:
            st.caption(f"Hiện {limit}/{len(hits)} kết quả — nhập cụ thể hơn.")
    for i, value in enumerate(selected):
        col, remove = st.columns([9, 1])
        col.caption("✅ " + str(display(value))[:200])
        remove.button("✕", key=f"{key}__remove_{i}", help="Bỏ chọn",
                      on_click=_remove_multi, args=(key, value))
    return selected


def related_index(pairs, fetch_rows, stock_rows=None):
    """Search context for exact (customer, PO) only, including item and document refs.

    Missing customers are not inferred; duplicate PO across customers stays separate.
    """
    out = {(str(c).strip().upper(), str(p).strip().upper()): []
           for c, p in pairs}
    sources = (
        ("crm_purchases", "customer", "po_no"),
        ("db_customer_orders", "customer", "po_number"),
        ("db_supplier_orders", "customer", "customer_po"),
        ("crm_po_follow", "customer", "po_no"),
        ("crm_payments", "partner", "po_no"),
        ("crm_tracking", "partner", "po_no"),
        ("crm_documents", "customer", "po_no"),
        ("crm_po_files", "customer", "customer_po"),
        ("crm_quote_outcomes", "customer", "po_no"),
    )
    quote_links = {}
    for table, customer_col, po_col in sources:
        try:
            rows = stock_rows if table == "crm_purchases" and stock_rows is not None else fetch_rows(table)
        except Exception:
            continue  # an unavailable optional table must not invent search results
        for r in rows:
            # NCC tracking uses supplier identity, not customer; only KH tracking can join here.
            if table == "crm_tracking" and str(r.get("order_type") or "").strip().upper() == "NCC":
                continue
            cust = str(r.get(customer_col) or "").strip().upper()
            refs = re.split("[,;]", str(r.get(po_col) or "")) if table in (
                "crm_documents", "crm_quote_outcomes") else [r.get(po_col)]
            for ref in refs:
                key = cust, str(ref or "").strip().upper()
                if key not in out:
                    continue
                out[key].append(row_text(r))
                if table == "crm_quote_outcomes" and r.get("quote_no"):
                    q = (cust, str(r["quote_no"]).strip().upper())
                    quote_links.setdefault(q, set()).add(key)
    if quote_links:
        try:
            for r in fetch_rows("crm_quotations_log"):
                quote = (str(r.get("customer") or "").strip().upper(),
                         str(r.get("quote_no") or "").strip().upper())
                for pair in quote_links.get(quote, ()):
                    out[pair].append(row_text(r))
        except Exception:
            pass
    return {key: " ".join(values) for key, values in out.items()}
