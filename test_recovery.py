import unittest
from copy import deepcopy
from crm_recovery import TABLES,plan_delete

class RecoveryPlanTests(unittest.TestCase):
    def setUp(self):
        self.db={t:[] for t in TABLES}
        self.db['db_customer_orders']=[dict(id=1,customer='ACME',po_number='P-1'),dict(id=2,customer='OTHER',po_number='P-1')]
        self.db['db_supplier_orders']=[dict(id=10,customer='ACME',customer_po='P-1',supplier='SUP',po_number='S-1'),dict(id=20,customer='OTHER',customer_po='P-1',supplier='SUP2',po_number='S-2')]
        self.identity={'customer':'ACME','po_number':'P-1'}
    def plan(self,scope='customer_po',identity=None):return plan_delete(lambda t:self.db[t],scope,identity or self.identity)
    def test_po_delete_cross_tab_and_no_cross_customer(self):
        for t,row in [('crm_purchases',dict(id=3,customer='ACME',po_no='P-1')),('crm_documents',dict(id=4,customer='ACME',po_no='P-1')),('crm_supplier_payments',dict(id=5,customer='ACME',customer_po='P-1',supplier='SUP',supplier_po='S-1')),('crm_tracking',dict(id=6,partner='SUP',po_no='S-1',order_type='NCC')),('crm_po_registry',dict(po_uid='u',customer_key='acme',current_po='P-1')),('crm_po_aliases',dict(po_uid='u',alias_po='OLD')),('crm_po_quote_links',dict(id=7,po_uid='u',stock_ids=[3]))]:self.db[t].append(row)
        p=self.plan()
        self.assertEqual([r['id'] for r in p['deletes']['db_customer_orders']],[1])
        self.assertEqual([r['id'] for r in p['deletes']['db_supplier_orders']],[10])
        for t in ['crm_purchases','crm_supplier_payments','crm_tracking','crm_po_aliases','crm_po_quote_links']:self.assertIn(t,p['deletes'])
        self.assertTrue(p['updates']['crm_documents'][0]['after']['deleted'])
        self.assertLess(p['order'].index('crm_po_aliases'),p['order'].index('crm_po_registry'))
        self.assertLess(p['order'].index('db_supplier_orders'),p['order'].index('db_customer_orders'))
    def test_shared_shipment_blocks_partial_deletion(self):
        self.db['crm_shipments']=[dict(id=30)]
        self.db['crm_shipment_lines']=[dict(id=31,shipment_id=30,supplier_order_id=10),dict(id=32,shipment_id=30,supplier_order_id=20)]
        with self.assertRaisesRegex(ValueError,'dùng chung'):self.plan()
    def test_full_shared_group_can_be_deleted_and_ordered(self):
        self.db['crm_shipments']=[dict(id=30)]
        self.db['crm_shipment_lines']=[dict(id=31,shipment_id=30,supplier_order_id=10),dict(id=32,shipment_id=30,supplier_order_id=20)]
        p=self.plan(identity={'orders':[self.identity,{'customer':'OTHER','po_number':'P-1'}]})
        self.assertEqual(len(p['deletes']['crm_shipment_lines']),2)
        self.assertLess(p['order'].index('crm_shipment_lines'),p['order'].index('crm_shipments'))
    def test_shared_declaration_blocks_partial_deletion(self):
        self.db['crm_customs_decl']=[dict(id=30,decl_no='D',supplier_pos='S-1, S-2')]
        with self.assertRaisesRegex(ValueError,'dùng chung'):self.plan()
    def test_whole_declaration_and_lines_are_deleted(self):
        self.db['crm_customs_decl']=[dict(id=30,decl_no='D',supplier_pos='S-1')]
        self.db['crm_customs_lines']=[dict(id=31,decl_no='D',supplier_po='S-1')]
        p=self.plan()
        self.assertIn('crm_customs_decl',p['deletes']);self.assertIn('crm_customs_lines',p['deletes'])
    def test_read_error_is_not_treated_as_empty(self):
        def read(t):
            if t=='crm_documents':raise ConnectionError('offline')
            return self.db[t]
        with self.assertRaises(ConnectionError):plan_delete(read,'customer_po',self.identity)
    def test_all_eight_tab_resets_are_available(self):
        for scope in ['warehouse','quotes','po','tracking','documents','projects','delivery','master']:
            with self.subTest(scope=scope):self.assertEqual(self.plan(scope)['scope'],scope)
    def test_quote_reset_preserves_po_cost_history(self):
        self.db['crm_shared_history']=[dict(id=5,customer='ACME',quote_no='P-1')]
        self.assertNotIn('crm_shared_history',self.plan('quotes')['deletes'])
    def test_stock_delete_cleans_links_without_deleting_po(self):
        self.db['crm_purchases']=[dict(id=3,customer='ACME',po_no='P-1')]
        self.db['crm_po_quote_links']=[dict(id=4,stock_ids=[3,9])]
        p=self.plan('warehouse')
        self.assertNotIn('db_customer_orders',p['deletes'])
        self.assertEqual(p['updates']['crm_po_quote_links'][0]['after']['stock_ids'],[9])
    def test_null_id_quote_rows_are_snapshotted(self):
        self.db['crm_quotations_log']=[dict(id=None,customer='ACME',quote_no='Q')]
        self.assertEqual(len(self.plan('quotes')['deletes']['crm_quotations_log']),1)
    def test_punctuation_is_significant(self):
        self.db['db_customer_orders'].append(dict(id=9,customer='ACME',po_number='P1'))
        self.assertEqual(len(self.plan()['deletes']['db_customer_orders']),1)
    def test_baseline_and_original_not_mutated_by_plan(self):
        before=deepcopy(self.db);p=self.plan()
        self.assertEqual(self.db,before)
        p['deletes']['db_customer_orders'][0]['customer']='Changed'
        self.assertEqual(self.db,before)
    def test_po_refs_removed_without_erasing_other_project_orders(self):
        self.db['crm_projects']=[dict(id=3,customer_name='ACME',po_refs='P-1, P2',quote_refs='Q')]
        p=self.plan()
        self.assertEqual(p['updates']['crm_projects'][0]['after']['po_refs'],'P2')
    def test_supplier_po_does_not_delete_customer_parent(self):
        p=self.plan('supplier_po',dict(customer='ACME',customer_po='P-1',supplier='SUP',po_number='S-1'))
        self.assertNotIn('db_customer_orders',p['deletes'])

    def test_ambiguous_declaration_customer_po_is_blocked(self):
        self.db['crm_customs_decl']=[dict(id=4,decl_no='OTHER-D',customer_pos='P-1')]
        with self.assertRaisesRegex(ValueError,'trùng'):self.plan()
    def test_semicolon_shared_document_blocks_single_po(self):
        self.db['db_customer_orders'].append(dict(id=8,customer='ACME',po_number='P2'))
        self.db['crm_documents']=[dict(id=9,customer='ACME',po_no='P-1; P2',deleted=False)]
        with self.assertRaisesRegex(ValueError,'dùng chung'):self.plan()
    def test_semicolon_shared_document_whole_group_is_trashed(self):
        self.db['db_customer_orders'].append(dict(id=8,customer='ACME',po_number='P2'))
        self.db['crm_documents']=[dict(id=9,customer='ACME',po_no='P-1; P2',deleted=False)]
        p=self.plan(identity={'orders':[self.identity,{'customer':'ACME','po_number':'P2'}]})
        self.assertTrue(p['updates']['crm_documents'][0]['after']['deleted'])
    def test_shared_supplier_group_without_tracking_is_blocked(self):
        self.db['db_supplier_orders'].append(dict(id=30,customer='OTHER',customer_po='P2',supplier='SUP',po_number='S-1'))
        self.db['crm_supplier_payments']=[dict(id=31,customer='ACME',customer_po='P-1',supplier='SUP',supplier_po='S-1',amount_fc=100)]
        with self.assertRaisesRegex(ValueError,'dùng chung'):self.plan()
    def test_unrelated_project_whitespace_is_not_rewritten(self):
        self.db['crm_projects']=[dict(id=9,customer_name='OTHER',po_refs=' P2 ,  P3 ',quote_refs=' Q ')]
        self.assertNotIn('crm_projects',self.plan()['updates'])

if __name__=='__main__':unittest.main()

