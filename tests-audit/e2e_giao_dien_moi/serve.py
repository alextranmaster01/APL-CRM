"""Server RAM (không ra mạng) cho test giao diện mới staging vs main, cùng 1 bộ dữ liệu chuỗi đủ.
Chạy: APP=<đường dẫn streamlit_app.py> TZ=ICT-7 streamlit run tests-audit/e2e_giao_dien_moi/serve.py --server.port 8601 --server.headless true
Đăng nhập: ?s=tok-audit_gd"""
import os, sys, runpy
APP = os.environ.get("APP") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "streamlit_app.py")
R = os.path.dirname(os.path.abspath(APP)); S = os.path.dirname(os.path.abspath(__file__)) + "/.."
sys.path[:0] = [R, os.path.abspath(S)]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    import copy as _cp, hashlib as _hl
    def rpc(self):   # xoá/khôi phục giống RPC thật crm_recover_data (bản chụp trước khi xoá -> khôi phục trả lại)
        bk = db.setdefault("crm_data_backups", [])
        if self.name == "crm_recovery_generation": return fake.Res("g-" + ",".join(f"{b['id']}{b.get('restored_at') or ''}" for b in bk))
        if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
        if self.name == "crm_recover_data":
            a = self.args
            if a["p_action"] == "delete":
                plan = a["p_plan"]; before = {t: _cp.deepcopy(v) for t, v in db.items() if t not in ("crm_data_backups", "__cols__")}
                for t, rows in plan.get("deletes", {}).items(): db[t] = [r for r in db.get(t, []) if r not in rows]
                for t, rows in plan.get("updates", {}).items():
                    for u in rows:
                        if u["before"] in db.get(t, []): db[t][db[t].index(u["before"])] = _cp.deepcopy(u["after"])
                bk.append(dict(id=a["p_id"], created_at="2026-11-21T10:00:00", actor=a.get("p_actor"), scope=plan.get("scope"), restored_at=None, plan=plan, _before=before))
                return fake.Res(dict(id=a["p_id"]))
            b = next(x for x in bk if x["id"] == a["p_id"])
            for t, v in b["_before"].items(): db[t] = _cp.deepcopy(v)
            b["restored_at"] = "2026-11-21T10:05:00"; return fake.Res(dict(id=a["p_id"], restored=True))
        fake.WRITES.append(("rpc", self.name, 0))
        raise Exception(f"rpc {self.name} không có trong bản giả")
    _salt = "ab" * 8   # mật khẩu audit_gd = test123 (để thử xoá / khôi phục)
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = f"pbkdf2$200000${_salt}${_hl.pbkdf2_hmac('sha256', b'test123', _salt.encode(), 200000).hex()}"
    fake.RPC.execute = rpc
    _ex = fake.Q.execute
    def _ex2(self):   # DB thật: winrate_row_id NOT NULL (identity) -> bản giả tự cấp khi ghi
        if self.t == "crm_quotations_log" and self.op in ("insert", "upsert"):
            rows = self.payload if isinstance(self.payload, list) else [self.payload]; n = max([r.get("winrate_row_id") or 0 for r in self.db.get(self.t, [])] + [0])
            self.payload = [dict(r, winrate_row_id=r.get("winrate_row_id") or n + i + 1) for i, r in enumerate(rows)]
        return _ex(self)
    fake.Q.execute = _ex2
    K = [("KH-AN", "CTY AN"), ("KH-BINH", "CTY BINH"), ("KH-CUONG", "CTY CUONG")]
    N = [("NCC-SZ", "SHENZHEN ABC"), ("NCC-OM", "OMRON VN")]
    db["crm_customers"] = [{"id": i + 1, "short_name": s, "eng_name": n + " CO LTD", "vn_name": n, "address_1": "KCN Yên Phong", "contact_person": "Mr A",
                            "phone": "0900", "tax_code": f"01000{i}", "payment_term": "30 days", "cust_code": s[3:6]} for i, (s, n) in enumerate(K)]
    db["crm_suppliers"] = [{"id": i + 1, "short_name": s, "eng_name": n, "vn_name": n, "address_1": "Shenzhen", "contact_person": "Ms B",
                            "phone": "+86", "payment_term": "T/T 50/50", "supp_code": s[4:]} for i, (s, n) in enumerate(N)]
    items = [(f"ITM-{j:02d}", ["Cảm biến", "Motor", "Vòi phun", "Xi lanh", "Van khí"][j % 5], f"Spec {j}") for j in range(1, 13)]
    db["crm_purchases"] = [{"id": 100 + j, "no": str(j), "item_code": c_, "item_name": n, "specs": s, "qty": 1 + j % 3, "buying_price_rmb": 100 + 10 * j,
                            "total_buying_price_rmb": (100 + 10 * j) * (1 + j % 3), "exchange_rate": 3600, "buying_price_vnd": (100 + 10 * j) * 3600,
                            "total_buying_price_vnd": (100 + 10 * j) * 3600 * (1 + j % 3), "leadtime": "30", "supplier_name": N[j % 2][0], "type": "Spare part",
                            "nuoc": "CN", "customer": K[j % 3][0], "po_no": f"PO-{K[j % 3][0]}-1", "po_date": "2026-11-10"} for j, (c_, n, s) in enumerate(items, 1)]
    co, so, trk, fol, hist, pay, spay = [], [], [], [], [], [], []
    for k, (cu, _) in enumerate(K):
        po = f"PO-{cu}-1"; spo = f"S-{cu}-1"; sup = N[k % 2][0]; tot = 0
        for j, (ic, nm, sp) in enumerate(items[k * 3:k * 3 + 3]):
            q = 2 + j; up = 1500000 + 100000 * j; tot += q * up; lk = f"lk{k}{j}"
            co.append({"id": 500 + k * 10 + j, "po_number": po, "customer": cu, "order_date": "10/11/2026", "item_code": ic, "item_name": nm, "specs": sp,
                       "qty": q, "unit_price": up, "total_price": q * up, "eta": "10/12/2026", "category": "Spare part", "created_by": "audit_gd",
                       "quote_ref": f"BG-{cu}-1", "has_logo": "Không logo", "customs_method": "OZ", "line_key": lk})
            so.append({"id": 600 + k * 10 + j, "po_number": spo, "supplier": sup, "order_date": "10/11/2026", "item_code": ic, "item_name": nm, "specs": sp,
                       "qty": q, "buying_price_rmb": 200, "total_rmb": 200 * q, "exchange_rate": 3600, "buying_price_vnd": 720000, "total_vnd": 720000 * q,
                       "eta": "10/12/2026", "customer_po": po, "customer": cu, "leadtime": "30", "has_logo": "Không logo", "customs_method": "OZ", "line_key": lk})
            fol.append({"id": 700 + k * 10 + j, "follow_key": f"fk{k}{j}", "source": "CRM", "po_no": po, "customer": cu, "po_date": "2026-11-10",
                        "deadline": "2026-12-10", "item_code": ic, "item_name": nm, "qty": q, "unit_price": up, "amount": q * up, "status": "open"})
            hist.append({"id": 800 + k * 10 + j, "history_id": f"PO_{po}_{j}", "date": "2026-11-10", "quote_no": po, "customer": cu, "item_code": ic,
                         "qty": q, "unit_price": up, "total_price_vnd": q * up, "profit_vnd": int(q * up * 0.2), "config_data": "{}"})
        trk += [{"id": 900 + 2 * k, "po_no": po, "partner": cu, "status": "Ordered", "order_type": "KH", "last_update": "10/11/2026", "eta": "10/12/2026"},
                {"id": 901 + 2 * k, "po_no": spo, "partner": sup, "status": ["Ordered", "Shipping", "Arrived"][k], "order_type": "NCC", "last_update": "10/11/2026", "eta": "10/12/2026"}]
        pay.append({"id": 950 + k, "po_no": po, "invoice_no": "", "partner": cu, "payment_status": "Đợi xuất hóa đơn", "eta_payment": "", "delivered_date": "12/11/2026", "amount": tot, "source": "giao hàng"})
        spay.append({"id": 980 + k, "supplier_po": spo, "supplier": sup, "customer": cu, "customer_po": po, "stage": "Trả 100%", "percent": 100, "currency": "RMB",
                     "amount_fc": 600 * 3, "amount_vnd_est": 600 * 3 * 3600, "due_date": "15/11/2026", "status": "Chờ trả", "created_by": "audit_gd"})
    db["db_customer_orders"], db["db_supplier_orders"], db["crm_tracking"], db["crm_po_follow"] = co, so, trk, fol
    db["crm_shared_history"], db["crm_payments"], db["crm_supplier_payments"] = hist, pay, spay
    db["crm_quotations_log"] = [{"id": 1000 + i, "history_id": f"BG-{cu}-1_{i}", "date": "2026-11-05", "quote_no": f"BG-{cu}-1", "customer": cu,
                                 "item_code": items[i][0], "item_name": items[i][1], "specs": items[i][2], "qty": 2, "unit_price": 1500000,
                                 "total_price_vnd": 3000000, "profit_vnd": 600000, "buying_price_rmb": 200, "exchange_rate": 3600, "winrate_row_id": 1000 + i, "config_data": "{}"} for i, (cu, _) in enumerate(K)]
from streamlit.runtime.scriptrunner import script_runner as _sr
if not getattr(_sr.ScriptRunner, "_cnt_ok", False):   # đếm số lần chạy (full + fragment) -> /tmp/claude-0/run/runs_<port>.log
    _orig = _sr.ScriptRunner._run_script; _sr.ScriptRunner._cnt_ok = True
    def _cnt(self, rerun_data, *a, **k):
        try:
            frag = bool(getattr(rerun_data, "fragment_id_queue", None))
            open(os.environ.get("RUNLOG", "/tmp/claude-0/run/runs.log"), "a").write(("F" if frag else "R") + "\n")
        except Exception: pass
        return _orig(self, rerun_data, *a, **k)
    _sr.ScriptRunner._run_script = _cnt
runpy.run_path(APP, run_name="__main__")
