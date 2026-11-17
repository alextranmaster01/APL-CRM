"""17/11 Tư vấn kênh nhập khẩu SH / OZ / DHL: phí theo bậc, nhiều pcs OZ đắt, DHL thuế theo HS, cảnh báo lỗ, AI chỉ mô tả hàng."""
import json, unittest
from unittest import mock
import erp_import_channel as IC

CFG = IC.cfg_from({})
L = lambda unit, qty=1, kg=1.0, tax=None, name="X": {"name": name, "qty": qty, "unit": unit, "value": unit * qty, "kg": kg, "tax": tax}


class Fees(unittest.TestCase):
    def test_bang_phi_anh_alex(self):
        # bậc 25-100tr: 1 pcs SH 400k / OZ 600k; 2 pcs SH 600k / OZ 1.200k (ví dụ trong bảng)
        self.assertEqual((IC.trust_fee(CFG, [L(50e6)], "SH"), IC.trust_fee(CFG, [L(50e6)], "OZ")), (400e3, 600e3))
        self.assertEqual((IC.trust_fee(CFG, [L(50e6, 2)], "SH"), IC.trust_fee(CFG, [L(50e6, 2)], "OZ")), (600e3, 1200e3))
        for v, sh, oz in ((5e6, 500e3, 510e3), (20e6, 500e3, 525e3), (150e6, 600e3, 700e3), (450e6, 950e3, 1000e3), (650e6, 900e3, 1200e3)):
            self.assertEqual((IC.trust_fee(CFG, [L(v)], "SH"), IC.trust_fee(CFG, [L(v)], "OZ")), (sh, oz), v)
        self.assertTrue(IC.tier(CFG, 900e6)[1])                                     # vượt bảng → báo

    def test_dem_theo_dong(self):
        c = {**CFG, "count_by": "line"}
        self.assertEqual(IC.trust_fee(c, [L(50e6, 5)], "OZ"), 600e3)

    def test_don_nho_dhl_lo(self):
        # đơn 3,5 triệu, 2kg, thuế HS 10%: DHL = 300k + 2×250k + 350k = 1.15tr; SH = 500k + 30k
        opts, miss = IC.compare(CFG, [L(3.5e6, 1, 2.0, 10)], 0, profit_base=800e3, revenue=4.5e6)
        self.assertEqual(opts[0]["ch"], "SH"); self.assertEqual(opts[0]["total"], 530e3)
        dhl = next(o for o in opts if o["ch"] == "DHL")
        self.assertEqual(dhl["total"], 1150e3); self.assertEqual(IC.flag(CFG, dhl), "🔴 LỖ")
        ch, why = IC.advise(CFG, opts, miss)
        self.assertEqual(ch, "SH"); self.assertIn("Đi DHL là LỖ", why); self.assertIn("thuế NK", why)

    def test_nhieu_item_dhl_re_hon(self):
        # 6 pcs hàng 30tr, thuế 0%, nhẹ: OZ = 6×600k, SH = 200k + 6×200k, DHL = 300k + 3kg×250k
        opts, _ = IC.compare(CFG, [L(30e6, 6, 0.5, 0)])
        self.assertEqual([o["ch"] for o in opts], ["DHL", "SH", "OZ"])

    def test_thieu_hs_kg_va_m3(self):
        opts, miss = IC.compare(CFG, [L(5e6, 1, None, None, "PN-1")], m3=0.5)
        self.assertEqual((miss["kg"], miss["hs"]), (["PN-1"], ["PN-1"]))
        sh = next(o for o in opts if o["ch"] == "SH"); self.assertEqual(sh["ship"], 1_000_000)   # 0,5 m3 × 2tr
        dhl = next(o for o in opts if o["ch"] == "DHL"); self.assertEqual(dhl["tax"], 500e3)       # chưa HS → 10% tạm
        self.assertIn("chưa có mã HS", IC.advise(CFG, opts, miss)[1])

    def test_cfg_hong(self):
        self.assertEqual(IC.cfg_from("không phải json")["SH_kg"], 15000)
        c = IC.cfg_from(json.dumps({"OZ_kg": 40000, "tiers": [[1e9, 1, 2, 3, 4], ["x"]], "la": 1}))
        self.assertEqual((c["OZ_kg"], c["tiers"], "la" in c), (40000, [[1e9, 1, 2, 3, 4]], False))


class AI(unittest.TestCase):
    def test_body_chi_mo_ta_hang(self):
        b = json.dumps(IC.build_body([{"code": "6ES7-214", "name": "PLC", "specs": "24VDC"}]), ensure_ascii=False)
        self.assertIn("6ES7-214", b); self.assertIn("google_search", b)
        for bad in ("Total", "VND", "customer", "PO-"): self.assertNotIn(bad, b.split("user")[-1])

    def test_parse(self):
        r = IC.parse('xx [{"i":1,"kg":"0.35","hs_code":"8537.10.19","tax_pct":0,"source":"siemens.com"},{"i":9,"kg":1}]', 1)
        self.assertEqual(r, {0: {"kg": 0.35, "hs": "85371019", "tax": 0.0, "src": "siemens.com"}})
        with self.assertRaises(RuntimeError): IC.parse("no", 1)

    def test_ask_cache_va_fallback_khong_search(self):
        sent = []
        def post(key, model, body, timeout):
            sent.append(body)
            if "tools" in body: raise RuntimeError("400 Search grounding is not supported")
            return '[{"i":1,"kg":2}]'
        IC._ask_cached.clear()
        with mock.patch("erp_help_ai._secret", side_effect=lambda n: "k" if n == "GEMINI_API_KEY" else ""), mock.patch("erp_help_ai._post", post):
            self.assertEqual(IC.ask([{"code": "A"}])[0][0]["kg"], 2.0)
            IC.ask([{"code": "A"}]); self.assertEqual(len(sent), 2)                   # lần 2 dùng cache
        with mock.patch("erp_help_ai._secret", return_value=""):
            self.assertIn("GEMINI_API_KEY", IC.ask([{"code": "A"}])[1])


if __name__ == "__main__": unittest.main()
