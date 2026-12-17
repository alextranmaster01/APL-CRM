"""Tab Quản lý PO – DANH SÁCH PO (LIST_VIEW), hồ sơ PO (sub-tab / ngăn kéo) và 🗑 Xoá PO. Chỉ gọi hàm GỐC, không viết lại công thức.

- Danh sách: `_po_groups_compute()` = `po_register_groups(...)` gốc (streamlit_app.py ~14067) trên đúng các bảng mà `cached_po_groups()` dùng;
  trạng thái = `po_where(g, po_register_is_done(g, po_flow_data()))` gốc (thang màu PO_STAGE_SCALE). Chỉ lấy nguồn "PO đã lưu"
  (mặc định của bộ lọc "Nguồn PO" gốc: po_reg_sources = ["PO đã lưu"]).
- Hồ sơ PO: chép đúng cách đọc của 4 tab con trong render_po_register gốc (~14558-14590): Item = g["rows"], PO NCC = g["suppliers"],
  Hóa đơn / thu tiền = crm_payments theo po_key, File & chứng từ = crm_po_files + crm_documents (cùng điều kiện lọc).
  Lãi dự kiến / chi phí = bảng chi phí đã lưu (crm_shared_history.profit_vnd + config_data.full_data – g["costs"]).
- Xoá PO: chạy NGUYÊN VĂN `po_delete_btn(customer, number, key="reg")` gốc (streamlit_app.py ~1612) -> `quick_delete` gốc
  (crm_recovery_ui.py ~98): kiểm quyền can("danger") + verify_password + plan_delete + RPC crm_recover_data (tự lưu bản chụp).
  Chỉ thay lớp giao diện st.popover / text_input / button bằng giá trị từ Web Grid (mật khẩu người dùng gõ, nút '🗑 Xoá' = bấm).
"""
import json
import re

from legacy_loader import LOCK, legacy

APP = ("_po_groups_compute", "po_where", "po_register_is_done", "po_flow_data", "PF", "po_register_key", "po_key", "is_true",
       "po_delete_btn", "recovery_invalidate", "verify_password", "load_users", "parse_date", "fetch_all_rows", "safe_str", "to_float",
       "audit_flush", "PO_STAGE_SCALE", "ncc_state_label",
       # 30/11: cột English name / Tên VAT, PO NCC, PO hoàn tất (score), Đã xoá + khôi phục
       "customs_name_of", "vat_name_of", "CUSTOMS_EN_COL", "VAT_NAME_COL", "po_ncc_matching", "po_flow_of", "NCC_STATE_OPTS",
       "fetch_rows", "deleted_po_rows", "po_invalidate_all", "_raw_supabase", "can")
_ready = False

# Nút lọc nhanh của Web Grid -> công đoạn gốc (po_where). Không đổi cách tính công đoạn, chỉ gom nhãn để lọc.
STATUS_GROUP = {"Đặt NCC": "Chờ xử lý", "Chỉ doanh số": "Chờ xử lý", "Hàng về": "Đang giao", "Giao khách": "Đang giao",
                "Thu tiền": "Đang giao", "Hoàn tất": "Hoàn tất"}


def ensure():
    global _ready
    import legacy_po
    ns = legacy_po.ensure()
    with LOCK:
        if not _ready:
            legacy().load_app(*APP)
            _ready = True
        # mỗi yêu cầu = 1 "lần chạy trang" của Streamlit: bỏ cache trong lần chạy (_RUN_CACHE), giữ cache chung theo phiên bản bảng
        ns["_RUN_CACHE"].clear()
    return ns


def _cfg(cost):
    cfg = cost.get("config_data") or {}
    if isinstance(cfg, str):
        try: cfg = json.loads(cfg)
        except ValueError: cfg = {}
    return cfg if isinstance(cfg, dict) else {}


def _full_data(g):
    """Bảng chi phí đã lưu của PO – đúng cách po_register_groups gốc đọc saved_lines (lấy bản cuối có full_data)."""
    lines = []
    for cost in g["costs"]:
        cfg = _cfg(cost)
        if isinstance(cfg.get("full_data"), list): lines = cfg["full_data"] or lines
    return [r for r in lines if isinstance(r, dict) and str(r.get("No")) != "TOTAL"]


def _customers(ns):
    return {ns["safe_str"](c.get("short_name")).strip().casefold(): c for c in ns["fetch_all_rows"]("crm_customers")}


def _row(ns, g, flow, custs):
    tf, done = ns["to_float"], ns["po_register_is_done"](g, flow)
    where = ns["po_where"](g, done)
    lines = _full_data(g)
    c = custs.get(g["customer"].strip().casefold(), {})
    return {
        "key": "\u0000".join(g["key"]), "number": g["number"], "customer": g["customer"],
        "customer_full": ns["safe_str"](c.get("eng_name") or c.get("vn_name")) or g["customer"],
        "end_user": sum(tf(r.get("End user(%)")) for r in lines),
        "date": g["date"].strftime("%d/%m/%Y") if g.get("date") else "", "date_iso": g["date"].isoformat() if g.get("date") else "",
        "items": len(g["rows"]), "stage": where, "status": STATUS_GROUP.get(where.split(" ", 1)[-1], "Chờ xử lý"),
        "value": g["value"], "profit": sum(tf(r.get("profit_vnd")) for r in g["costs"]) if g["costs"] else None,
        "sales": g.get("sales") or "", "alerts": g["alerts"], "placing": g["placing"], "receiving": g["receiving"],
        "delivery": g["delivery"], "payment": g["payment"], "source": g["source"], "done": bool(done),
        # cột bảng PO khách gốc (render_po_register ~14433): Người lưu, Hạn giao gần nhất
        "created_by": ", ".join(sorted({ns["safe_str"](r.get("created_by")) for r in g["rows"] if ns["safe_str"](r.get("created_by"))})) or "-",
        "deadline": g["deadline"].strftime("%d/%m/%Y") if g.get("deadline") else "", "deadline_iso": g["deadline"].isoformat() if g.get("deadline") else "",
        "items_text": " ".join(ns["safe_str"](r.get(c)) for r in g["rows"] + g["suppliers"] for c in ("item_code", "item_name", "specs", "supplier", "po_number"))[:4000],
    }


def register():
    ns = ensure()
    with LOCK:
        groups = ns["_po_groups_compute"]()
        flow, custs = ns["po_flow_data"](), _customers(ns)
        rows = []
        for g in groups:
            if g["source"] != "PO đã lưu": continue
            r = _row(ns, g, flow, custs)
            if r["done"]:   # tab ✅ Hoàn tất gốc (~14438): cột "Hoàn tất" = PF.score(po_flow_of(g, flow=_flow))
                x = ns["PF"].score(ns["po_flow_of"](g, flow=flow))
                r["done_score"] = "✅ Đủ" if x[0] >= x[1] else f"🟡 {x[0]}/{x[1]}"
            rows.append(r)
        return {"rows": rows, "scale": [{"name": n, "dark": d, "light": l} for n, d, l, _ in ns["PO_STAGE_SCALE"]]}


def ncc_register():
    """Danh sách PO NCC – chép từng lệnh render_po_register gốc (streamlit_app.py ~14447-14474, mode "PO NCC", chưa lọc;
    lọc / tìm làm ở Web Grid). Gọi đúng hàm gốc: po_register_key, ncc_state_label, PF.kind_of, po_where, po_register_is_done."""
    ns = ensure()
    with LOCK:
        sf, tf, prk, pk = ns["safe_str"], ns["to_float"], ns["po_register_key"], ns["po_key"]
        suppliers, tracking = ns["fetch_all_rows"]("db_supplier_orders"), ns["fetch_all_rows"]("crm_tracking")
        groups, _flow = ns["_po_groups_compute"](), ns["po_flow_data"]()
        _is_done = lambda g: ns["po_register_is_done"](g, _flow)
        allowed = {g["key"] for g in groups}
        sg = {}
        for r in suppliers:
            parent = prk(r.get("customer"), r.get("customer_po"))
            if parent not in allowed and all(parent): continue
            key = (parent, sf(r.get("supplier")), sf(r.get("po_number")))
            sg.setdefault(key, []).append(r)
        out = []
        for (parent, supplier, number), rows in sorted(sg.items()):
            tr = next((r for r in tracking if r.get("order_type") == "NCC" and prk(r.get("partner"), r.get("po_no")) == prk(supplier, number)), {})
            _recv = bool(rows) and all(tf(r.get("qty_received")) >= tf(r.get("qty")) > 0 for r in rows)
            _pg = next((x for x in groups if pk(x["number"]) == pk(rows[0].get("customer_po"))), None)
            _ncc_stage = ("🟦 Đặt NCC" if not tr.get("ordered_at") else "🟨 Hàng về" if not _recv
                          else ns["po_where"](_pg, _is_done(_pg)) if _pg and ns["po_where"](_pg, _is_done(_pg)) not in ("🟦 Đặt NCC", "🟨 Hàng về") else "🟧 Giao khách")
            out.append({"key": "\u0000".join(parent) + "\u0000" + number, "number": number, "stage": _ncc_stage, "supplier": supplier,
                        "kind": ns["PF"].kind_of(supplier, rows, _flow, tr), "customer_po": sf(rows[0].get("customer_po")),
                        "customer": sf(rows[0].get("customer")), "lines": len(rows), "buy_vnd": sum(tf(r.get("total_vnd")) for r in rows),
                        "buy_rmb": sum(tf(r.get("total_rmb")) for r in rows), "ordered": "Đã xác nhận" if tr.get("ordered_at") else "Chưa xác nhận",
                        "state": ns["ncc_state_label"](tr), "parent_customer": parent[0], "parent_number": parent[1],
                        "date": sf(rows[0].get("order_date")),
                        "items_text": " ".join(sf(r.get(c)) for r in rows for c in ("item_code", "item_name", "specs"))[:3000]})
        return {"rows": out, "states": list(ns["NCC_STATE_OPTS"]),
                "scale": [{"name": n, "dark": d, "light": l} for n, d, l, _ in ns["PO_STAGE_SCALE"]]}


def ncc_detail(supplier_po):
    """Khung '🏭 PO NCC · kiểm tra/xác nhận đã đặt' gốc (render_po_workflow_actions ~13979-14009): ① nội dung đặt hàng, ② file, ③ xác nhận."""
    ns = ensure()
    with LOCK:
        sf = ns["safe_str"]
        orders = ns["fetch_all_rows"]("db_supplier_orders")
        unique = {sf(r.get("po_number")): r for r in orders if sf(r.get("po_number"))}
        po = sf(supplier_po)
        if po not in unique: raise ValueError(f"Không thấy PO NCC {po}")
        tr = next(iter(ns["fetch_rows"]("crm_tracking", ("ordered_at", "ordered_by"), {"po_no": po, "order_type": "NCC"})), {})
        _lines = [r for r in orders if sf(r.get("po_number")) == po]
        lines = [{"Mã": sf(r.get("item_code")), "Tên hàng": sf(r.get("item_name")), ns["CUSTOMS_EN_COL"]: ns["customs_name_of"](r.get("item_code"), r.get("item_name")),
                  ns["VAT_NAME_COL"]: ns["vat_name_of"](r.get("item_code"), r.get("item_name")), "SL": r.get("qty"), "Đã nhận": r.get("qty_received"),
                  "Đơn giá": r.get("unit_price") or r.get("buying_price_vnd") or r.get("buying_price_rmb"), "ETA": sf(r.get("eta"))} for r in _lines]
        stored = next((r for r in ns["fetch_all_rows"]("crm_po_files") if r.get("supplier_po") == po), None) or {}
        u = unique[po]
        return {"po": po, "supplier": sf(u.get("supplier")), "customer": sf(u.get("customer")), "customer_po": sf(u.get("customer_po")),
                "lines": lines, "file": {"link": sf(stored.get("file_link")), "folder": sf(stored.get("folder_link")), "path": sf(stored.get("stored_path"))},
                "ordered_at": sf(tr.get("ordered_at")), "ordered_by": sf(tr.get("ordered_by"))}


def deleted():
    """Tab 🗑 Đã xoá: deleted_po_rows() gốc (bản chụp xoá PO + lưu trữ cũ)."""
    ns = ensure()
    with LOCK:
        return {"rows": [dict(r, _id=list(r["_id"])) for r in ns["deleted_po_rows"]()]}


def _login(ns, user):
    sf = ns["safe_str"]
    user = sf(user).strip()
    if not user: raise ValueError("Thiếu tài khoản.")
    me = next((u for u in (ns["load_users"]() or []) if u.get("username") == user), None)
    if not me: raise ValueError(f"Không thấy tài khoản '{user}'.")
    real = ns["st"]
    real.session_state["auth_user"] = {"username": user, "role": me.get("role", "")}   # như phiên đăng nhập gốc (can / verify_password đọc)
    ns["CURRENT_USER"] = real.session_state["auth_user"]
    return real


def restore(pick, user, password):
    """↩ Khôi phục PO – chép từng lệnh render_po_manager gốc (streamlit_app.py ~14653-14675)."""
    from datetime import datetime
    ns = ensure()
    with LOCK:
        _login(ns, user)
        if not ns["can"]("danger"):
            return {"ok": False, "error": "🔒 Khôi phục PO: chỉ Giám đốc / Admin."}
        try:
            if not ns["verify_password"](password): raise ValueError("Mật khẩu chưa đúng.")
            kind, aid = pick
            if kind == "snap":
                res = ns["_raw_supabase"].rpc("crm_recover_data", dict(p_action="restore", p_actor=ns["CURRENT_USER"]["username"], p_id=aid)).execute().data
                if not res or not res.get("restored"): raise ValueError("Chưa nhận được xác nhận khôi phục.")
                ns["recovery_invalidate"]()
            else:
                saved_archive = next(r for r in ns["fetch_all_rows"]("crm_po_archive") if r.get("id") == aid)
                snapshot = saved_archive.get("snapshot") or {}
                if isinstance(snapshot, str): snapshot = json.loads(snapshot)
                if snapshot.get("_dashboard_only"):
                    ns["_raw_supabase"].table("crm_po_archive").update({"restored_at": datetime.now().isoformat()}).eq("id", aid).execute()
                else:
                    ns["_raw_supabase"].rpc("crm_restore_po", dict(p_id=aid)).execute()
            ns["po_invalidate_all"]()
            return {"ok": True, "message": "Đã khôi phục PO."}
        except Exception as e:
            return {"ok": False, "error": f"Chưa khôi phục: {e}"}
        finally:
            ns["audit_flush"]()


def multi_save(batch, user):
    """Multi PO · nút 'Lưu PO mới vào doanh số' (streamlit_tab_po.py ~868-898) – thân nút chạy NGUYÊN VĂN qua legacy_blocks."""
    import legacy_po, legacy_save
    from legacy_blocks import compile_block, find_if_body
    ns = legacy_po.ensure()
    with LOCK:
        legacy_save._as_user(ns, user)
        s, e = find_if_body("streamlit_tab_po.py", "Lưu PO mới vào doanh số")
        fn = compile_block("streamlit_tab_po.py", s, e, "_wg_po_multi_save")
        ss = ns["st"].session_state
        ss.pop("_po_load_batch_saved", None)
        ss["_po_load_batch"] = batch
        ns["batch"] = batch   # biến cục bộ `batch` của tab gốc (if batch := st.session_state.get("_po_load_batch"))
        class _Stop(Exception): pass
        st = ns["st"]; old_rerun = st.rerun
        st.rerun = lambda *a, **k: (_ for _ in ()).throw(_Stop())
        try:
            with legacy_po._capture(ns) as msgs:
                try: fn()
                except _Stop: pass
        finally:
            st.rerun = old_rerun
            ns["audit_flush"]()
        done = ss.pop("_po_load_batch_saved", None)
        ss.pop("_po_load_batch", None)
        errs = [m["text"] for m in msgs if m["kind"] == "error"]
        return {"ok": bool(done) and not errs, "message": done or "", "error": " · ".join(errs), "messages": msgs}


def _find(ns, customer, number):
    key = ns["po_register_key"](customer, number)
    return next((g for g in ns["_po_groups_compute"]() if g["key"] == key), None)


def detail(customer, number):
    ns = ensure()
    with LOCK:
        g = _find(ns, customer, number)
        if not g: raise ValueError(f"Không tìm thấy PO {number} · {customer}")
        sf, tf, pk = ns["safe_str"], ns["to_float"], ns["po_key"]
        flow, custs = ns["po_flow_data"](), _customers(ns)
        head = _row(ns, g, flow, custs)
        lines = _full_data(g)
        # 📦 Danh sách hàng: dòng PO khách (g["rows"]) + giá mua / AP từ bảng chi phí đã lưu (cùng thứ tự dòng như openPO của Web Grid)
        items = []
        for i, r in enumerate(g["rows"]):
            l = lines[i] if i < len(lines) else {}
            items.append({"code": sf(r.get("item_code")), "name": sf(r.get("item_name")), "specs": sf(r.get("specs")), "qty": tf(r.get("qty")),
                          "buy_rmb": tf(l.get("Buying price(RMB)")), "buy_vnd": tf(l.get("Buying price(VND)")), "ap": tf(l.get("AP price(VND)")),
                          "unit": tf(r.get("unit_price")), "total": tf(r.get("total_price")), "eta": sf(r.get("eta")),
                          "supplier": sf(l.get("Supplier")), "logo": sf(r.get("has_logo")), "decl": sf(r.get("customs_method")),
                          # tab Item gốc (~14568): English name for customs / Tên VAT theo mã hàng (customs_name_of / vat_name_of)
                          "en": ns["customs_name_of"](r.get("item_code"), r.get("item_name")), "vat": ns["vat_name_of"](r.get("item_code"), r.get("item_name")),
                          "repl": sf(l.get("Tên quy đổi")), "cat": sf(r.get("category"))})
        # 💰 Chi phí & Lãi: cộng cột của bảng chi phí đã lưu (như dòng TOTAL của save_cost gốc) + % đang dùng (_hidden_cfg)
        sums = {c: sum(tf(r.get(c)) for r in lines) for c in ("Total buying price(VND)", "Total buying price(rmb)", "AP total price(VND)",
                "Total price(VND)", "GAP", "End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)", "Profit(VND)")}
        rates = sorted({tf(r.get("Exchange rate")) for r in lines if tf(r.get("Exchange rate"))})
        hcfg = {}
        for r in lines:
            try: hcfg = json.loads(r.get("_hidden_cfg") or "{}") or {}
            except (TypeError, ValueError): hcfg = {}
            if hcfg: break
        nondeduct = []
        for cost in g["costs"]:
            nondeduct = _cfg(cost).get("nondeduct") or nondeduct
        cost = {"has_cost": bool(lines), "sums": sums, "rates": rates, "pcts": hcfg, "nondeduct": nondeduct,
                "profit_saved": head["profit"], "cit_pct": tf(hcfg.get("cit")) if hcfg.get("cit") not in (None, "") else None}
        # 🚚 Giao hàng & Chứng từ: tracking / giao hàng / hóa đơn – thu tiền / file (điều kiện lọc như render_po_register gốc)
        pays = [p for p in ns["fetch_all_rows"]("crm_payments") if pk(p.get("po_no")) == pk(g["number"])]
        tracking = ns["fetch_all_rows"]("crm_tracking")
        ncc = {}
        for r in g["suppliers"]: ncc.setdefault((sf(r.get("supplier")), sf(r.get("po_number"))), []).append(r)
        ncc_rows = []
        for (sup, no), rs in ncc.items():
            tr = next((t for t in tracking if t.get("order_type") == "NCC" and ns["po_register_key"](t.get("partner"), t.get("po_no")) == ns["po_register_key"](sup, no)), {})
            ncc_rows.append({"po": no, "supplier": sup, "lines": len(rs), "qty": sum(tf(x.get("qty")) for x in rs),
                             "received": sum(tf(x.get("qty_received")) for x in rs), "ordered": bool(tr.get("ordered_at")),
                             "state": ns["ncc_state_label"](tr), "eta": sf(tr.get("eta")), "awb": sf(tr.get("awb"))})
        files = []
        for f in ns["fetch_all_rows"]("crm_po_files"):
            if ns["po_register_key"](f.get("customer"), f.get("customer_po")) == g["key"] and f.get("file_link"):
                files.append({"name": sf(f.get("file_name")) or sf(f.get("supplier_po")), "link": f["file_link"], "folder": sf(f.get("folder_link")), "kind": "PO NCC"})
        for d in ns["fetch_all_rows"]("crm_documents"):
            if ns["po_register_key"](d.get("customer"), "")[0] != g["key"][0] or ns["is_true"](d.get("deleted")) or ns["is_true"](d.get("purged")): continue
            if any(ns["po_register_key"]("", n)[1] == g["key"][1] for n in re.split(r"[;,]", sf(d.get("po_no")))):
                files.append({"name": sf(d.get("file_name")) or sf(d.get("doc_no")) or "Mở file", "kind": sf(d.get("doc_type")), "no": sf(d.get("doc_no")),
                              "link": f"https://drive.google.com/file/d/{d['file_id']}/view" if d.get("file_id") else "",
                              "file_id": sf(d.get("file_id"))})
        ship = {"tracking": [{"status": sf(t.get("status")), "eta": sf(t.get("eta")), "update": sf(t.get("last_update")), "awb": sf(t.get("awb")),
                              "carrier": sf(t.get("carrier")), "note": sf(t.get("progress_note")), "delivered": sf(t.get("delivered_on"))} for t in g["tracking"]],
                "follows": [{"code": sf(f.get("item_code")), "name": sf(f.get("item_name")), "qty": tf(f.get("qty")), "status": sf(f.get("status")),
                             "deadline": sf(f.get("deadline"))} for f in g["follows"]],
                "payments": [{"invoice": sf(p.get("invoice_no")), "invoice_date": sf(p.get("invoice_date")), "amount": tf(p.get("amount")),
                              "status": sf(p.get("payment_status")), "eta": sf(p.get("eta_payment")), "paid": sf(p.get("payment_date")),
                              "delivered": sf(p.get("delivered_date"))} for p in pays],
                "ncc": ncc_rows, "files": files,
                # tab PO NCC gốc (~14571-14575): bảng matching PO khách ↔ PO NCC + chi tiết từng dòng PO NCC
                "matching": ns["po_ncc_matching"]({g["number"]}, g["suppliers"], tracking).to_dict("records") if g["suppliers"] else [],
                "ncc_lines": [{"po": sf(r.get("po_number")), "supplier": sf(r.get("supplier")), "code": sf(r.get("item_code")), "name": sf(r.get("item_name")),
                               "en": ns["customs_name_of"](r.get("item_code"), r.get("item_name")), "vat": ns["vat_name_of"](r.get("item_code"), r.get("item_name")),
                               "qty": tf(r.get("qty")), "received": r.get("qty_received"), "eta": sf(r.get("eta"))} for r in g["suppliers"]]}
        # 📝 Thông tin khác: báo giá gốc, pháp nhân (config của báo giá nguồn), điều khoản thanh toán, người phụ trách
        refs = sorted({sf(r.get("quote_ref")) for r in g["rows"] if sf(r.get("quote_ref"))})
        entity = ""
        if refs:
            for q in ns["fetch_all_rows"]("crm_quotations_log"):
                if sf(q.get("quote_no")) in refs:
                    entity = sf(_cfg(q).get("entity")) or entity
                    if entity: break
        c = custs.get(g["customer"].strip().casefold(), {})
        info = {"quotes": refs, "entity": entity, "payment_term": sf(c.get("payment_term")), "sales": head["sales"],
                "sales_owner": ", ".join(sorted({sf(r.get("sales_owner")) for r in g["rows"] if sf(r.get("sales_owner"))})),
                "created_by": ", ".join(sorted({sf(r.get("created_by")) for r in g["rows"] if sf(r.get("created_by"))})),
                "created_at": min((sf(r.get("created_at")) for r in g["rows"] if r.get("created_at")), default=""),
                "alerts": g["alerts"], "address": sf(c.get("address_1")), "tax_code": sf(c.get("tax_code")), "contact": sf(c.get("contact_person"))}
        # Lịch sử thay đổi: nhật ký crm_audit có nhắc số PO
        num = g["number"].casefold()
        hist = [{"ts": sf(a.get("ts")), "user": sf(a.get("username")), "action": sf(a.get("action")), "table": sf(a.get("tbl")), "detail": sf(a.get("detail"))}
                for a in ns["fetch_all_rows"]("crm_audit") if num and num in sf(a.get("detail")).casefold()]
        _iso = lambda t: t if t[4:5] == "-" else (t[6:10] + "-" + t[3:5] + "-" + t[0:2] + t[10:])   # nhật ký có cả 2 kiểu ngày (yyyy-mm-dd / dd/mm/yyyy)
        hist.sort(key=lambda a: _iso(a["ts"]), reverse=True)
        return {"head": head, "items": items, "cost": cost, "ship": ship, "info": info, "history": hist[:200]}


class _DeleteSt:
    """Lớp giao diện cho quick_delete gốc: popover / markdown -> bỏ qua, text_input -> mật khẩu từ Web Grid,
    button('🗑 Xoá') -> đã bấm (người dùng bấm 🗑️ Xác nhận xoá), error -> thu lại. Mọi thứ khác dùng đúng st gốc."""
    def __init__(self, real, password, msgs):
        self._real, self._pw, self._msgs = real, password, msgs

    def __getattr__(self, name): return getattr(self._real, name)

    def popover(self, *a, **k):
        import contextlib
        return contextlib.nullcontext(self)

    def markdown(self, *a, **k): return None
    def text_input(self, *a, **k): return self._pw
    def button(self, label="", *a, **k): return label == "🗑 Xoá"
    def error(self, body="", *a, **k): self._msgs.append(str(body))
    def rerun(self, *a, **k): return None


def delete(customer, number, user, password, supplier="", customer_po=""):
    """🗑 Xoá PO – po_delete_btn gốc chạy nguyên văn: PO khách (key="reg") hoặc PO NCC (supplier + customer_po, key="regncc", ~14596)."""
    ns = ensure()
    with LOCK:
        if not ns["safe_str"](user).strip(): raise ValueError("Thiếu tài khoản người xoá.")
        real = _login(ns, user)
        if not ns["can"]("danger"):
            return {"ok": False, "error": "Chỉ Giám đốc / Admin được xoá PO (như bản gốc)."}
        if not supplier:
            g = _find(ns, customer, number)
            if not g or g["source"] != "PO đã lưu":
                return {"ok": False, "error": f"Không thấy PO đã lưu {number} · {customer}."}
        msgs = []
        real.session_state.pop("_quick_delete_msg", None)
        ns["st"] = _DeleteSt(real, password or "", msgs)
        try:
            if supplier: ns["po_delete_btn"](customer, number, supplier, customer_po, key="regncc")
            else: ns["po_delete_btn"](g["customer"], g["number"], key="reg")
        finally:
            ns["st"] = real
            ns["audit_flush"]()
        done = real.session_state.pop("_quick_delete_msg", None)
        if done:
            return {"ok": True, "message": done, "backup_id": real.session_state.get("recovery_last_id")}
        return {"ok": False, "error": " · ".join(msgs) or "Chưa xoá (không có dòng PO nào khớp)."}
