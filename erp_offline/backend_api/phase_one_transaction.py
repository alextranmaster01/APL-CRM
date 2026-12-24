"""Atomic phase-one writes for the local APL-CRM database."""
from contextlib import contextmanager
from pathlib import Path
import json
import logging
import re
from urllib.parse import urlparse

from fastapi import HTTPException
import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor

from master_sku_delta import sku_conflict

TABLES = frozenset({
    "crm_customers", "crm_suppliers", "crm_code_registry", "crm_purchases",
    "crm_stock_counts", "crm_stock_moves", "crm_items", "crm_misa_stock",
    "crm_audit", "crm_settings",
})


class PhaseOneTransaction:
    def __init__(self, cursor, ns, lock, generation):
        self.cursor = cursor
        self.ns = ns
        self.lock = lock
        self.generation = generation
        self.touched = set()

    def table(self, name):
        if name not in TABLES:
            raise ValueError("Bảng nằm ngoài giao dịch Đợt 1.")
        return sql.Identifier("public", name)

    def rows(self, table, filters=None):
        query = sql.SQL("SELECT *, xmin::text AS xmin FROM {}").format(self.table(table))
        filters = filters or {}
        if filters:
            query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(
                sql.SQL("{} = %s").format(sql.Identifier(key)) for key in filters
            )
        self.cursor.execute(query, tuple(filters.values()))
        return [dict(row) for row in self.cursor.fetchall()]

    def guard(self, table, operation, old=(), patch=None):
        self.ns["_PL"].check(table, operation, self.lock, old, patch)
        self.touched.add(table)

    def insert(self, table, row):
        self.guard(table, "insert", patch=[row])
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            self.table(table), sql.SQL(", ").join(map(sql.Identifier, row)),
            sql.SQL(", ").join(sql.Placeholder() for _ in row),
        )
        self.cursor.execute(query, tuple(row.values()))

    def update(self, table, row, patch):
        if not patch:
            return
        self.guard(table, "update", [row], patch)
        query = sql.SQL("UPDATE {} SET {} WHERE id = %s AND xmin = %s::xid").format(
            self.table(table),
            sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(key)) for key in patch),
        )
        self.cursor.execute(query, (*patch.values(), row["id"], row["xmin"]))
        if self.cursor.rowcount != 1:
            raise sku_conflict(row["id"])

    def delete_snapshot(self, row):
        table = "crm_misa_stock"
        self.guard(table, "delete", [row])
        self.cursor.execute(
            sql.SQL("DELETE FROM {} WHERE id = %s AND xmin = %s::xid").format(self.table(table)),
            (row["id"], row["xmin"]),
        )
        if self.cursor.rowcount != 1:
            raise sku_conflict(row["id"])

    def audit(self, action, table, detail):
        actor = self.ns["CURRENT_USER"]
        self.insert("crm_audit", {
            "ts": self.ns["datetime"].now().strftime("%Y-%m-%d %H:%M:%S"),
            "username": actor["username"], "role": actor["role"],
            "action": action, "tbl": table, "detail": detail[:500],
        })


def local_dsn():
    config = Path(__file__).resolve().parents[1] / "tools" / "postgrest.conf"
    match = re.search(r'^\s*db-uri\s*=\s*"([^"]+)"', config.read_text(encoding="utf-8-sig"), re.MULTILINE)
    dsn = match[1] if match else ""
    parsed = urlparse(dsn)
    if parsed.hostname not in ("localhost", "127.0.0.1") or parsed.path != "/apl_erp" or parsed.port not in (None, 5432):
        raise HTTPException(503, "Cần cấu hình PostgreSQL apl_erp cục bộ.")
    return dsn


@contextmanager
def phase_one_transaction(ns, *tables):
    """Use the local PostgreSQL connection for multi-table atomic writes."""
    generation = ns["_raw_supabase"].generation()
    if not isinstance(generation, str):
        raise HTTPException(503, "Không xác minh được phiên dữ liệu.")
    connection = None
    try:
        connection = psycopg2.connect(local_dsn(), connect_timeout=5)
        with connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("SET LOCAL ROLE service_role")
                cursor.execute("SET LOCAL lock_timeout = '5s'")
                cursor.execute("SELECT set_config('request.headers', %s, true)",
                               (json.dumps({"x-crm-recovery-generation": generation}),))
                cursor.execute("SELECT pg_advisory_xact_lock(hashtext('crm_rename_customer_po'))")
                cursor.execute("SELECT public.crm_recovery_generation() AS generation")
                if cursor.fetchone()["generation"] != generation:
                    raise sku_conflict("recovery")
                tx = PhaseOneTransaction(cursor, ns, None, generation)
                for table in sorted(set(tables) | {"crm_settings"}):
                    cursor.execute(sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(tx.table(table)))
                tx.lock = ns["_PL"].lock_date(tx.rows("crm_settings"))
                yield tx
        ns["_RUN_CACHE"].clear()
        for table in tx.touched - {"crm_audit"}:
            ns["_bump"](table)
    except psycopg2.Error as exc:
        if exc.pgcode in ("40001", "40P01", "55P03"):
            raise sku_conflict("transaction") from exc
        if exc.pgcode and exc.pgcode[:2] in ("22", "23"):
            raise HTTPException(422, "Dữ liệu không hợp lệ. Giao dịch đã được hoàn tác.") from exc
        logging.getLogger(__name__).error("Phase-one PostgreSQL failure: %s", exc.pgcode)
        raise HTTPException(503, "Không thể hoàn tất giao dịch PostgreSQL.") from exc
    finally:
        if connection is not None:
            connection.close()

