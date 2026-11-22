"""Tăng tốc x2 (06/11): các hàm được tối ưu phải cho KẾT QUẢ GIỐNG HỆT bản cũ.
Bản cũ chép nguyên văn (REF_*) từ staging 5cc9e3d; đã so thêm trên dữ liệu staging thật (4.805 dòng Kho, 7.225 dòng doanh số – giống hệt)."""
import copy, itertools, datetime as _dt
import pytest

# 08/11: tham chiếu cập nhật theo gom tên Kho (CSG COSMO = CSG-COSMO, tên lạ viết HOA, gộp dấu cách)
REF_KHO = 'def kho_sales_customers(r, customers):\n    """Luật phân doanh số cho dòng Kho (PO KHÔNG qua quy trình báo giá, user 25/10) -> (pháp nhân, [(khách, tỷ lệ)]):\n    1) có mã HEV, không IMV CODE -> HANSOL · 2) có mã HEV + IMV CODE -> IMARKET\n    3) DRT -> chia đều cho các công ty Dreamtech trong Master data\n    4) \'OLP-DRT\', \'CSG-DRT\', \'NEXGA-AJAX\' = pháp nhân OLP/CSG/NEXGA + khách; khách có nhiều xưởng trong Master -> chia đều."""\n    names = [safe_str(c.get("short_name")) for c in customers if safe_str(c.get("short_name"))]\n    def find(*keys):\n        return next((n for n in names if norm_key(n) in keys), None) or next(\n            (safe_str(c.get("short_name")) for c in customers if any(k in norm_key(c.get("eng_name")) + norm_key(c.get("vn_name")) for k in keys if len(k) > 4)), None)\n    raw = safe_str(r.get("customer"))\n    m = re.match(r"^\\s*(" + "|".join(ENTITIES) + r")(?:\\s*-\\s*|\\s+)(.+)$", raw, re.I)\n    ent, rest = (m.group(1).upper(), m.group(2).strip()) if m else ("APL", raw)\n    hev = HEV_CODE_RE.search(safe_str(r.get("hev_code")).upper()) or HEV_CODE_RE.search(safe_str(r.get("item_code")).upper())\n    if hev:\n        return ent, [((find("imarket", "imv") or "IMARKET") if safe_str(r.get("imv_code")) else (find("hansol") or "HANSOL"), 1.0)]\n    first = norm_key(re.split(r"[\\s\\-_>/(]+", rest)[0]) if rest else ""\n    if first in ("imv", "imarket"): return ent, [(find("imarket", "imv") or "IMARKET", 1.0)]    # IMV-SEMV, IMV-HSL, IMV-HS... (user 25/10)\n    if first in ("hsl", "hansol"): return ent, [(find("hansol") or "HANSOL", 1.0)]              # HSL-IMV, HSL...\n    is_drt = first in ("drt", "dreamtech")\n    group = [c for c in customers if safe_str(c.get("short_name")) and (\n             norm_key(re.split(r"[\\s\\-_>/(]+", safe_str(c.get("short_name")))[0]) in ({first} | ({"drt", "dreamtech"} if is_drt else set()))\n             or (is_drt and "dreamtech" in norm_key(c.get("eng_name")) + norm_key(c.get("vn_name"))))]\n    gnames = list(dict.fromkeys(safe_str(c.get("short_name")) for c in group))\n    exact = next((n for n in names if norm_key(n) == norm_key(rest)), None)\n    if exact and not is_drt: return ent, [(exact, 1.0)]\n    if gnames: return ent, [(n, 1.0 / len(gnames)) for n in gnames]\n    return ent, [(re.sub(r"\\s+", " ", safe_str(rest or raw)).upper(), 1.0)]\n\n'
REF_PO_DATE = 'def parse_po_date(v, ym=None):\n    """Ngày PO trong file theo dõi: \'16/9\', \'1/10/26\', \'2026-10-02\', datetime. Excel hay đảo ngày/tháng (\'3/9\' thành 2026-03-09 ở\n    sheet tháng 9) -> nếu tháng lệch với tháng của sheet mà NGÀY = tháng sheet thì đảo lại. Thiếu năm -> năm của sheet."""\n    import datetime as _dt\n    Y, M = ym or (datetime.now().year, None)\n    if v is None or safe_str(v) == "": return None\n    if isinstance(v, (_dt.datetime, _dt.date)):\n        d = v.date() if isinstance(v, _dt.datetime) else v\n        if M and d.month != M and d.day == M and d.month <= 12:\n            try: d = _dt.date(d.year, d.day, d.month)\n            except ValueError: pass\n        return d\n    if isinstance(v, (int, float)) and 20000 < float(v) < 80000:       # số serial Excel\n        return (_dt.date(1899, 12, 30) + _dt.timedelta(days=int(v)))\n    s = safe_str(v)\n    m = re.fullmatch(r"(\\d{4})-(\\d{1,2})-(\\d{1,2})(?:[ T].*)?", s)\n    if m: return parse_po_date(_dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), ym)\n    m = re.fullmatch(r"(\\d{1,2})\\s*[/.\\-]\\s*(\\d{1,2})(?:\\s*[/.\\-]\\s*(\\d{2,4}))?\\.?", s)\n    if not m: return None\n    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)\n    y = (2000 + int(y) if len(y) == 2 else int(y)) if y else (Y - 1 if M and mo > M + 1 else Y)   # \'Dec\' trong sheet tháng 1 = năm trước\n    try: return _dt.date(y, mo, d)\n    except ValueError: return None\n\n'


@pytest.fixture(scope="module")
def ref(A):
    ns = dict(A._ns)
    exec(REF_KHO.replace("def kho_sales_customers(", "def ref_kho_sales_customers("), ns)
    exec(REF_PO_DATE.replace("def parse_po_date(", "def ref_parse_po_date(").replace("return parse_po_date(", "return ref_parse_po_date("), ns)
    return ns

CUSTS = [{"short_name": "HANSOL", "eng_name": "Hansol Electronics Vietnam"}, {"short_name": "IMARKET", "eng_name": "iMarket Vietnam"},
         {"short_name": "DRT-VINA", "eng_name": "Dreamtech Vina"}, {"short_name": "DRT HN", "eng_name": "x"}, {"short_name": "", "eng_name": "Dreamtech HP"},
         {"short_name": "SEMV", "eng_name": "Samsung"}, {"short_name": "SEMV-2", "vn_name": "Sam sung 2"}, {"short_name": "Dây quay", "eng_name": ""}]
ROWS = [{"customer": c, "hev_code": h, "imv_code": i, "item_code": ic}
        for c in ["DRT", "OLP-DRT", "CSG - SEMV", "IMV-HSL", "HSL-IMV", "Dreamtech", "semv", "", "NEXGA-AJAX", "dây quay", "HANSOL", "Lạ"]
        for h in ["", "02006-NOZZL-002", "tên hàng"] for i in ["", "X1"] for ic in ["", "02006-NOZZL-003"]]


def test_PF01_kho_sales_customers_same(A, ref):
    idx = A._kho_cust_index(CUSTS)
    for r in ROWS:
        exp = ref["ref_kho_sales_customers"](r, CUSTS)
        assert A.kho_sales_customers(r, CUSTS) == exp, r
        assert A.kho_sales_customers(r, CUSTS, idx) == exp, r


def test_PF02_kho_sales_orders_uses_index_same(A, ref, monkeypatch):
    rows = [dict(r, id=n, po_date="16/9", po_no=f"P{n % 7}", qty=1 + n % 3, po_unit_price_vnd=1000 * (1 + n % 5), item_name=f"Hàng {n % 11}")
            for n, r in enumerate(ROWS)]
    got = A.kho_sales_orders(copy.deepcopy(rows), [], CUSTS, [])
    monkeypatch.setitem(A._ns, "kho_sales_customers", lambda r, c, idx=None: ref["ref_kho_sales_customers"](r, c))
    exp = A.kho_sales_orders(copy.deepcopy(rows), [], CUSTS, [])
    assert got == exp and len(got) > 50


@pytest.mark.parametrize("v", ["16/9", "1/10/26", "2026-10-02", "2026-10-02 10:00", "3/9", "", None, "abc", 45000, 3.5, " 1/2 ",
                               _dt.date(2026, 3, 9), _dt.datetime(2026, 3, 9, 8), "31/2", "12.5.2025"])
def test_PF03_parse_po_date_memo_same(A, ref, v):
    for ym in (None, (2026, 9), (2026, 3), (2026, 1)):
        exp = ref["ref_parse_po_date"](v, ym)
        assert A.parse_po_date(v, ym) == exp and A.parse_po_date(v, ym) == exp      # lần 2 = lấy từ memo


def test_PF04_norm_key_fast_path(A):
    for v in ["Dây quay-01", " ABC ", "none", "None", "NaN", "nan", 12, 1.5, None, "Đường", "x" * 50, "  "]:
        a = A.norm_key(v); assert A.norm_key(v) == a
    assert A.norm_key("none") == "" and A.norm_key(" ABC ") == "abc" and A.norm_key("Đường") == "duong"


def test_PF05_app_memo_survives_rerun(A):
    m = A._app_memo("pytest_x"); m["k"] = 1
    assert A._app_memo("pytest_x") is m and A._app_memo("pytest_x")["k"] == 1


class _Q:
    def __init__(self, db, log): self.db, self.log, self.a, self.cnt = db, log, 0, False
    def select(self, *a, **k): self.cnt = k.get("count") == "exact"; return self
    def range(self, a, b): self.a, self.b = a, b; return self
    def execute(self):
        self.log.append(self.a)
        return type("R", (), {"data": [dict(r) for r in self.db[self.a:self.b + 1]], "count": len(self.db) if self.cnt else None})()


@pytest.mark.parametrize("n", [0, 5, 999, 1000, 1001, 4765, 5000])
def test_PF06_read_table_parallel_same_rows_in_order(A, monkeypatch, n):
    db, log = [{"id": i} for i in range(n)], []
    monkeypatch.setitem(A._ns, "supabase", type("C", (), {"table": lambda self, t: _Q(db, log)})())
    assert A._read_table_parallel("x") == db
    assert A._read_table("x") == db


def test_PF07_shared_table_stale_while_revalidate(A, monkeypatch):
    """Hết CACHE_TTL: trả bản đang có NGAY + đọc lại nền; có người ghi (phiên bản đổi) hoặc ↻ Làm mới: đọc lại ngay."""
    import time as _t
    ns, reads, db = A._ns, [], {"x": [{"id": 1}]}
    def fake_read(table):
        reads.append(table); return [dict(r) for r in db["x"]]
    monkeypatch.setitem(ns, "_read_table_parallel", fake_read)
    monkeypatch.setitem(ns, "CACHE_TTL", 90)
    started = []
    monkeypatch.setitem(ns, "_refresh_bg", lambda t, v: started.append((t, v)))
    ns["_TABLE_STORE"].pop("pf07", None)
    ver = ns["_shared"]()["ver"]["pf07"]
    assert A._read_table_shared("pf07", ver) == [{"id": 1}] and len(reads) == 1          # lần đầu: đọc
    db["x"] = [{"id": 2}]
    assert A._read_table_shared("pf07", ver) == [{"id": 1}] and len(reads) == 1          # còn hạn: không đọc
    e = ns["_TABLE_STORE"]["pf07"]; ns["_TABLE_STORE"]["pf07"] = (e[0], e[1] - 100) + tuple(e[2:])
    assert A._read_table_shared("pf07", ver) == [{"id": 1}] and started == [("pf07", ver)] and len(reads) == 1   # hết hạn: trả ngay, đọc nền
    rows = A._read_table_shared("pf07", ver + 1)                                          # có người ghi: đọc lại ngay
    assert rows == [{"id": 2}] and len(reads) == 2
    rows[0]["id"] = 99
    assert A._read_table_shared("pf07", ver + 1) == [{"id": 2}]                           # bản sao riêng, sửa không lan
    e = ns["_TABLE_STORE"]["pf07"]; ns["_TABLE_STORE"]["pf07"] = (e[0], e[1] - ns["STALE_MAX"] - 10) + tuple(e[2:])
    assert A._read_table_shared("pf07", ver + 1) == [{"id": 2}] and len(reads) == 3      # quá STALE_MAX (P5b: 1 giờ): đọc lại ngay
    ns["_TABLE_STORE"]["pf07"] = ns["_TABLE_STORE"]["pf07"][:3] + ("epoch-cu",)
    A._read_table_shared("pf07", ver + 1); assert len(reads) == 4                         # ↻ Làm mới (đổi epoch): đọc lại ngay
