"""Chạy: python tests-audit/e2e_song_ngu_20261201/apptest_song_ngu.py — APP THẬT (Supabase giả RAM), như anh Alex 01/12:
Báo giá có Item code + Item name tiếng Việt + Specs -> Item name tự thêm dòng tiếng Anh (Kho/từ điển), dòng đã tiếng Anh giữ nguyên;
XUẤT BÁO GIÁ -> Excel ô Item name 2 dòng (wrap) + PDF (LibreOffice) tiếng Việt trên, tiếng Anh dưới."""
import os, sys, io, json, subprocess, tempfile
S = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(S)); sys.path[:0] = [os.path.dirname(S), R]; os.chdir(R)
import _ramdb as fake, supabase, pandas as pd
supabase.create_client = fake.create_client
from openpyxl.workbook.workbook import Workbook
_saved = []; _save = Workbook.save
def save(self, f):
    _save(self, f)
    if isinstance(f, io.BytesIO): _saved.append(f.getvalue())
Workbook.save = save
from streamlit.testing.v1 import AppTest
db = fake.create_client().db
db["crm_customers"] = [{"id": 1, "short_name": "AJAX", "cust_code": "AJX"}]
db["crm_purchases"] = [{"id": 1, "item_code": "SN-02", "item_name": "Gioăng cao su. V-ring", "specs": "VR-20"}]
_rpc = fake.RPC.execute
def rpc(self):
    if self.name == "crm_recovery_generation": return fake.Res("ram-0")
    if self.name in ("crm_recovery_locked_documents", "crm_company_expense_snapshot"): return fake.Res([])
    return _rpc(self)
fake.RPC.execute = rpc
bad = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, "" if ok else info); (None if ok else bad.append(name))
at = AppTest.from_file(os.path.join(R, "streamlit_app.py"), default_timeout=300)
at.query_params["s"] = "tok-audit_gd"; at.session_state["main_nav"] = "Báo giá"; at.session_state["quote_view_mode"] = "editor"
at.run(timeout=300)
base = dict(at.session_state["quote_df"].iloc[0]) if len(at.session_state["quote_df"]) else {}
def row(no, code, name, specs):
    return {**{k: None for k in base}, "No": no, "Item code": code, "Item name": name, "Specs": specs, "Q'ty": 1,
            "Buying price(VND)": 1000000, "AP price(VND)": 1200000, "Unit price(VND)": 1500000, "Total price(VND)": 1500000, "Leadtime": "2-4WKS"}
at.session_state["quote_df"] = pd.DataFrame([row("1", "SN-01", "Động cơ servo MR-J4 400W", "400W"), row("2", "SN-02", "Gioăng cao su", "VR-20"),
                                             row("3", "SN-03", "Router Vcut machine", "AP-500D")])
at.session_state["q_cust"] = "AJAX"; at.session_state["q_no"] = "BG-SN-01"
at.run(timeout=300)
check("không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
names = at.session_state["quote_df"]["Item name"].tolist()
check("dòng 1 từ điển: Việt trên, Anh dưới", names[0] == "Động cơ servo MR-J4 400W\nServo motor MR-J4 400W", names)
check("dòng 2 lấy tên tiếng Anh đã có ở Kho cùng mã", names[1] == "Gioăng cao su\nV-ring", names)
check("dòng 3 đã tiếng Anh -> giữ nguyên", names[2] == "Router Vcut machine", names)
# người dùng xoá dòng tiếng Anh -> không tự thêm lại
qd = at.session_state["quote_df"]; qd.at[qd.index[1], "Item name"] = "Gioăng cao su"; at.session_state["quote_df"] = qd
at.run(timeout=300)
check("xoá tiếng Anh -> không tự thêm lại", at.session_state["quote_df"]["Item name"].tolist()[1] == "Gioăng cao su")
qd = at.session_state["quote_df"]; qd.at[qd.index[1], "Item name"] = "Gioăng cao su\nV-ring"; at.session_state["quote_df"] = qd
# XUẤT: dựng file như nút XUẤT BÁO GIÁ (build_quote_workbook)
at.session_state["_q_export_go"] = True
_saved.clear(); at.run(timeout=300)
check("xuất không lỗi", not at.exception, [str(e.message)[:300] for e in at.exception])
errs = [e.value for e in at.error]
if not _saved: check("đã dựng file Excel", False, errs)
else:
    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(_saved[-1])).active
    cell = next((c for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("Động cơ servo")), None)
    check("Excel: ô Item name 2 dòng + wrap", cell is not None and cell.value == "Động cơ servo MR-J4 400W\nServo motor MR-J4 400W" and cell.alignment.wrap_text,
          cell and (cell.value, cell.alignment.wrap_text))
    check("Excel: dòng đủ cao cho 2 dòng", cell is not None and (ws.row_dimensions[cell.row].height or 0) >= 30, cell and ws.row_dimensions[cell.row].height)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "q.xlsx"); open(p, "wb").write(_saved[-1])
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, p], capture_output=True, timeout=180)
        txt = subprocess.run(["pdftotext", "-layout", os.path.join(d, "q.pdf"), "-"], capture_output=True, text=True).stdout
        open(os.path.join(S, "bao_gia_pdf.txt"), "w").write(txt)
        lines = txt.splitlines(); i = next((k for k, l in enumerate(lines) if "Động cơ servo" in l), -1)
        check("PDF: tiếng Việt trên, tiếng Anh ngay dòng dưới", i >= 0 and any("Servo motor" in l for l in lines[i + 1:i + 3]), lines[i - 1:i + 4] if i >= 0 else txt[:500])
print("KẾT QUẢ:", "OK" if not bad else f"{len(bad)} FAIL"); sys.exit(1 if bad else 0)
