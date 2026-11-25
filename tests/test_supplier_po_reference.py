from datetime import date

import pytest

from supplier_po_reference import numeric_customer_po, parse_supplier_po_ref, supplier_po_intro, supplier_po_refs


ORDER_DATE = date(2026, 11, 25)


def test_supplier_po_refs_preserve_leading_zeros_and_confidential_codes():
    refs = supplier_po_refs("PO No 001120/MRO/HEV", {"KAMI": "03KAMI", "LNC": "10LNC"}, ORDER_DATE)
    assert refs == {"KAMI": "001120-03KAMI-1/2-25/11/26", "LNC": "001120-10LNC-2/2-25/11/26"}
    assert all(parse_supplier_po_ref(ref) == ref for ref in refs.values())


@pytest.mark.parametrize("value", ["MRO/HEV", "2026110120/MRO/HEV2", "2026-110120", "١2"])
def test_needs_unambiguous_numeric_po(value):
    with pytest.raises(ValueError, match="đúng một dãy số"):
        numeric_customer_po(value)


@pytest.mark.parametrize("codes", [
    {"KAMI": ""},
    {"KAMI": "=03KAMI"},
    {"KAMI": "03KAMI/EX"},
    {"KAMI": "03KAMI", "LNC": "03kami"},
])
def test_invalid_confidential_codes(codes):
    with pytest.raises(ValueError, match="[Mm]ã kín"):
        supplier_po_refs("2026110120/MRO/HEV", codes, ORDER_DATE)


def test_requires_one_known_txt_order_type_per_supplier():
    new_categories = {"machine", "spare part"}
    assert supplier_po_intro(["machine", "spare part"], "KAMI", new_categories) == "Please help me order"
    assert supplier_po_intro(["service"], "LNC", new_categories) == "please help me repair"
    with pytest.raises(ValueError, match="cả Service và hàng mới"):
        supplier_po_intro(["service", "machine"], "LNC", new_categories)
    with pytest.raises(ValueError, match="Loại hàng"):
        supplier_po_intro([""], "LNC", new_categories)


@pytest.mark.parametrize("reference", ["11-03KAMI-3/2-25/11/26", "11-03KAMI-1/2-31/11/26"])
def test_bill_parser_rejects_invalid_reference(reference):
    assert parse_supplier_po_ref(reference) == ""
