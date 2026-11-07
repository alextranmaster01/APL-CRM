"""100 MẪU NGẪU NHIÊN MỖI TAB trên Supabase STAGING THẬT (anh Alex 07/11: "mỗi tab 100 sample để ra kết quả thực tế").
Mỗi tab: nạp 100 dòng TEST-Q-* (ca biên: ngày rác, định dạng lạ) ngẫu nhiên (ngày nhiều định dạng, trống, rác; trạng thái; giờ chờ đặt NCC…) → chạy app THẬT
(AppTest, đăng nhập phiên thật) ở 3 GIỜ trong ngày (02:00 / 12:00 / 23:30 giờ VN, server UTC như Streamlit Cloud) → đọc bảng
hiển thị → so với kết quả TÍNH TAY theo quy tắc nghiệp vụ (oracle viết độc lập, không gọi hàm của app).
Chạy: SAMPLE_TOKEN=<phiên crm_sessions của audit_gd> python tests-audit/staging_sample_100.py [tab ...]   (--clean: dọn TEST-Q)
Cần ~/.streamlit/secrets.toml (hoặc .streamlit/secrets.toml) trỏ STAGING. Host khác staging -> dừng."""
import os, sys, json, random, re, datetime as dt, tomllib, pathlib, requests
ROOT = pathlib.Path(__file__).resolve().parents[1]; os.chdir(ROOT); sys.path.insert(0, str(ROOT))
SEC = next(p for p in (ROOT / ".streamlit/secrets.toml", pathlib.Path.home() / ".streamlit/secrets.toml") if p.exists())
S = tomllib.load(open(SEC, "rb"))["supabase"]
assert "qxmmqwrnbfibhvdimusl" in S["url"], "chỉ chạy trên STAGING"
H = {"apikey": S["key"], "Authorization": "Bearer " + S["key"], "Content-Type": "application/json"}
U = S["url"] + "/rest/v1/"
def get(t, q): r = requests.get(U + t + "?" + q, headers=H); r.raise_for_status(); return r.json()
def post(t, rows): r = requests.post(U + t, headers={**H, "Prefer": "return=representation"}, data=json.dumps(rows, default=str)); r.raise_for_status(); return r.json()
def delete(t, q): requests.delete(U + t + "?" + q, headers=H).raise_for_status()
P = "TEST-Q"   # TEST-R = bộ chuỗi đầy đủ (staging_full_chain.py), không đụng
CLEAN = [("crm_tracking", "po_no"), ("crm_payments", "po_no"), ("crm_supplier_payments", "supplier_po"), ("crm_po_follow", "po_no"),
         ("crm_projects", "project_code"), ("crm_issues", "description")]
def clean():
    for t, c in CLEAN: delete(t, f"{c}=like.{P}*")

VN = dt.timezone(dt.timedelta(hours=7))
CLOCKS = [dt.datetime(2026, 11, 8, 2, 0, tzinfo=VN), dt.datetime(2026, 11, 8, 12, 0, tzinfo=VN), dt.datetime(2026, 11, 8, 23, 30, tzinfo=VN)]
rnd = random.Random(int(os.environ.get("SEED", "20261107")))

def rdate(base):
    """ngày ngẫu nhiên quanh base, nhiều định dạng như dữ liệu thật; (chuỗi, date|None)."""
    k = rnd.random()
    if k < .08: return "", None
    if k < .12: return rnd.choice(["TBD", "chưa rõ", "-"]), None
    d = base + dt.timedelta(days=rnd.randint(-20, 25))
    f = rnd.choice(["%Y-%m-%d", "%d/%m/%Y", "%d/%m/%Y", "%Y-%m-%d"])
    return d.strftime(f), d

def badge(d, today):                       # Tracking / Trả NCC / Hạn TT
    if d is None: return "⚪ Chưa có hạn"
    n = (d - today).days
    return f"🔴 Quá hạn {-n} ngày" if n < 0 else (f"🟠 Còn {n} ngày" if n <= 7 else f"🟢 Còn {n} ngày")

# ---------------- app chạy thật ----------------
from streamlit.testing.v1 import AppTest
import time_machine
TOK = os.environ["SAMPLE_TOKEN"]
def run(clock, **state):
    with time_machine.travel(clock, tick=False):
        a = AppTest.from_file("streamlit_app.py", default_timeout=600); a.query_params["s"] = TOK
        for k, v in state.items(): a.session_state[k] = v
        a.run(timeout=600)
        return a
def frames(a, col):
    out = []
    for d in a.dataframe:
        try: df = d.value
        except Exception: continue
        if hasattr(df, "columns") and col in df.columns: out.append(df)
    return out
R = {"tab": {}, "fail": []}
def report(tab, n, bad):
    R["tab"][tab] = {"mẫu": n, "sai": len(bad)}; R["fail"] += [dict(tab=tab, **b) for b in bad[:30]]
    print(json.dumps({"tab": tab, "mẫu": n, "sai": len(bad), "vd": bad[:5]}, ensure_ascii=False, default=str), flush=True)

# ---------------- TAB Tracking › THEO DÕI: 100 PO (NCC/KH) ----------------
def tab_tracking():
    base = CLOCKS[0].date(); rows, exp = [], {}
    for i in range(100):
        po = f"{P}-T{i:03d}"; ot = rnd.choice(["NCC", "NCC", "KH"])
        st_ = rnd.choice(["Chờ đặt hàng", "Ordered", "Shipping", "Arrived", "Delivered", "Waiting"] if ot == "NCC" else ["Ordered", "Shipping", "Waiting", "Delivered"])
        eta, d = rdate(base); hrs = rnd.uniform(0, 60)
        rows.append({"po_no": po, "order_type": ot, "partner": f"{P} ĐT", "status": st_, "eta": eta,
                     "created_ts": None, "_h": hrs})
        exp[po] = (ot, st_, d, hrs)
    for clock in CLOCKS:
        clean_t = [dict(r) for r in rows]
        now_utc = clock.astimezone(dt.timezone.utc).replace(tzinfo=None)
        for r in clean_t: r["created_ts"] = (now_utc - dt.timedelta(hours=r.pop("_h"))).isoformat(timespec="seconds")
        delete("crm_tracking", f"po_no=like.{P}-T*"); post("crm_tracking", clean_t)
        a = run(clock, _pending_nav="Tracking")
        got = {}
        for df in frames(a, "HẠN GIAO"):
            for r in df.astype(str).to_dict("records"):
                if str(r.get("po_no", "")).startswith(P): got[r["po_no"]] = r["HẠN GIAO"]
        today = clock.date(); bad = []
        for po, (ot, st_, d, h) in exp.items():
            done = (ot == "NCC" and st_ in ("Arrived", "Delivered")) or (ot == "KH" and st_ == "Delivered")
            if done: want = "✅ Hoàn tất"
            elif ot == "NCC" and st_ in ("Chờ đặt hàng", "Waiting") and h >= 24: want = f"🔴 Chưa đặt hàng {int(h)} giờ"
            elif ot == "NCC" and st_ in ("Chờ đặt hàng", "Waiting") and h >= 20: want = "🟠 Còn"
            else: want = badge(d, today)
            g = got.get(po)
            if g is None or not g.startswith(want): bad.append(dict(po=po, clock=str(clock), loai=ot, tt=st_, eta=str(d), gio_cho=round(h, 1), app=g, dung=want))
        report(f"Tracking ({clock:%H:%M} VN)", len(exp), bad)

# ---------------- TAB Hóa đơn › Thanh toán: 100 công nợ ----------------
def tab_payments():
    base = CLOCKS[0].date(); rows, exp = [], {}
    for i in range(100):
        po = f"{P}-P{i:03d}"; st_ = rnd.choice(["Đợi xuất hóa đơn", "Đợi thanh toán", "Đợi thanh toán", "Đã nhận thanh toán"])
        eta, d = rdate(base); pdt, pd_ = rdate(base) if st_ == "Đã nhận thanh toán" else ("", None)
        rows.append({"po_no": po, "partner": f"{P} KHÁCH", "payment_status": st_, "eta_payment": eta, "invoice_no": f"{P}-INV{i}" if st_ != "Đợi xuất hóa đơn" else None,
                     "payment_date": pdt, "amount": rnd.randint(1, 500) * 100000})
        exp[po] = (st_, eta, d, pd_)
    delete("crm_payments", f"po_no=like.{P}-P*"); post("crm_payments", rows)
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Hóa đơn & Chứng từ")
        got = {}
        for df in frames(a, "Hạn TT"):
            for r in df.astype(str).to_dict("records"):
                if str(r.get("po_no", "")).startswith(P): got[r["po_no"]] = r["Hạn TT"]
        bad = []
        for po, (st_, eta, d, pd_) in exp.items():
            paid = st_ == "Đã nhận thanh toán" and pd_ is not None
            want = None if paid else ("🧾 Chờ xuất hóa đơn" if not eta.strip() else badge(d, clock.date()))
            g = got.get(po)
            if (want is None and g is not None) or (want is not None and g != want):
                bad.append(dict(po=po, clock=str(clock), tt=st_, han=eta, ngay_thu=str(pd_), app=g, dung=want or "(đã thu → Lịch sử)"))
        report(f"Thanh toán ({clock:%H:%M} VN)", len(exp), bad)

# ---------------- TAB Hóa đơn › Trả NCC: 100 đợt ----------------
def tab_suppay():
    base = CLOCKS[0].date(); rows, exp = [], {}
    for i in range(100):
        po = f"{P}-N{i:03d}"; st_ = rnd.choice(["Chưa trả", "Chưa trả", "Chưa trả", "Đã trả"])
        due, d = rdate(base)
        rows.append({"supplier_po": po, "supplier": f"{P} NCC", "customer": f"{P} KHÁCH", "customer_po": f"{P}-P{i:03d}", "stage": "Trả 100%",
                     "percent": 100, "currency": "VND", "amount_fc": 1000000, "amount_vnd_est": 1000000, "due_date": due, "status": st_,
                     "paid_date": base.strftime("%d/%m/%Y") if st_ == "Đã trả" else None, "amount_vnd_paid": 1000000 if st_ == "Đã trả" else None, "created_by": "sample100"})
        exp[po] = (st_, d)
    delete("crm_supplier_payments", f"supplier_po=like.{P}*"); post("crm_supplier_payments", rows)
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Hóa đơn & Chứng từ")
        got = {}
        for df in frames(a, "PO NCC"):
            if "Hạn" not in df.columns: continue
            for r in df.astype(str).to_dict("records"):
                if str(r.get("PO NCC", "")).startswith(P): got[r["PO NCC"]] = r["Hạn"]
        bad = []
        for po, (st_, d) in exp.items():
            want = None if st_ == "Đã trả" else badge(d, clock.date()); g = got.get(po)
            if g != want: bad.append(dict(po=po, clock=str(clock), tt=st_, han=str(d), app=g, dung=want or "(đã trả → không ở danh sách chờ)"))
        report(f"Trả NCC ({clock:%H:%M} VN)", len(exp), bad)

# ---------------- TAB Tracking › Đếm ngược: 100 PO ----------------
def tab_follow():
    base = CLOCKS[0].date(); rows, exp = [], {}
    for i in range(100):
        po = f"{P}-F{i:03d}"; deliv = rnd.random() < .25
        dl, d = rdate(base); dd = base + dt.timedelta(days=rnd.randint(-10, 0)) if deliv else None
        rows.append({"follow_key": f"{P}-FK{i:03d}", "source": "CRM", "sheet": "", "po_no": po, "customer": f"{P} KHÁCH", "deadline": dl,
                     "deadline_manual": "Y", "item_code": f"{P}-IT{i}", "item_name": "Mẫu", "qty": 1,
                     "status": "delivered" if deliv else "pending", "delivered_date": dd.isoformat() if dd else None})
        exp[po] = (deliv, d, dd)
    delete("crm_po_follow", f"po_no=like.{P}-F*"); post("crm_po_follow", rows)
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Tracking")
        txt = {}
        for d_ in a.dataframe:
            try: df = d_.value
            except Exception: continue
            if not hasattr(df, "columns"): continue
            for r in df.astype(str).to_dict("records"):
                v = " | ".join(r.values())
                m = re.search(rf"{P}-F\d{{3}}", v)
                if m and any(x in v for x in ("HẠN", "Còn", "Chưa có hạn", "Đã giao", "Giao trễ")): txt.setdefault(m.group(0), v)
        today = clock.date(); bad = []
        for po, (deliv, d, dd) in exp.items():
            if deliv:
                late = (dd - d).days if d else 0
                want = f"⚠️ Giao trễ {late} ngày" if late > 0 else "✅ Đã giao"
            elif d is None: want = "⚪ Chưa có hạn"
            else:
                n = (d - today).days
                want = (f"⛔ QUÁ HẠN {-n} ngày" if n < 0 else "🔴 HẠN GIAO HÔM NAY" if n == 0 else f"🔴 Còn {n} ngày" if n <= 3
                        else f"🟠 Còn {n} ngày" if n <= 7 else f"🟡 Còn {n} ngày" if n <= 14 else f"🟢 Còn {n} ngày")
            g = txt.get(po)
            if g is not None and want not in g: bad.append(dict(po=po, clock=str(clock), da_giao=deliv, han=str(d), ngay_giao=str(dd), app=g[:160], dung=want))
        report(f"Đếm ngược ({clock:%H:%M} VN) – {len(txt)}/100 dòng hiện", len(exp), bad)

# ---------------- TAB Dự án: 100 dự án ----------------
def tab_projects():
    base = CLOCKS[0].date(); rows, exp = [], {}
    for i in range(100):
        code = f"{P}-DA{i:03d}"; nd, d = rdate(base)
        rows.append({"project_code": code, "project_name": f"{P} dự án {i}", "customer_name": "", "status": "In Progress", "stage": "1. Yêu cầu / khảo sát",
                     "ptype": "Cải tiến", "owner": "", "next_action": "Gọi khách", "next_due": nd, "watch": False, "start_date": base.isoformat()})
        exp[code] = d
    delete("crm_projects", f"project_code=like.{P}*"); post("crm_projects", rows)
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Dự án", prj_q=P)
        got = {}
        for df in frames(a, "Mã"):
            for r in df.astype(str).to_dict("records"):
                if str(r.get("Mã", "")).startswith(P): got[r["Mã"]] = " | ".join(r.values())
        today = clock.date(); bad = []
        for code, d in exp.items():
            if d is None: want = None
            else:
                n = (d - today).days
                want = f"⛔ Quá {-n} ngày" if n < 0 else ("🔴 Hôm nay" if n == 0 else f"{'🟠' if n <= 3 else '🟢'} {d:%d/%m}")
            g = got.get(code)
            if g is None or (want and want not in g): bad.append(dict(ma=code, clock=str(clock), han=str(d), app=(g or "")[:140], dung=want))
        report(f"Dự án ({clock:%H:%M} VN)", len(exp), bad)

# ---------------- Ô tìm PO (Tracking › cập nhật): 100 truy vấn ----------------
def tab_search():
    from po_search_ui import match, rank
    pos = [r["po_no"] for r in get("crm_tracking", "select=po_no")]
    bad = []
    for i in range(100):
        target = rnd.choice(pos); q = rnd.choice([target, target.lower(), target.replace("-", " ")])
        hits = sorted([p for p in pos if match(q, p)], key=lambda p: rank(q, p))
        if not hits or hits[0] != target and q == target: bad.append(dict(q=q, top=hits[:3]))
    report("Ô tìm PO – gõ đúng số PO đứng đầu", 100, bad)

TABS = {"tracking": tab_tracking, "payments": tab_payments, "suppay": tab_suppay, "follow": tab_follow, "projects": tab_projects, "search": tab_search}
if __name__ == "__main__":
    if "--clean" in sys.argv: clean(); print("Đã dọn TEST-Q"); sys.exit()
    for name in [a for a in sys.argv[1:] if a in TABS] or list(TABS): TABS[name]()
    out = os.environ.get("SAMPLE_OUT", "sample100_result.json"); json.dump(R, open(out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(R["tab"], ensure_ascii=False)); sys.exit(1 if R["fail"] else 0)
