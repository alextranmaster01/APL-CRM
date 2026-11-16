"""07/11: đẩy trạng thái bộ mẫu TEST-R (tạo bởi staging_full_chain.py) bằng NÚT THẬT trên app, như người dùng:
 1 Tracking: tick 'NCC đã nhận PO' + ✅ Xác nhận đã đặt (app tự sinh lịch trả NCC theo điều khoản)
 2 Tracking › Bill: gõ PO NCC + AWB -> 💾 Gán bill (Đang vận chuyển)
 3 Tracking › Nhận hàng: gõ số PO NCC trên kiện -> 📦 Xác nhận hàng ĐÃ VỀ KHO
 4 Tracking › QC: Đạt (1/6 dòng Lỗi + SL + ghi chú) -> 💾 Lưu kết quả QC
 5 Tracking: PO khách -> Đã giao + file biên bản -> 💾 LƯU TRẠNG THÁI (app tự tạo phiếu chờ HĐ + đếm ngược 'đã giao')
Mỗi bước đọc lại DB kiểm đúng. Mức đích mỗi PO ngẫu nhiên (seed cố định) -> bộ mẫu có đủ mọi trạng thái.
Chạy: SAMPLE_TOKEN=<token GĐ> python tests-audit/staging_full_chain_advance.py"""
import os, sys, io, json, random, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests-audit"))
import streamlit as st
from streamlit.testing.v1 import AppTest
import staging_full_chain as g

UPLOADS, EDITS = {}, {}
_fu, _de = st.file_uploader, st.data_editor


class _F(io.BytesIO):
    def __init__(self, name, data, typ):
        super().__init__(data); self.name, self.type, self.size, self.file_id = name, typ, len(data), name


def _uploader(label, *a, key=None, **k):
    _fu(label, *a, key=key, **k)
    v = UPLOADS.get(key)
    return None if v is None else (v if k.get("accept_multiple_files") else v[0])


def _editor(data, *a, key=None, **k):
    out = _de(data, *a, key=key, **k)
    for pre, fn in EDITS.items():
        if key and key.startswith(pre): return fn(data.copy())
    return out


st.file_uploader, st.data_editor = _uploader, _editor
LOG = []


def page(nav, **state):
    a = AppTest.from_file("streamlit_app.py", default_timeout=300); a.query_params["s"] = os.environ["SAMPLE_TOKEN"]
    a.session_state["_pending_nav"] = nav
    for k, v in state.items(): a.session_state[k] = v
    return a.run(timeout=300)


def btn(a, key):
    b = [x for x in a.button if x.key == key]
    if not b: raise KeyError(f"không thấy nút {key}")
    b[0].click(); return a.run(timeout=300)


def msgs(a):
    return [str(e.value)[:200] for e in a.error] + [str(e.message)[:200] for e in a.exception]


def trk(po): return (g.get("crm_tracking", f"po_no=eq.{po}") or [{}])[0]


def check(po, step, cond, a=None):
    LOG.append((po, step, bool(cond), msgs(a) if a is not None and not cond else []))
    print(("  OK " if cond else "  LỖI ") + po, step, "" if cond else msgs(a) if a is not None else "")


def ordered(pn):
    if trk(pn).get("ordered_at"): return
    a = page("Tracking", _tracking_pending_grid_po=pn)
    chk = [c for c in a.checkbox if c.key == f"btn_ordered_{pn}_chk"]
    if not chk: return check(pn, "đặt NCC: không thấy form xác nhận", False, a)
    chk[0].check(); a.run(timeout=300); a = btn(a, f"btn_ordered_{pn}")
    t = trk(pn); sp = g.get("crm_supplier_payments", f"supplier_po=eq.{pn}")
    check(pn, "đặt NCC -> Ordered + ordered_at", t.get("status") == "Ordered" and t.get("ordered_at"), a)
    check(pn, f"lịch trả NCC sinh tự động ({len(sp)} đợt)", sp, a)


def shipping(pn, rng):
    if trk(pn).get("status") != "Ordered": return
    a = page("Tracking", _erp_section_tracking_bill=True, bill_po=pn, bill_awb=f"{rng.randint(10**9, 10**10 - 1)}", bill_car="DHL")
    a = btn(a, "btn_bill_save"); t = trk(pn)
    check(pn, "gán bill -> Shipping + AWB", t.get("status") == "Shipping" and t.get("awb"), a)


def arrived(pn):
    if trk(pn).get("status") in ("Arrived", "Delivered"): return
    a = page("Tracking", sel_po_act=pn); a = btn(a, "btn_rcv_pn")   # 16/11: ô "Nhận hàng" gộp vào form PO đã tick
    t = trk(pn); so = g.get("db_supplier_orders", f"po_number=eq.{pn}")
    check(pn, "nhận hàng -> Arrived + SL nhận đủ", t.get("status") == "Arrived" and all(float(r["qty_received"] or 0) >= float(r["qty"]) for r in so), a)


def qc(cpo, rng):
    fail = rng.random() < 1 / 6

    def fill(df):
        mine = df["PO khách"] == cpo
        if not mine.any(): return df
        df.loc[mine, "QC"] = "Đạt" if not fail else df.loc[mine, "QC"]
        if fail:
            i = df[mine].index[0]; df.loc[mine, "QC"] = "Đạt"; df.loc[i, ["QC", "SL lỗi", "Ghi chú"]] = ["Lỗi", 1.0, "móp vỏ hộp"]
        return df
    if all(r.get("qc_status") for r in g.get("db_supplier_orders", f"customer_po=eq.{cpo}")): return fail
    EDITS["ed_qc_"] = fill   # vào QC như người dùng: hàng vừa về -> khung QC tự mở (hoặc từ Việc của tôi)
    a = page("Tracking", _qc_open=cpo, _erp_section_tracking_qc=True); a = btn(a, "btn_qc_save"); EDITS.clear()
    so = g.get("db_supplier_orders", f"customer_po=eq.{cpo}")
    check(cpo, "QC" + (" (1 dòng lỗi)" if fail else " đạt"), all(r.get("qc_status") for r in so), a)
    return fail


def delivered(cpo, cust, qc_fail):
    if trk(cpo).get("status") == "Delivered": return
    UPLOADS[f"up_img_act_{cpo}"] = [_F(f"BB_giao_{cpo}.pdf", b"%PDF-1.4 bien ban giao hang " + cpo.encode(), "application/pdf")]
    a = page("Tracking", _tracking_pending_grid_po=cpo)
    a.session_state[f"sel_st_act_{cpo}"] = "Delivered"; a.run(timeout=300)
    if qc_fail:
        for c in a.checkbox:
            if c.key == f"trk_qc_override_{cpo}": c.check()
        a.run(timeout=300)
    a = btn(a, "btn_sv_act"); UPLOADS.clear()
    t = trk(cpo); pay = g.get("crm_payments", f"po_no=eq.{cpo}"); fol = g.get("crm_po_follow", f"po_no=eq.{cpo}")
    check(cpo, "giao khách -> Delivered + bằng chứng", t.get("status") == "Delivered" and t.get("proof_folder"), a)
    check(cpo, "phiếu chờ xuất HĐ tự tạo", pay, a)
    check(cpo, "đếm ngược ghi đã giao", fol and all(r.get("status") for r in fol) and all(r.get("delivered_date") for r in fol), a)


def pick(a, key, q):
    ti = [t for t in a.text_input if t.key == f"{key}__query"]
    if not ti: raise KeyError(f"không thấy ô tìm {key}")
    ti[0].set_value(q); a.run(timeout=300)
    return btn(a, f"{key}__hit_0")


def invoice(cpo, cust, rng):
    no = f"TR{rng.randint(10**5, 10**6 - 1)}"
    if (g.get("crm_payments", f"po_no=eq.{cpo}") or [{}])[0].get("invoice_no"):
        _p = g.get("crm_payments", f"po_no=eq.{cpo}")[0]
        check(cpo, f"(đã xuất HĐ {_p['invoice_no']}) file HĐ trong kho chứng từ", g.get("crm_documents", f"doc_no=eq.{_p['invoice_no']}&select=doc_type,file_id")); return
    EDITS["ed_inv_"] = lambda df: df.assign(**{"Chọn": df["PO"] == cpo})
    UPLOADS["inv_file_batch"] = [_F(f"HD_{no}.pdf", b"%PDF-1.4 hoa don " + no.encode(), "application/pdf")]
    a = page("Hóa đơn & Chứng từ"); a = pick(a, "inv_cus", cust)
    a.text_input(key="inv_no_batch").set_value(no); a.run(timeout=300)
    if (back := int(os.environ.get("INV_BACK_DAYS", "0"))):   # ngày HĐ lùi (ô Ngày hoá đơn) -> có công nợ quá hạn / sắp hạn để test
        import datetime as dt
        a.date_input(key="inv_dt_batch").set_value(dt.date.today() - dt.timedelta(days=rng.randint(0, back))); a.run(timeout=300)
    a = btn(a, "btn_inv_batch"); EDITS.clear(); UPLOADS.clear()
    p = (g.get("crm_payments", f"po_no=eq.{cpo}") or [{}])[0]
    d = g.get("crm_documents", f"doc_no=eq.{no}&select=doc_type,file_id")
    check(cpo, f"xuất HĐ {no} -> Đợi thanh toán + hạn TT + file HĐ vào kho chứng từ",
          p.get("invoice_no") == no and p.get("eta_payment") and p.get("payment_status") == "Đợi thanh toán" and d, a)


def paid(cpo):
    if (g.get("crm_payments", f"po_no=eq.{cpo}") or [{}])[0].get("payment_status") == "Đã nhận thanh toán": return
    a = page("Hóa đơn & Chứng từ"); a = pick(a, "sel_pay_row", cpo)
    p = (g.get("crm_payments", f"po_no=eq.{cpo}") or [{}])[0]; rid = p.get("id")
    a.selectbox(key=f"sel_st_pay_{rid}").set_value("Đã nhận thanh toán"); a.run(timeout=300)
    a = btn(a, "btn_sv_pay"); p = (g.get("crm_payments", f"po_no=eq.{cpo}") or [{}])[0]
    check(cpo, "thu tiền -> Đã nhận thanh toán + ngày", p.get("payment_status") == "Đã nhận thanh toán" and p.get("payment_date"), a)


if __name__ == "__main__":
    chain = json.load(open(os.environ.get("CHAIN_JSON", "/tmp/claude-0/s100/chain.json")))
    rng = random.Random(11); plan = []
    for c in chain:
        lvl = rng.choices([0, 1, 2, 3, 4, 5, 6, 7], [12, 12, 12, 12, 12, 12, 14, 14])[0]
        lvl = min(max(lvl, int(os.environ.get("ADV_MIN", 0))), int(os.environ.get("ADV_MAX", 7))); plan.append((c, lvl))
    for c, lvl in plan:
        print(c["po"], "-> mức", lvl, c["ncc"])
        for pn in c["ncc"]:
            if lvl >= 1: ordered(pn)
            if lvl >= 2 and rng.random() < 0.7: shipping(pn, rng)
            if lvl >= 3: arrived(pn)
        qf = qc(c["po"], rng) if lvl >= 4 else False
        if lvl >= 5: delivered(c["po"], c["cust"], qf)
        if lvl >= 6: invoice(c["po"], c["cust"], rng)
        if lvl >= 7: paid(c["po"])
    json.dump({"plan": [(c["po"], l) for c, l in plan], "log": LOG}, open(os.environ.get("CHAIN_JSON", "/tmp/claude-0/s100/chain.json").replace(".json", "_adv.json"), "w"), ensure_ascii=False, indent=1)
    bad = [x for x in LOG if not x[2]]
    print("XONG", len(LOG), "kiểm tra, lỗi", len(bad))
    for b in bad: print(" ", b)
