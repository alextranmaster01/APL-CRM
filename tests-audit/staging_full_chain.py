"""07/11 (anh Alex): bộ mẫu FULL OPTION trên staging, sinh bằng ĐÚNG đường đi của app (không chèn tay PO NCC).
Chuỗi mỗi PO: Master data khách + NCC (mã, địa chỉ, liên hệ, điều khoản) -> Kho (giá mua, NCC) -> PO khách (Logo, Khai báo, Leadtime)
-> nút ✅ XÁC NHẬN PO trên màn Quản lý PO (app tự: PO khách + tách PO NCC theo NCC + file PO NCC lên Drive + crm_po_files + tracking + đếm ngược + chi phí).
Sau đó (--advance) đẩy trạng thái bằng nút thật: xác nhận đã đặt NCC, ...

Chạy:  SAMPLE_TOKEN=<token Giám đốc> python tests-audit/staging_full_chain.py --n 25      (tạo)
       python tests-audit/staging_full_chain.py --clean                              (dọn TEST-R-*)
Mã mẫu: khách TEST-R-KH*, NCC TEST-R-NCC*, PO khách TEST-R-PO###."""
import os, sys, json, random, argparse, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
import tomllib, requests
import pandas as pd

S = tomllib.load(open(ROOT / ".streamlit/secrets.toml", "rb"))["supabase"]
H = {"apikey": S["key"], "Authorization": "Bearer " + S["key"], "Content-Type": "application/json"}
U = S["url"] + "/rest/v1/"
assert "qxmmqwrnbfibhvdimusl" in S["url"], "chỉ chạy trên STAGING"


def get(t, q=""):
    r = requests.get(U + t + "?" + q, headers=H); r.raise_for_status(); return r.json()


def post(t, d):
    r = requests.post(U + t, headers={**H, "Prefer": "return=representation"}, data=json.dumps(d)); r.raise_for_status(); return r.json()


def delete(t, q):
    r = requests.delete(U + t + "?" + q, headers=H); r.raise_for_status()


CUSTS = [dict(short_name=f"TEST-R-KH{i}", cust_code=f"TRK{i}", eng_name=f"TEST R CUSTOMER {i} CO., LTD", vn_name=f"CÔNG TY TNHH KHÁCH MẪU {i}",
              address_1=f"Lô {i}, KCN Yên Phong, Bắc Ninh", contact_person=f"Mr Test {i}", phone=f"09000000{i}", tax_code=f"010000000{i}",
              payment_term=t, province="Bắc Ninh") for i, t in enumerate(["30 days", "45 days", "60 days", "TT in advance"], 1)]
SUPPS = [dict(short_name=f"TEST-R-NCC{c}", supp_code=f"TRN{c}", eng_name=f"TEST R SUPPLIER {c} LTD", vn_name=f"NCC MẪU {c}",
              address_1=f"No.{i} Industrial Rd, Shenzhen", contact_person=f"Ms Supplier {c}", phone=f"+86 1380000{i}", payment_term=t)
         for i, (c, t) in enumerate(zip("ABCD", ["T/T 30% deposit", "T/T 100% before ship", "30 days", "T/T 50/50"]), 1)]
ITEMS = [dict(item_code=f"TR-ITEM-{i:02d}", item_name=n, specs=s, supplier_name=SUPPS[i % 4]["short_name"], buying_price_rmb=p,
              exchange_rate=3650, buying_price_vnd=p * 3650, leadtime=lt)
         for i, (n, s, p) in enumerate([("Cylinder", "SMC CDQ2B20-10D", 85), ("Sensor", "Omron E2E-X5ME1", 120), ("Nozzle", "Yamaha KV8-M7710", 35),
                                            ("Feeder", "Hanwha SM 8mm", 900), ("Belt", "HTD 5M-450", 60), ("Valve", "SMC SY5120-5LZD", 150),
                                            ("Motor", "Panasonic MSMD022", 1300), ("Filter", "Yamaha KHY-M7155", 25), ("Bearing", "NSK 6204ZZ", 18),
                                            ("Gripper", "SMC MHZ2-16D", 420), ("Cable", "Igus CF9.10.08", 75), ("Pad", "Juki 40011047", 12)], 1)
         for lt in [random.Random(i).choice(["7-10 days", "2 weeks", "3-4 weeks", "10 days"])]]


def seed_master():
    have_c = {r["short_name"] for r in get("crm_customers", "select=short_name&short_name=like.TEST-R-*")}
    have_s = {r["short_name"] for r in get("crm_suppliers", "select=short_name&short_name=like.TEST-R-*")}
    if (n := [c for c in CUSTS if c["short_name"] not in have_c]): post("crm_customers", n)
    if (n := [s for s in SUPPS if s["short_name"] not in have_s]): post("crm_suppliers", n)
    have_i = {r["item_code"] for r in get("crm_purchases", "select=item_code&item_code=like.TR-ITEM-*")}
    if (n := [dict(it, qty=1, total_buying_price_rmb=it["buying_price_rmb"], total_buying_price_vnd=it["buying_price_vnd"])
              for it in ITEMS if it["item_code"] not in have_i]): post("crm_purchases", n)


def po_df(rng):
    rows = []
    for no, it in enumerate(rng.sample(ITEMS, rng.randint(2, 5)), 1):
        q = rng.choice([1, 2, 5, 10, 20]); vnd = it["buying_price_vnd"]; sell = round(vnd * rng.uniform(1.4, 2.2), -3)
        rows.append({"No": no, "Item code": it["item_code"], "Item name": it["item_name"], "SPECS": it["specs"], "Q'ty": q,
                     "Buying price(RMB)": it["buying_price_rmb"], "Total buying price(rmb)": it["buying_price_rmb"] * q, "Exchange rate": 3650,
                     "Buying price(VND)": vnd, "Total buying price(VND)": vnd * q, "Unit price(VND)": sell, "Total price(VND)": sell * q,
                     "Leadtime": it["leadtime"], "Supplier": it["supplier_name"], "Logo": rng.choice(["Có logo", "Không logo"]),
                     "Khai báo": rng.choice(["DHL", "OZ", "SH", "HABA", "HANKYU"]), "Loại hàng": ""})
    return pd.DataFrame(rows)


def create_po(po_no, cust, df, po_date):
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file("streamlit_app.py", default_timeout=300); a.query_params["s"] = os.environ["SAMPLE_TOKEN"]
    a.session_state["_pending_nav"] = "Quản lý PO"
    a.run(timeout=300)
    a.session_state["po_no_input_val"] = po_no; a.session_state["po_cust_sel"] = cust; a.session_state["po_date_val"] = po_date
    a.session_state["po_main_df"] = df
    a.run(timeout=300)
    btn = next(b for b in a.button if b.key == "btn_confirm_po")
    btn.click(); a.run(timeout=300)
    ok = [s.value for s in a.success if po_no in str(s.value)]
    return ok, [str(e.value)[:300] for e in a.error] + [str(e.message)[:300] for e in a.exception]


def _app(nav, **state):
    """AppTest đăng nhập GĐ; ô 'Dòng' trong popover 📖 của bảng (number_input động) bỏ qua vì AppTest không đọc được."""
    import streamlit as st
    from streamlit.testing.v1 import AppTest
    if not getattr(st.number_input, "_skip_grid", False):
        _ni = st.number_input
        def _n(label, *a, key=None, **k):
            return 1 if key and str(key).startswith("_grid_detail_") else _ni(label, *a, key=key, **k)
        _n._skip_grid = True; st.number_input = _n
    a = AppTest.from_file("streamlit_app.py", default_timeout=300); a.query_params["s"] = os.environ["SAMPLE_TOKEN"]
    a.session_state["_pending_nav"] = nav
    for k, v in state.items(): a.session_state[k] = v
    return a.run(timeout=300)


def _click(a, key=None, label=None):
    b = next(b for b in a.button if (key and b.key == key) or (label and str(b.label).startswith(label)))
    b.click(); return a.run(timeout=300)


def _errs(a): return [str(e.value)[:300] for e in a.error] + [str(e.message)[:300] for e in a.exception]


def create_quote(qno, cust, items, qty, pct, q_date):
    """Báo giá bằng nút thật: nhập tay mã/tên/specs/SL -> 🔗 Matching -> ✅ Áp giá kho -> 🎯 % LN -> 💾 LƯU LỊCH SỬ.
    App luôn lưu ngày hôm nay -> lùi cột date về ngày gửi BG mẫu (q_date) để chuỗi BG trước PO đúng thời gian."""
    a = _app("Báo giá", q_cust=cust, _pending_q_no=qno)
    a.session_state["quote_df"] = pd.DataFrame([{"Select": False, "No": i, "Item code": it["item_code"], "Item name": it["item_name"],
                                                 "Specs": it["specs"], "Q'ty": q} for i, (it, q) in enumerate(zip(items, qty), 1)])
    a.run(timeout=300)
    a = _click(a, key="btn_q_man_add")
    if any(b.key == "btn_buyopt_yes" for b in a.button): a = _click(a, key="btn_buyopt_yes")
    a.session_state["target_pct"] = float(pct); a = _click(a, label="🎯 Tính giá theo % LN")
    a = _click(a, label="💾 LƯU LỊCH SỬ")
    rows = get("crm_quotations_log", f"quote_no=eq.{qno}&customer=eq.{cust}&select=id,history_id,full:config_data")
    if rows:
        r = requests.patch(U + "crm_quotations_log", params={"quote_no": f"eq.{qno}", "customer": f"eq.{cust}"}, headers=H,
                           data=json.dumps({"date": q_date.isoformat()})); r.raise_for_status()
    return rows, _errs(a)


def create_po_from_quote(qno, cust, po_no, po_date, logo="Có logo", decl="DHL"):
    """BG -> 📤 ĐƠN BÁN (cùng gói dữ liệu nút btn_qh_to_po gửi sang) -> Quản lý PO tự nạp item + giá BG -> ✅ XÁC NHẬN PO."""
    logs = get("crm_quotations_log", f"quote_no=eq.{qno}&customer=eq.{cust}")
    full = json.loads(logs[0]["config_data"])["full_data"]
    lines = [{"code": safe(r.get("Item code")), "name": safe(r.get("Item name")), "specs": safe(r.get("Specs")),
              "qty": float(r.get("Q'ty") or 1), "unit_price": float(r.get("Unit price(VND)") or 0), "codes": {},
              "leadtime": safe(r.get("Leadtime")), "customer": cust, "po_no": po_no, "ocr": False} for r in full]
    a = _app("Quản lý PO", _po_from_quote={"customer": cust, "quote_no": qno, "po_no": po_no, "lines": lines, "open_parts": False})
    a.session_state["po_no_input_val"] = po_no; a.session_state["po_cust_sel"] = cust; a.session_state["po_date_val"] = po_date
    a.run(timeout=300)
    a.selectbox(key="po_all_logo").set_value(logo); a.run(timeout=300)    # ô "áp cho cả PO" như người dùng
    a.selectbox(key="po_all_decl").set_value(decl); a.run(timeout=300)
    a = _click(a, key="btn_confirm_po")
    df = a.session_state["po_main_df"] if "po_main_df" in a.session_state else pd.DataFrame()
    return df, [s.value for s in a.success if po_no in str(s.value)], _errs(a)


def safe(v): return "" if v is None else str(v).strip()


def verify(po_no, cust, df):
    """đọc lại DB: đủ chuỗi liên kết"""
    from urllib.parse import quote
    q = f"customer_po=eq.{quote(po_no)}"
    ko = get("db_customer_orders", f"po_number=eq.{quote(po_no)}&customer=eq.{quote(cust)}")
    so = get("db_supplier_orders", q)
    files = get("crm_po_files", q)
    ncc = sorted({r["po_number"] for r in so})
    trk = get("crm_tracking", "po_no=in.(" + ",".join(f'"{x}"' for x in ncc + [po_no]) + ")") if ncc else []
    fol = get("crm_po_follow", f"po_no=eq.{quote(po_no)}")
    miss = []
    if len(ko) != len(df): miss.append(f"PO khách {len(ko)}/{len(df)} dòng")
    if any(not r.get("has_logo") or not r.get("customs_method") or not r.get("line_key") for r in ko): miss.append("PO khách thiếu logo/khai báo/line_key")
    if len(so) != len(df): miss.append(f"PO NCC {len(so)}/{len(df)} dòng")
    if len(ncc) != df["Supplier"].nunique(): miss.append(f"số PO NCC {len(ncc)} != số NCC {df['Supplier'].nunique()}")
    if {f["supplier_po"] for f in files} != set(ncc): miss.append(f"file PO NCC thiếu: {set(ncc) - {f['supplier_po'] for f in files}}")
    if {t["po_no"] for t in trk} != set(ncc) | {po_no}: miss.append("tracking thiếu")
    if not fol: miss.append("đếm ngược giao hàng thiếu")
    if QNO.get(po_no):
        if {r.get("quote_ref") for r in ko} != {QNO[po_no]}: miss.append(f"PO khách chưa gắn báo giá {QNO[po_no]}")
        if not get("crm_quote_outcomes", f"quote_no=eq.{quote(QNO[po_no])}&status=eq.won"): miss.append("item BG chưa ghi TRÚNG")
    return ncc, miss


QNO = {}


def clean():
    pos = sorted({r["po_number"] for r in get("db_customer_orders", "select=po_number&po_number=like.TEST-R-PO*")})
    ncc = sorted({r["po_number"] for r in get("db_supplier_orders", "select=po_number&customer_po=like.TEST-R-PO*")})
    lst = lambda xs: "(" + ",".join(f'"{x}"' for x in xs) + ")"
    for t, col, xs in [("crm_tracking", "po_no", ncc + pos), ("crm_po_files", "customer_po", pos), ("crm_po_follow", "po_no", pos),
                       ("crm_payments", "po_no", pos), ("crm_supplier_payments", "customer_po", pos),
                       ("db_supplier_orders", "customer_po", pos), ("crm_shared_history", "quote_no", pos), ("db_customer_orders", "po_number", pos)]:
        if xs:
            try: delete(t, f"{col}=in.{lst(xs)}")
            except Exception as e: print("  dọn", t, str(e)[:120])
    for t in ("crm_quote_outcomes", "crm_quotations_log"):
        try: delete(t, "quote_no=like.TEST-R-BG*")
        except Exception as e: print("  dọn", t, str(e)[:120])
    print("đã dọn", len(pos), "PO khách,", len(ncc), "PO NCC + BG TEST-R-BG*")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=25); ap.add_argument("--clean", action="store_true")
    ap.add_argument("--start", type=int, default=1); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--bg", action="store_true", help="đi từ BÁO GIÁ: BG -> ĐƠN BÁN -> XÁC NHẬN PO (mã BG TEST-R-BG###)")
    ap.add_argument("--bg-only", type=int, default=0, help="thêm N báo giá chưa có PO (việc 'Báo giá chờ khách phản hồi')")
    a = ap.parse_args()
    if a.clean: clean(); sys.exit()
    import datetime as dt
    seed_master(); rng = random.Random(a.seed); bad = 0; out = []
    for i in range(a.start, a.start + a.n):
        po = f"TEST-R-PO{i:03d}"; cust = rng.choice(CUSTS)["short_name"]; df = po_df(rng)
        d = dt.date(2026, 11, 7) - dt.timedelta(days=rng.randint(0, 40))
        if a.bg:
            qno = f"TEST-R-BG{i:03d}"; items = [next(x for x in ITEMS if x["item_code"] == c) for c in df["Item code"]]
            _, qerr = create_quote(qno, cust, items, list(df["Q'ty"]), rng.choice([15, 20, 25, 30]), d - dt.timedelta(days=rng.randint(3, 15)))
            QNO[po] = qno
            df2, ok, err = create_po_from_quote(qno, cust, po, d, rng.choice(["Có logo", "Không logo"]), rng.choice(["DHL", "OZ", "SH", "HABA", "HANKYU"]))
            err = qerr + err
            df = df2 if len(df2) else df
        else:
            ok, err = create_po(po, cust, df, d)
        ncc, miss = verify(po, cust, df)
        print(po, cust, d, "OK" if ok and not miss else "LỖI", ncc, miss, err[:2])
        bad += bool(miss or not ok); out.append(dict(po=po, cust=cust, date=str(d), ncc=ncc, miss=miss, err=err))
    for j in range(a.bg_only):   # BG đã gửi, khách chưa có PO -> Việc của tôi: "Báo giá chờ khách phản hồi"
        qno = f"TEST-R-BG9{j:02d}"; cust = rng.choice(CUSTS)["short_name"]; items = rng.sample(ITEMS, rng.randint(1, 4))
        rows, qerr = create_quote(qno, cust, items, [rng.choice([1, 2, 5, 10]) for _ in items], 20, dt.date(2026, 11, 7) - dt.timedelta(days=rng.randint(4, 60)))
        print(qno, cust, "OK" if rows and not qerr else "LỖI", len(rows), qerr[:2]); bad += not rows
    json.dump(out, open(os.environ.get("CHAIN_JSON", "/tmp/claude-0/s100/chain.json"), "w"), ensure_ascii=False, indent=1)
    print("XONG", a.n, "PO, lỗi", bad)
