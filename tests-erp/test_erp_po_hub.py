import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_po_hub import dossier, impact, quote_from_stock, customer_identity


def sample():
    return {
        'crm_purchases': [{'id': 1, 'customer': 'ABC', 'po_no': 'PO-1', 'qty': 2, 'item_code': 'A'},
                          {'id': 2, 'customer': 'ABC', 'po_no': 'PO-1', 'qty': 3, 'item_code': 'B'},
                          {'id': 3, 'customer': 'DEF', 'po_no': 'PO-1', 'qty': 1, 'item_code': 'X'}],
        'db_customer_orders': [], 'crm_documents': [], 'db_supplier_orders': [], 'crm_po_follow': []}


def test_po_customer_isolation():
    d = dossier('ABC', 'PO-1', sample())
    assert [r['id'] for r in d['related']['crm_purchases']] == [1, 2]


def test_unlinked_stock_rename_allowed():
    x = impact('ABC', 'PO-1', sample())
    assert x['stock_rows'] == 2 and x['may_rename_stock_only']


def test_cost_or_order_link_blocks_rename():
    data = sample(); data['db_customer_orders'].append({'customer':'ABC', 'po_number':'PO-1'})
    assert not impact('ABC', 'PO-1', data)['may_rename_stock_only']


def test_unscoped_document_is_not_silently_linked():
    data = sample(); data['crm_documents'].append({'customer':'', 'po_no':'PO-1'})
    d = dossier('ABC', 'PO-1', data)
    assert not d['related']['crm_documents']
    assert len(d['unresolved']['crm_documents']) == 1
    assert not impact('ABC', 'PO-1', data)['may_rename_stock_only']


def test_quote_must_keep_stock_ids_and_customer():
    rows = sample()['crm_purchases']
    assert len(quote_from_stock(rows[:2], 'ABC', 'PO-1')) == 2
    with pytest.raises(ValueError): quote_from_stock(rows, 'ABC', 'PO-1')
    with pytest.raises(ValueError): quote_from_stock(rows[:1] * 2, 'ABC', 'PO-1')


def test_customer_code_required_unique():
    assert customer_identity('ABC', [{'short_name':'ABC','cust_code':'CHT482'}]) == 'CHT482'
    with pytest.raises(ValueError): customer_identity('ABC',[{'short_name':'ABC','cust_code':''}])
    with pytest.raises(ValueError): customer_identity('ABC',[{'short_name':'ABC','cust_code':'1'}, {'short_name':'ABC','cust_code':'2'}])
