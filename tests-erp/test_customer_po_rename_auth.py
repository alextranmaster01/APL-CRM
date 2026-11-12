import unittest
from erp_customer_po_rename import RenameRequest, PORenameRejected, rename_customer_po


class LinkedPORenameAuthTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.user = RenameRequest("4P HP", "PO 2611-59 Apollo",
                                  "HP-APOLLO-2611-59", "alex", "Giám đốc")

    def rpc(self, name, payload):
        self.calls.append((name, payload))
        return {"changed": 2}

    def invoke(self, user=None, password="testpassword", confirmed=True, verify=None):
        return rename_customer_po(user or self.user, password=password, confirmed=confirmed,
            verify_current_password=verify or (lambda u, p: True), rpc=self.rpc)

    def test_happy_path(self):
        self.assertEqual(self.invoke()["changed"], 2)
        self.assertEqual(self.calls[0][0], "crm_rename_linked_customer_po_v1")
        self.assertNotIn("testpassword", str(self.calls))

    def test_missing_confirmation_has_distinct_error(self):
        with self.assertRaisesRegex(PORenameRejected, "Chưa tick"):
            self.invoke(confirmed=False)
        self.assertEqual(self.calls, [])

    def test_wrong_password_has_distinct_error(self):
        with self.assertRaisesRegex(PORenameRejected, "Mật khẩu xác nhận không đúng"):
            self.invoke(verify=lambda u, p: False)
        self.assertEqual(self.calls, [])

    def test_sales_not_authorized(self):
        user = RenameRequest("4P HP", "OLD", "NEW", "martin", "Sales")
        with self.assertRaises(PORenameRejected):
            self.invoke(user=user)
        self.assertEqual(self.calls, [])

    def test_no_session_is_blocked(self):
        user = RenameRequest("4P HP", "OLD", "NEW", "", "Giám đốc")
        with self.assertRaises(PORenameRejected):
            self.invoke(user=user)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
