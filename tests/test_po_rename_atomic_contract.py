"""Offline safety contract. Supabase staging E2E and live browser QA are separate gates."""
import ast
from pathlib import Path
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V6.sql").read_text(encoding="utf-8")
SRC = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")

class RenameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = ast.parse(SRC)
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in
                 ("rename_customer_po", "preview_rename_customer_po")]
        ns = {}
        exec(compile(ast.Module(body=funcs, type_ignores=[]), "po_rename_funcs", "exec"), ns)
        cls.funcs = ns

    def setUp(self):
        self.rpc = Mock()
        self.rpc.execute.return_value.data = {"dry_run": False, "rows": 3, "tables": {"db_customer_orders": 1}}
        self.client = Mock()
        self.client.rpc.return_value = self.rpc
        self.funcs.update({"_raw_supabase": self.client, "CURRENT_USER": {"username": "test-staging"},
                           "safe_str": str, "_bump": Mock(), "_RUN_CACHE": {}, "audit": Mock(),
                           "can": lambda permission: True})

    def test_linked_rename_uses_atomic_rpc_once(self):
        self.funcs["rename_customer_po"](" TEST ", " OLD ", " NEW ")
        self.client.rpc.assert_called_once_with("crm_rename_linked_customer_po",
            {"p_customer": "TEST", "p_old": "OLD", "p_new": "NEW",
             "p_actor": "test-staging", "p_dry_run": False})

    def test_preview_is_dry_run(self):
        self.rpc.execute.return_value.data = {"dry_run": True, "rows": 3}
        self.funcs["preview_rename_customer_po"]("TEST", "OLD", "NEW")
        self.client.rpc.assert_called_once_with("crm_rename_linked_customer_po",
            {"p_customer": "TEST", "p_old": "OLD", "p_new": "NEW",
             "p_actor": "test-staging", "p_dry_run": True})
        self.funcs["audit"].assert_not_called()

    def test_stock_only_keeps_legacy_rpc(self):
        self.funcs["rename_customer_po"]("TEST", "OLD", "NEW", stock_only=True)
        self.client.rpc.assert_called_once_with("crm_rename_unlinked_stock_po",
            {"p_customer": "TEST", "p_old": "OLD", "p_new": "NEW", "p_actor": "test-staging"})

    def test_same_or_blank_po_rejected(self):
        for old,new in [("ONE", "one"), ("", "NEW"), ("ONE", "")]:
            with self.assertRaises(ValueError):
                self.funcs["rename_customer_po"]("TEST", old, new)
        self.client.rpc.assert_not_called()

    def test_unknown_commit_not_reported_success(self):
        self.rpc.execute.return_value.data = {"dry_run": True}
        with self.assertRaises(RuntimeError):
            self.funcs["rename_customer_po"]("TEST", "OLD", "NEW")
        self.funcs["audit"].assert_not_called()

    def test_authorization_guard_on_preview_and_commit(self):
        self.funcs["can"] = lambda perm: False
        for f in ("rename_customer_po", "preview_rename_customer_po"):
            with self.assertRaises(PermissionError):
                self.funcs[f]("TEST", "OLD", "NEW")
        self.client.rpc.assert_not_called()

    def test_stock_only_keeps_current_permission_path(self):
        self.funcs["can"] = lambda perm: False
        self.funcs["rename_customer_po"]("TEST", "OLD", "NEW", stock_only=True)
        self.client.rpc.assert_called_once()

    def test_preview_requires_explicit_dry_run_receipt(self):
        self.rpc.execute.return_value.data = {"dry_run": False}
        with self.assertRaises(RuntimeError):
            self.funcs["preview_rename_customer_po"]("TEST", "OLD", "NEW")

    def test_sql_contracts_and_financial_protection(self):
        for required in ("SECURITY INVOKER", "pg_advisory_xact_lock", "LOCK TABLE",
            "FROM PUBLIC,anon,authenticated", "IF affected<>(result->>table_name)::int",
            "crm_po_change_log", "db_supplier_orders", "crm_company_expenses",
            "crm_customs_valuation_lines", "follow_key",
            "crm_tracking", "FROM public.crm_progress_events"):
            with self.subTest(required=required):
                self.assertIn(required, SQL)
        for forbidden in ("UPDATE public.crm_shared_history", "SET unit_price", "SET amount"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, SQL)

if __name__ == "__main__":
    unittest.main()
