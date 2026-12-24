"""Tab Báo giá › 🗂 Lịch sử báo giá: Kết quả item (✅ Ghi TRÚNG · ❌ Đánh dấu trượt · ↩️ Bỏ trạng thái) và 🗑 Xoá báo giá.

- Thân 3 nút Trúng / Trượt / Bỏ trạng thái chạy NGUYÊN VĂN qua legacy_blocks (find_if_body theo key nút gốc:
  btn_qh_won ~streamlit_tab_quote.py:1124, btn_qh_lost ~1136, btn_qh_reset_oc ~1149).
- Điều kiện hiện nút (_can_decide, _qa_lock, _can_reset) và biến màn xem báo giá (hist_rows, hist_row, config_loaded, full_data,
  _ocs, _sts, _qb, _qc) viết thẳng trong giao diện -> chép từng lệnh, ghi dòng nguồn ở từng hàm dưới.
- Xoá: gọi đúng hàm gốc crm_recovery_ui.quick_delete (planner plan_delete + RPC crm_recover_data, tự lưu bản chụp khôi phục được),
  với cùng tham số tab gốc dùng (~streamlit_tab_quote.py:975-982). Quyền xoá / khoá khi đã TRÚNG chép từ ~957-985.
Mật khẩu kiểm bằng verify_password gốc (như pw_button / quick_delete).
"""
import contextlib
import json

import pandas as pd

from legacy_blocks import compile_block, find_if_body
from legacy_loader import LOCK, legacy

TAB = "streamlit_tab_quote.py"
TAB_FUNCS = ("quote_log_full_data", "local_parse_money")
APP = ("load_data", "quote_outcomes_index", "outcome_state", "outcome_label", "quote_item_key", "quote_base", "record_quote_wins", "LOST_REASONS",
       "fetch_all_rows", "db_update", "db_insert", "safe_str", "norm_key", "sales_periods", "sales_of", "verify_password", "can", "PERMS",
       "qa_cfg", "qa_approvals", "QA", "is_true", "vn_now", "_raw_supabase", "supabase", "recovery_invalidate", "clear_deleted_quote_cache")
_ready = False


class _Rerun(BaseException):   # như RerunException của Streamlit: không bị `except Exception` của khối gốc nuốt
    pass


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            import legacy_save, legacy_status
            legacy_save.ensure(); legacy_status.ensure()
            lg = legacy()
            lg.load_app(*APP)
            lg.load_tab(TAB, *TAB_FUNCS)
            _ready = True
        return legacy().ns


@contextlib.contextmanager
def _ui(ns):
    """Thu thông báo st.* và chặn st.rerun (dừng khối như Streamlit)."""
    st = ns["st"]; msgs = []; saved = {}
    for name in ("warning", "error", "toast", "success", "info"):
        saved[name] = getattr(st, name)
        setattr(st, name, (lambda kind: (lambda body="", *a, **k: msgs.append({"kind": kind, "text": str(body)})))(name))
    saved["rerun"] = st.rerun
    st.rerun = lambda *a, **k: (_ for _ in ()).throw(_Rerun())
    try:
        yield msgs
    except _Rerun:
        pass
    finally:
        for name, f in saved.items(): setattr(st, name, f)


def _user(ns, user):
    import legacy_save, legacy_status
    legacy_save._as_user(ns, user)
    role = legacy_status.user_role(ns, user)
    ns["CURRENT_USER"]["role"] = role          # cùng dict với session_state["auth_user"] -> can() đọc đúng vai trò
    return role


def _view(ns, body):
    """Màn xem 1 báo giá trong Lịch sử (chép ~streamlit_tab_quote.py:729-734, 806, 830-847, 1003-1017)."""
    safe_str, quote_base, quote_item_key = ns["safe_str"], ns["quote_base"], ns["quote_item_key"]
    cust, qno, date = (body.get("customer") or "").strip(), (body.get("quote_no") or "").strip(), safe_str(body.get("date"))
    df_hist_idx = ns["load_data"]("crm_quotations_log", order_by="date")
    if df_hist_idx.empty: raise ValueError("Chưa có lịch sử báo giá.")
    for c in ["date", "customer", "quote_no", "config_data"]:
        if c not in df_hist_idx.columns: df_hist_idx[c] = ""
    m = (df_hist_idx["customer"].astype(str) == cust) & (df_hist_idx["quote_no"].astype(str) == qno)
    if date and (m & (df_hist_idx["date"].astype(str) == date)).any(): m &= df_hist_idx["date"].astype(str) == date
    elif m.any():   # Web Grid mở theo khách + số BG: lấy ngày mới nhất của bản đó (1 bản = 1 ngày lưu)
        m &= df_hist_idx["date"].astype(str) == sorted(df_hist_idx[m]["date"].astype(str))[-1]
    hist_rows = df_hist_idx[m]
    if hist_rows.empty: raise ValueError(f"Không thấy báo giá {qno} · {cust} trong lịch sử.")
    _hfd = hist_rows["config_data"].astype(str).str.contains("full_data", regex=False) if "config_data" in hist_rows else None
    hist_row = (hist_rows[_hfd] if _hfd is not None and _hfd.any() else hist_rows).iloc[0]
    config_loaded = {}
    if hist_row.get('config_data'):
        try: config_loaded = json.loads(hist_row['config_data'])
        except Exception: pass
    if not isinstance(config_loaded, dict): config_loaded = {}
    full_data = config_loaded.get("full_data", []) or ns["quote_log_full_data"](hist_rows.to_dict("records"))
    try: _oc_idx = ns["quote_outcomes_index"](ns["fetch_all_rows"]("crm_quote_outcomes"))
    except Exception: _oc_idx = {}
    _qb, _qc = quote_base(hist_row["quote_no"]), safe_str(hist_row["customer"]).lower()
    _ocs = [_oc_idx.get((_qc, _qb, quote_item_key(it.get("Item code"), it.get("Item name"), it.get("Specs")))) for it in full_data]
    _sts = [ns["outcome_state"](o, hist_row.get("date")) for o in _ocs]
    ns.update(hist_rows=hist_rows, hist_row=hist_row, config_loaded=config_loaded, full_data=full_data, _ocs=_ocs, _sts=_sts, _qb=_qb, _qc=_qc)
    return hist_rows, hist_row, full_data, _ocs, _sts


def _qa_lock(ns, hist_row, full_data):
    """~streamlit_tab_quote.py:1092-1093 (_qa_st / _qa_lock)."""
    QA, safe_str = ns["QA"], ns["safe_str"]
    _qa = ns["qa_cfg"](); _qa_st = QA.status(full_data, _qa, ns["qa_approvals"](), safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]))
    return bool(_qa_st) and not QA.can_send(full_data, _qa, ns["qa_approvals"](), safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]),
                                            ns["CURRENT_USER"].get("role", ""))


def _delete_right(ns, hist_rows, hist_row):
    """Quyền xoá (~streamlit_tab_quote.py:957-985): (được xoá, lý do khoá)."""
    safe_str, norm_key, quote_base, fetch_all_rows = ns["safe_str"], ns["norm_key"], ns["quote_base"], ns["fetch_all_rows"]
    _qd_c, _qd_q, _qd_d = safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]), safe_str(hist_row.get("date"))
    _qd_role, _qd_me = safe_str(ns["CURRENT_USER"].get("role")), safe_str(ns["CURRENT_USER"].get("username"))
    def _quote_owned():
        if _qd_me in {safe_str(v) for v in hist_rows.get("created_by", pd.Series(dtype=str))}: return True
        _per = ns["sales_periods"](fetch_all_rows("crm_sales_assignments"))
        if _per.get(norm_key(_qd_c)): return ns["sales_of"](_per, _qd_c, _qd_d) == _qd_me
        return any(norm_key(c.get("short_name")) == norm_key(_qd_c) and safe_str(c.get("sales_owner")) == _qd_me for c in fetch_all_rows("crm_customers"))
    if _qd_role == "Giám đốc" or (_qd_role == "Sales" and _quote_owned()):
        _qd_won = [o for o in fetch_all_rows("crm_quote_outcomes") if safe_str(o.get("status")) == "won" and norm_key(o.get("customer")) == norm_key(_qd_c)
                   and quote_base(o.get("quote_no")).lower() == quote_base(_qd_q).lower() and (not safe_str(o.get("quote_rev")) or safe_str(o.get("quote_rev")).lower() == _qd_q.lower())]
        if _qd_won:
            return False, ("🔒 Không xoá được: báo giá đã có item TRÚNG (PO " + ", ".join(sorted({safe_str(o.get("po_no")) or "?" for o in _qd_won}))
                           + "). Xoá / sửa PO ở Quản lý PO trước để không lệch doanh số, giá vốn.")
        return True, ""
    return False, f"🔒 Chỉ Sales phụ trách khách {_qd_c} hoặc Giám đốc được xoá báo giá này."


def outcomes(body):
    """Trạng thái từng item + quyền các nút (như màn xem báo giá gốc)."""
    ns = ensure()
    with LOCK:
        _user(ns, body.get("user"))
        hist_rows, hist_row, full_data, _ocs, _sts = _view(ns, body)
        safe_str, to_money = ns["safe_str"], ns["local_parse_money"]
        _nw = _sts.count("won"); _nl = _sts.count("lost") + _sts.count("expired")
        items = [{"i": i, "no": safe_str(it.get("No")) or str(i + 1), "code": safe_str(it.get("Item code")), "name": safe_str(it.get("Item name")),
                  "specs": safe_str(it.get("Specs")), "qty": to_money(it.get("Q'ty")), "unit_price": to_money(it.get("Unit price(VND)")),
                  "state": _sts[i], "label": ns["outcome_label"](o, hist_row.get("date"), batch=_nw > 0), "has_outcome": bool(o)}
                 for i, (it, o) in enumerate(zip(full_data, _ocs))]
        can_del, del_msg = _delete_right(ns, hist_rows, hist_row)
        return {"customer": safe_str(hist_row["customer"]), "quote_no": safe_str(hist_row["quote_no"]), "date": safe_str(hist_row.get("date")),
                "items": items, "won": _nw, "lost": _nl, "pending": len(_ocs) - _nw - _nl,
                "qa_lock": _qa_lock(ns, hist_row, full_data), "can_reset": bool(ns["can"]("danger")), "can_delete": can_del,
                "delete_msg": del_msg, "lost_reasons": list(ns["LOST_REASONS"]), "role": ns["CURRENT_USER"].get("role", "")}


def outcome(body):
    """body: action won|lost|reset, customer, quote_no, date, user, lines [i], qty {i: SL PO}, po_no, reason, note, password (reset)."""
    ns = ensure()
    with LOCK:
        _user(ns, body.get("user"))
        hist_rows, hist_row, full_data, _ocs, _sts = _view(ns, body)
        _sel_lines = sorted({int(i) for i in body.get("lines") or [] if 0 <= int(i) < len(full_data)})
        if not _sel_lines: raise ValueError("Chưa chọn item nào.")
        act = body.get("action")
        qty = {int(k): v for k, v in (body.get("qty") or {}).items()}
        # bảng chọn của màn xem (_pick_ed): cột Q'ty PO sửa được (~1027-1034)
        _pick_ed = pd.DataFrame({"Q'ty": [qty.get(i, it.get("Q'ty")) for i, it in enumerate(full_data)]})
        _can_decide = bool(_sel_lines) and all(_sts[i] in ("pending", "expired") for i in _sel_lines)       # ~1110
        ns.update(_sel_lines=_sel_lines, _pick_ed=_pick_ed, _po_no_q=str(body.get("po_no") or ""),
                  _lr=str(body.get("reason") or ""), _ln=str(body.get("note") or ""))
        with _ui(ns) as msgs:
            if act == "won":
                if not _can_decide: raise ValueError("Chỉ ghi TRÚNG cho item đang chờ PO / hết hạn.")
                if _qa_lock(ns, hist_row, full_data): raise ValueError("Báo giá lãi thấp chưa được Giám đốc duyệt – chưa ghi TRÚNG được.")
                if not ns["_po_no_q"].strip(): raise ValueError("Nhập Số PO khách rồi bấm Ghi TRÚNG.")
                s, e = find_if_body(TAB, "btn_qh_won"); compile_block(TAB, s, e, "_wg_qh_won")()
            elif act == "lost":
                if not _can_decide: raise ValueError("Chỉ đánh dấu trượt item đang chờ PO / hết hạn.")
                if ns["_lr"] not in ns["LOST_REASONS"]: raise ValueError("Chọn lý do trượt.")
                s, e = find_if_body(TAB, "btn_qh_lost"); compile_block(TAB, s, e, "_wg_qh_lost")()
            elif act == "reset":
                _can_reset = ns["can"]("danger") and any(_ocs[i] for i in _sel_lines)                     # ~1117
                if not _can_reset: raise ValueError("Chỉ Giám đốc / Admin bỏ trạng thái được, và item phải đang có kết quả.")
                if not ns["verify_password"](body.get("password")): raise ValueError("Sai mật khẩu – chưa xoá.")   # pw_button gốc
                s, e = find_if_body(TAB, "btn_qh_reset_oc"); compile_block(TAB, s, e, "_wg_qh_reset")()
            else:
                raise ValueError("action phải là won / lost / reset")
        return {"ok": True, "messages": msgs}


class _DelSt:
    """`st` cho quick_delete gốc: ô mật khẩu = mật khẩu gửi lên, bấm '🗑 Xoá'. Lệnh khác thu lại."""
    def __init__(self, real, password):
        self.session_state = real.session_state; self.password = password; self.msgs = []
    def markdown(self, *a, **k): pass
    def text_input(self, *a, **k): return self.password
    def button(self, label, key="", **k): return str(key).endswith("_qdel")
    def error(self, body="", *a, **k): self.msgs.append({"kind": "error", "text": str(body)})
    def rerun(self, *a, **k): raise _Rerun()


def delete(body):
    """🗑 Xoá báo giá (phiên bản đang mở). body: customer, quote_no, date, user, password."""
    from crm_recovery_ui import quick_delete
    ns = ensure()
    with LOCK:
        _user(ns, body.get("user"))
        hist_rows, hist_row, full_data, _ocs, _sts = _view(ns, body)
        ok, why = _delete_right(ns, hist_rows, hist_row)
        if not ok: raise ValueError(why)
        safe_str = ns["safe_str"]
        _qd_c, _qd_q, _qd_d = safe_str(hist_row["customer"]), safe_str(hist_row["quote_no"]), safe_str(hist_row.get("date"))
        _qd_me = safe_str(ns["CURRENT_USER"].get("username"))
        real = ns["st"]; fst = _DelSt(real, body.get("password") or "")
        auth = dict(real.session_state.get("auth_user") or {})
        real.session_state.pop("_quick_delete_msg", None)
        try:
            quick_delete(fst, ns["_raw_supabase"], _qd_me, ns["verify_password"],
                         lambda c=_qd_c, q=_qd_q: (ns["recovery_invalidate"](), ns["clear_deleted_quote_cache"](c, q)),
                         "qh_delete_wg", "quote", f"báo giá {_qd_q} · {_qd_c}",
                         {"quotes": [{"customer": _qd_c, "quote_no": _qd_q, "date": _qd_d}]},
                         note="Chỉ xoá phiên bản này (bản -R khác giữ nguyên); kết quả trượt / chờ chỉ xoá khi không còn bản nào. "
                              "Tự lưu bản chụp, khôi phục ở 🗂 Lịch sử báo giá › ↩ Khôi phục báo giá đã xoá.",
                         box=contextlib.nullcontext())
        except _Rerun:
            pass
        finally:
            if auth: real.session_state["auth_user"] = auth; ns["CURRENT_USER"] = auth   # recovery_invalidate giữ auth_user; giữ chắc
        msg = real.session_state.pop("_quick_delete_msg", "")
        if fst.msgs or not msg: raise ValueError("; ".join(m["text"] for m in fst.msgs) or "Chưa xoá.")
        return {"ok": True, "message": msg, "backup_id": real.session_state.get("recovery_last_id")}
