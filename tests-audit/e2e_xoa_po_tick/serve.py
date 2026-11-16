"""Server giả cho e2e "Xoá PO bằng tick": KH AN / AN-1, AN-2 + PO NCC NCC-AN-1 (cha AN-1) + tracking.
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_xoa_po_tick/serve.py --server.port 8598 --server.headless true"""
import os, sys, runpy, hashlib, uuid, copy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); S = R + "/tests-audit"; sys.path[:0] = [R, S]; os.chdir(R)
import _ramdb as fake, supabase
supabase.create_client = fake.create_client
c = fake.create_client(); db = c.db
if not getattr(c, "_seeded", False):
    c._seeded = True
    h = lambda pw, salt="s4lt", it=1000: f"pbkdf2${it}${salt}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt.encode(), it).hex()}"
    for u in db["crm_users"]:
        if u["username"] == "audit_gd": u["pw_hash"] = h("pw123")
    for po in ("AN-1", "AN-2"):
        db.setdefault("db_customer_orders", []).extend({"id": 7000 + len(db["db_customer_orders"]), "customer": "KH AN", "po_number": po,
            "order_date": "2026-11-11", "item_code": f"IT{i}", "item_name": f"Hàng {i}", "qty": 1, "unit_price": 1000000} for i in range(2))
    db.setdefault("db_supplier_orders", []).append({"id": 8001, "customer": "KH AN", "customer_po": "AN-1", "supplier": "NCC AN", "po_number": "NCC-AN-1",
        "item_code": "IT0", "item_name": "Hàng 0", "qty": 1, "total_vnd": 500000, "order_date": "2026-11-11"})
    db.setdefault("crm_tracking", []).extend([{"id": 9001, "order_type": "KH", "partner": "KH AN", "po_no": "AN-2", "status": "Ordered"},
                                             {"id": 9002, "order_type": "NCC", "partner": "NCC AN", "po_no": "NCC-AN-1", "status": "Ordered"}])
    db.setdefault("crm_data_backups", [])
    def rpc(self):
        if self.name == "crm_recovery_generation": return fake.Res("ram-%d" % len(db["crm_data_backups"]))
        if self.name == "crm_recovery_locked_documents": return fake.Res([])
        a = self.args or {}
        if self.name == "crm_recover_data" and a["p_action"] == "delete":
            plan = a["p_plan"]; snap = {}
            for t, rows in plan["deletes"].items():
                ids = {str(r.get("id")) for r in rows}
                snap[t] = [r for r in db.get(t, []) if str(r.get("id")) in ids]
                db[t] = [r for r in db.get(t, []) if str(r.get("id")) not in ids]
            db["crm_data_backups"].append({"id": a["p_id"], "created_at": "2026-11-14 11:00", "actor": a["p_actor"], "scope": plan["scope"], "restored_at": None, "plan": {"identity": plan.get("identity")}, "snap": snap})
            return fake.Res({"id": a["p_id"]})
        if self.name == "crm_recover_data" and a["p_action"] == "restore":
            b = next(x for x in db["crm_data_backups"] if x["id"] == a["p_id"])
            for t, rows in b["snap"].items(): db.setdefault(t, []).extend(copy.deepcopy(rows))
            b["restored_at"] = "2026-11-14 11:05"; return fake.Res({"restored": True})
        raise Exception(f"rpc {self.name} không có trong bản giả")
    fake.RPC.execute = rpc
runpy.run_path(os.environ.get("APP", R + "/streamlit_app.py"), run_name="__main__")
