import unittest
from erp_po_rename_router import PORenameContext, RenameKind, UnsafePORename, choose_rename_kind


class RenameRoutingTest(unittest.TestCase):
    def ctx(self, customer_rows, stock_rows, linked_rows, new_po="HP-APOLLO-2611-59"):
        return PORenameContext("4P HP", "PO 2611-59 Apollo", new_po, customer_rows, stock_rows, linked_rows)

    def test_apollo_linked_po_does_not_use_stock_rpc(self):
        with self.assertRaisesRegex(UnsafePORename, "PO khách đã có liên kết"):
            choose_rename_kind(self.ctx(2, 0, 8))

    def test_customer_po_without_links_uses_customer_route(self):
        self.assertEqual(choose_rename_kind(self.ctx(2, 0, 0)), RenameKind.CUSTOMER_PO)

    def test_stock_only_unlinked_uses_stock_route(self):
        self.assertEqual(choose_rename_kind(self.ctx(0, 2, 0)), RenameKind.UNLINKED_STOCK_PO)

    def test_missing_po_fails_closed(self):
        with self.assertRaises(UnsafePORename):
            choose_rename_kind(self.ctx(0, 0, 0))

    def test_linked_stock_fails_closed(self):
        with self.assertRaises(UnsafePORename):
            choose_rename_kind(self.ctx(0, 2, 1))

    def test_same_number_fails_closed(self):
        with self.assertRaises(UnsafePORename):
            choose_rename_kind(self.ctx(2, 0, 0, "PO 2611-59 Apollo"))


if __name__ == "__main__":
    unittest.main()
