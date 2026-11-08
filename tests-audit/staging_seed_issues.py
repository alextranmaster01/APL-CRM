"""SEED dữ liệu giả có "issue" trên Supabase STAGING để anh Alex bấm thử từng tab (~5 issue/tab).
Mọi mã có tiền tố TEST-S (PO, PO NCC, HĐ, tờ khai, bill, khách, NCC, job, dự án) -> dọn sạch bằng --clean.
Chỉ chạy trên staging (host qxmmqwrnbfibhvdimusl), host khác dừng ngay.

  python tests-audit/staging_seed_issues.py            # dọn TEST-S cũ rồi nạp mới (ngày tính theo hôm nay giờ VN)
  python tests-audit/staging_seed_issues.py --clean    # chỉ dọn sạch
Key: SEED_SECRETS=<file toml> (mặc định ~/.streamlit/secrets_staging.toml, rồi ~/.streamlit/secrets.toml), mục [supabase] url/key.
"""
import hashlib, json, os, re, sys, tomllib, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

STAGING = "qxmmqwrnbfibhvdimusl.supabase.co"
P = "TEST-S"                       # tiền tố mọi mã giả
KA, KB = "TEST-S KHÁCH A", "TEST-S KHÁCH B"
N1, N2 = "TEST-S NCC 1", "TEST-S NCC 2"


def _secrets():
    for f in (os.environ.get("SEED_SECRETS"), "~/.streamlit/secrets_staging.toml", "~/.streamlit/secrets.toml"):
        if f and os.path.exists(os.path.expanduser(f)):
            return tomllib.load(open(os.path.expanduser(f), "rb"))["supabase"]
    sys.exit("Không thấy file secrets staging")


_c = _secrets(); URL, KEY = _c["url"].rstrip("/"), _c["key"]
if urllib.parse.urlparse(URL).hostname != STAGING: sys.exit(f"DỪNG: {URL} không phải STAGING")
H = {"apikey": KEY, "Authorization": "Bearer " + KEY, "Content-Type": "application/json"}


def req(method, path, body=None, prefer=None):
    h = dict(H, **({"Prefer": prefer} if prefer else {}))
    r = urllib.request.Request(f"{URL}/rest/v1/{path}", data=None if body is None else json.dumps(body).encode(), headers=h, method=method)
    try:
        with urllib.request.urlopen(r) as f:
            t = f.read(); return json.loads(t) if t else []
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} {method} {path}: {e.read().decode()[:500]}")


def ins(t, rows):
    keys = {k for r in rows for k in r}
    return req("POST", t, [{k: r.get(k) for k in keys} for r in rows], "return=representation")


# ---- hàm khóa giống app (streamlit_app.norm_key / order_line_key / quote_item_key) ----
def norm_key(v):
    s = unicodedata.normalize("NFD", str(v or "").lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def line_key(code, name="", specs="", n=0):
    return hashlib.sha1("|".join([norm_key(code), norm_key(name), norm_key(specs), str(n)]).encode()).hexdigest()[:16]


# (bảng, cột, mẫu ilike) để dọn
CLEAN = [("crm_customs_lines", "decl_no", f"{P}-*"), ("crm_customs_decl", "decl_no", f"{P}-*"),
         ("crm_shipments", "bill_no", f"{P}-*"), ("crm_supplier_payments", "supplier_po", f"{P}-*"),
         ("crm_payments", "po_no", f"{P}-*"), ("crm_po_follow", "po_no", f"{P}-*"), ("crm_tracking", "po_no", f"{P}-*"),
         ("db_supplier_orders", "po_number", f"{P}-*"), ("db_customer_orders", "po_number", f"{P}-*"),
         ("crm_quote_outcomes", "quote_no", f"{P}-*"), ("crm_quotations_log", "quote_no", f"{P}-*"),
         ("crm_purchases", "item_code", f"{P}-*"), ("crm_issues", "customer_name", f"{P}*"),
         ("crm_repair_jobs", "job_key", f"{P}-*"), ("crm_project_tasks", "project_code", f"{P}-*"),
         ("crm_projects", "project_code", f"{P}-*"), ("crm_documents", "po_no", f"{P}-*")]


def clean():
    n = 0
    for t, c, pat in CLEAN:
        try: n += len(req("DELETE", f"{t}?{c}=ilike.{urllib.parse.quote(pat)}", prefer="return=representation"))
        except RuntimeError as e: print("  bỏ qua", t, str(e)[:120])
    return n


def seed():
    vn = datetime.now(timezone(timedelta(hours=7))); T = vn.date()
    d = lambda k: (T + timedelta(days=k)).isoformat()
    dmy = lambda k: (T + timedelta(days=k)).strftime("%d/%m/%Y")
    ago = lambda h: (datetime.utcnow() - timedelta(hours=h)).isoformat(timespec="seconds")
    po = lambda s: f"{P}-PO{s}"; ncc = lambda s: f"{P}-N{s}"
    out = {}

    # ---------- PO khách (Quản lý PO) ----------
    CO = []  # (po, khách, code, name, qty, đơn giá)
    lines = [("01", KA, "A1", "Van khí thử A1", 2, 1_000_000), ("01", KA, "A2", "Cảm biến thử A2", 1, 3_000_000),
             ("02", KA, "B1", "Đầu hút thử B1", 4, 500_000),
             ("03", KB, "C1", "Xy lanh thử C1", 10, 800_000), ("03", KB, "C2", "Gioăng thử C2", 5, 200_000),
             ("04", KB, "D1", "Bo mạch thử D1", 3, 2_000_000), ("05", KA, "E1", "Robot thử E1", 1, 10_000_000),
             ("06", KB, "F1", "Motor thử F1", 2, 1_500_000), ("07", KA, "G1", "Encoder thử G1", 1, 4_000_000),
             ("08", KB, "H1", "Băng tải thử H1", 1, 7_000_000), ("09", KA, "I1", "Nozzle thử I1", 5, 100_000),
             ("09", KB, "I1", "Nozzle thử I1", 3, 100_000), ("10", KA, "J1", "Feeder thử J1", 1, 2_500_000)]
    seen = {}
    for s, cus, code, name, q, u in lines:
        c = f"{P}-ITEM-{code}"; k = (s, cus, c); n = seen.get(k, 0); seen[k] = n + 1
        CO.append(dict(po_number=po(s), customer=cus, order_date=d(-20), item_code=c, item_name=name, specs="TEST",
                       qty=q, unit_price=u, total_price=q * u, eta=d(10), created_by="seed", line_key=line_key(c, name, "TEST", n)))
    ins("db_customer_orders", CO)
    item = {r["item_code"]: r for r in CO}

    # ---------- PO NCC (nối PO khách qua customer_po) ----------
    def so(n, sup, s, cus, code, q, vnd):
        it = item[f"{P}-ITEM-{code}"]
        return dict(po_number=ncc(n), supplier=sup, order_date=dmy(-18), item_code=it["item_code"], item_name=it["item_name"], specs="TEST",
                    qty=q, buying_price_vnd=vnd, total_vnd=q * vnd, exchange_rate=4000, buying_price_rmb=vnd / 4000, total_rmb=q * vnd / 4000,
                    eta=dmy(14), customer_po=po(s), customer=cus, leadtime="14", line_key=line_key(it["item_code"], it["item_name"], "TEST"))
    SO = [so("01", N1, "01", KA, "A1", 2, 600_000), so("01", N1, "01", KA, "A2", 1, 1_800_000),
          so("02", N2, "02", KA, "B1", 4, 300_000),
          so("03", N1, "03", KB, "C1", 10, 400_000), so("03", N1, "03", KB, "C2", 5, 200_000),
          so("04", N2, "04", KB, "D1", 3, 1_200_000), so("07", N1, "07", KA, "G1", 1, 2_000_000),
          so("10", N2, "10", KA, "J1", 1, 1_000_000),
          dict(so("90", N1, "01", KA, "A1", 1, 600_000), customer_po=f"{P}-PO-KHONG-CO")]   # mồ côi
    ins("db_supplier_orders", SO)

    # ---------- Tracking ----------
    TR = [dict(po_no=ncc("01"), partner=N1, order_type="NCC", status="Chờ đặt hàng", eta=d(14), created_ts=ago(30)),
          dict(po_no=ncc("02"), partner=N2, order_type="NCC", status="Chờ đặt hàng", eta=d(14), created_ts=ago(21)),
          dict(po_no=ncc("03"), partner=N1, order_type="NCC", status="Ordered", eta=d(-5), created_ts=ago(400)),
          dict(po_no=ncc("04"), partner=N2, order_type="NCC", status="Arrived", eta=d(-1), created_ts=ago(400)),
          dict(po_no=ncc("07"), partner=N1, order_type="NCC", status="Delivered", eta=d(-10), created_ts=ago(600)),
          dict(po_no=ncc("10"), partner=N2, order_type="NCC", status="Delivered", eta=d(-10), created_ts=ago(600)),
          dict(po_no=ncc("95"), partner=N2, order_type="NCC", status="Ordered", eta=d(20), created_ts=ago(50)),   # mồ côi
          dict(po_no=f"{po('05')}-NCC", partner=N1, order_type="NCC", status="Chờ đặt hàng", eta=d(14), created_ts=ago(26)),   # chưa có item, PO gốc dò theo tên → nút sang PO khách → 🏭
          dict(po_no=po("01"), partner=KA, order_type="KH", status="Ordered", eta=d(-3)),
          dict(po_no=po("02"), partner=KA, order_type="KH", status="Ordered", eta=d(4)),
          dict(po_no=po("03"), partner=KB, order_type="KH", status="Ordered", eta=d(20)),
          dict(po_no=po("04"), partner=KB, order_type="KH", status="Shipping", eta=d(2)),
          dict(po_no=po("05"), partner=KA, order_type="KH", status="Delivered", eta=d(-20), delivered_on=d(-20)),
          dict(po_no=po("06"), partner=KB, order_type="KH", status="Delivered", eta=d(-15), delivered_on=d(-15)),
          dict(po_no=po("07"), partner=KA, order_type="KH", status="Delivered", eta=d(-8), delivered_on=d(-8)),
          dict(po_no=po("08"), partner=KB, order_type="KH", status="Ordered", eta=d(25)),
          dict(po_no=po("10"), partner=KA, order_type="KH", status="Delivered", eta=d(-5), delivered_on=d(-5))]
    for r in TR:
        r.setdefault("created_ts", ago(200)); r["last_update"] = dmy(0)
        r["eta"] = datetime.fromisoformat(r["eta"]).strftime("%d/%m/%Y")   # cùng định dạng app ghi (upsert_tracking)
    ins("crm_tracking", TR)

    # ---------- Đếm ngược giao hàng ----------
    def fl(s, cus, code, deadline, status="pending"):
        it = next(r for r in CO if r["po_number"] == po(s) and r["customer"] == cus and r["item_code"] == f"{P}-ITEM-{code}")
        return dict(follow_key=f"{P}-FL{s}-{code}", source="CRM", sheet="", po_no=po(s), customer=cus, po_date=d(-20), deadline=deadline,
                    deadline_manual="Y" if deadline else None, item_code=it["item_code"], item_name=it["item_name"], qty=it["qty"],
                    unit_price=it["unit_price"], amount=it["total_price"], status=status)
    FL = [fl("01", KA, "A1", d(-3)), fl("01", KA, "A2", d(-3)), fl("02", KA, "B1", d(0)), fl("03", KB, "C1", d(5)),
          fl("03", KB, "C2", d(5)), fl("04", KB, "D1", None),
          dict(follow_key=f"{P}-FL94", source="CRM", sheet="", po_no=f"{P}-PO94", customer=KA, deadline=d(3), deadline_manual="Y",
               item_code=f"{P}-ITEM-Z9", item_name="Dòng mồ côi", qty=1, status="pending")]
    ins("crm_po_follow", FL)

    # ---------- Công nợ khách / hóa đơn ----------
    PAY = [dict(po_no=po("04"), partner=KB, payment_status="Đợi xuất hóa đơn", amount=6_000_000, delivered_date=d(-1)),
           dict(po_no=po("05"), partner=KA, payment_status="Đợi thanh toán", invoice_no=f"{P}-INV05", invoice_date=d(-45),
                eta_payment=d(-15), amount=12_000_000, delivered_date=d(-20)),
           dict(po_no=po("06"), partner=KB, payment_status="Đã nhận thanh toán", invoice_no=f"{P}-INV06", invoice_date=d(-15),
                eta_payment=d(-1), amount=3_000_000, delivered_date=d(-15)),
           dict(po_no=po("07"), partner=KA, payment_status="Đã nhận thanh toán", payment_date=d(-2), eta_payment=d(-2),
                amount=4_000_000, delivered_date=d(-8)),
           dict(po_no=po("08"), partner=KB, payment_status="Đợi thanh toán", invoice_no=f"{P}-INV08", invoice_date=d(-3),
                amount=7_000_000),
           dict(po_no=po("10"), partner=KA, payment_status="Đợi thanh toán", invoice_no=f"{P}-INV10", invoice_date=d(-5),
                eta_payment=d(3), amount=2_500_000, delivered_date=d(-5)),
           dict(po_no=f"{P}-PO92", partner=KA, payment_status="Đợi thanh toán", invoice_no=f"{P}-INV92", eta_payment=d(20), amount=1_000_000)]
    ins("crm_payments", PAY)

    # ---------- Trả NCC ----------
    def sp(n, sup, s, cus, stage, pct, est, due, status="Chưa trả", **kw):
        return dict(supplier_po=ncc(n), supplier=sup, customer=cus, customer_po=po(s), stage=stage, percent=pct, currency="VND",
                    amount_fc=est, amount_vnd_est=est, due_date=due, status=status, created_by="seed", **kw)
    SP = [sp("02", N2, "02", KA, "Trả 100%", 100, 1_200_000, dmy(4)),
          sp("03", N1, "03", KB, "Cọc 30%", 30, 1_500_000, dmy(-12), "Đã trả", paid_date=dmy(-10), amount_vnd_paid=1_500_000, rate_paid=1),
          sp("03", N1, "03", KB, "Trả 70%", 70, 3_500_000, dmy(-6)),
          sp("04", N2, "04", KB, "Trả 100%", 100, 2_000_000, dmy(30)),
          sp("07", N1, "07", KA, "Trả 100%", 100, 2_000_000, dmy(-9), "Đã trả", paid_date=dmy(-9), amount_vnd_paid=2_600_000,
             rate_paid=1, ref_no=f"{P}-UNC07", paid_by="seed"),
          sp("10", N2, "10", KA, "Trả 100%", 100, 1_000_000, None),
          sp("91", N1, "01", KA, "Trả 100%", 100, 500_000, dmy(10))]   # mồ côi
    ins("crm_supplier_payments", SP)

    # ---------- Kiện hàng & tờ khai (Invoice HQ) ----------
    SH = [dict(carrier="TEST-S DHL", bill_no=f"{P}-AWB01", dispatched_on=d(-4), eta=d(1), status="In transit", phase="customs pending",
               customs_provider="", invoice_no="", note="seed", actor="seed"),
          dict(carrier="TEST-S DHL", bill_no=f"{P}-AWB02", dispatched_on=d(-6), eta=d(-1), status="In transit", phase="customs clearance",
               customs_provider="TEST-S DV HQ", invoice_no=f"{P}-CI02", note="seed", actor="seed"),
          dict(carrier="TEST-S FEDEX", bill_no=f"{P}-AWB03", dispatched_on=d(-8), eta=d(-2), status="In transit", phase="customs clearance",
               customs_provider="TEST-S DV HQ", invoice_no=f"{P}-CI03", note="seed", actor="seed")]
    ins("crm_shipments", SH)
    c1, c2 = item[f"{P}-ITEM-C1"], item[f"{P}-ITEM-C2"]
    DE = [dict(decl_no=f"{P}-TK01", kind="IMP", type_code="A11", reg_date=d(-3), importer="TEST-S APL", exporter=N1,
               invoice_no=f"{P}-CI03", currency="VND", invoice_value=5_000_000, customs_value_vnd=5_000_000, fx_rate=1,
               import_tax=500_000, vat=440_000, gross_kg=12, bill_no=f"{P}-AWB03", supplier_pos=ncc("03"), freight_vnd=300_000, created_by="seed"),
          dict(decl_no=f"{P}-TK02", kind="IMP", type_code="A11", reg_date=d(-10), release_date=d(-9), importer="TEST-S APL",
               invoice_no="", currency="VND", invoice_value=600_000, customs_value_vnd=600_000, fx_rate=1, import_tax=60_000, vat=53_000,
               supplier_pos=ncc("93"), file_name="TEST-S-TK02.pdf", created_by="seed"),
          dict(decl_no=f"{P}-TK03", kind="IMP", type_code="A11", reg_date=d(-7), release_date=d(-6), importer="TEST-S APL",
               invoice_no=f"{P}-CI-TK03", currency="VND", invoice_value=900_000, customs_value_vnd=900_000, fx_rate=1, import_tax=90_000,
               vat=80_000, supplier_pos="", file_name="TEST-S-TK03.pdf", created_by="seed")]
    ins("crm_customs_decl", DE)
    ins("crm_customs_lines", [
        dict(decl_no=f"{P}-TK01", line_no=1, hs_code="8412", description=c1["item_name"], qty=10, uom="PCE", invoice_value=4_000_000,
             customs_value_vnd=4_000_000, import_tax_rate=10, import_tax=400_000, vat_rate=8, vat=352_000, est_kg=10, freight_vnd=0,
             supplier_po=ncc("03"), supplier_line_key=c1["line_key"]),
        dict(decl_no=f"{P}-TK01", line_no=2, hs_code="4016", description=c2["item_name"], qty=5, uom="PCE", invoice_value=1_000_000,
             customs_value_vnd=1_000_000, import_tax_rate=10, import_tax=100_000, vat_rate=8, vat=88_000, est_kg=2, freight_vnd=0,
             supplier_po="", supplier_line_key=""),                                                  # chưa nối dòng PO NCC
        dict(decl_no=f"{P}-TK01", line_no=3, hs_code="4016", description="Dòng trỏ khóa đã xóa", qty=1, uom="PCE", invoice_value=0,
             customs_value_vnd=0, import_tax_rate=0, import_tax=0, vat_rate=0, vat=0, est_kg=0, freight_vnd=0,
             supplier_po=ncc("03"), supplier_line_key="deadbeef00000000")])                           # mồ côi

    # ---------- Báo giá ----------
    def ql(qno, day, cus, code, name, q, unit, buy, sup=N1):
        return dict(history_id=f"{qno}-{code}", date=day, quote_no=qno, customer=cus, item_code=code, item_name=name, specs="TEST", qty=q,
                    unit_price=unit, total_price_vnd=q * unit, buying_price_vnd=buy, total_buying_price_vnd=q * buy, exchange_rate=4000,
                    buying_price_rmb=buy / 4000, ap_price_vnd=unit, ap_total_price_vnd=q * unit, profit_vnd=q * (unit - buy),
                    supplier_name=sup, leadtime="2-4WKS", created_by="seed", winrate_excluded=False)
    QL = [ql(f"{P}-BG01", d(-120), KA, f"{P}-ITEM-Q1", "Hàng BG cũ quá 90 ngày", 2, 900_000, 500_000),
          ql(f"{P}-BG02", d(-20), KA, f"{P}-ITEM-A1", "Van khí thử A1", 2, 1_000_000, 600_000),
          ql(f"{P}-BG02", d(-20), KA, f"{P}-ITEM-Q2", "Hàng đặt đợt sau Q2", 3, 700_000, 400_000),
          ql(f"{P}-BG02", d(-20), KA, f"{P}-ITEM-Q3", "Hàng đặt đợt sau Q3", 1, 1_200_000, 800_000),
          ql(f"{P}-BG03", d(-5), KB, f"{P}-ITEM-Q4", "Hàng BG mới chưa có PO", 4, 300_000, 150_000),
          ql(f"{P}-BG04", d(-10), KB, f"{P}-ITEM-KHO1", "Hàng giá Kho khác BG", 1, 1_800_000, 1_000_000)]
    ins("crm_quotations_log", QL)
    ins("crm_quote_outcomes", [dict(quote_no=f"{P}-BG02", quote_rev=f"{P}-BG02", customer=KA, item_key=norm_key(f"{P}-ITEM-A1"),
                                    item_code=f"{P}-ITEM-A1", item_name="Van khí thử A1", status="won", reason="", po_no=po("01"), qty=2,
                                    updated_by="seed", updated_at=vn.strftime("%Y-%m-%d %H:%M"))])

    # ---------- Kho hàng (crm_purchases) ----------
    def kh(code, name, buy, **kw):
        return dict(item_code=code, item_name=name, specs="TEST", qty=0, buying_price_vnd=buy, buying_price_rmb=buy / 4000, exchange_rate=4000,
                    total_buying_price_rmb=0, total_buying_price_vnd=0, leadtime="2-4WKS", supplier_name=N1, po_date=d(-3), sku="", **kw)
    ins("crm_purchases", [kh(f"{P}-ITEM-KHO1", "Hàng giá Kho khác BG", 1_250_000, customer=KB, po_no=f"{P}-PO-KHO1", note="Giá Kho mới hơn BG"),
                          kh(f"{P}-ITEM-KHO2", "Kho thiếu khách", 500_000, customer="", po_no=po("03")),
                          kh(f"{P}-ITEM-KHO3", "Kho trùng mã khác giá", 700_000, customer=KA, po_no=po("02")),
                          kh(f"{P}-ITEM-KHO3", "Kho trùng mã khác giá", 950_000, customer=KA, po_no=po("09")),
                          kh(f"{P}-ITEM-KHO4", "Kho chưa có giá", 0, customer=KB, po_no=po("08"))])

    # ---------- Issue ----------
    ins("crm_issues", [dict(date_reported=d(-k), customer_name=c, description=f"TEST-S {t}", assignee="alex", status=s, progress_pct=p,
                            last_updated=vn.isoformat(), watch=True) for k, c, t, s, p in [
        (12, KA, "Robot E1 báo lỗi servo sau 1 tuần", "Open", "0"), (8, KB, "Giao thiếu 2 gioăng C2", "In Progress", "50"),
        (5, KA, "Khách phản ánh hóa đơn INV05 sai đơn giá", "Open", "0"), (3, KB, "Motor F1 kêu to, cần đổi", "In Progress", "30"),
        (1, KA, "Nozzle I1 sai size, khách trả lại", "Open", "0")]])

    # ---------- Giao nhận & sửa chữa ----------
    def rj(n, name, **kw):
        return dict(job_key=f"{P}-SC0{n}", created_by="seed", item_name=f"TEST-S {name}", specs="TEST", serial_no=f"{P}-SN0{n}", qty=1, unit="pcs",
                    **{"customer": KA if n % 2 else KB, "supplier": "", "repair_cost": 0, "warranty_required": False, "warranty_months": 0,
                       "images": [], "note": "seed", "archived": False, **kw})
    ins("crm_repair_jobs", [rj(1, "Driver quá hẹn nhận về", received_on=d(-20), sent_on=d(-18), supplier=N1, expected_return_on=d(-4)),
                            rj(2, "Bo mạch nhận 10 ngày chưa gửi sửa", received_on=d(-10)),
                            rj(3, "Motor đã sửa xong chưa trả khách", received_on=d(-25), sent_on=d(-22), supplier=N2, expected_return_on=d(-8),
                               returned_on=d(-7), repair_success=True, repair_cost=1_500_000),
                            rj(4, "Encoder bảo hành sắp hết", received_on=d(-200), sent_on=d(-195), supplier=N1, returned_on=d(-180),
                               delivered_on=d(-178), repair_success=True, repair_cost=800_000, warranty_required=True, warranty_months=6),
                            rj(5, "Servo không sửa được", received_on=d(-15), sent_on=d(-14), supplier=N2, returned_on=d(-3), repair_success=False)])

    # ---------- Dự án ----------
    pr = lambda n, name, stage, nd, act: dict(project_code=f"{P}-DA0{n}", project_name=f"TEST-S {name}", customer_name=KA if n % 2 else KB,
                                             start_date=d(-40), end_date=d(30), budget_vnd=50_000_000, status="In Progress", manager="alex",
                                             stage=stage, ptype="Cải tiến", owner="alex", next_action=act, next_due=d(nd), quote_refs="",
                                             po_refs="", watch=True, updated_at=vn.isoformat())
    ins("crm_projects", [pr(1, "Line SMT quá hạn bước tiếp", "1. Yêu cầu / khảo sát", -5, "Gửi khảo sát cho khách"),
                         pr(2, "Cải tiến feeder – hạn hôm nay", "2. Chuẩn bị data / giải pháp", 0, "Chốt giải pháp"),
                         pr(3, "Thử nghiệm nozzle – chờ KH đánh giá", "3. Gửi KH đánh giá / thử nghiệm", 2, "Gọi KH lấy kết quả"),
                         pr(4, "Báo giá robot – chưa có BG", "4. Báo giá", -1, "Gửi báo giá"),
                         pr(5, "Dự án chưa có việc tiếp theo", "5. Có PO", 10, "")])
    ins("crm_project_tasks", [dict(project_code=f"{P}-DA0{n}", task_name=f"TEST-S việc {n}", assignee="alex", start_date=d(-10), end_date=d(e),
                                   status=s, progress_pct=p) for n, e, s, p in [(1, -3, "Doing", "40"), (2, 0, "To-do", "0"),
                                   (3, -1, "Review", "80"), (4, 5, "Doing", "20"), (5, -7, "To-do", "0")]])
    return {"today_vn": T.isoformat()}


if __name__ == "__main__":
    print("Dọn TEST-S cũ:", clean(), "dòng")
    if "--clean" not in sys.argv:
        print("Nạp xong:", seed())
