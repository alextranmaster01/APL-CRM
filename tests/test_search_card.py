import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_search_card import card


class SearchCardTests(unittest.TestCase):
    def test_draft_is_readable_and_hides_technical_fields(self):
        rows = [{"Item code": f"C{i}", "Item name": "N" * 400, "Q'ty": 1} for i in range(30)]
        raw = {"draft_key": "266db5999eca", "updated_at": "2026-11-28T07:50:00", "data": json.dumps(
            {"rows": rows, "customer": "AJAX", "quote_no": "AJAX-1", "owner": "alex", "params": {"end": 0}})}
        kind, pairs, lines = card("crm_quote_drafts", {"draft_key": "266db5999eca"}, raw)
        d = dict(pairs)
        self.assertIn("nháp", kind)
        self.assertEqual((d["Số báo giá"], d["Khách"], d["Số item"], d["Người soạn"]), ("AJAX-1", "AJAX", "30", "alex"))
        self.assertNotIn("266db5999eca", " ".join(v for _, v in pairs))
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(len(v) <= 140 for _, v in pairs) and all(len(x) <= 140 for x in lines))

    def test_quote_log_row_hides_history_and_config(self):
        row = {"history_id": "IMP-KHO-1", "config_data": "", "quote_no": "VTN1", "customer": "NEXGA", "item_code": "KLJ", "date": "2026-09-26"}
        _, pairs, _ = card("crm_quotations_log", row)
        labels = [k for k, _ in pairs]
        self.assertEqual(labels[:2], ["Số báo giá", "Khách"])
        self.assertNotIn("IMP-KHO-1", " ".join(v for _, v in pairs))

    def test_empty_values_skipped(self):
        _, pairs, lines = card("crm_purchases", {"item_code": "A", "item_name": None, "specs": "nan", "supplier_name": ""})
        self.assertEqual(pairs, [("Mã item", "A")]); self.assertEqual(lines, [])


if __name__ == "__main__": unittest.main()
