"""17/11 nút 🗑 Reset data dùng chung: nhiều tab 1 bản chụp (scope 'multi'), Reset all không đụng bảng ngoài phạm vi."""
import pytest
from crm_recovery import plan_delete, TABLES, TAB_SCOPES, ROOTS

DATA = {
    'db_customer_orders': [{'id': 1, 'customer': 'AN', 'po_number': 'P1'}],
    'db_supplier_orders': [{'id': 2, 'customer': 'AN', 'customer_po': 'P1', 'supplier': 'S', 'po_number': 'N1'}],
    'crm_quotations_log': [{'id': 3, 'history_id': 'H1', 'customer': 'AN', 'quote_no': 'Q1'}, {'id': 4, 'history_id': 'IMP-1'}],
    'crm_customers': [{'id': 5, 'short_name': 'AN'}],
    'crm_purchases': [{'id': 6, 'po_no': '', 'item_code': 'X'}],
    'crm_projects': [{'id': 7, 'project_code': 'D1'}],
}
read = lambda t: [dict(r) for r in DATA.get(t, [])]

def test_multi_gom_nhieu_tab_mot_ban_chup():
    p = plan_delete(read, 'multi', {'scopes': ['quotes', 'projects']})
    assert p['scope'] == 'multi' and p['counts'] == {'crm_quotations_log': 2, 'crm_projects': 1}

def test_reset_all_giu_master_khi_khong_chon():
    tabs = [s for s in TAB_SCOPES if s != 'master']
    p = plan_delete(read, 'multi', {'scopes': tabs, 'all': True})
    assert 'crm_customers' not in p['counts'] and p['counts']['db_customer_orders'] == 1 and p['counts']['crm_purchases'] == 1
    assert set(p['counts']) <= set(TABLES)

def test_reset_all_kem_master():
    p = plan_delete(read, 'multi', {'scopes': list(TAB_SCOPES), 'all': True})
    assert p['counts']['crm_customers'] == 1

@pytest.mark.parametrize('bad', [{}, {'scopes': []}, {'scopes': ['md_sku']}, {'scopes': ['xyz']}])
def test_multi_chan_pham_vi_la(bad):
    with pytest.raises(ValueError):
        plan_delete(read, 'multi', bad)

def test_tab_don_le_van_nhu_cu():
    assert plan_delete(read, 'md_gia')['counts'] == {'crm_quotations_log': 1}
    assert plan_delete(read, 'quotes')['counts'] == {'crm_quotations_log': 2}
    assert all(s in ROOTS for s in TAB_SCOPES)
