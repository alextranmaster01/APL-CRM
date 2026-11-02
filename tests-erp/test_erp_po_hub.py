import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_po_hub import dossier, impact, quote_from_stock, customer_identity, quote_selection_from_stock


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

def test_click_one_row_quotes_every_item_of_same_customer_po():
    data = sample()['crm_purchases'] + [
        {'id': 4, 'customer': 'ABC', 'po_no': 'PO-2', 'qty': 9},
        {'id': 5, 'customer': 'ABC', 'po_no': 'PO-1', 'qty': 4},
    ]
    out = quote_selection_from_stock(data, anchor_id=1)
    assert out['stock_ids'] == [1, 2, 5] and out['mode'] == 'all_po'
    assert out['customer'] == 'ABC' and out['po'] == 'PO-1'
    assert quote_selection_from_stock(data, anchor_id=3)['stock_ids'] == [3]


def test_ticks_only_selected_lines_of_one_po():
    rows = sample()['crm_purchases']
    out = quote_selection_from_stock(rows, selected_ids=[2])
    assert out['stock_ids'] == [2] and out['mode'] == 'selected'
    assert quote_selection_from_stock(rows, selected_ids=[2, 1])['stock_ids'] == [1, 2]


@pytest.mark.parametrize('ids', [[1, 3], [1, 999], [1, 1], []])
def test_tick_rejects_mixed_customer_missing_or_duplicate(ids):
    with pytest.raises(ValueError):
        quote_selection_from_stock(sample()['crm_purchases'], selected_ids=ids)


def test_click_rejects_missing_po_and_invalid_qty():
    rows = sample()['crm_purchases'] + [{'id': 8, 'customer': 'ABC', 'po_no': '', 'qty': 3}]
    with pytest.raises(ValueError, match='Khách hàng'):
        quote_selection_from_stock(rows, anchor_id=8)
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows, anchor_id=999)
    rows[1]['qty'] = 0
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows, anchor_id=1)


def test_click_matches_normalized_po_but_never_other_customer():
    rows = sample()['crm_purchases'] + [
        {'id': 6, 'customer': ' abc ', 'po_no': ' po-1 ', 'qty': 1}
    ]
    assert quote_selection_from_stock(rows, anchor_id=2)['stock_ids'] == [1, 2, 6]
    with pytest.raises(ValueError):
        quote_selection_from_stock(rows, selected_ids=[1, 3])
