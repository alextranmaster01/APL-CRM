"""15/11 thanh tiến độ 8 bước: màu/%/bỏ qua/đóng PO chưa đủ/loại hàng (erp_po_flow)."""
import unittest
import erp_po_flow as PF

G = {"customer": "KH AN", "number": "AN-1", "suppliers": [{"supplier": "NCC A", "qty": 4, "qty_received": 1}],
     "follows": [{"status": "delivered"}, {"status": "open"}]}
STEPS = [("Báo giá", "Không gắn", "na", "Báo giá"), ("PO khách", "x", "done", "Quản lý PO"), ("Đặt NCC", "Đã xác nhận 1/2 PO NCC", "doing", "Quản lý PO"),
         ("Nhận hàng", "Nhận một phần", "doing", "Tracking"), ("Giao khách", "Giao một phần", "doing", "Tracking"),
         ("Biên bản", "Chưa", "todo", "HĐ"), ("Hóa đơn", "Chưa", "todo", "HĐ"), ("Thanh toán", "Chưa thu", "todo", "HĐ")]

class Flow(unittest.TestCase):
    def test_8_steps_frac_pct(self):
        fs = PF.build(G, STEPS, [], {})
        self.assertEqual([s["name"] for s in fs], PF.STEPS)
        d = {s["name"]: s for s in fs}
        self.assertEqual(d["Báo giá"]["level"], "na")
        self.assertAlmostEqual(d["Đặt NCC"]["frac"], .5); self.assertAlmostEqual(d["Hàng về / HQ"]["frac"], .25); self.assertAlmostEqual(d["Giao khách"]["frac"], .5)
        self.assertEqual(PF.pct(fs), round(100 * (1 + .5 + .25 + .5) / 7))

    def test_bad_flag_red(self):
        fs = PF.build(G, STEPS, [("Trễ giao 3 ngày", "bad")], {})
        self.assertEqual(next(s for s in fs if s["name"] == "Giao khách")["level"], "bad")

    def test_skip_undo_and_money_rule(self):
        pid = PF.po_id("KH AN", "AN-1")
        f, _ = PF.apply({}, "skip", pid, "u", step="Biên bản", why="Khách không yêu cầu")
        f, _ = PF.apply(f, "skip", pid, "u", step="Thu tiền / Trả NCC", why="Khách trừ phí ngân hàng", diff=22000)
        d = {s["name"]: s for s in PF.build(G, STEPS, [], f)}
        self.assertEqual(d["Biên bản"]["level"], "skip")
        self.assertEqual(d["Thu tiền / Trả NCC"]["level"], "done")          # tiền: không 'skip', chỉ ghi chênh lệch
        self.assertIn("22,000", d["Thu tiền / Trả NCC"]["note"])
        f2, (_, before, _) = PF.apply(f, "unskip", pid, "u", step="Biên bản")
        self.assertIsNotNone(before)
        self.assertEqual({s["name"]: s for s in PF.build(G, STEPS, [], f2)}["Biên bản"]["level"], "todo")
        self.assertIn("Biên bản", (f["po"][pid]["skip"]))                  # bản cũ không bị sửa

    def test_close_incomplete_fix_list_score(self):
        pid = PF.po_id("KH AN", "AN-1")
        f, _ = PF.apply({}, "close", pid, "u", steps={"Biên bản": {"fix": True, "why": "chờ khách ký"}, "Hóa đơn": {"fix": False, "why": "hàng mẫu"}})
        self.assertTrue(PF.closed_info(f, "kh an", "an-1"))
        self.assertEqual(PF.fix_list(f), [(pid, "Biên bản", "chờ khách ký")])
        self.assertEqual(PF.score(PF.build(G, STEPS, [], f)), (1, 7))
        f, _ = PF.apply(f, "reopen", pid, "u")
        self.assertIsNone(PF.closed_info(f, "KH AN", "AN-1")); self.assertEqual(f["po"], {})

    def test_kind_guess_and_memory(self):
        self.assertEqual(PF.guess_kind({"total_rmb": 100}), PF.IMPORT)
        self.assertEqual(PF.guess_kind({"total_vnd": 100}), PF.DOMESTIC)
        self.assertEqual(PF.guess_kind({}, {"tracking_no": "SF123"}), PF.IMPORT)
        f, _ = PF.apply({}, "kind", "", "u", supplier="ncc a", kind=PF.IMPORT)
        self.assertEqual(PF.kind_of("NCC A", [{}], f), PF.IMPORT)
        d = {s["name"]: s for s in PF.build(G, STEPS, [], {}, [PF.DOMESTIC])}
        self.assertIn("nội địa", d["Hàng về / HQ"]["text"])

    def test_import_counts_customs_domestic_does_not(self):
        g = dict(G, suppliers=[{"supplier": "NCC A", "po_number": "N1", "qty": 4, "qty_received": 4}])
        st = [x if x[0] != "Nhận hàng" else ("Nhận hàng", "Đã nhận đủ", "done", "Tracking") for x in STEPS]
        hq = lambda **k: next(s for s in PF.build(g, st, [], {}, **k) if s["name"] == "Hàng về / HQ")
        d = hq(kinds=[PF.DOMESTIC], ncc=[("N1", PF.DOMESTIC)], decl_pos=set())
        self.assertEqual((d["level"], d["frac"]), ("done", 1.0)); self.assertIn("Nội địa", d["note"])      # nội địa: không tính hải quan
        i = hq(kinds=[PF.IMPORT], ncc=[("N1", PF.IMPORT)], decl_pos=set())
        self.assertEqual((i["level"], i["frac"]), ("doing", .5)); self.assertIn("tờ khai 0/1", i["note"])   # nhập khẩu: nhận đủ nhưng chưa tờ khai = 50%
        i = hq(kinds=[PF.IMPORT], ncc=[("N1", PF.IMPORT)], decl_pos={"N1"})
        self.assertEqual((i["level"], i["frac"]), ("done", 1.0))
        i = hq(kinds=[PF.IMPORT], ncc=[("N1", PF.IMPORT)], decl_pos=None)                                   # chưa có bảng tờ khai: không xét HQ
        self.assertEqual(i["level"], "done")

    def test_active_stages(self):
        fs = PF.build(G, STEPS, [], {})
        self.assertEqual(PF.active(fs), {"Đặt NCC", "Hàng về / HQ", "Giao khách", "Biên bản"})

if __name__ == "__main__": unittest.main()
