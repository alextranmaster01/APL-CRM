import random
import unittest
from decimal import Decimal
from copy import deepcopy
from delivery_batch import plan, remaining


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


if __name__ == '__main__':
    unittest.main()
