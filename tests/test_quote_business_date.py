from datetime import date, datetime
from openpyxl import Workbook
import pytest

from crm_quote_business_date import parse_quote_business_date, put_quote_business_date, quote_history_path


@pytest.mark.parametrize("raw", [date(2026, 8, 20), "20/08/2026", "2026-08-20",
                                "2026-08-20T00:00:00+07:00", datetime(2026, 8, 20, 23, 59)])
def test_date_never_changes_via_utc_or_locale(raw):
    d = parse_quote_business_date(raw)
    assert d == date(2026, 8, 20)
    assert quote_history_path("QA", "R1", d) == ["QUOTATION_HISTORY", "QA", "2026", "AUG", "R1"]


@pytest.mark.parametrize("raw", [None, "", "invalid", "2026-02-30", "31/11/2026"])
def test_invalid_dates_do_not_silently_route_into_today(raw):
    assert parse_quote_business_date(raw) is None
    with pytest.raises(ValueError, match="Ngày báo giá"):
        quote_history_path("QA", "R1", raw)


def test_date_field_in_customer_template_supports_inline_and_merged_header():
    ws = Workbook().active
    ws.merge_cells("A3:B3")
    ws["A3"] = "Ngày báo giá"
    ws["C3"] = "Old date"
    ws["A4"] = "Quotation Date: Old date"
    ws["A9"] = "Date: Do not change line"
    put_quote_business_date(ws, date(2026, 8, 20), header_row=8)
    assert ws["C3"].value == date(2026, 8, 20)
    assert ws["A4"].value == "Quotation Date: 20/08/2026"
    assert ws["A9"].value == "Date: Do not change line"


def test_overwrite_exact_dossier_resolver_is_readonly_and_rejects_ambiguity():
    from crm_quote_business_date import unique_quote_folder
    path = quote_history_path("QA", "R1", "2026-08-20")
    state = {("root", name): [name + "-id"] for name in path[:1]}
    for previous, name in zip(path, path[1:]):
        state[(previous + "-id", name)] = [name + "-id"]
    read_children = lambda p, n: state.get((p, n), [])
    assert unique_quote_folder("root",path,read_children) == "R1-id"
    state[("2026-id", "AUG")] = ["AUG-id","DUPLICATE-AUG"]
    with pytest.raises(ValueError, match="duy nhất"):
        unique_quote_folder("root",path,read_children)
    with pytest.raises(ValueError, match="duy nhất"):
        unique_quote_folder("root",quote_history_path("QA","R1","2026-09-20"),read_children)
