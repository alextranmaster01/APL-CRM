"""T07 chống trùng khách / mã hàng (MISA M24-03): MST, tên chuẩn hoá, tên gần giống, mã 'ABC-123' == 'abc 123', rà trùng chỉ đọc."""

ROWS = [{"id": 1, "short_name": "HANSOL", "eng_name": "HANSOL ELECTRONICS VIETNAM CO., LTD", "tax_code": "2300-123 456"},
        {"id": 2, "short_name": "KAMI", "eng_name": "Công ty TNHH Kami Việt Nam", "tax_code": ""},
        {"id": 3, "short_name": "OLD", "eng_name": "Old Deleted Co", "tax_code": "999", "deleted": True}]


def _lv(d): return [x[0] for x in d]


def test_tax_block_with_without_dash(A):
    d = A.find_partner_dups({"short_name": "NEW", "tax_code": "2300123456"}, ROWS)
    assert _lv(d)[0] == "block" and d[0][2]["id"] == 1


def test_name_exact_block_case_accents(A):
    assert _lv(A.find_partner_dups({"short_name": "hansol"}, ROWS)) == ["block"]
    assert _lv(A.find_partner_dups({"short_name": "X", "vn_name": "CÔNG TY TNHH KAMI VIỆT NAM"}, ROWS)) == ["block"]


def test_name_near_warn(A):
    for n in ["Hansol Electronics", "HANSOL ELECTRONICS VINA", "Công ty TNHH Hansol Electronics Việt Nam"]:
        d = A.find_partner_dups({"short_name": "HSE", "eng_name": n}, ROWS)
        assert _lv(d) == ["warn"], n


def test_no_dup_empty_deleted_self(A):
    assert A.find_partner_dups({"short_name": "ABB", "eng_name": "ABB Ltd"}, ROWS) == []
    assert A.find_partner_dups({"short_name": "", "tax_code": ""}, ROWS) == []
    assert A.find_partner_dups({"short_name": "OLD", "tax_code": "999"}, ROWS) == []         # dòng đã xoá
    assert A.find_partner_dups({"id": 1, **ROWS[0]}, ROWS) == []                              # sửa chính nó
    assert A.find_partner_dups({"short_name": "Z"}, []) == []


def test_rules_off_and_warn(A):
    assert A.find_partner_dups({"short_name": "NEW", "tax_code": "2300123456"}, ROWS, {"tax": "off"}) == []
    assert _lv(A.find_partner_dups({"short_name": "HANSOL"}, ROWS, {"name": "warn"})) == ["warn"]


def test_item_code_normalized_block(A):
    items = [{"id": 1, "sku": "ABC-123", "item_name": "Belt", "specs": "15mm"}]
    assert _lv(A.find_item_dups("abc 123", "", "", items)) == ["block"]
    assert _lv(A.find_item_dups("X1", "", "", items, [{"sku": "HH1", "alias_code": "x-1"}])) == ["block"]
    assert _lv(A.find_item_dups("NEW1", "belt", "15 MM", items)) == ["warn"]
    assert A.find_item_dups("NEW1", "Belt", "20mm", items) == []
    assert A.find_item_dups("", "", "", items) == []


def test_scan_readonly(A):
    rows = ROWS + [{"id": 4, "short_name": "HANSOL2", "eng_name": "Hansol Electronics", "tax_code": "2300123456"}]
    before = [dict(r) for r in rows]
    g = A.scan_partner_dups(rows)
    assert len(g) == 1 and set(g[0][1]) == {"HANSOL", "HANSOL2"}
    assert rows == before
    ig = A.scan_item_dups([{"sku": "ABC-123", "item_name": "a"}, {"sku": "abc123", "item_name": "b"}, {"sku": "", "item_name": "c"}])
    assert ig == [("Mã abc123", ["ABC-123", "abc123"])]
