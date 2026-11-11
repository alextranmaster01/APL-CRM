import unittest
from decimal import Decimal
from erp_expenses import *

def row(**kw):
    r = dict(zip(COLUMNS, ['2026-11-11', 'AJAX', 'Chuyến công tác', 'Taxi', 'Taxi sân bay', 2, 12500, ADDITIONAL, 'bill.jpg']))
    r.update(kw)
    return r

class ExpenseTests(unittest.TestCase):
    def test_totals_and_scopes(self):
        rs = normalize([row(), row(**{'Hạch toán': INCLUDED}), row(**{'Hạch toán': PENDING})])
        totals, groups = summarize(rs)
        self.assertEqual(totals[ADDITIONAL], Decimal(25000))
        self.assertEqual(sum(totals.values()), Decimal(75000))
        self.assertEqual(Decimal(100000) - totals[ADDITIONAL], Decimal(75000))
        self.assertEqual(sum(groups.values()), sum(totals.values()))
    def test_period(self):
        rs = normalize([row(), row(**{'Ngày chi': '2025-12-31'})])
        self.assertEqual(summarize(rs, 2026)[0][ADDITIONAL], Decimal(25000))
    def test_bad_inputs(self):
        for k,v in [('Số lượng', 0),('Số tiền',-1),('Số tiền','NaN'),('Số tiền','Infinity'),('Số tiền','1e999'),('Số lượng','1e999'),('Chi tiết',None),('Chi tiết',''),('Ngày chi','2026-02-30'),('Phân loại','bad'),('Hạch toán','bad')]:
            with self.subTest(k=k,v=v), self.assertRaises(ValueError): normalize([row(**{k:v})])
    def test_reference_required(self):
        with self.assertRaises(ValueError): normalize([row(**{'Hạch toán': INCLUDED,'Tham chiếu PO/bill':''})])
    def test_decimal_rounding(self):
        self.assertEqual(normalize([row(**{'Số lượng':3,'Số tiền':'0.5'})])[0]['amount'],'2')
    def test_batch_order(self):
        a,b=normalize([row(),row(**{'Số tiền':15000})])
        self.assertEqual(batch_key([a,b]),batch_key([b,a]))
        self.assertNotEqual(batch_key([a]),batch_key([b]))
    def test_empty(self):
        with self.assertRaises(ValueError): normalize([])
    def test_actual_replaces_estimate_once(self):
        rs = normalize([row(**{'Phân loại':'Vận chuyển','PO khách':'PO1','Hạch toán':ACTUAL_SHIP}),
                        row(**{'Phân loại':'Vận chuyển','PO khách':'PO1','Hạch toán':ACTUAL_SHIP,'Số tiền':5000})])
        hs=[{'customer':'AJAX','quote_no':'PO1','config_data':json.dumps({'full_data':[{'Transportation':50000}]})}]
        self.assertEqual(actual_shipping(rs,'AJAX','PO1'),Decimal(35000))
        self.assertEqual(profit_adjustment(rs,hs),Decimal(15000))
        self.assertEqual(Decimal(100000)+profit_adjustment(rs,hs),Decimal(115000))
    def test_actual_cross_year(self):
        rs=normalize([row(**{'Phân loại':'Vận chuyển','PO khách':'PO1','Hạch toán':ACTUAL_SHIP,'Ngày chi':'2025-12-30'}),
                      row(**{'Phân loại':'Vận chuyển','PO khách':'PO1','Hạch toán':ACTUAL_SHIP,'Ngày chi':'2026-01-01'})])
        hs=[{'customer':'AJAX','quote_no':'PO1','config_data':{'full_data':[{'Transportation':50000}]}}]
        self.assertEqual(profit_adjustment(rs,hs,2025),Decimal(25000))
        self.assertEqual(profit_adjustment(rs,hs,2026),Decimal(-25000))
    def test_actual_missing_po_estimate_blocks_profit(self):
        rs=normalize([row(**{'Phân loại':'Vận chuyển','PO khách':'PO1','Hạch toán':ACTUAL_SHIP})])
        with self.assertRaises(ValueError): profit_adjustment(rs,[])
    def test_item_shipping_allocation_conserves_total(self):
        items=[{'Giá mua':100,'Cước':9,'Giá vốn':109,'SL':1} for _ in range(4)]
        result=allocate_shipping(items,Decimal(2))
        self.assertEqual(sum(i['Cước'] for i in result),2)
        self.assertTrue(all(i['Cước']>=0 for i in result))
        self.assertEqual(sum(i['Giá vốn'] for i in result),402)
    def test_blank_excel_reference_canonical(self):
        self.assertEqual(normalize([row(**{'Tham chiếu PO/bill':float('nan')})])[0]['reference'],'')
    def test_snapshot_error_is_not_zero(self):
        class Response:
            def execute(self): return type('R',(),{'data':None})()
        class Client:
            def rpc(self,*args): return Response()
        with self.assertRaises(RuntimeError): read_rows(Client())
    def test_po_freight_cannot_be_double_deducted_as_overhead(self):
        with self.assertRaises(ValueError): normalize([row(**{'Phân loại':'Vận chuyển','PO khách':'PO1'})])
    def test_random_accounting_identities_1000(self):
        import random
        rng=random.Random(20261111)
        for _ in range(1000):
            estimate=rng.randrange(100000000)
            amounts=[rng.randrange(10000000) for _ in range(rng.randrange(1,15))]
            rs=[dict(customer='AJAX',customer_po='PO1',cost_group='Freight',category='Vận chuyển',scope=ACTUAL_SHIP,amount=str(a),expense_date=f'{2025+i%2}-11-11') for i,a in enumerate(amounts)]
            hist=[dict(customer='AJAX',quote_no='PO1',config_data={'full_data':[{'Transportation':estimate}]})]
            delta=profit_adjustment(rs,hist)
            self.assertEqual(delta,Decimal(estimate-sum(amounts)))
            self.assertEqual(delta,sum((profit_adjustment(rs,hist,y) for y in (2025,2026)),Decimal(0)))
            items=[{'Giá mua':rng.randrange(1000000),'Cước':0,'Giá vốn':0,'SL':1} for _ in range(rng.randrange(1,25))]
            allocated=allocate_shipping(items,Decimal(sum(amounts)))
            self.assertEqual(sum(i['Cước'] for i in allocated),sum(amounts))
            self.assertTrue(all(i['Cước']>=0 for i in allocated))

if __name__ == '__main__': unittest.main()
