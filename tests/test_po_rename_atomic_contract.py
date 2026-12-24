"""Offline safety contract. Database E2E is separately mandatory before production."""
import ast
from pathlib import Path
import unittest
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]
SQL=(ROOT/'sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V8.sql').read_text(encoding='utf-8')
SRC=(ROOT/'streamlit_app.py').read_text(encoding='utf-8')

class RenameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree=ast.parse(SRC)
        functions=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('rename_customer_po','preview_rename_customer_po','is_customer_po','rename_target_taken','can_rename_po','po_register_key')]
        ns={}
        exec(compile(ast.Module(body=functions,type_ignores=[]),'rename_funcs','exec'),ns)
        cls.funcs=ns

    def setUp(self):
        self.rpc=Mock()
        self.rpc.execute.return_value.data={'dry_run':False,'rows':3,'tables':{'db_customer_orders':1}}
        self.client=Mock(); self.client.rpc.return_value=self.rpc
        self.client.table.return_value.select.return_value.ilike.return_value.execute.return_value.data=[{'customer':' test ','po_number':'old '}]
        self.funcs.update({'_raw_supabase':self.client, 'CURRENT_USER':{'username':'test-staging'},
            '_read_table': lambda t: self.orders,
            'safe_str':str,'_bump':Mock(),'_RUN_CACHE':{},'audit':Mock(), 'can': lambda x: True, 'is_director': lambda: True})

    orders = []

    def test_creator_replaces_only_own_temporary_number(self):
        # 23/12 anh Alex: người tạo PO tự thay số tạm của mình; mọi trường hợp khác vẫn cần Admin/Giám đốc.
        self.funcs['can'] = lambda x: False
        mine = {'customer':'TEST','po_number':'TAM-1','created_by':'test-staging'}
        self.orders = [mine]
        self.client.table.return_value.select.return_value.ilike.return_value.execute.return_value.data=[mine]
        self.funcs['rename_customer_po']('TEST','TAM-1','PO-9')
        self.assertEqual(self.client.rpc.call_args[0][0],'crm_rename_linked_customer_po_v8')
        for rows, old in (([mine, {**mine,'created_by':'other'}],'TAM-1'), ([{**mine,'po_number':'PO-1'}],'PO-1'), ([],'TAM-1')):
            self.orders = rows
            self.client.table.return_value.select.return_value.ilike.return_value.execute.return_value.data=[{**mine,'po_number':old}]
            self.client.rpc.reset_mock()
            with self.assertRaises(PermissionError): self.funcs['rename_customer_po']('TEST',old,'PO-9')
            with self.assertRaises(PermissionError): self.funcs['preview_rename_customer_po']('TEST',old,'PO-9')
            self.client.rpc.assert_not_called()

    def test_linked_rename_uses_atomic_rpc_once(self):
        out=self.funcs['rename_customer_po'](' TEST ',' OLD ',' NEW ')
        self.assertEqual(out['rows'],3)
        self.client.rpc.assert_called_once_with('crm_rename_linked_customer_po_v8',
             {'p_customer':'TEST','p_old':'OLD','p_new':'NEW','p_actor':'test-staging','p_dry_run':False,'p_approved_reason':None})

    def test_preview_never_mutates(self):
        self.rpc.execute.return_value.data={'dry_run':True,'rows':3}
        self.funcs['preview_rename_customer_po']('TEST','OLD','NEW')
        self.client.rpc.assert_called_once_with('crm_rename_linked_customer_po_v8',
             {'p_customer':'TEST','p_old':'OLD','p_new':'NEW','p_actor':'test-staging','p_dry_run':True,'p_approved_reason':None})
        self.funcs['audit'].assert_not_called()

    def test_auto_route_customer_po_never_uses_stock_rpc(self):
        # Lỗi cũ: PO khách đã liên kết bị gọi RPC kho -> P0001 sau khi bấm Lưu.
        self.funcs['rename_customer_po']('TEST','OLD','NEW',stock_only=None)
        self.assertEqual(self.client.rpc.call_args[0][0],'crm_rename_linked_customer_po_v8')

    def test_auto_route_stock_only_when_no_customer_po(self):
        self.client.table.return_value.select.return_value.ilike.return_value.execute.return_value.data=[{'customer':'OTHER','po_number':'OLD'}]
        self.funcs['rename_customer_po']('TEST','OLD','NEW')
        self.assertEqual(self.client.rpc.call_args[0][0],'crm_rename_unlinked_stock_po')

    def test_served_reason_passed_and_role_checked(self):
        self.funcs['rename_customer_po']('TEST','OLD','NEW',reason='Khách gửi lại PO đúng số')
        self.assertEqual(self.client.rpc.call_args[0][1]['p_approved_reason'],'Khách gửi lại PO đúng số')
        self.funcs['is_director'] = lambda: False
        with self.assertRaisesRegex(PermissionError,'Giám đốc'):
            self.funcs['rename_customer_po']('TEST','OLD','NEW',reason='Khách gửi lại PO đúng số')

    def test_v8_served_contract(self):
        self.assertIn("u.role='Giám đốc'", SQL)
        self.assertIn("length(reason) < 10", SQL)
        self.assertIn("e.key not in (''po_no'',''follow_key'')", SQL)
        self.assertIn(",reason,served)", SQL)

    def test_ui_has_no_direct_stock_rpc_call(self):
        self.assertEqual(SRC.count('"crm_rename_unlinked_stock_po"'),1)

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

    def test_linked_rename_role_guard(self):
        self.funcs['can'] = lambda perm: False
        for name in ('rename_customer_po', 'preview_rename_customer_po'):
            with self.assertRaisesRegex(PermissionError, 'Admin/Giám đốc'):
                self.funcs[name]('TEST', 'OLD', 'NEW')
        self.client.rpc.assert_not_called()

    def test_stock_only_keeps_existing_permission_route(self):
        self.funcs['can'] = lambda perm: False
        self.funcs['rename_customer_po']('TEST','OLD','NEW',stock_only=True)
        self.client.rpc.assert_called_once()

    def test_preview_requires_dry_run_confirmation(self):
        self.rpc.execute.return_value.data = {'dry_run':False}
        with self.assertRaisesRegex(RuntimeError, 'xem trước'):
            self.funcs['preview_rename_customer_po']('TEST','OLD','NEW')

    def test_history_identity_and_snapshot_contract(self):
        self.assertIn('["crm_shared_history", "customer", "quote_no"]',SQL)
        self.assertNotIn('UPDATE public.crm_shared_history SET config_data',SQL)
        self.assertIn('FROM public.crm_progress_events',SQL)

    def test_preview_validates_follow_keys_before_returning(self):
        self.assertLess(SQL.index('IF NOT matched_key THEN'), SQL.index("'dry_run',true"))
        self.assertIn("PO đã giao/đã giao một phần", SQL)

    def test_collision_check_is_not_conditional_on_old_rows(self):
        checks = SQL.split('-- Exact old/customer matching only.', 1)[1].split('-- Prevent silently', 1)[0]
        self.assertNotIn('IF matched>0 THEN', checks)
        self.assertIn('INTO affected USING c,n;', checks)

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
