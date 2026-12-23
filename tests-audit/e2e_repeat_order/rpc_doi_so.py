"""RPC giả của DB trong RAM cho đổi số PO NCC: đổi đúng các cột app đọc. SQL thật được thử ở tests-audit/test_doi_so_po_tam_sql.py."""
import _ramdb as fake

COLS = (("db_supplier_orders", "po_number"), ("crm_tracking", "po_no"), ("crm_supplier_payments", "supplier_po"), ("crm_po_files", "supplier_po"))


class _Rpc:
    def __init__(self, db, a): self.db, self.a = db, a

    def execute(self):
        db, old, new, dry = self.db, self.a["p_old"], self.a["p_new"], self.a["p_dry_run"]
        rows = [(r, c) for t, c in COLS for r in db.get(t, []) if r.get(c) == old]
        if any(r.get(c) == new for t, c in COLS for r in db.get(t, [])): raise Exception({"message": "Số PO NCC mới đã có dữ liệu tại db_supplier_orders"})
        served = any(r.get("qty_received") for r, _ in rows)
        sup = next((r["supplier"] for r in db["db_supplier_orders"] if r["po_number"] == old), "")
        if not dry:
            for r, c in rows: r[c] = new
            db.setdefault("crm_supplier_po_change_log", []).append({"id": len(db.get("crm_supplier_po_change_log", [])) + 1, "old_po": old, "new_po": new, "supplier": sup,
                                                                    "actor": self.a["p_actor"], "reason": self.a["p_approved_reason"]})
        return type("R", (), {"data": {"dry_run": dry, "rows": len(rows), "served": served, "tables": {}}})()


def install(client):
    other = client.rpc
    client.rpc = lambda name, args=None, **k: _Rpc(client.db, args) if name == "crm_rename_supplier_po_v1" else other(name, args, **k)
    client.db.setdefault("crm_supplier_po_change_log", [])


def password(db, pw):
    import hashlib
    h = f"pbkdf2$1$00${hashlib.pbkdf2_hmac('sha256', pw.encode(), b'00', 1).hex()}"
    for u in db["crm_users"]: u["pw_hash"] = h
