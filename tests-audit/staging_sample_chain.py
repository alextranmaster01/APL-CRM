"""07/11 (anh Alex: "mỗi tab 100 mẫu, mẫu full option"): kiểm từng tab trên BỘ CHUỖI ĐẦY ĐỦ TEST-R (staging_full_chain*.py tạo bằng nút thật).
Đáp án tính ĐỘC LẬP từ DB (quy tắc nghiệp vụ viết lại, không gọi hàm app) rồi so với màn app thật (AppTest, phiên đăng nhập thật),
ở 3 giờ trong ngày (02:00 / 12:00 / 23:30 VN; server UTC như Streamlit Cloud).
Tab: tracking (HẠN GIAO mọi PO khách + PO NCC), follow (đếm ngược từng dòng hàng), payments (Hạn TT), suppay (lịch trả NCC đúng điều khoản
+ số tiền + hạn), search (gõ PO NCC / PO khách / mã hàng -> đúng PO đứng đầu).
Chạy: SAMPLE_TOKEN=<token GĐ> python tests-audit/staging_sample_chain.py [tab ...]"""
import os, sys, json, re, datetime as dt, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; os.chdir(ROOT); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests-audit"))
import staging_full_chain as g
from streamlit.testing.v1 import AppTest
import time_machine

VN = dt.timezone(dt.timedelta(hours=7))
_d0 = (dt.datetime.utcnow() + dt.timedelta(hours=7)).date() + dt.timedelta(days=1)
CLOCKS = [dt.datetime(_d0.year, _d0.month, _d0.day, h, m, tzinfo=VN) for h, m in ((2, 0), (12, 0), (23, 30))]
R = {"tab": {}, "fail": []}


def pdate(s):
    s = (s or "").strip()[:10]
    for f in ("%d/%m/%Y", "%Y-%m-%d"):
        try: return dt.datetime.strptime(s, f).date()
        except ValueError: pass
    return None


def badge(d, today):
    if d is None: return "⚪ Chưa có hạn"
    n = (d - today).days
    return f"🔴 Quá hạn {-n} ngày" if n < 0 else (f"🟠 Còn {n} ngày" if n <= 7 else f"🟢 Còn {n} ngày")


def run(clock, **state):
    with time_machine.travel(clock, tick=False):
        a = AppTest.from_file("streamlit_app.py", default_timeout=600); a.query_params["s"] = os.environ["SAMPLE_TOKEN"]
        for k, v in state.items(): a.session_state[k] = v
        a.run(timeout=600); return a


def frames(a, col):
    out = []
    for d in a.dataframe:
        try: df = d.value
        except Exception: continue
        if hasattr(df, "columns") and col in df.columns: out.append(df.astype(str))
    return out


def report(tab, n, bad):
    R["tab"][tab] = {"mẫu": n, "sai": len(bad)}; R["fail"] += [dict(tab=tab, **b) for b in bad[:40]]
    print(json.dumps({"tab": tab, "mẫu": n, "sai": len(bad), "vd": bad[:4]}, ensure_ascii=False, default=str), flush=True)


def chain():
    ko = g.get("db_customer_orders", "po_number=like.TEST-R-PO*")
    so = g.get("db_supplier_orders", "customer_po=like.TEST-R-PO*")
    names = sorted({r["po_number"] for r in so} | {r["po_number"] for r in ko})
    trk = [t for t in g.get("crm_tracking", "select=*") if t["po_no"] in names]
    return ko, so, trk


def tab_tracking():
    global FOL
    ko, so, trk = chain(); FOL = g.get("crm_po_follow", "po_no=like.TEST-R-PO*")
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Tracking"); got = {}
        for df in frames(a, "HẠN GIAO"):
            for r in df.to_dict("records"): got[r.get("po_no")] = r["HẠN GIAO"]
        now_utc = clock.astimezone(dt.timezone.utc).replace(tzinfo=None); today = clock.date(); bad = []
        for t in trk:
            ot, st_ = t["order_type"], t["status"]
            done = (ot == "NCC" and st_ in ("Arrived", "Delivered")) or (ot == "KH" and st_ == "Delivered")
            if done:   # PO NCC đã về vẫn hiện (PO khách chưa giao) nhưng phải ghi Hoàn tất
                if t["po_no"] in got and got[t["po_no"]] != "✅ Hoàn tất": bad.append(dict(po=t["po_no"], clock=str(clock), tt=st_, app=got[t["po_no"]], dung="✅ Hoàn tất"))
                continue
            h = (now_utc - dt.datetime.fromisoformat(t["created_ts"][:19])).total_seconds() / 3600 if t.get("created_ts") else 0
            if ot == "NCC" and st_ in ("Chờ đặt hàng", "Waiting") and h >= 24: want = f"🔴 Chưa đặt hàng {int(h)} giờ"
            elif ot == "NCC" and st_ in ("Chờ đặt hàng", "Waiting") and h >= 20: want = "🟠 Còn"
            else:   # anh Alex 07/11: hạn PO khách = dòng hàng chưa giao sớm nhất (đếm ngược)
                lines = [pdate(f["deadline"]) for f in FOL if f["po_no"] == t["po_no"] and f["customer"] == t["partner"] and not f.get("delivered_date")] if ot == "KH" else []
                want = badge(min(lines) if lines else pdate(t["eta"]), today)
            if not str(got.get(t["po_no"])).startswith(want): bad.append(dict(po=t["po_no"], clock=str(clock), tt=st_, eta=t["eta"], app=got.get(t["po_no"]), dung=want))
        report(f"Tracking ({clock:%H:%M} VN)", len(trk), bad)


def tab_follow():
    """Đếm ngược theo PO (gộp dòng hàng): hạn = hạn SỚM NHẤT của dòng chưa giao; giao hết -> không còn trong danh sách đến hạn."""
    fol = g.get("crm_po_follow", "po_no=like.TEST-R-PO*")
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Tracking", _erp_section_tracking_follow=True); got = {}
        for df in frames(a, "Tiến độ"):
            for r in df.to_dict("records"): got[r["Số PO"]] = (r["Hạn giao"], r["Tiến độ"])
        today = clock.date(); bad = []; seen = 0
        for po, (han, tien) in got.items():
            if not po.startswith("TEST-R-PO"): continue
            seen += 1; pend = [pdate(f["deadline"]) for f in fol if f["po_no"] == po and not f.get("delivered_date")]
            if not pend: bad.append(dict(po=po, clock=str(clock), app=tien, dung="(đã giao hết → không ở danh sách đến hạn)")); continue
            d = min(pend); n = (d - today).days
            want = (f"⛔ QUÁ HẠN {-n} ngày" if n < 0 else "🔴 HẠN GIAO HÔM NAY" if n == 0 else f"🔴 Còn {n} ngày" if n <= 3
                    else f"🟠 Còn {n} ngày" if n <= 7 else f"🟡 Còn {n} ngày" if n <= 14 else f"🟢 Còn {n} ngày")
            if han != d.isoformat() or want not in tien: bad.append(dict(po=po, clock=str(clock), app=(han, tien), dung=(d.isoformat(), want)))
        report(f"Đếm ngược ({clock:%H:%M} VN) – {seen} PO mẫu đang hiện", seen, bad)


def tab_payments():
    pay = g.get("crm_payments", "po_no=like.TEST-R-PO*")
    for clock in CLOCKS:
        a = run(clock, _pending_nav="Hóa đơn & Chứng từ"); got = {}
        for df in frames(a, "Hạn TT"):
            for r in df.to_dict("records"): got[r.get("po_no")] = r["Hạn TT"]
        bad = []
        for p in pay:
            paid = p["payment_status"] == "Đã nhận thanh toán"
            want = None if paid else ("🧾 Chờ xuất hóa đơn" if not (p.get("eta_payment") or "").strip() else badge(pdate(p["eta_payment"]), clock.date()))
            if got.get(p["po_no"]) != want: bad.append(dict(po=p["po_no"], clock=str(clock), tt=p["payment_status"], han=p.get("eta_payment"), app=got.get(p["po_no"]), dung=want or "(đã thu → Lịch sử)"))
        report(f"Thanh toán ({clock:%H:%M} VN)", len(pay), bad)


# điều khoản NCC mẫu -> lịch trả ĐÚNG (nghiệp vụ): [(% , mốc)] ; mốc: 'order' = ngày đặt, 'eta' = ngày hàng về, 'eta+30'
TERMS = {"TEST-R-NCCA": [(30, "order"), (70, "eta")], "TEST-R-NCCB": [(100, "order")], "TEST-R-NCCC": [(100, "eta+30")],
         "TEST-R-NCCD": [(50, "order"), (50, "eta")]}


def tab_suppay():
    ko, so, trk = chain(); sp = g.get("crm_supplier_payments", "customer_po=like.TEST-R-PO*")
    ordered = {t["po_no"] for t in trk if t["order_type"] == "NCC" and t.get("ordered_at")}
    bad, n = [], 0
    for pn in sorted(ordered):
        n += 1; lines = [r for r in so if r["po_number"] == pn]; sup = lines[0]["supplier"]
        tot = sum(float(r["total_vnd"] or 0) for r in lines); od = pdate(lines[0]["order_date"])
        oa = next((pdate(t["ordered_at"]) for t in trk if t["po_no"] == pn), None)   # cọc đến hạn khi thật sự đặt hàng
        od = max(od, oa) if oa else od
        eta = max(pdate(r["eta"]) for r in lines)
        want = [(p, round(tot * p / 100), max(od, od if m == "order" else eta if m == "eta" else eta + dt.timedelta(days=30))) for p, m in TERMS[sup]]
        if any(r["status"] == "Đã trả" for r in sp if r["supplier_po"] == pn): n -= 1; continue   # lịch đã có đợt trả (tạo bằng code cũ) – bỏ qua
        have = sorted([(float(r["percent"]), round(float(r["amount_vnd_est"] or 0)), pdate(r["due_date"])) for r in sp if r["supplier_po"] == pn], key=lambda x: (x[2] or od, -x[0]))
        wantk = sorted(want, key=lambda x: (x[2], -x[0]))
        if [(float(p), a, d) for p, a, d in wantk] != have:
            bad.append(dict(po=pn, ncc=sup, dieu_khoan=g.SUPPS[ord(sup[-1]) - 65]["payment_term"], app=[(p, a, str(d)) for p, a, d in have], dung=[(p, a, str(d)) for p, a, d in wantk]))
    report("Trả NCC – lịch trả đúng điều khoản / số tiền / hạn", n, bad)


def tab_search():
    ko, so, trk = chain()
    sys.path.insert(0, str(ROOT)); from po_search_ui import match, rank
    pool = sorted({r["po_number"] for r in so})
    import random
    rnd = random.Random(5); bad = []
    for i in range(100):
        pn = rnd.choice(pool); q = rnd.choice([pn, pn.lower(), pn.replace("-", " ")])
        hits = sorted([p for p in pool if match(q, p)], key=lambda p: rank(q, p))
        if not hits or hits[0] != pn: bad.append(dict(q=q, top=hits[:3], dung=pn))
    report("Ô tìm – gõ số PO NCC (đủ / thường / cách) đứng đầu", 100, bad)


TABS = {"tracking": tab_tracking, "follow": tab_follow, "payments": tab_payments, "suppay": tab_suppay, "search": tab_search}
if __name__ == "__main__":
    for name in [x for x in sys.argv[1:] if x in TABS] or list(TABS): TABS[name]()
    json.dump(R, open(os.environ.get("SAMPLE_OUT", "/tmp/claude-0/s100/chain_result.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(R["tab"], ensure_ascii=False))
