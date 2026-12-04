"""28/11 anh Alex (A+B+C): kết quả 🔍 gọn – 1 đối tượng 1 dòng, khớp chính xác lên đầu, ≤5 dòng/nhóm, bỏ dòng 'liên quan cùng mã'."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import erp_search_view as SV

rec = lambda t, row, direct=True, page="Báo giá": ("x", "record", {"table": t, "row": row, "direct": direct, "page": page, "label": "x", "query": "q"})

class T(unittest.TestCase):
    def test_one_po_one_row_and_exact_first(self):
        hits = {"📄 PO khách": [("PO-1 · A", "po", "PO-1")],
                "🔎 PO khách": [rec("db_customer_orders", {"po_number": "PO-1", "customer": "A", "item_code": "I1"}),
                               rec("db_customer_orders", {"po_number": "PO-1", "customer": "A", "item_code": "I2"}),
                               rec("db_customer_orders", {"po_number": "PO-12", "customer": "B"})],
                "🔎 Theo dõi PO": [rec("crm_po_follow", {"po_no": "PO-1", "customer": "A"})]}
        exact, groups = SV.build("po-1", hits)
        g = dict((t, (n, top)) for t, _, n, top in groups)
        self.assertEqual(g["PO khách"][0], 2)                 # PO-1 gộp 4 dòng thành 1 + PO-12
        self.assertEqual(g["PO khách"][1][0][2], "PO-1")       # khớp chính xác lên đầu
        self.assertEqual(len(exact), 1)

    def test_limit_and_related_rows_dropped(self):
        hits = {"🔎 Báo giá": [rec("crm_quotations_log", {"quote_no": f"Q{i}", "customer": "A"}) for i in range(12)]
                + [rec("crm_quotations_log", {"quote_no": "REL", "customer": "A"}, direct=False)]}
        exact, groups = SV.build("abc", hits)
        t, page, n, top = groups[0]
        self.assertEqual((t, page, n, len(top)), ("Báo giá", "Báo giá", 12, 5))
        self.assertFalse(exact)

    def test_quote_lines_grouped_per_quote(self):
        hits = {"🔎 Báo giá": [rec("crm_quotations_log", {"quote_no": "Q1", "customer": "A", "item_code": c}) for c in ("a", "b", "c")]}
        self.assertEqual(SV.build("q1", hits)[1][0][2], 1)

    def test_other_pages_excludes_current(self):
        groups = [("Báo giá", "Báo giá", 3, []), ("Kho hàng", "Kho hàng", 2, []), ("Mã hàng", "Master data", 1, [])]
        self.assertEqual(SV.other_pages(groups, "Báo giá"), {"Kho hàng": [("Kho hàng", 2)], "Master data": [("Mã hàng", 1)]})

    def test_flow_order(self):   # 04/12: xếp dọc theo luồng BG → PO khách → PO NCC → Tracking → Hóa đơn
        order = [t for t, _ in SV.TYPES]
        self.assertEqual(order[:5], ["Báo giá", "PO khách", "PO NCC", "Tracking & kiện hàng", "Hóa đơn & chứng từ"])

    def test_view_table_no_repeat_no_empty_col(self):   # 04/12 ca HEL-3R9GS: dòng 'HANA' = File PO / Trả NCC, không lặp chữ
        f = ("HANA", "record", {"table": "crm_po_files", "row": {"customer": "HANA", "supplier": "06 APL-HELLER", "customer_po": "HMV2-1", "file_name": "HEL-1.xlsx"}})
        p = ("HEL-1 · 06 APL-HELLER (PO khách HMV2-1)", "po", "HEL-1")
        rows, entries, cols = SV.view_table([f, f, p], "PO khách")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], {"Số / mã": "HMV2-1", "Khách / NCC": "HANA → 06 APL-HELLER", "Nội dung": "File PO · HEL-1.xlsx"})
        self.assertEqual(rows[1], {"Số / mã": "HEL-1", "Khách / NCC": "06 APL-HELLER", "Nội dung": "PO khách HMV2-1"})
        rows, _, cols = SV.view_table([("HMV2 · HANA", "po", "HMV2")])
        self.assertEqual(cols, ["Số / mã", "Khách / NCC"])   # cột Nội dung trống -> ẩn

if __name__ == "__main__": unittest.main()
