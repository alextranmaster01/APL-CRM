"""Offline scenarios for newly surfaced read-only exceptions and missing evidence."""
from __future__ import annotations
import ast
from pathlib import Path
from datetime import date
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_guardrails import (document_exceptions, customer_payment_exceptions,
    supplier_payment_exceptions, missing_delivery_dates, customs_exceptions, merge_alerts)
from erp_workflow import action_queue

PAGES = {'Tracking', 'Hóa đơn & Chứng từ'}

class GuardrailTests(unittest.TestCase):
    def test_delivery_missing_date_is_not_marked_safe(self):
        rows = [{'id': 7, 'po_no':'PO-1','customer':'KH A','deadline':'','status':'open'},
                {'id': 8, 'po_no':'PO-1','customer':'KH A','deadline':None,'status':'open'},
                {'id': 9, 'po_no':'PO-2','customer':'KH B','deadline':'','status':'delivered'}]
        out = missing_delivery_dates(rows)
        self.assertEqual(len(out['delivery_due_unknown']), 1)
        self.assertEqual(out['delivery_due_unknown'][0]['__target_kind'], 'follow')

    def test_delivery_document_check_waits_for_actual_payment_record(self):
        paid = [{'id': 4, 'po_no':'A12', 'partner':'ABC','invoice_no':'HĐ-001'},
                {'id': 5, 'po_no':'B12', 'partner':'B','invoice_no':''}]
        docs = [{'po_no':'A12','doc_type':'Biên bản giao hàng'},
                {'po_no':'A12','doc_type':'Hóa đơn GTGT','doc_no':'HĐ-001','deleted':True},
                {'po_no':'B12','doc_type':'Biên bản giao hàng'}]
        out=document_exceptions(paid,docs)
        self.assertEqual(len(out['doc_review']),1)
        self.assertEqual(out['doc_review'][0]['PO'],'A12')
        self.assertIn('hóa đơn',out['doc_review'][0]['Hạn'])
        docs[1]['deleted']=False
        self.assertFalse(document_exceptions(paid,docs))

    def test_customer_no_due_and_paid_without_date_are_unverified(self):
        pays=[{'po_no':'X1', 'partner':'A','payment_status':'Đợi thanh toán', 'eta_payment':''},
              {'po_no':'X2', 'partner':'B','payment_status':'Đã nhận thanh toán', 'payment_date':''},
              {'po_no':'X3', 'partner':'C','payment_status':'Đợi thanh toán', 'eta_payment':'03/12/2026'}]
        result=customer_payment_exceptions(pays)
        self.assertEqual(len(result['customer_due_unknown']),1)
        self.assertEqual(len(result['customer_paid_unverified']),1)

    def test_supplier_due_plan_and_paid_evidence(self):
        payments=[{'id':3,'supplier_po':'N1','supplier':'NCC A','status':'Chờ trả','due_date':'01/11/2026'},
                  {'id':4,'supplier_po':'N1','supplier':'NCC A','status':'Đã trả','paid_date':'2026-11-02','ref_no':''}]
        orders=[{'id':51,'po_number':'N1','supplier':'NCC A'},{'id':52,'po_number':'N2','supplier':'NCC B'}]
        tracking=[{'po_no':'N1','order_type':'NCC','status':'Shipping'},
                  {'po_no':'N2','order_type':'NCC','status':'Ordered'}]
        result=supplier_payment_exceptions(payments,orders,tracking,date(2026,11,2))
        self.assertEqual(len(result['supplier_pay_overdue']),1)
        self.assertEqual(len(result['supplier_plan_review']),1)
        self.assertEqual(len(result['supplier_paid_unverified']),1)
        self.assertEqual(result['supplier_plan_review'][0]['PO'],'N2')

    def test_customs_does_not_require_declarations_for_domestic(self):
        packages=[{'id':1, 'phase':'In transit','bill_no':'DHL22','invoice_no':''},
                  {'id':2, 'phase':'Customs pending','bill_no':'DHL23','invoice_no':'INV-22','customs_provider':'DHL'}]
        result=customs_exceptions(packages,[])
        self.assertEqual(len(result['customs_review']),1)
        self.assertIn('ECUS',result['customs_review'][0]['Hạn'])

    def test_alert_queue_exposes_required_modules_without_mutations(self):
        issues=merge_alerts(missing_delivery_dates([{'po_no':'A','customer':'B','deadline':'','status':'open'}]),
            customer_payment_exceptions([{'po_no':'C','partner':'D','payment_status':'Đợi thanh toán','eta_payment':''}]))
        queue=action_queue(issues,PAGES)
        self.assertEqual(len(queue),2)
        self.assertEqual({x['Trang xử lý'] for x in queue},PAGES)

    def test_guardrails_pure_functions(self):
        mod=ast.parse((Path(__file__).resolve().parents[1]/'erp_guardrails.py').read_text())
        banned={'update','delete','upsert','insert','write','execute','db_update','db_insert'}
        attrs={n.attr for n in ast.walk(mod) if isinstance(n,ast.Attribute)}
        self.assertFalse(banned & attrs)

if __name__=='__main__': unittest.main()
