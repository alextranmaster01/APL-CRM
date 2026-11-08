"""E2E trên Supabase STAGING THẬT, chỉ ĐỌC (không bấm nút ghi): kiểm "chế độ 1 việc" như người dùng.
Đăng nhập audit_gd bằng form thật → mở từng việc cần làm (TEST-WQ-*) → kiểm trang đích chỉ hiện đúng PO, đúng form.
Chạy (máy có ~/.streamlit/secrets.toml trỏ staging): AUDIT_PW=... python tests-audit/staging_e2e_one_job.py
In JSON từng bước; exit 1 nếu có FAIL."""
import os, sys, json
from streamlit.testing.v1 import AppTest

PW = os.environ.get("AUDIT_PW"); USER = os.environ.get("AUDIT_USER", "audit_gd")
NCCS = os.environ.get("NCC_PO", "TEST-S-N01,TEST-S-PO05-NCC,TEST-S-N02,TEST-WQ-NCC-003").split(",")  # N01: có PO khách gốc (đi trọn tới 🏭); WQ-003: mồ côi
out, bad = [], 0


def log(step, ok, **kw):
    global bad
    bad += not ok
    out.append(dict(step=step, status="PASS" if ok else "FAIL", **kw)); print(json.dumps(out[-1], ensure_ascii=False), flush=True)


def app(tok, **state):
    a = AppTest.from_file("streamlit_app.py", default_timeout=300)
    if tok: a.query_params["s"] = tok
    else: a.session_state["auth_user"] = {"username": USER, "full_name": USER, "role": os.environ.get("AUDIT_ROLE", "Giám đốc")}
    for k, v in state.items(): a.session_state[k] = v
    return a.run(timeout=300)


def exc(a): return [str(e.message)[:200] for e in a.exception]
def caps(a, s): return [c.value[:120] for c in a.caption if s in c.value]


if PW:   # đăng nhập bằng form thật → token
    lg = AppTest.from_file("streamlit_app.py", default_timeout=300).run()
    lg.text_input(key="login_user").input(USER); lg.text_input(key="login_pw").input(PW); lg.button[0].click(); lg.run()
    tok = lg.query_params.get("s"); tok = tok[0] if isinstance(tok, list) else tok
    log("đăng nhập", "auth_user" in lg.session_state and bool(tok))
else:   # không có mật khẩu: dùng tài khoản THẬT đang active trên staging (app vẫn tự kiểm lại crm_users mỗi 60s)
    tok = None
    log("đăng nhập (phiên giả lập tài khoản " + USER + ")", True)

for NCC in NCCS:
    # 1) Đặt NCC: Việc của tôi → Quản lý PO › PO NCC (giống open_work_item kind ncc_order)
    a = app(tok, _workflow_focus={"po": NCC, "customer": "", "kind": "ncc_order", "group": "not_ordered", "next": "Đặt NCC"},
            po_register_mode="PO NCC", po_search_kw=NCC, _po_focus_select=NCC, _po_focus_panel="supplier", main_nav="Quản lý PO")
    log(NCC + " · Đặt NCC: mở Quản lý PO", not exc(a), exc=exc(a), nav=a.session_state["main_nav"],
        info=[x.value[:120] for x in list(a.error) + list(a.info) + list(a.warning) if NCC in x.value or "gốc" in x.value][:4])
    b = [x for x in a.button if x.key in ("po_ncc_goto_customer",)]
    if b:
        b[0].click().run(timeout=300)
        one = caps(a, "PO ·")
        log(NCC + " · Đặt NCC: sang PO khách gốc", not exc(a) and any(c.startswith("1 PO") for c in one) and "_po_reg_selected" in a.session_state,
            exc=exc(a), captions=one + caps(a, "Chỉ hiện PO liên quan"),
            edit=[x.label for x in a.button if x.key == "po_register_edit"])
        e = [x for x in a.button if x.key == "po_register_edit"]
        if e:
            e[0].click().run(timeout=300)
            log(NCC + " · Đặt NCC: ✏️ Sửa → có nút 🏭 Đặt hàng NCC", not exc(a) and any(x.key == "btn_po_ncc_only" for x in a.button), exc=exc(a))
            o = [x for x in a.button if x.key == "btn_po_ncc_only"]
            if o and os.environ.get("E2E_WRITE"):   # bấm thật 🏭 (dữ liệu TEST-S, dọn bằng seed --clean)
                o[0].click().run(timeout=300)
                log(NCC + " · Đặt NCC: bấm 🏭 → tách item theo NCC", not exc(a), exc=exc(a),
                    msg=[x.value[:120] for x in list(a.success) + list(a.error) + list(a.warning)][:5])
    elif any(x.key and x.key.startswith("po_ncc_parent") for x in a.text_input):
        log(NCC + " · Đặt NCC: PO NCC chưa gắn PO khách → hỏi số PO khách gốc (không đổ cả trăm PO)", True)
    else:
        log(NCC + " · Đặt NCC: PO NCC đã có item → khung 🏭 chọn sẵn", "_po_reg_selected" in a.session_state, exc=exc(a))

    # 2) Tìm theo số PO NCC trong ô tìm (không có focus)
    a = app(tok, main_nav="Quản lý PO"); a.text_input(key="po_search_kw").set_value(NCC).run(timeout=300)
    log(NCC + " · Tìm số PO NCC ra PO khách", not exc(a) and bool(caps(a, "thuộc PO khách") or caps(a, "PO ·")), exc=exc(a),
        captions=caps(a, "thuộc PO khách") + caps(a, "PO ·"))

    # 3) Trả NCC 1 việc
    a = app(tok, _workflow_focus={"po": NCC, "customer": "", "kind": "supplier_payment", "group": "supplier_pay_overdue", "next": "Trả NCC"},
            _pending_nav="Hóa đơn & Chứng từ")
    log(NCC + " · Trả NCC: chỉ form PO này (không tab, không số liệu tổng)", not exc(a) and len(a.tabs) == 0 and len(a.metric) == 0,
        exc=exc(a), tabs=len(a.tabs), metrics=len(a.metric),
        form=[m.value[:80] for m in a.markdown if "Đợt đang xử lý" in str(m.value)] + [w.value[:80] for w in a.warning if NCC in w.value])


print(json.dumps({"fail": bad, "total": len(out)}, ensure_ascii=False))
sys.exit(1 if bad else 0)
