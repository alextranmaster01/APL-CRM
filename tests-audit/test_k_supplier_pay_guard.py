"""08/11 (dữ liệu thật: PO NCC 01APTC-8QGL5-1-1 trả 17,32tr > giá trị 15,9tr): chặn sửa / lưu trữ PO NCC đã trả."""
OLD = [{"po_number": "NCC-1", "supplier": "ABC", "total_vnd": 10_000_000, "total_rmb": 0},
       {"po_number": "NCC-2", "supplier": "XYZ", "total_vnd": 5_000_000, "total_rmb": 0}]
PAID = [{"supplier_po": "NCC-1", "status": "Đã trả", "currency": "VND", "amount_vnd_paid": 3_000_000},
        {"supplier_po": "NCC-1", "status": "Chờ trả", "currency": "VND", "amount_vnd_est": 7_000_000}]
line = lambda sup, vnd, rmb=0: {"Supplier": sup, "Total buying price(VND)": vnd, "Total buying price(rmb)": rmb}


def test_PG01_no_payments_no_check(A):
    assert A.supplier_po_pay_guard(OLD, [line("ABC", 1)], []) == ([], [])


def test_PG02_reduce_below_paid_blocked(A):
    e, _ = A.supplier_po_pay_guard(OLD, [line("ABC", 2_000_000), line("XYZ", 5_000_000)], PAID)
    assert len(e) == 1 and "NCC-1" in e[0] and "đã trả" in e[0]


def test_PG03_drop_paid_supplier_blocked(A):
    e, _ = A.supplier_po_pay_guard(OLD, [line("XYZ", 5_000_000)], PAID)
    assert e and "không được bỏ" in e[0]


def test_PG04_change_above_paid_warns(A):
    e, w = A.supplier_po_pay_guard(OLD, [line("ABC", 12_000_000), line("XYZ", 5_000_000)], PAID)
    assert not e and len(w) == 1 and "tự chia lại" in w[0]


def test_PG05_same_value_ok(A):
    assert A.supplier_po_pay_guard(OLD, [line("abc ", "10,000,000"), line("XYZ", 5_000_000)], PAID) == ([], [])


def test_PG06_archive_paid_blocked(A):
    e, _ = A.supplier_po_pay_guard(OLD, None, PAID)
    assert e and "lưu trữ" in e[0]
    assert A.supplier_po_pay_guard(OLD, None, [dict(PAID[1])]) == ([], [])


def test_PG07_rmb_uses_foreign_amount(A):
    old = [{"po_number": "NCC-R", "supplier": "CN", "total_vnd": 0, "total_rmb": 1000}]
    pays = [{"supplier_po": "NCC-R", "status": "Đã trả", "currency": "RMB", "amount_fc": 600, "amount_vnd_paid": 2_100_000}]
    assert A.supplier_po_pay_guard(old, [line("CN", 0, 500)], pays)[0]
    assert not A.supplier_po_pay_guard(old, [line("CN", 0, 700)], pays)[0]


def test_PG08_real_case_overpaid_blocked(A):
    """Tái hiện đúng số liệu thật: đã trả 17.320.000, PO NCC 15.916.000 -> lưu lại PO bị chặn, báo rõ."""
    old = [{"po_number": "01APTC-8QGL5-1-1", "supplier": "APTC", "total_vnd": 15_916_000, "total_rmb": 0}]
    pays = [{"supplier_po": "01APTC-8QGL5-1-1", "status": "Đã trả", "currency": "VND", "amount_vnd_paid": 17_320_000}]
    e, _ = A.supplier_po_pay_guard(old, [line("APTC", 15_916_000)], pays)
    assert e and "17,320,000" in e[0]


# ---------- KC: tên khách gõ tay ở Kho (dữ liệu thật main 08/11) gom về Master, không đoán lỗi chính tả ----------
CUST = [{"short_name": "SI FLEX", "eng_name": "SI FLEX VIETNAM CO., LTD", "vn_name": ""},
        {"short_name": "4P HP", "eng_name": "FOUR P ELECTRONICS JOINT STOCK COMPANY", "vn_name": ""},
        {"short_name": "FOXLING", "eng_name": "FOXLINK DA NANG ELECTRONICS COMPANY LIMITED", "vn_name": "CÔNG TY TNHH ĐIỆN TỬ FOXLINK ĐÀ NẴNG"},
        {"short_name": "SUN", "eng_name": "SUNHOUSE TECHNOLOGIES", "vn_name": "CÔNG TY CỔ PHẦN SUNHOUSE"},
        {"short_name": "HAENGSUNG", "eng_name": "HAENGSUNG ELECTRONICS VIET NAM CO.,LTD", "vn_name": "CÔNG TY TNHH HAENGSUNG"},
        {"short_name": "CHEMTRO", "eng_name": "CHEMTROVINA CO., LTD", "vn_name": "CÔNG TY TNHH CHEMTROVINA"}]


def _who(A, raw):
    return [n for n, _ in A.kho_sales_customers({"customer": raw}, CUST)[1]]


def test_KC01_spacing_variants(A):
    assert _who(A, "SIFLEX") == ["SI FLEX"] and _who(A, "4PHP") == ["4P HP"] and _who(A, "4P-HP") == ["4P HP"]


def test_KC02_company_lead_word(A):
    assert _who(A, "Foxlink anh Linh") == ["FOXLING"] and _who(A, "Sunhouse") == ["SUN"]


def test_KC03_existing_rules_unchanged(A):
    assert _who(A, "Chemtro") == ["CHEMTRO"] and _who(A, "HAENGSUNG a Thịnh") == ["HAENGSUNG"]


def test_KC04_typo_not_guessed(A):
    assert _who(A, "Haesong") == ["HAESONG"] and _who(A, "Cong ty  ABC") == ["CONG TY ABC"]


def test_KC05_case_and_dash_variants_one_customer(A):
    """08/11 thật: COSMO / Cosmo / CSG COSMO / CSG-Cosmo tính thành nhiều khách."""
    got = {(e, tuple(n for n, _ in w)) for e, w in (A.kho_sales_customers({"customer": c}, CUST) for c in ["CSG COSMO", "CSG-Cosmo", "CSG-COSMO", "csg  cosmo"])}
    assert got == {("CSG", ("COSMO",))}
    assert _who(A, "COSMO") == _who(A, "Cosmo") == _who(A, " cosmo ") == ["COSMO"]


def test_KC06_confirmed_aliases(A):
    """Anh Alex xác nhận 08/11: cặp 1-5 là cùng khách."""
    cust = CUST + [{"short_name": n} for n in ("UNIGEN", "COASIA", "HANA", "IMARKET")]
    w = lambda raw: [n for n, _ in A.kho_sales_customers({"customer": raw}, cust)[1]]
    for raw in ("Haesung", "HEASUNG", "Haessung", "HAENGSUG", "Haesung Mr Toàn", "CSG-HAESUNG"):
        assert w(raw) == ["HAENGSUNG"], raw
    assert w("UINIGEN") == ["UNIGEN"] and w("Cosia") == ["COASIA"] and w("HANNA") == ["HANA"]
    assert w("IMW-WH") == w("IIM-WH") == w("IMV-WH") == ["IMARKET"]
    assert w("DVH") == ["DVH"] and w("EMS") == ["EMS"]                       # cặp 6-9 chưa xác nhận: giữ nguyên


# ---------- CG: cùng nguyên lý cho PO KHÁCH (học 1 biết 10) ----------
INV = [{"po_no": "PO-9", "partner": "ACME", "amount": 8_000_000, "invoice_no": "HD1", "payment_status": "Chờ thanh toán"}]


def test_CG01_reduce_below_invoiced_blocked(A):
    e = A.customer_po_pay_guard("ACME", "PO-9", 5_000_000, INV)
    assert e and "đã xuất hóa đơn" in e[0]


def test_CG02_above_invoiced_ok_and_other_po_ignored(A):
    assert A.customer_po_pay_guard("ACME", "PO-9", 8_000_000, INV) == []
    assert A.customer_po_pay_guard("ACME", "PO-1", 1, INV) == []
    assert A.customer_po_pay_guard("OTHER", "PO-9", 1, INV) == []


# ---------- RS: PO NCC đổi giá trị -> chia lại đợt CHƯA TRẢ (thật: 01APTC-8QGL5-1-1 lịch 4.220 RMB, PO sửa còn 3.979) ----------
def _tot(rmb=0.0, vnd=0.0): return {"po": "N1", "rmb": rmb, "vnd": vnd}


def test_RS01_real_case_unpaid_single_stage_follows_new_value(A):
    pays = [{"id": 6, "supplier_po": "N1", "percent": 100, "currency": "RMB", "status": "Chờ trả", "amount_fc": 4220, "amount_vnd_est": 16880000}]
    assert A.supplier_pay_resync_rows(_tot(3979, 15916000), pays) == [(6, {"amount_fc": 3979.0, "amount_vnd_est": 15916000})]


def test_RS02_paid_stage_kept_rest_split_by_percent(A):
    pays = [{"id": 1, "supplier_po": "N1", "percent": 30, "status": "Đã trả", "amount_vnd_paid": 3_000_000, "amount_vnd_est": 3_000_000},
            {"id": 2, "supplier_po": "N1", "percent": 40, "status": "Chờ trả", "amount_vnd_est": 4_000_000},
            {"id": 3, "supplier_po": "N1", "percent": 30, "status": "Chờ trả", "amount_vnd_est": 3_000_000}]
    got = dict(A.supplier_pay_resync_rows(_tot(vnd=12_000_000), pays))
    assert 1 not in got and got[2]["amount_vnd_est"] == 5_142_857 and got[3]["amount_vnd_est"] == 3_857_143
    assert got[2]["amount_vnd_est"] + got[3]["amount_vnd_est"] + 3_000_000 == 12_000_000


def test_RS03_unchanged_or_all_paid_no_write(A):
    same = [{"id": 1, "supplier_po": "N1", "percent": 100, "status": "Chờ trả", "amount_fc": 0, "amount_vnd_est": 5_000_000}]
    assert A.supplier_pay_resync_rows(_tot(vnd=5_000_000), same) == []
    assert A.supplier_pay_resync_rows(_tot(vnd=1), [dict(same[0], status="Đã trả")]) == []
    assert A.supplier_pay_resync_rows(_tot(vnd=1), [dict(same[0], supplier_po="KHAC")]) == []
