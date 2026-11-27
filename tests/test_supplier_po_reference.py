from datetime import date

import pytest

from supplier_po_reference import numeric_customer_po, parse_supplier_po_ref, supplier_po_intro, supplier_po_refs


ORDER_DATE = date(2026, 11, 25)


def test_supplier_po_refs_preserve_leading_zeros_and_confidential_codes():
    refs = supplier_po_refs("PO No 001120/MRO/HEV", {"KAMI": "03KAMI", "LNC": "10LNC"}, ORDER_DATE)
    assert refs == {"KAMI": "001120-03KAMI-1/2-25/11/26", "LNC": "001120-10LNC-2/2-25/11/26"}
    assert all(parse_supplier_po_ref(ref) == ref for ref in refs.values())


@pytest.mark.parametrize("value,number", [
    ("HMV2-261123-02", "261123-02"), ("HP-APOLLO-2611-38", "2611-38"), ("YV2026-01006", "01006"),
    ("PO Wilson PRE 19- Nov", "19"), ("2026110120/MRO/HEV2", "2026110120"), ("CHEM261028", "261028"),
])
def test_customer_po_keeps_digit_groups_only(value, number):
    assert numeric_customer_po(value) == number


@pytest.mark.parametrize("value", ["MRO/HEV", "١٢"])
def test_customer_po_without_ascii_digits(value):
    with pytest.raises(ValueError, match="chữ số"):
        numeric_customer_po(value)


def test_added_supplier_continues_numbering():
    refs = supplier_po_refs("261118003", {"NEW": "SAB123"}, ORDER_DATE, start=3, total=3)
    assert refs == {"NEW": "261118003-SAB123-3/3-25/11/26"}


@pytest.mark.parametrize("codes", [
    {"KAMI": ""},
    {"KAMI": "=03KAMI"},
    {"KAMI": "03KAMI/EX"},
    {"KAMI": "03KAMI", "LNC": "03kami"},
])
def test_invalid_confidential_codes(codes):
    with pytest.raises(ValueError, match="[Mm]ã kín"):
        supplier_po_refs("2026110120/MRO/HEV", codes, ORDER_DATE)


def test_txt_intro_by_category():
    assert supplier_po_intro(["machine", "spare part"]) == "Please help me order"
    assert supplier_po_intro([""]) == "Please help me order"
    assert supplier_po_intro(["service"]) == "please help me repair"
    assert supplier_po_intro(["service", "machine"]) == "Please help me order and repair"


@pytest.mark.parametrize("reference", ["11-03KAMI-3/2-25/11/26", "11-03KAMI-1/2-31/11/26"])
def test_bill_parser_rejects_invalid_reference(reference):
    assert parse_supplier_po_ref(reference) == ""


def test_grouped_number_ref_parses():
    ref = supplier_po_refs("HP-APOLLO-2611-38", {"KAMI": "SKM482"}, ORDER_DATE)["KAMI"]
    assert ref == "2611-38-SKM482-1/1-25/11/26" and parse_supplier_po_ref(ref) == ref


def test_customer_code_prefix():
    ref = supplier_po_refs("HP-APOLLO-2611-38", {"KAMI": "SKM482"}, ORDER_DATE, customer_code="hs")["KAMI"]
    assert ref == "HS-2611-38-SKM482-1/1-25/11/26" and parse_supplier_po_ref(ref) == ref
    with pytest.raises(ValueError, match="mã kín khách"):
        supplier_po_refs("2611", {"KAMI": "SKM482"}, ORDER_DATE, customer_code="")
