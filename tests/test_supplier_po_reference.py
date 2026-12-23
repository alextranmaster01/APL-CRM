from datetime import date

import pytest

from supplier_po_reference import (SUPPLIER_PO_REF, numeric_customer_po, parse_supplier_po_ref, renumbered_ref, supplier_po_intro,
                                   supplier_po_refs)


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


def test_temporary_customer_po_is_kept_in_supplier_ref():
    # 23/12 anh Alex: lấy số tạm thì PO xuất cho NCC phải theo số tạm, trước đây chỉ còn ngày đặt (20261223)
    one = supplier_po_refs("TAM-20261223-A1B2C3", {"KAMI": "SKM482"}, ORDER_DATE, customer_code="APL1")["KAMI"]
    two = supplier_po_refs("tam-20261223-D4E5F6", {"KAMI": "SKM482"}, ORDER_DATE, customer_code="APL1")["KAMI"]
    assert one == "APL1-TAM-20261223-A1B2C3-SKM482-1/1-25/11/26" and two != one   # 2 đơn tạm cùng ngày không trùng số NCC
    for ref in (one, two, supplier_po_refs("TAM-20261223-123456", {"KAMI": "SKM482"}, ORDER_DATE)["KAMI"]):
        assert parse_supplier_po_ref(ref) == ref
    assert SUPPLIER_PO_REF.fullmatch(one)["number"] == "TAM-20261223-A1B2C3" and SUPPLIER_PO_REF.fullmatch(one)["code"] == "SKM482"
    assert numeric_customer_po("TAM-APOLLO-01") == "01"   # số tự gõ có thể lộ tên khách: vẫn chỉ lấy phần số


@pytest.mark.parametrize("ref,po,code,out", [
    ("APL1-TAM-20261223-A1B2C3-SKM482-2/3-23/12/26", "HP-APOLLO-2611-38", "", "APL1-2611-38-SKM482-2/3-23/12/26"),
    ("APL1-20261223-SKM482-1/1-23/12/26", "2611", "", "APL1-2611-SKM482-1/1-23/12/26"),
    ("20261223-03-KAMI-1/1-23/12/26", "2611", "03-KAMI", "2611-03-KAMI-1/1-23/12/26"),
    ("SKM482-K7M3X-1-3", "2611", "", ""), ("APL1-20261223-SKM482-1/1-23/12/26", "KHONG SO", "", ""),
])
def test_suggested_ref_after_official_number(ref, po, code, out):
    assert renumbered_ref(ref, po, code) == out
