import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_misa_connector import DraftError, SimulationOutbox, prepare_delivery
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor


class TestConnector(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "simulation.db"
        self.q = SimulationOutbox(self.path)
        self.row = {"Khóa dòng ERP": "batch1/line1", "Pháp nhân ERP": "APL",
                    "Ngày giao": "2026-12-16", "Mã đợt ERP": "GH01", "PO khách": "PO1",
                    "SL giao đợt này": "2.500"}
        self.mapping = dict(tenant="AMIS-TEST", customer_code="KH1", sku_code="SKU1",
                            warehouse_code="K1", unit_code="PCS")
        self.draft = prepare_delivery(self.row, **self.mapping)

    def test_existing_erp_delivery_adapter(self):
        from datetime import date
        from erp_misa_offline import delivery_export_rows
        b = dict(id="batch1", customer="A", proof_doc="GH01", delivered_on="2026-12-16",
                 details=[dict(id="line1", po_no="PO1", item_code="ITEM", qty_before=3, qty_after=5.5)])
        docs = [dict(doc_no="GH01", doc_type="Biên bản giao hàng", customer="A",
                     entity="APL", file_id="test-proof")]
        rows = delivery_export_rows([b], docs, date(2026,12,16), date(2026,12,16),
                                    lambda item, customer: "SKU1")
        self.assertEqual(prepare_delivery(rows[0], **self.mapping), self.draft)

    def test_decimal_no_float(self):
        self.assertEqual(self.draft["quantity"], "2.5")

    def test_partial_delivery_source(self):
        self.assertEqual(self.draft["source_key"], "batch1/line1")
        self.assertNotIn("revenue", self.draft)

    def test_no_mapping_guess(self):
        for k in self.mapping:
            with self.subTest(k=k), self.assertRaises(DraftError):
                prepare_delivery(self.row, **(self.mapping | {k:""}))

    def test_missing_entity(self):
        with self.assertRaises(DraftError):
            prepare_delivery(self.row | {"Pháp nhân ERP":""}, **self.mapping)

    def test_already_linked(self):
        with self.assertRaises(DraftError):
            prepare_delivery(self.row | {"Số CT MISA":"CT01"}, **self.mapping)

    def test_invalid_quantity(self):
        for value in ("NaN", "Infinity", "0", "-1", "1e100", "0.0000000001"):
            with self.subTest(value=value), self.assertRaises(DraftError):
                prepare_delivery(self.row | {"SL giao đợt này":value}, **self.mapping)

    def test_invalid_date(self):
        with self.assertRaises(DraftError):
            prepare_delivery(self.row | {"Ngày giao":"invalid"}, **self.mapping)

    def test_register_duplicate_is_idempotent(self):
        key = self.q.register(self.draft)
        self.assertEqual(self.q.register(self.draft), key)
        self.assertEqual(SimulationOutbox(self.path).get(key)["state"], "pending")

    def test_changed_destination_rejected(self):
        self.q.register(self.draft)
        for field, value in (("tenant","OTHER"), ("entity","OTHER"), ("quantity","3")):
            with self.subTest(field=field), self.assertRaises(DraftError):
                self.q.register(self.draft | {field:value})

    def test_approval_gate(self):
        key = self.q.register(self.draft)
        with self.assertRaises(DraftError):
            self.q.claim(key)
        self.q.approve(key, "test-accountant")
        self.q.claim(key)
        self.q.finish(key, success=True)
        self.assertEqual(self.q.get(key)["state"], "simulated")
        self.assertTrue(self.q.get(key)["result_ref"].startswith("SIM:"))

    def test_uncertain_not_replayed(self):
        key = self.q.register(self.draft)
        self.q.approve(key,"test-accountant")
        self.q.claim(key)
        self.q.finish(key, success=False)
        self.assertEqual(self.q.get(key)["state"],"uncertain")
        with self.assertRaises(DraftError):
            self.q.claim(key)

    def test_concurrent_claim_one_wins(self):
        key = self.q.register(self.draft)
        self.q.approve(key,"test-accountant")
        def claim(_):
            try:
                SimulationOutbox(self.path).claim(key)
                return True
            except DraftError:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(claim, range(16))),1)

    def test_reject_forged_contract(self):
        for draft in (self.draft | {"amount":"100"}, self.draft | {"quantity":"NaN"},
                      self.draft | {"quantity":"2.500"}, self.draft | {"version":"unknown"}):
            with self.assertRaises(DraftError):
                self.q.register(draft)

    def test_crash_in_flight_not_replayed(self):
        key = self.q.register(self.draft)
        self.q.approve(key,"test-accountant")
        self.q.claim(key)
        rebuilt = SimulationOutbox(self.path)
        self.assertEqual(rebuilt.get(key)["state"],"simulating")
        with self.assertRaises(DraftError):
            rebuilt.claim(key)


if __name__ == "__main__":
    unittest.main()
