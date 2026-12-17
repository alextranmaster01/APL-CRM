"""Tab Quản lý PO – các nút LƯU của bản gốc (streamlit_tab_po.py ~1510–1567), chạy hàm lồng NGUYÊN VĂN:
check_ready, check_customer_payment, prepare_supplier_pos, save_customer_po, create_supplier_pos, save_cost, po_apply_pct…
Vỏ nút (thứ tự lệnh, thông báo) chép từng dòng; st.error/st.toast -> trả JSON. Biến của tab (cust_name, now, today_s…) đặt vào globals
như tab gốc (tab khai báo `global`), bảng làm việc qua st.session_state.po_main_df.
"""
import base64
import contextlib
import io

from legacy_loader import LOCK, legacy

TAB = ("check_ready", "check_customer_payment", "prepare_supplier_pos", "save_customer_po", "create_supplier_pos", "save_cost",
       "po_already_saved", "po_apply_pct", "po_row_pct", "PO_PCT", "recalculate_po_logic_final")
APP = ("po_editor_sig", "confirm_supplier_order", "store_supplier_po_file", "_po_save_lock", "load_data", "safe_str", "to_float",
       "vn_now", "LOGO_COL", "DECL_COL", "LOGO_OPTS", "CUSTOMS_PROVIDERS", "PRODUCT_CATS", "audit_flush", "fetch_all_rows", "supplier_po_path")
_ready = False


class _Upload:
    """Giả UploadedFile của Streamlit (name / type / size / getvalue / read) cho file PO gốc gửi từ Web Grid."""
    def __init__(self, name, data, mime=""):
        self.name, self._data, self.type, self.size = name, data, mime, len(data)
    def getvalue(self): return self._data
    def read(self): return self._data
    def seek(self, *_): return 0


def ensure():
    global _ready
    with LOCK:
        if not _ready:
            import legacy_save
            legacy_save.ensure()            # nạp sẵn db_insert / audit / save_cost … như các nút lưu khác
            lg = legacy()
            lg.load_app(*APP)
            lg.load_tab("streamlit_tab_po.py", *TAB)
            _ready = True
        return legacy().ns


@contextlib.contextmanager
def _capture(ns):
    st = ns["st"]; msgs = []; saved = {}
    for name in ("warning", "error", "toast", "success", "info"):
        saved[name] = getattr(st, name)
        setattr(st, name, (lambda kind: (lambda body="", *a, **k: msgs.append({"kind": kind, "text": str(body)})))(name))
    try: yield msgs
    finally:
        for name, f in saved.items(): setattr(st, name, f)


def _setup(ns, body):
    """Đặt trạng thái tab PO như lúc người dùng đang mở PO trên Streamlit."""
    import pandas as pd
    from datetime import datetime
    import legacy_save
    legacy_save._as_user(ns, body.get("user"))
    d = None
    for f in ("%d/%m/%Y", "%Y-%m-%d"):
        try: d = datetime.strptime(str(body.get("po_date") or "")[:10], f).date(); break
        except ValueError: pass
    po_date = d or ns["vn_now"]().date()
    now = datetime.combine(po_date, datetime.now().time())   # tab gốc dòng ~1196
    ss = ns["st"].session_state
    rows = [{k: v for k, v in r.items() if k not in ("_rid",)} for r in body.get("rows") or []]
    ss["po_no_input"] = str(body.get("po_no") or "")
    ss["po_main_df"] = pd.DataFrame(rows)
    ss["po_overwrite"] = bool(body.get("overwrite"))
    ups = [_Upload(f["name"], base64.b64decode(f["data"].split(",", 1)[-1]), f.get("type", "")) for f in body.get("files") or []]
    ns.update(cust_name=(body.get("customer") or "").strip(), now=now, po_date=po_date, today_s=now.strftime("%d/%m/%Y"),
              curr_year=now.strftime("%Y"), curr_month=now.strftime("%m"), cust_db=ns["load_data"]("crm_customers"),
              uploaded_files=ups, po_state=ss)
    return ss


def _outs(ss):
    out = []
    for o in ss.get("_ncc_out") or []:
        o = dict(o)
        if isinstance(o.get("data"), (bytes, bytearray)): o["data"] = base64.b64encode(o["data"]).decode()
        out.append(o)
    return out


def save(body):
    """mode: full (💾 Lưu PO đầy đủ) | sales (💰 Chỉ lưu doanh số) | ncc (🏭 Đặt hàng NCC)."""
    ns = ensure()
    with LOCK:
        ss = _setup(ns, body)
        mode = body.get("mode")
        saved_before = bool(ss.get("po_no_input")) and bool(ns["cust_name"]) and ns["po_already_saved"]()
        overwrite = bool(body.get("overwrite")) if saved_before else False
        ss.pop("_ncc_out", None); ss.pop("_po_save_feedback", None)
        res = {"ok": False}
        with _capture(ns) as msgs:
            def _blocked():
                if saved_before and not overwrite: ns["st"].error("PO đã tồn tại – tick 'Ghi đè' nếu muốn lưu lại."); return True
                return False
            try:
                if mode == "full":
                    if ns["check_ready"](need_supplier=True) and not _blocked():
                        with ns["_po_save_lock"]():
                            ns["check_customer_payment"]()
                            supplier_plan = ns["prepare_supplier_pos"]()
                            lnk, _ = ns["save_customer_po"]()
                            supps = ns["create_supplier_pos"](*supplier_plan)
                        res = {"ok": True, "message": f"✅ Đã lưu PO {ss['po_no_input']}: PO khách + {len(supps)} PO NCC ({', '.join(supps)}) + chi phí + tracking!",
                               "link": lnk}
                elif mode == "sales":
                    if ns["check_ready"]() and not _blocked():
                        _df = ss["po_main_df"]; to_float = ns["to_float"]
                        n0 = int((_df["Unit price(VND)"].apply(to_float) <= 0).sum())
                        with ns["_po_save_lock"](): ns["check_customer_payment"](); lnk, _ = ns["save_customer_po"](track=False)
                        res = {"ok": True, "link": lnk,
                               "message": f"Đã lưu PO {ss['po_no_input']} vào doanh số: {len(_df)} dòng · "
                                          f"{_df['Total price(VND)'].apply(to_float).sum():,.0f} VND · ngày {ns['today_s']}.",
                               "warning": f"⚠️ {n0} dòng giá bán = 0 → chưa có doanh số. Sửa cột Unit price rồi lưu lại (ghi đè)." if n0 else ""}
                elif mode == "ncc":
                    if ns["check_ready"](need_supplier=True):
                        with ns["_po_save_lock"]():
                            supps = ns["create_supplier_pos"](*ns["prepare_supplier_pos"]())
                        res = {"ok": True, "message": f"Đã đặt {len(supps)} PO NCC ({', '.join(supps)}) + lưu chi phí."}
                else:
                    raise ValueError("mode phải là full / sales / ncc")
            except Exception as e:
                res = {"ok": False, "error": f"Lỗi {'đặt NCC' if mode == 'ncc' else 'lưu PO'}: {e}"}
            ns["audit_flush"]()
        errs = [m["text"] for m in msgs if m["kind"] == "error"]
        if not res.get("ok") and not res.get("error") and errs: res["error"] = " · ".join(errs)
        res.update(messages=msgs, saved_before=saved_before, ncc_out=_outs(ss),
                   std_file=base64.b64encode(ss["_po_std_file"][1]).decode() if ss.get("_po_std_file") else None,
                   std_name=ss["_po_std_file"][0] if ss.get("_po_std_file") else None,
                   doc_err=ss.pop("_po_doc_err", None), pay_warn=ss.pop("_ncc_pay_warn", None))
        return res


def confirm_ncc(po_no, user):
    """'✅ Đã đặt hàng với NCC' (confirm_supplier_order gốc)."""
    ns = ensure()
    with LOCK:
        import legacy_save
        legacy_save._as_user(ns, user)
        ns["confirm_supplier_order"](po_no)
        ns["audit_flush"]()
        return {"ok": True, "message": "Đã xác nhận đặt hàng."}


def apply_pct(body):
    """Ô % chi phí cả PO (po_apply_pct gốc): % mới cho mọi dòng -> tính lại bằng po_line_calc (= công thức Báo giá)."""
    ns = ensure()
    with LOCK:
        ss = _setup(ns, body)
        ns["po_apply_pct"](body["key"], float(body["value"]))
        return ss["po_main_df"]


def row_pcts(body):
    ns = ensure()
    with LOCK:
        ss = _setup(ns, body)
        df = ss["po_main_df"]
        return {a: (ns["po_row_pct"](df.iloc[0].to_dict(), a) if len(df) else 0.0) for a, _, _ in ns["PO_PCT"]}


def options():
    ns = ensure()
    return {"logo": ns["LOGO_OPTS"], "decl": ns["CUSTOMS_PROVIDERS"], "logo_col": ns["LOGO_COL"], "decl_col": ns["DECL_COL"],
            "cats": list(ns["PRODUCT_CATS"])}   # cột Loại hàng = pick_col(CAT_COL, PRODUCT_CATS) gốc
