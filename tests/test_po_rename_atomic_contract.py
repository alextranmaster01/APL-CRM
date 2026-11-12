"""Offline safety contract. Database E2E is separately mandatory before production."""
import ast
from pathlib import Path
import unittest
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]
SQL=(ROOT/'sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V4.sql').read_text()
SRC=(ROOT/'streamlit_app.py').read_text()

class RenameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree=ast.parse(SRC)
        functions=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('rename_customer_po','preview_rename_customer_po')]
        ns={}
        exec(compile(ast.Module(body=functions,type_ignores=[]),'rename_funcs','exec'),ns)
        cls.funcs=ns

    def setUp(self):
        self.rpc=Mock()
        self.rpc.execute.return_value.data={'dry_run':False,'rows':3,'tables':{'db_customer_orders':1}}
        self.client=Mock(); self.client.rpc.return_value=self.rpc
        self.funcs.update({'_raw_supabase':self.client, 'CURRENT_USER':{'username':'test-staging'},
            'safe_str':str,'_bump':Mock(),'_RUN_CACHE':{},'audit':Mock()})

    def test_linked_rename_uses_atomic_rpc_once(self):
        out=self.funcs['rename_customer_po'](' TEST ',' OLD ',' NEW ')
        self.assertEqual(out['rows'],3)
        self.client.rpc.assert_called_once_with('crm_rename_linked_customer_po',
             {'p_customer':'TEST','p_old':'OLD','p_new':'NEW','p_actor':'test-staging','p_dry_run':False})

    def test_preview_never_mutates(self):
        self.rpc.execute.return_value.data={'dry_run':True,'rows':3}
        self.funcs['preview_rename_customer_po']('TEST','OLD','NEW')
        self.client.rpc.assert_called_once_with('crm_rename_linked_customer_po',
             {'p_customer':'TEST','p_old':'OLD','p_new':'NEW','p_actor':'test-staging','p_dry_run':True})
        self.funcs['audit'].assert_not_called()

    def test_stock_only_uses_old_guarded_rpc(self):
        self.funcs['rename_customer_po']('TEST','OLD','NEW',stock_only=True)
        self.client.rpc.assert_called_once_with('crm_rename_unlinked_stock_po',
             {'p_customer':'TEST','p_old':'OLD','p_new':'NEW','p_actor':'test-staging'})

    def test_rejects_bad_po(self):
        for old,new in [('ONE','one'),('','NEW'),('ONE','')]:
            with self.assertRaises(ValueError): self.funcs['rename_customer_po']('TEST',old,new)
        self.client.rpc.assert_not_called()

    def test_unknown_result_not_reported_as_success(self):
        self.rpc.execute.return_value.data={'dry_run':True}
        with self.assertRaises(RuntimeError):self.funcs['rename_customer_po']('TEST','OLD','NEW')
        self.funcs['audit'].assert_not_called()

    def test_contract_rpc_transactions_and_security(self):
        self.assertIn('SECURITY INVOKER',SQL)
        self.assertIn('p_dry_run boolean DEFAULT true',SQL)
        self.assertIn('pg_advisory_xact_lock',SQL)
        self.assertIn('LOCK TABLE',SQL)
        self.assertIn('FROM PUBLIC,anon,authenticated',SQL)
        self.assertIn('IF affected<>(result->>table_name)::int',SQL)
        self.assertIn('crm_po_change_log',SQL)
        self.assertIn('db_supplier_orders',SQL)
        self.assertIn('crm_company_expenses',SQL)
        self.assertIn('crm_customs_valuation_lines',SQL)
        self.assertIn('crm_po_follow.follow_key',SQL)
        self.assertIn('crm_tracking',SQL)
        self.assertIn('order_type',SQL)
        self.assertNotIn('SET unit_price',SQL)
        self.assertNotIn('SET amount',SQL)

if __name__=='__main__': unittest.main()
