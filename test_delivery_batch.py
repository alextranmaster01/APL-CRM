import random
import unittest
from decimal import Decimal
from copy import deepcopy
from delivery_batch import plan, remaining, prepare, stock_out_lines


class DeliveryBatchTests(unittest.TestCase):
    def test_randomized(self):
        rng = random.Random(20261119)
        for n in range(1000):
            rows = []
            picks = {}
            for i in range(rng.randint(2, 20)):
                q = rng.randint(1, 100)
                delivered = rng.randint(0, q-1)
                rows.append(dict(id=i, customer='A', po_no=f'PO{i%4}', qty=q,
                                 delivered_qty=delivered, amount=q*100, status='open'))
                if rng.random() < 0.6:
                    picks[i] = rng.randint(1, q-delivered)
            if not picks:
                picks[0] = 1
            before = deepcopy(rows)
            lines = plan(rows, 'A', picks)
            self.assertEqual(sum(x['amount'] for x in lines), sum(picks.values())*100)
            for line in lines:
                self.assertEqual(line['qty']+line['remaining'], remaining(rows[line['id']]))
            self.assertEqual(rows, before)

    def test_reject(self):
        rows = [dict(id=1, customer='A', po_no='P', qty=10, delivered_qty=3, amount=700),
                dict(id=2, customer='B', po_no='P', qty=10, amount=700),
                dict(id=3, customer='A', po_no='P', qty=10, amount=700, status='delivered')]
        for picks in ({1:8}, {1:0}, {1:-1}, {2:1}, {3:1}, {4:1}, {1:'NaN'}, {1:'Infinity'}):
            with self.assertRaises(ValueError):
                plan(rows, 'A', picks)
        self.assertEqual(plan(rows, 'A', {1:2})[0]['amount'], Decimal(140))

    def test_prepare_multi_and_invoice_rounding(self):
        snapshot = {'crm_po_follow': [dict(id=1,customer='A',po_no='P1',qty=3,amount=100,status='open'),
                     dict(id=2,customer='A',po_no='P2',qty=2,amount=200,status='open'),
                     dict(id=3,customer='B',po_no='P1',qty=3,amount=900,status='open')],
                    'crm_tracking':[dict(id=1,partner='A',po_no='P1',order_type='KH',status='Waiting'),
                                    dict(id=2,partner='A',po_no='P2',order_type='KH',status='Waiting'),
                                    dict(id=3,partner='B',po_no='P1',order_type='KH',status='Waiting')],
                    'crm_payments': []}
        before=deepcopy(snapshot)
        after, lines=prepare(snapshot,'A',{1:1,2:2},'2026-11-19','QA','folder','proof.pdf')
        self.assertEqual(snapshot,before)
        self.assertEqual([r['status'] for r in after['crm_po_follow']],['partial','delivered','open'])
        self.assertEqual([r['status'] for r in after['crm_tracking']],['Waiting','Delivered','Waiting'])
        self.assertEqual([r['amount'] for r in after['crm_payments']],[33.33,200])
        after['crm_payments'][0].update(id=5,payment_status='Đợi thanh toán',invoice_no='HD1')
        final,_=prepare(after,'A',{1:2},'2026-11-19','QA','folder','proof2.pdf')
        self.assertEqual(final['crm_payments'][0],after['crm_payments'][0])
        self.assertEqual(final['crm_payments'][-1]['amount'],66.67)
        self.assertEqual(final['crm_tracking'][0]['status'],'Delivered')

    def test_stock_out_partial_legacy_and_customer_collision(self):
        orders=[dict(customer='A',po_number='P',item_code='X',qty=10),dict(customer='B',po_number='P',item_code='X',qty=20),dict(customer='C',po_number='L',item_code='Y',qty=8)]
        tracking=[dict(order_type='KH',partner='A',po_no='P',status='Waiting'),dict(order_type='KH',partner='B',po_no='P',status='Delivered'),dict(order_type='KH',partner='C',po_no='L',status='Delivered')]
        follow=[dict(customer='A',po_no='P',item_code='X',qty=10,delivered_qty=4,status='partial'),dict(customer='B',po_no='P',item_code='X',qty=20,status='delivered')]
        out=stock_out_lines(orders,tracking,follow)
        self.assertEqual([(r['customer'],r['qty']) for r in out],[('A',4),('B',20),('C',8)])


if __name__ == '__main__':
    unittest.main()
