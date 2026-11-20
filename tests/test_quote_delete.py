"""20/11 Xoá 1 phiên bản báo giá (scope 'quote') qua planner xoá có bản chụp."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crm_recovery import TABLES, plan_delete


class QuoteDeletePlanTests(unittest.TestCase):
    def setUp(self):
        self.db = {t: [] for t in TABLES}
        self.db['crm_quotations_log'] = [
            dict(id=1, history_id='H1', date='2026-11-18', customer='ACME', quote_no='BG-1', item_code='A', created_by='an'),
            dict(id=2, history_id='H1', date='2026-11-18', customer='ACME', quote_no='BG-1', item_code='B', created_by='an'),
            dict(id=3, history_id='H2', date='2026-11-19', customer='ACME', quote_no='BG-1-R1', item_code='A', created_by='an'),
            dict(id=4, history_id='H3', date='2026-11-18', customer='OTHER', quote_no='BG-1', item_code='A', created_by='binh'),
            dict(id=5, history_id='IMP-9', date='2026-11-18', customer='ACME', quote_no='BG-1', item_code='Z'),
        ]

    def plan(self, quotes):
        return plan_delete(lambda t: self.db[t], 'quote', {'quotes': quotes})

    def test_deletes_only_selected_version_of_selected_customer(self):
        p = self.plan([dict(customer='ACME', quote_no='BG-1', date='2026-11-18')])
        self.assertEqual(sorted(r['id'] for r in p['deletes']['crm_quotations_log']), [1, 2])   # -R1, OTHER, IMP- giữ nguyên
        self.assertEqual(set(p['deletes']), {'crm_quotations_log'})

    def test_family_outcomes_kept_while_other_revision_remains(self):
        self.db['crm_quote_outcomes'] = [dict(id=7, customer='ACME', quote_no='BG-1', quote_rev='BG-1', item_key='a', status='lost')]
        p = self.plan([dict(customer='ACME', quote_no='BG-1')])
        self.assertNotIn('crm_quote_outcomes', p['deletes'])
        p = self.plan([dict(customer='ACME', quote_no='BG-1'), dict(customer='ACME', quote_no='BG-1-R1')])
        self.assertEqual([r['id'] for r in p['deletes']['crm_quote_outcomes']], [7])

    def test_won_items_block_delete(self):
        self.db['crm_quote_outcomes'] = [dict(id=8, customer='ACME', quote_no='BG-1', quote_rev='BG-1-R1', item_key='a', status='won', po_no='PO-9')]
        with self.assertRaisesRegex(ValueError, 'TRÚNG'):
            self.plan([dict(customer='ACME', quote_no='BG-1-R1')])
        # trúng ở bản -R1 không chặn xoá bản gốc BG-1 (bản đó không gắn PO)
        p = self.plan([dict(customer='ACME', quote_no='BG-1')])
        self.assertNotIn('crm_quote_outcomes', p['deletes'])

    def test_po_link_blocks_delete_and_is_never_cascaded(self):
        self.db['crm_po_quote_links'] = [dict(id=9, po_uid='u', customer_key='acme', history_id='H1', quote_no='BG-1', stock_ids=[])]
        with self.assertRaisesRegex(ValueError, 'gắn PO'):
            self.plan([dict(customer='ACME', quote_no='BG-1')])

    def test_project_reference_is_unlinked_not_deleted(self):
        self.db['crm_projects'] = [dict(id=1, project_code='P', customer_name='ACME', quote_refs='BG-1, BG-7', po_refs='')]
        p = self.plan([dict(customer='ACME', quote_no='BG-1')])
        self.assertEqual(p['updates']['crm_projects'][0]['after']['quote_refs'], 'BG-7')
        self.assertNotIn('crm_projects', p['deletes'])

    def test_missing_or_incomplete_identity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Chưa đủ'):
            self.plan([dict(customer='ACME', quote_no='')])
        with self.assertRaisesRegex(ValueError, 'không còn tồn tại'):
            self.plan([dict(customer='ACME', quote_no='BG-404')])


if __name__ == '__main__':
    unittest.main()
