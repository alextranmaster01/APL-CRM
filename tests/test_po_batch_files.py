import unittest
from datetime import date

from web.api import _po_batch as po

CUSTOMERS = ["Test A", "Test B"]


def row(number, code="PART", customer="", qty=1, price=50000):
    return dict(po_no=number, customer=customer, po_date="", code=code,
                name="Synthetic", specs=code, qty=qty, unit_price=price)


def group(files, customer="Test A"):
    return po.group_po_batch_files(files, CUSTOMERS, customer, lambda values: date.fromisoformat(values[0]), "2026-12-09")


class MultiFilePOTest(unittest.TestCase):
    def test_two_spreadsheets_keep_both_orders_and_each_line(self):
        actual = group([("a.xlsx", [row("PO-A", "A1"), row("PO-A", "A2", qty=2)]),
                        ("b.csv", [row("PO-B", "B1"), row("PO-B", "B2", qty=3)])])
        self.assertEqual([(g["poNo"], [(r["code"], r["qty"]) for r in g["items"]]) for g in actual],
                         [("PO-A", [("A1", 1), ("A2", 2)]), ("PO-B", [("B1", 1), ("B2", 3)])])
        self.assertEqual([g["sourceFile"] for g in actual], ["a.xlsx", "b.csv"])
        self.assertEqual([g["poDate"] for g in actual], ["2026-12-09", "2026-12-09"])

    def test_same_order_in_two_files_is_blocked_not_doubled(self):
        with self.assertRaisesRegex(ValueError, r"(?i)a.xlsx.*b.xlsx"):
            group([("a.xlsx", [row("PO-A")]), ("b.xlsx", [row("po-a")])])

    def test_same_number_different_customers_remains_two_orders(self):
        actual = group([("a.xlsx", [row("PO-1", customer="Test A")]),
                        ("b.xlsx", [row("PO-1", customer="Test B")])], customer="")
        self.assertEqual([g["customer"] for g in actual], CUSTOMERS)

    def test_missing_po_or_empty_file_blocks_entire_batch(self):
        with self.assertRaisesRegex(ValueError, "b.xlsx"):
            group([("a.xlsx", [row("PO-A")]), ("b.xlsx", [row("")])])
        with self.assertRaisesRegex(ValueError, "b.xlsx"):
            group([("a.xlsx", [row("PO-A")]), ("b.xlsx", [])])

    def test_bad_price_in_second_file_blocks_entire_batch(self):
        with self.assertRaisesRegex(ValueError, "b.xlsx"):
            group([("a.xlsx", [row("PO-A")]), ("b.xlsx", [row("PO-B", price=-1)])])

    def test_existing_single_file_single_po_still_uses_ordinary_flow(self):
        self.assertEqual(po.group_po_batch([row("ONE"), row("ONE", "TWO")], CUSTOMERS,
                                           "Test A", lambda _: None, "2026-12-09"), [])
