"""28/11 anh Alex: xoá PO khách xoá sạch dữ liệu liên quan – Chi phí gắn PO (+ nhật ký), phiếu thu, trả hàng; BG hết khoá Trúng."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crm_recovery import TABLES, plan_delete


class PoDeleteLinkedTests(unittest.TestCase):
    def setUp(self):
        d = self.db = {t: [] for t in TABLES}
        d['db_customer_orders'] = [dict(id=1, customer='AJAX', po_number='TAM-1'), dict(id=2, customer='AJAX', po_number='PO-KHAC')]
        d['crm_purchases'] = [dict(id=3, customer='AJAX', po_no='TAM-1', item_code='A')]
        d['crm_shared_history'] = [dict(id=4, customer='AJAX', quote_no='TAM-1')]
        d['crm_quote_outcomes'] = [dict(id=5, customer='AJAX', quote_no='BG', status='won', po_no='TAM-1')]
        d['crm_company_expenses'] = [dict(id=10, customer='AJAX', customer_po='TAM-1'), dict(id=11, customer='AJAX', customer_po=''),
                                     dict(id=12, customer='AJAX', customer_po='PO-KHAC')]
        d['crm_company_expense_audit'] = [dict(id=20, expense_id=10), dict(id=21, expense_id=11)]
        d['crm_payments'] = [dict(id=30, partner='AJAX', po_no='TAM-1')]
        d['crm_receipts'] = [dict(id=40, payment_id=30, po_no='TAM-1', partner='AJAX', deleted=False), dict(id=41, payment_id=99, po_no='PO-KHAC', partner='AJAX', deleted=False)]
        d['crm_returns'] = [dict(id=50, customer='AJAX', customer_po='TAM-1', deleted=False)]
        self.p = plan_delete(lambda t: d[t], 'customer_po', {'orders': [dict(customer='AJAX', po_number='TAM-1')]}, actor='alex')

    def ids(self, t, part='deletes'):
        rows = self.p[part].get(t, [])
        return sorted((r['before'] if part == 'updates' else r)['id'] for r in rows)

    def test_expenses_of_this_po_and_audit_deleted_only(self):
        self.assertEqual(self.ids('crm_company_expenses'), [10])          # chi phí chung / PO khác giữ nguyên
        self.assertEqual(self.ids('crm_company_expense_audit'), [20])

    def test_receipts_and_returns_soft_deleted(self):
        self.assertEqual(self.ids('crm_receipts', 'updates'), [40]); self.assertEqual(self.ids('crm_returns', 'updates'), [50])
        self.assertNotIn('crm_receipts', self.p['deletes']); self.assertNotIn('crm_returns', self.p['deletes'])
        self.assertTrue(all(u['after']['deleted'] for u in self.p['updates']['crm_returns']))
        self.assertEqual(self.p['updates']['crm_returns'][0]['after']['deleted_by'], 'alex')

    def test_won_outcome_deleted_so_quote_unlocks(self):
        self.assertEqual(self.ids('crm_quote_outcomes'), [5])

    def test_expenses_deleted_before_guarded_parents(self):
        o = self.p['order']   # trigger crm_company_expense_parent_guard chặn xoá Kho / lịch sử / PO khi còn Chi phí gắn PO
        for parent in ('crm_purchases', 'crm_shared_history', 'db_customer_orders'):
            self.assertLess(o.index('crm_company_expenses'), o.index(parent))
        self.assertLess(o.index('crm_company_expense_audit'), o.index('crm_company_expenses'))


if __name__ == '__main__': unittest.main()
