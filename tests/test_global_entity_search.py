import unittest
from erp_global_search import search, SOURCES

class LegalEntitySearch(unittest.TestCase):
    def test_search_keeps_access_and_entity_boundaries(self):
        data = {
            "crm_quotations_log": [
                {"history_id":"A1","customer":"A","date":"D","quote_no":"Q","item_code":"ABC","config_data":'{"entity":"APL"}'},
                {"history_id":"A1","customer":"A","date":"D","quote_no":"Q","item_code":"ABC-2"},
                {"history_id":"B1","customer":"B","date":"D","quote_no":"Q","item_code":"ABC","config_data":'{"entity":"CSG"}'},
                {"history_id":"C2","customer":"C","date":"D","quote_no":"R","item_code":"ABC","config_data":'{"entity":"APL"}'},
            ],
            "crm_documents": [
                {"customer":"A","doc_no":"D1","entity":"APL","po_no":"ABC"},
                {"customer":"A","doc_no":"D2","entity":"CSG","po_no":"ABC"},
                {"customer":"A","doc_no":"D3","po_no":"ABC"},
            ],
            "crm_items": [{"sku":"ABC","name":"Shared item"}],
            "db_customer_orders": [{"customer":"A","po_number":"ABC","quote_ref":"APL-Q"}],
        }
        kw = dict(visible=lambda t,r: r.get("customer") != "C", entity_names=["APL","CSG"])
        hits = search("ABC", lambda t: data.get(t, []), {p for _,_,p in SOURCES}, entity="APL", **kw)
        self.assertEqual(set(hits), {"Báo giá","Chứng từ","PO khách"})
        self.assertEqual([r["row"]["doc_no"] for r in hits["Chứng từ"]], ["D1"])
        self.assertEqual({r["row"]["item_code"] for r in hits["Báo giá"] if r["direct"]}, {"ABC", "ABC-2"})
        only = search("", lambda t: data.get(t, []), {"Hóa đơn & Chứng từ"}, entity="CSG", **kw)
        self.assertEqual([r["row"]["doc_no"] for r in only["Chứng từ"]], ["D2"])
        self.assertFalse(search("unrelated", lambda t: data.get(t, []), {"Báo giá"}, entity="APL", **kw))

    def test_conflict_and_unrecognized_are_not_guessed(self):
        data = {"db_customer_orders": [
            {"customer":"A","po_number":"P1","entity":"APL","quote_ref":"CSG-01"},
            {"customer":"A","po_number":"P2","quote_ref":"APLUS-01"},
            {"customer":"A","po_number":"P3","entity":"APL"},
        ]}
        hits = search("", lambda t: data.get(t, []), {"Quản lý PO"}, entity="APL", entity_names=["APL","CSG"])
        self.assertEqual([r["row"]["po_number"] for r in hits["PO khách"]], ["P3"])
