import pytest
from quote_lookup_import import apply_ocr_review

def test_corrected_code_replaces_all_old_ocr_identifiers():
    rows=[{"code":"XVZ54321","name":"Demo sensor","specs":"","codes":{"Part No":"XVZ54321"},"sheet":"Ảnh","excel_row":1}]
    out=apply_ocr_review(rows,[{"code":"XYZ54321","name":"Demo sensor","specs":""}])
    assert out[0]["code"]=="XYZ54321" and out[0]["codes"]=={}
    assert out[0]["sheet"]=="Ảnh" and rows[0]["code"]=="XVZ54321"

def test_blank_or_row_count_change_is_not_matched():
    with pytest.raises(ValueError):
        apply_ocr_review([{"code":"A","name":"B"}],[{"code":"","name":"","specs":""}])
    with pytest.raises(ValueError):
        apply_ocr_review([], [{"code":"new"}])
