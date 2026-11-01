import unittest
from datetime import date
from smart_tracking_panel import analyze

class TestTracking(unittest.TestCase):
    def test_order_not_confirmed(self):
        out = analyze([{"po_no":"P1","order_type":"NCC","status":"Waiting","eta":"2026-11-20"}], date(2026,11,1))
        self.assertEqual(out[0]["issue"], "Chưa xác nhận đặt hàng NCC")
    def test_missing_awb(self):
        out = analyze([{"po_no":"P2","order_type":"NCC","status":"Shipping","eta":"20/11/2026"}], date(2026,11,1))
        self.assertEqual(out[0]["issue"], "Đang vận chuyển, thiếu AWB")
    def test_overdue(self):
        out = analyze([{"po_no":"P3","order_type":"KH","status":"Waiting","eta":"2026-10-20"}], date(2026,11,1))
        self.assertTrue(out[0]["overdue"])
    def test_invalid_date(self):
        out = analyze([{"po_no":"P4","order_type":"KH","eta":"garbage"}], date(2026,11,1))
        self.assertEqual(out[0]["issue"], "Thiếu/không rõ hạn giao")
if __name__=="__main__":
    unittest.main()
