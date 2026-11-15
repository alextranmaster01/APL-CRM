"""Server giả cho e2e bố cục xổ xuống (15/11): 2 dự án, 2 phiếu giao nhận, 2 PO đã giao (1 thiếu chứng từ, 1 đủ).
Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_xo_xuong/serve.py --server.port 8596 --server.headless true  (APP=<bản backup> để so)."""
import os, sys, runpy
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]
import _ramdb as fake
c = fake.create_client(); db = c.db
def _seed():   # trong hàm: Streamlit "magic" không tự in gì ra trang (trước đây hiện khối "runpy module")
    if not getattr(c, "_seeded_xx", False):
        c._seeded_xx = True
        db["crm_projects"] = [{"id": 1, "project_code": "PRJ-2611-01", "project_name": "Cải tạo máy CNC", "customer_name": "KH AN", "ptype": "Cải tiến",
                               "stage": "1. Yêu cầu / khảo sát", "status": "In Progress", "next_action": "Khảo sát", "next_due": "2026-11-20", "start_date": "2026-11-01"},
                              {"id": 2, "project_code": "PRJ-2611-02", "project_name": "Dây chuyền SMT", "customer_name": "KH AN", "ptype": "Cải tiến",
                               "stage": "1. Yêu cầu / khảo sát", "status": "In Progress", "next_action": "Gọi khách", "next_due": "2026-11-25", "start_date": "2026-11-02"}]
        db["crm_repair_jobs"] = [{"id": 1, "job_key": "SC-20261110-AAA111", "item_name": "Servo", "serial_no": "SN111", "qty": 1, "unit": "EA", "customer": "KH AN",
                                  "received_on": "2026-11-10", "images": []},
                                 {"id": 2, "job_key": "SC-20261111-BBB222", "item_name": "PLC", "serial_no": "SN222", "qty": 1, "unit": "EA", "customer": "KH AN",
                                  "received_on": "2026-11-11", "images": []}]
        if not any(r.get("short_name") == "KH AN" for r in db.setdefault("crm_customers", [])): db["crm_customers"].append({"id": 9901, "short_name": "KH AN"})
        db["crm_payments"] = [{"id": 2, "po_no": "AN-9", "partner": "KH AN", "delivered_date": "2026-11-12", "payment_status": "Chưa thu", "invoice_no": "0001"},   # đủ: đứng trước trong DB
                              {"id": 1, "po_no": "AN-1", "partner": "KH AN", "delivered_date": "2026-11-12", "payment_status": "Chưa thu", "invoice_no": ""}]
        db["crm_documents"] = [{"id": 1, "doc_type": "Biên bản giao hàng", "po_no": "AN-9", "customer": "KH AN", "doc_date": "2026-11-12"},
                               {"id": 2, "doc_type": "Hóa đơn GTGT", "doc_no": "0001", "po_no": "AN-9", "customer": "KH AN", "doc_date": "2026-11-12"}]
    runpy
    R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [R, R + "/tests-audit"]
    import _ramdb as fake
    c = fake.create_client(); db = c.db
    if not getattr(c, "_seeded_xx", False):
        c._seeded_xx = True
        db["crm_projects"] = [{"id": 1, "project_code": "PRJ-2611-01", "project_name": "Cải tạo máy CNC", "customer_name": "KH AN", "ptype": "Cải tiến",
                               "stage": "1. Yêu cầu / khảo sát", "status": "In Progress", "next_action": "Khảo sát", "next_due": "2026-11-20", "start_date": "2026-11-01"},
                              {"id": 2, "project_code": "PRJ-2611-02", "project_name": "Dây chuyền SMT", "customer_name": "KH AN", "ptype": "Cải tiến",
                               "stage": "1. Yêu cầu / khảo sát", "status": "In Progress", "next_action": "Gọi khách", "next_due": "2026-11-25", "start_date": "2026-11-02"}]
        db["crm_repair_jobs"] = [{"id": 1, "job_key": "SC-20261110-AAA111", "item_name": "Servo", "serial_no": "SN111", "qty": 1, "unit": "EA", "customer": "KH AN",
                                  "received_on": "2026-11-10", "images": []},
                                 {"id": 2, "job_key": "SC-20261111-BBB222", "item_name": "PLC", "serial_no": "SN222", "qty": 1, "unit": "EA", "customer": "KH AN",
                                  "received_on": "2026-11-11", "images": []}]
        db["crm_payments"] = [{"id": 1, "po_no": "AN-1", "partner": "KH AN", "delivered_date": "2026-11-12", "payment_status": "Chưa thu", "invoice_no": ""},
                              {"id": 2, "po_no": "AN-9", "partner": "KH AN", "delivered_date": "2026-11-12", "payment_status": "Chưa thu", "invoice_no": "0001"}]
_seed()
_ = runpy.run_path(R + "/tests-audit/e2e_chi_phi/serve.py", run_name="__main__")
