# HANDOFF 21/11 – Nối Chi phí ↔ Trả NCC (1 dữ liệu gốc, không nhập lần 2)

## Mục tiêu (anh Alex 21/11)
Ở tab Chi phí: PO nhiều NCC thì trả và upload bill riêng từng nhà, PO 1 NCC thì upload 1 lần. Tiền đã trả phải tự sang phần Trả NCC,
Dashboard và Việc của tôi (theo % đã trả), không phải nhập lại. Áp nguyên tắc này cho mọi tab.

## Đã làm (PR #375 main · PR #374 staging, cùng nội dung)
- `erp_supplier_settle.py` (mới, hàm thuần): `po_suppliers` (NCC của 1 PO khách từ db_supplier_orders + đợt trong crm_supplier_payments),
  `paid_pct` (% theo VND dự kiến, thiếu thì theo %), `po_paid_summary`, `allocate`/`pay_payloads` (chia VND thực trả đúng từng đồng, payload y hệt form Trả NCC).
- `erp_expenses.py`: bảng PO trong "Chi phí theo khách hàng" thêm cột **Đã trả NCC** (%); tick PO → mục **🏦 Trả NCC** (`_supplier_settle`):
  nhiều NCC → tick 1 NCC → form riêng + upload bill; 1 NCC → form mở sẵn. Đợt trả mặc định = mọi đợt còn chờ (trả hết nhà đó), bỏ bớt được (vd chỉ cọc).
  PO NCC chưa có lịch → tự tạo theo điều khoản NCC (Master data) rồi ghi.
- `streamlit_app.py`: `supplier_settle_ctx()` ghi crm_supplier_payments (db_update + audit + cost_recalc_watch), bill → kho chứng từ loại
  "Ủy nhiệm chi (trả NCC)" (doc_link_po). `supplier_pay_status` (thanh 8 bước) + Việc của tôi hiện "đã trả x%".
  Staging: truyền `supplier_settle_ctx` qua `streamlit_tab_expenses.render`.
- Không đổi DB, không SQL.

## Điểm nối / conflict đã kiểm
- Sổ gốc duy nhất = crm_supplier_payments: Trả NCC (Hóa đơn & Chứng từ), Dashboard Phải trả NCC (erp_dashboard_kpi.payable, render_exec_panel),
  tuổi nợ phải trả, Việc của tôi, thanh 8 bước, Thực chi & ghi nhận tháng (erp_cost_match.cash_ledger đọc amount_vnd_paid) → tự cập nhật.
- Net Profit tab Chi phí KHÔNG đổi (tiền mua NCC vẫn là chi phí chuẩn PO; trả NCC chỉ là dòng tiền) → không trừ trùng.
- PO NCC dùng chung nhiều PO khách: cảnh báo "số trả tính cho cả PO NCC".
- Quyền: chỉ hiện khi có see_cost + see_price + pay_supplier.

## Rà các tab khác theo nguyên tắc "1 dữ liệu gốc"
- Thu tiền khách: phiếu thu (crm_receipts) tự đóng/mở lại HĐ (crm_payments.payment_status) → Dashboard Phải thu đúng, không nhập 2 lần. OK.
- Giao hàng → biên bản → hóa đơn: cùng crm_po_follow / crm_documents theo PO. OK.
- Tờ khai (thuế NK, cước) → cost_match đọc thẳng crm_customs_decl. OK.
- RỦI RO còn lại: sổ chi phí loại "Comm" gắn PO mặc định "Chi bổ sung" → nếu đó là hoa hồng End user/Buyer đã có trong bảng chi phí PO thì trừ lãi 2 lần.
  Đề xuất (chưa làm, chờ anh): Comm gắn PO mặc định "Chờ đối soát" như Vận chuyển.

## Test
- tests/test_supplier_settle.py 5 PASS; pytest tests tests-erp: main 3577 PASS, staging 3598 PASS (cần fetch sâu cho test ancestor).
- E2E tests-audit/e2e_tra_ncc_chi_phi (serve.py cổng 8599, dữ liệu RAM: KH HAI P-2NCC SMC+Misumi, KH MOT P-1NCC Autonics chưa có lịch):
  12/12 PASS trên cả main và staging: tách 2 NCC, trả Misumi → 33.3%, trả SMC → 100%, PO 1 NCC tự tạo lịch + trả, tab Trả NCC 4 đợt Đã trả,
  Dashboard Phải trả NCC = 0, Việc của tôi hết việc Trả NCC.

## Lưu ý
- Backup: backup/main-truoc-tra-ncc-chi-phi-20261121 (2d69a01), backup/staging-truoc-tra-ncc-chi-phi-20261121 (ec1cdfd).
- Thêm hàm top-level → đã khai trong tests-erp/test_sti_reference_visual_100.py (supplier_settle_ctx, supplier_pay_status).

## Phần 2 (21/11 chiều) – Comm: mặc định số báo giá, sửa ở Chi phí (PR #379 main · #378 staging)
- Anh Alex: Comm thường cố định, lấy số báo giá; cần đối soát thì vào Chi phí tìm PO sửa, lãi/Dashboard dùng số mới.
- erp_expenses: comm_rows/comm_estimate/comm_adjustment; profit_adjustment cộng lại Comm báo giá (End user + Buyer) khi PO có khoản Comm gắn PO (Chi bổ sung) → Chi phí + Dashboard cùng 1 hàm. Ô "💼 Comm PO" (_comm_edit) dưới bảng item khi tick PO; sửa lần sau chuyển khoản cũ "Đã trong giá vốn PO" (rpc crm_reconcile_company_expenses) nên không cộng dồn. Thực chi (_cost_match_compute) trừ Comm báo giá khỏi chi bổ sung PO.
- Không SQL. Test: tests/test_comm_thuc_te.py 6 PASS; e2e_comm.py 6/6 PASS main + staging.
- Staging có 13 test đỏ sẵn sau #376/#377 (fetch_rows) – đã báo coordinator, thread khác sửa.
