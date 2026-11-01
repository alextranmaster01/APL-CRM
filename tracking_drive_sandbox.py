"""APL CRM Tracking isolated Drive sandbox (NOT the production CRM).

This app intentionally contains no Supabase client, no Telegram service, no
production CRM file mutations. All writes are allowlisted to dedicated TEST
Google Drive resources created on 2026-11-01. Its UI exercises the PO drilldown
and line-level delivery logic, not the full production invoice/Tracking RPCs.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import mimetypes
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

TEST_ROOT = "17JwSOfBTxNY89xhPlRmH1oOC2G6DQC67"
DATA_FOLDER = "1A3qWxgyt5BZZiYiBpG0ZJFk5hdhYtVoY"
DOC_FOLDER = "10ADqGK-kol3pUrWaMNTTUd4FAkKwy8ae"
LOG_FOLDER = "1MHcFjih_rcsswFacIty_o2mYFuqtz7J-"
DATA_SHEET = "1YMGDFhBjQ2WqB472Teo0WopYEvz0xSUQuW-4Fovrqxk"
LIVE_TAB = "crm_po_follow_TEST"
BASELINE_TAB = "crm_po_follow_BASELINE"
LOCAL_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
COLS = [
    "id", "created_at", "follow_key", "source", "sheet", "po_no", "customer",
    "po_date", "deadline", "deadline_manual", "item_code", "item_name", "qty",
    "unit", "unit_price", "amount", "note", "status", "delivered_date",
    "late_days", "delivered_by", "proof_folder", "proof_files"
]
BUCKETS = [
    ("overdue", "⛔ Quá hạn"), ("today", "🔴 Hạn hôm nay"),
    ("crit", "🔴 1–3 ngày"), ("high", "🟠 4–7 ngày"),
    ("mid", "🟡 8–14 ngày"), ("ok", "🟢 >14 ngày"),
    ("none", "⚪ Chưa có hạn")
]

st.set_page_config(page_title="APL CRM Tracking · SANDBOX", page_icon="🧪", layout="wide")


def stop_with_error(message: str):
    st.error(message)
    st.stop()


def get_secret(path: str):
    try:
        return st.secrets[path]
    except Exception:
        stop_with_error(f"Thiếu secret `{path}` trong app TEST. Không kết nối production.")


def login_guard():
    pwd = str(get_secret("test_password"))
    if len(pwd) < 12:
        stop_with_error("`test_password` phải dài tối thiểu 12 ký tự và khác mật khẩu CRM thật.")
    if not st.session_state.get("test_authenticated", False):
        st.warning("Đây là bản thử nghiệm dùng bản sao dữ liệu thật. Không chia sẻ URL công khai.")
        supplied = st.text_input("Mật khẩu TEST", type="password")
        if st.button("Vào CRM TEST"):
            if hmac.compare_digest(supplied, pwd):
                st.session_state.test_authenticated = True
                st.rerun()
            else:
                st.error("Sai mật khẩu TEST")
        st.stop()


@st.cache_resource(show_spinner=False)
def connections(client_id, client_secret, refresh_token):
    creds = Credentials(
        None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
    )
    drive = build("drive", "v3", credentials=creds, cache_discovery=False)
    sheets = build("sheets", "v4", credentials=creds, cache_discovery=False)
    return drive, sheets


def verify_isolation(drive):
    # These are hard-coded, created test-only resources. No production IDs accepted.
    checks = [
        (TEST_ROOT, "APL_CRM_TEST_ISOLATED_20261101", None),
        (DATA_FOLDER, "01_TRACKING_DATA", TEST_ROOT),
        (DOC_FOLDER, "02_TEST_DOCUMENTS", TEST_ROOT),
        (LOG_FOLDER, "03_QA_LOGS", TEST_ROOT),
        (DATA_SHEET, "CRM_TRACKING_SNAPSHOT_TEST_20261101", DATA_FOLDER),
    ]
    for file_id, name, parent in checks:
        meta = drive.files().get(fileId=file_id, fields="id,name,parents,trashed").execute()
        if meta.get("trashed") or meta.get("name") != name:
            raise RuntimeError(f"Sai tên tài nguyên TEST: {name}. Chặn toàn bộ thao tác.")
        if parent and parent not in meta.get("parents", []):
            raise RuntimeError(f"Tài nguyên TEST {name} không ở trong folder dự kiến.")


def sheet_rows(sheets, tab=LIVE_TAB):
    resp = sheets.spreadsheets().values().get(
        spreadsheetId=DATA_SHEET,
        range=f"'{tab}'!A1:W500",
        valueRenderOption="UNFORMATTED_VALUE",
    ).execute()
    vals = resp.get("values", [])
    if not vals or vals[0][:len(COLS)] != COLS:
        raise ValueError(f"Sai schema của {tab}; từ chối ghi dữ liệu.")
    result = []
    for index, seq in enumerate(vals[1:], start=2):
        if not seq or seq[0] in (None, ""):
            continue
        row = {k: (seq[i] if i < len(seq) else "") for i, k in enumerate(COLS)}
        row["__sheet_row"] = index
        try:
            row["id"] = int(row["id"])
        except Exception:
            raise ValueError(f"ID không hợp lệ ở dòng {index}")
        result.append(row)
    if len({r["id"] for r in result}) != len(result):
        raise ValueError("Có ID trùng; ngừng test để tránh ghi sai dòng.")
    return result


def d(v):
    if isinstance(v, (date, datetime)):
        return v.date() if isinstance(v, datetime) else v
    s = str(v or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def status(r, today):
    deadline = d(r.get("deadline"))
    if str(r.get("status")) == "delivered":
        dd = d(r.get("delivered_date")) or today
        late = (dd - deadline).days if deadline else 0
        return ("late", f"⚠️ Giao trễ {late} ngày", late) if late > 0 else ("done", "✅ Đã giao", late)
    if not deadline:
        return "none", "⚪ Chưa có hạn", None
    delta = (deadline - today).days
    if delta < 0:
        return "overdue", f"⛔ QUÁ HẠN {-delta} ngày", delta
    if delta == 0:
        return "today", "🔴 HẠN GIAO HÔM NAY", delta
    if delta <= 3:
        return "crit", f"🔴 Còn {delta} ngày", delta
    if delta <= 7:
        return "high", f"🟠 Còn {delta} ngày", delta
    if delta <= 14:
        return "mid", f"🟡 Còn {delta} ngày", delta
    return "ok", f"🟢 Còn {delta} ngày", delta


def groups_for(rows, today):
    grouped = defaultdict(list)
    for row in rows:
        customer, po = str(row.get("customer") or "").strip(), str(row.get("po_no") or "").strip()
        key = (customer, po, "" if po else str(row["id"]))
        grouped[key].append(row)
    groups = []
    for key, items in grouped.items():
        pending = [r for r in items if str(r.get("status")) != "delivered"]
        due = [d(r.get("deadline")) for r in pending or items]
        due = sorted(x for x in due if x)
        probe = dict(items[0], deadline=due[0].isoformat() if due else "", status="open" if pending else "delivered")
        level, label, days = status(probe, today)
        if not pending:
            level = "done"
        groups.append(dict(key=key, items=items, pending=pending, level=level,
                           label=label, days=days, deadline=due[0] if due else None))
    return groups


def col_letter(i):
    out = ""
    while i > 0:
        i, rem = divmod(i - 1, 26)
        out = chr(65 + rem) + out
    return out


def write_test_delivery(sheets, ids, deliver_date, evidence_ids):
    # Re-read to guard against a second tester having changed any selected line.
    fresh = sheet_rows(sheets)
    by_id = {r["id"]: r for r in fresh}
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Không có dòng hợp lệ hoặc ID bị trùng.")
    targets = [by_id[i] for i in ids if i in by_id]
    if len(targets) != len(ids) or any(str(r.get("status")) == "delivered" for r in targets):
        raise ValueError("Trạng thái item vừa thay đổi. Hãy làm mới trang và chọn lại.")
    if any(not str(r.get("po_no") or "").strip() for r in targets):
        raise ValueError("Không thể giao item thiếu số PO.")
    if len({(str(r.get("customer")), str(r.get("po_no"))) for r in targets}) != 1:
        raise ValueError("Chỉ được giao item thuộc cùng một PO và khách hàng.")
    number = str(targets[0]["po_no"]).strip().casefold()
    customers = {str(r.get("customer") or "").strip().casefold() for r in fresh if str(r.get("po_no") or "").strip().casefold() == number}
    if len(customers) > 1:
        raise ValueError("Trùng số PO ở hai khách hàng; không chốt giao.")
    data = []
    for r in targets:
        dl = d(r.get("deadline"))
        overdue = max(0, (deliver_date - dl).days) if dl else 0
        data.append({
            "range": f"'{LIVE_TAB}'!R{r['__sheet_row']}:W{r['__sheet_row']}",
            "values": [["delivered", deliver_date.isoformat(), overdue, "TEST ONLY", DOC_FOLDER, ", ".join(evidence_ids)]]
        })
    sheets.spreadsheets().values().batchUpdate(
        spreadsheetId=DATA_SHEET, body={"valueInputOption": "RAW", "data": data}
    ).execute()
    return targets


def upload_to_test_drive(drive, files, po):
    ids = []
    for ix, f in enumerate(files):
        raw = f.getvalue()
        if not raw or len(raw) > 20 * 1024 * 1024:
            raise ValueError("Bằng chứng trống hoặc vượt 20MB/file.")
        name = re.sub(r"[^a-zA-Z0-9_.-]+", "_", f.name)[:100]
        safe_po = re.sub(r"[^a-zA-Z0-9_.-]+", "_", po)[:55]
        fname = f"TEST_{datetime.now(LOCAL_TZ):%Y%m%d_%H%M%S}_{safe_po}_{ix}_{name}"
        media = MediaIoBaseUpload(io.BytesIO(raw), mimetype=f.type or mimetypes.guess_type(name)[0] or "application/octet-stream", resumable=False)
        info = drive.files().create(body={"name": fname, "parents": [DOC_FOLDER]}, media_body=media, fields="id,name,parents").execute()
        if DOC_FOLDER not in info.get("parents", []):
            raise ValueError("Bằng chứng không nằm trong thư mục TEST; ngừng.")
        ids.append(info["id"])
    return ids


def log_test(drive, event):
    blob = json.dumps(event, ensure_ascii=False, indent=2).encode("utf-8")
    filename = f"TEST_EVENT_{datetime.now(LOCAL_TZ):%Y%m%d_%H%M%S_%f}.json"
    upload = MediaIoBaseUpload(io.BytesIO(blob), mimetype="application/json", resumable=False)
    drive.files().create(body={"name": filename, "parents": [LOG_FOLDER]}, media_body=upload, fields="id").execute()


def reset_test(sheets, drive):
    source = sheet_rows(sheets, BASELINE_TAB)
    target = sheet_rows(sheets, LIVE_TAB)
    if len(source) != 154 or {r["id"] for r in source} != {r["id"] for r in target}:
        raise ValueError("BASELINE khác số dòng/ID với dữ liệu TEST; từ chối reset.")
    metadata = sheets.spreadsheets().get(spreadsheetId=DATA_SHEET, fields="sheets(properties(sheetId,title))").execute()
    ids = {x["properties"]["title"]: x["properties"]["sheetId"] for x in metadata["sheets"]}
    sheets.spreadsheets().batchUpdate(spreadsheetId=DATA_SHEET, body={"requests": [{"copyPaste": {
        "source": {"sheetId": ids[BASELINE_TAB], "startRowIndex": 0, "endRowIndex": 155, "startColumnIndex": 0, "endColumnIndex": 23},
        "destination": {"sheetId": ids[LIVE_TAB], "startRowIndex": 0, "endRowIndex": 155, "startColumnIndex": 0, "endColumnIndex": 23},
        "pasteType": "PASTE_VALUES", "pasteOrientation": "NORMAL"
    }}]}).execute()
    log_test(drive, {"action": "reset", "time": datetime.now(LOCAL_TZ).isoformat(), "rows": 154})


def main():
    st.title("🧪 APL CRM – TRACKING TEST (Drive độc lập)")
    st.caption("Không dùng Supabase production · mọi ghi chú/giao hàng thử chỉ vào Google Drive TEST")
    login_guard()
    oauth = get_secret("google_oauth")
    for k in ("client_id", "client_secret", "refresh_token"):
        if k not in oauth:
            stop_with_error(f"Thiếu google_oauth.{k} trong Secrets của app TEST")
    try:
        drive, sheets = connections(oauth["client_id"], oauth["client_secret"], oauth["refresh_token"])
        verify_isolation(drive)
        rows = sheet_rows(sheets)
    except Exception as ex:
        stop_with_error(f"Không đọc được dữ liệu TEST: {ex}")
    today = datetime.now(LOCAL_TZ).date()
    all_groups = groups_for(rows, today)
    pending = [g for g in all_groups if g["pending"]]
    count = Counter(g["level"] for g in pending)
    st.info(f"Dữ liệu thử: {len(rows)} item, {len(pending)} nhóm PO chưa giao; "
            f"{sum(1 for r in rows if not str(r.get('po_no') or '').strip())} item thiếu PO.")
    st.link_button("📂 Mở folder TEST", f"https://drive.google.com/drive/folders/{TEST_ROOT}")
    st.link_button("📄 Mở Google Sheet TEST", f"https://docs.google.com/spreadsheets/d/{DATA_SHEET}/edit")
    st.markdown("### 1. Chọn nhóm hạn giao")
    labels = {"all": f"📋 Tất cả: {len(pending)}"}
    labels.update({k: f"{name}: {count[k]}" for k, name in BUCKETS if count[k]})
    bucket = st.pills("Lọc theo hạn", options=list(labels), format_func=lambda x: labels[x], default="all", selection_mode="single", key="sandbox_bucket") or "all"
    filt = [g for g in pending if bucket == "all" or g["level"] == bucket]
    query = st.text_input("Tìm PO, khách hàng hoặc item", placeholder="VD: CHEM261028-1")
    if query.strip():
        q = query.strip().casefold()
        filt = [g for g in filt if any(q in " ".join(str(r.get(k) or "") for k in ("po_no", "customer", "item_code", "item_name")).casefold() for r in g["items"])]
    filt.sort(key=lambda g: (g["days"] if g["days"] is not None else 999999, str(g["key"])))
    if not filt:
        st.warning("Không có PO ở nhóm hạn đã chọn.")
        return
    entries = [json.dumps(g["key"], ensure_ascii=False) for g in filt]
    table = pd.DataFrame([{
        "Số PO": g["key"][1] or f"(thiếu PO · item {g['key'][2]})",
        "Khách": g["key"][0],
        "Số item": len(g["items"]), "Chưa giao": len(g["pending"]),
        "Hạn giao": str(g["deadline"] or ""), "Tình trạng": g["label"]
    } for g in filt])
    st.markdown("### 2. Nhấn dòng PO để xem toàn bộ item")
    sig = hashlib.sha1((str(entries)+bucket+query).encode()).hexdigest()[:12]
    picked = st.dataframe(table, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key=f"tb_{sig}", height=min(480, 40*(len(filt)+1)))
    ix = list(picked.selection.rows) if picked.selection else []
    # Only react to an actual *change* in table selection. Persisted selection
    # must not undo a later choice made in the phone-friendly dropdown.
    selected_ix = ix[0] if ix and 0 <= ix[0] < len(entries) else None
    event_key = (sig, selected_ix)
    changed_table = st.session_state.get("last_table_selection") != event_key
    st.session_state["last_table_selection"] = event_key
    if changed_table and selected_ix is not None:
        st.session_state["chosen_po"] = entries[selected_ix]
    select_key = f"po_select_{sig}"
    if changed_table or select_key not in st.session_state:
        st.session_state[select_key] = st.session_state.get("chosen_po") if st.session_state.get("chosen_po") in entries else None
    def select_from_dropdown():
        new_key = st.session_state.get(select_key)
        if new_key in entries:
            st.session_state["chosen_po"] = new_key
    st.selectbox("Hoặc chọn PO bằng danh sách (điện thoại)", [None] + entries,
                 key=select_key, on_change=select_from_dropdown,
                 format_func=lambda x: "Chọn PO..." if x is None else f"{json.loads(x)[1] or '(thiếu số PO)'} · {json.loads(x)[0]}")
    active = st.session_state.get("chosen_po")
    if active not in entries:
        st.caption("Chọn một PO ở bảng trên.")
        return
    group = filt[entries.index(active)]
    st.markdown(f"### 3. Chi tiết PO {group['key'][1] or '(thiếu PO)'} · {len(group['items'])} item")
    display = pd.DataFrame([{
        "Chọn": False, "Tên hàng": str(r.get("item_name") or ""),
        "Mã": str(r.get("item_code") or ""), "SL": float(r.get("qty") or 0),
        "ĐVT": str(r.get("unit") or ""), "Trạng thái": status(r, today)[1],
        "Hạn giao": str(r.get("deadline") or ""), "id": r["id"]
    } for r in group["items"]])
    ed = st.data_editor(display, hide_index=True, width="stretch", key=f"ed_{sig}_{active}",
                        disabled=[x for x in display.columns if x != "Chọn"],
                        column_config={"id": None, "Chọn": st.column_config.CheckboxColumn("☐ Chọn")})
    ticked = {int(rec["id"]) for rec in ed.to_dict("records") if rec.get("Chọn")}
    mode = st.radio("### 4. Phạm vi giao TEST", ["selected", "all"],
                    format_func=lambda x: "☑️ Giao các item đã tick" if x == "selected" else "📦 Giao mọi item còn chờ trong PO", horizontal=True)
    targets = [r for r in group["items"] if str(r.get("status")) != "delivered" and (mode == "all" or r["id"] in ticked)]
    st.write(f"**Dự kiến xác nhận {len(targets)} item**; không thay đổi Supabase thật.")
    if targets:
        st.dataframe(pd.DataFrame([{"Tên hàng":r.get("item_name"),"Mã":r.get("item_code"),"SL":r.get("qty")} for r in targets]),hide_index=True,width="stretch")
    po = str(group["key"][1]).strip()
    duplicate_customers = {str(r.get("customer") or "").strip().casefold() for r in rows if po and str(r.get("po_no") or "").strip().casefold() == po.casefold()}
    conflict = not po or len(duplicate_customers) > 1
    if conflict:
        st.error("⛔ Thiếu số PO hoặc số PO trùng khách hàng. Chặn xác nhận TEST.")
    qc = st.checkbox("Đã kiểm QC / điều kiện giao (chỉ TEST)")
    on = st.date_input("Ngày giao TEST", value=today, format="DD/MM/YYYY")
    proofs = st.file_uploader("Bằng chứng TEST (bắt buộc)",accept_multiple_files=True,key=f"proof_{sig}_{active}")
    confirm = st.checkbox("Tôi xác nhận đây là dữ liệu TEST; không giao hàng thật")
    if st.button("✅ Xác nhận giao TEST", type="primary", disabled=not targets or conflict or not qc or not proofs or not confirm):
        try:
            # Upload only to test destination; DO NOT call any Supabase method.
            media_ids = upload_to_test_drive(drive, proofs, po)
            delivered = write_test_delivery(sheets, [int(r["id"]) for r in targets], on, media_ids)
            log_test(drive, {"action":"deliver_test","timestamp":datetime.now(LOCAL_TZ).isoformat(),"po":po,
                             "customer":group["key"][0],"item_ids":[r["id"] for r in delivered],"evidence_ids":media_ids})
            st.success(f"Đã ghi TEST {len(delivered)} item vào Google Sheet bản sao; bằng chứng vào folder TEST.")
            st.rerun()
        except Exception as ex:
            st.error(f"TEST chưa hoàn tất: {ex}. Kiểm tra Sheet và thư mục QA trước khi thử lại.")
    with st.expander("⚙️ Khôi phục bản TEST về dữ liệu ban đầu"):
        st.warning("Chỉ reset Google Sheet TEST. File log & bằng chứng TEST vẫn được giữ lại để audit.")
        allow = st.checkbox("Đồng ý reset toàn bộ 154 item TEST")
        if st.button("RESET TEST", disabled=not allow):
            try:
                reset_test(sheets, drive)
                st.session_state.pop("chosen_po", None)
                st.success("Đã reset TEST về baseline.")
                st.rerun()
            except Exception as ex:
                st.error(f"Không thể reset: {ex}")


if __name__ == "__main__":
    main()