import unittest
from datetime import date
from erp_hs_tariff import hs8, rate, effective, lookup, load_tariffs


class TariffPreviewTests(unittest.TestCase):
    def test_codes(self):
        for value in ("01012100", "0101.21.00"):
            self.assertEqual(hs8(value), "01012100")
        for value in ("", "1234", "123456789", "AB01012100", 1012100, None):
            self.assertIsNone(hs8(value))

    def test_rates(self):
        self.assertEqual(rate("0"), 0)
        self.assertEqual(rate("6,7%"), 6.7)
        for value in ("", None, "*", "*/8/10", "0/5", "-1", "101"):
            self.assertIsNone(rate(value))

    def test_dates(self):
        self.assertEqual(effective("05/04/2026"), date(2026,4,5))
        self.assertIsNone(effective("30/06/20025"))

    def test_exact_lookup(self):
        db={"rows":{"01012100":[{"mfn":{"raw":"0"}, "vat":{"raw":"*/8/10"}}]},
            "fta":{"01012100":{"ACFTA":[{"raw":"*"}]}}}
        rows,rates=lookup(db,"0101.21.00")
        self.assertEqual(len(rows),1)
        self.assertEqual([r[1]["raw"] for r in rates],["0","*/8/10","*"])
        for i in range(100):
            self.assertEqual(lookup(db,str(i).zfill(8)),([],[]))

    def test_reject_unverified_workbook(self):
        with self.assertRaises(ValueError):
            load_tariffs(b"fake")


if __name__ == "__main__":
    unittest.main()
