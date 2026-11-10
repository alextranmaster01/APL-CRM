def test_truncated_stock_code_cannot_choose_different_full_model(A):
    rows=[dict(id=2,item_code='ABC-',item_name='Safety glove ABC-123',specs='',created_at='2026-11-09'),
          dict(id=3,item_code='ABC-',item_name='Safety glove ABC-456',specs='',created_at='2026-11-10')]
    result=A.po_stock_match(rows,'ABC-','Safety glove ABC-123','')
    assert result['id']==2

def test_truncated_stock_code_without_own_full_model_is_not_linked(A):
    rows=[dict(id=2,item_code='ABC-',item_name='Safety glove ABC-123',specs='')]
    assert A.po_stock_match(rows,'ABC-','Safety glove','') is None

