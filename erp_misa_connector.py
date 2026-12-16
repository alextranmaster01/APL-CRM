"""AMIS staging Phase 1: validate delivery drafts and simulate a durable outbox.

No MISA endpoints, credentials, or live posting are implemented. SQLite is a
local reference store, not the shared production queue. Never use its simulated
status as evidence of accounting.
"""
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
import sqlite3

VERSION = "apl.misa.delivery.v1"


class DraftError(ValueError):
    pass


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise DraftError(f"Missing {name}")
    return value.strip()


def _quantity(value):
    try:
        q = Decimal(str(value))
        if not q.is_finite() or q <= 0 or q.adjusted() > 15 or q.as_tuple().exponent < -9:
            raise DraftError("Invalid quantity")
        return format(q, "f").rstrip("0").rstrip(".") if "." in format(q, "f") else format(q, "f")
    except (InvalidOperation, ValueError) as exc:
        raise DraftError("Invalid quantity") from exc


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def prepare_delivery(row, *, tenant, customer_code, sku_code, warehouse_code, unit_code):
    """Explicitly mapped existing ERP delivery row; no inferred accounting entry."""
    source = _required(row.get("Khóa dòng ERP"), "ERP source line")
    entity = _required(row.get("Pháp nhân ERP"), "ERP entity")
    try:
        day = date.fromisoformat(str(row.get("Ngày giao"))).isoformat()
    except ValueError as exc:
        raise DraftError("Invalid delivery date") from exc
    if str(row.get("Số CT MISA") or "").strip():
        raise DraftError("Already linked to MISA; reconcile instead")
    draft = {
        "version": VERSION,
        "tenant": _required(tenant, "AMIS dataset"),
        "entity": entity,
        "source_key": source,
        "delivery_date": day,
        "delivery_ref": _required(row.get("Mã đợt ERP"), "delivery ref"),
        "po_ref": _required(row.get("PO khách"), "PO ref"),
        "customer_code": _required(customer_code, "AMIS customer"),
        "sku_code": _required(sku_code, "AMIS SKU"),
        "warehouse_code": _required(warehouse_code, "AMIS warehouse"),
        "unit_code": _required(unit_code, "AMIS unit"),
        "quantity": _quantity(row.get("SL giao đợt này")),
    }
    return draft


class SimulationOutbox:
    """Durable simulation only. All state transitions are transactional.
    Ambiguous outcome is terminal until verified manually; never automatically replay.
    """
    def __init__(self, path):
        self.path = str(path)
        if self.path == ":memory:":
            raise ValueError("Use a persistent simulation database")
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS simulation_outbox (
                source_key TEXT PRIMARY KEY, payload TEXT NOT NULL, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('pending','approved','simulating','simulated','uncertain')),
                approved_by TEXT, result_ref TEXT
            )""")

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def register(self, draft):
        fields = {"version", "tenant", "entity", "source_key", "delivery_date", "delivery_ref",
                  "po_ref", "customer_code", "sku_code", "warehouse_code", "unit_code", "quantity"}
        if set(draft) != fields or draft["version"] != VERSION:
            raise DraftError("Unsupported draft contract")
        for key in fields:
            if _required(draft[key], key) != draft[key]:
                raise DraftError("Noncanonical draft field")
        try:
            if date.fromisoformat(draft["delivery_date"]).isoformat() != draft["delivery_date"]:
                raise ValueError()
        except ValueError as exc:
            raise DraftError("Invalid delivery date") from exc
        if _quantity(draft["quantity"]) != draft["quantity"]:
            raise DraftError("Noncanonical quantity")
        # Source key must be a stable ID shared across Python/Rust migrations.
        # Uniqueness does not include the proposed destination: remapping must
        # trigger conflict, not silently create a second entry.
        key = draft["source_key"]
        payload = canonical_json(draft)
        fp = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT payload FROM simulation_outbox WHERE source_key=?", (key,)).fetchone()
            if existing:
                if existing[0] != payload:
                    raise DraftError("Source already registered with changed data; reconcile")
                return key
            db.execute("INSERT INTO simulation_outbox(source_key,payload,fingerprint,state) VALUES(?,?,?,'pending')",
                       (key, payload, fp))
        return key

    def get(self, key):
        with closing(self._connect()) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM simulation_outbox WHERE source_key=?", (key,)).fetchone()
            return dict(row) if row else None

    def _transition(self, key, before, after, *, actor=None, result=None):
        with closing(self._connect()) as db, db:
            changed = db.execute(
                "UPDATE simulation_outbox SET state=?, approved_by=COALESCE(?,approved_by), "
                "result_ref=COALESCE(?,result_ref) WHERE source_key=? AND state=?",
                (after, actor, result, key, before),
            ).rowcount
            if changed != 1:
                raise DraftError("Invalid or duplicate transition")

    def approve(self, key, actor):
        self._transition(key, "pending", "approved", actor=_required(actor, "simulated approver"))

    def claim(self, key):
        self._transition(key, "approved", "simulating")

    def finish(self, key, *, success):
        if not isinstance(success, bool):
            raise DraftError("Explicit simulation outcome required")
        # Result reference is explicitly synthetic, never a MISA voucher ID.
        result = "SIM:" + hashlib.sha256(key.encode("utf-8")).hexdigest() if success else None
        self._transition(key, "simulating", "simulated" if success else "uncertain", result=result)
