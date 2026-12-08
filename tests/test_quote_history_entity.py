import unittest
import pandas as pd

from erp_quote_history_entity import CONFLICT_ENTITY, UNKNOWN_ENTITY, quote_history_entities


class QuoteHistoryEntityTest(unittest.TestCase):
    def test_keeps_item_rows_and_exact_quote_identity(self):
        rows = pd.DataFrame([
            ("2026-12-01", "A", "Q1", '{"entity":"apl"}'),
            ("2026-12-01", "A", "Q1", None),
            ("2026-12-01", "A", "Q1-R1", {"entity":"SCT"}),
            ("2026-12-01", "B", "Q1", {"entity":"SCT"}),
            ("2026-12-02", "A", "Q1", {}),
            ("2026-12-01", "C", "OLD", '{"full_data":[]}'),
        ], columns=["date", "customer", "quote_no", "config_data"], index=[9, 2, 7, 1, 3, 5])
        self.assertEqual(quote_history_entities(rows, ["APL", "SCT"]),
                         ["APL", "APL", "SCT", "SCT", UNKNOWN_ENTITY, UNKNOWN_ENTITY])
        self.assertEqual(list(rows.index), [9, 2, 7, 1, 3, 5])

    def test_conflict_is_not_classified_under_either_company(self):
        rows = pd.DataFrame([("", "A", "Q2", {"entity":"APL"}),
                             ("", "A", "Q2", {"entity":"Other"}),
                             ("", "B", "Q2", "{broken")],
                            columns=["date", "customer", "quote_no", "config_data"])
        self.assertEqual(quote_history_entities(rows), [CONFLICT_ENTITY, CONFLICT_ENTITY, UNKNOWN_ENTITY])

    def test_full_snapshot_and_light_row_use_same_entity(self):
        rows = pd.DataFrame([
            ("d", "A", "Q", '{"full_data":["' + "x" * 5000 + '"],"entity":"APL"}'),
            ("d", "A", "Q", {"entity":"APL"}),
        ], columns=["date", "customer", "quote_no", "config_data"])
        self.assertEqual(quote_history_entities(rows), ["APL", "APL"])
