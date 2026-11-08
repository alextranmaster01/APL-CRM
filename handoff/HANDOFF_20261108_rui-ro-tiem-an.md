# HANDOFF 08/11/2026 – Rà lỗi tiềm ẩn trên DỮ LIỆU THẬT (main, chỉ đọc)

## Cách đánh giá
- Chụp các bảng nghiệp vụ của Supabase main (eqrfcbsiwqyplqrdstub) bằng SELECT chỉ đọc, nạp vào Supabase giả trong RAM (mọi lệnh ghi chỉ ở RAM, có nhật ký ghi). Bản chụp có dữ liệu khách nên KHÔNG commit, đã xoá sau khi xong.
- Bảng nhạy cảm (crm_users, crm_audit, crm_notify_recipients…) không chụp; tài khoản test giả audit_gd/sales/kt/admin.
- Kết quả: 4 vai trò × 36 trang mở được, không lỗi, không ghi khi chỉ mở; 1075 phép kiểm nghiệp vụ (giá vốn 6 PO/31 item, lợi nhuận, đối soát, mồ côi, cảnh báo, Việc của tôi, tỷ lệ trúng…); 21/21 báo giá thật chuyển sang Quản lý PO khớp báo giá, 5 ca khung chọn giá Kho/BG áp được.

## Đã sửa (PR này, staging)
| Lỗi thấy trên dữ liệu thật | Sửa | Test |
|---|---|---|
| 1 PO có cả bản gốc và -R1 cùng báo giá -> 1 item ghi TRÚNG 2 lần | record_quote_wins gom theo số BG gốc | RQ001 |
| NCC "Within 45 working days" bị coi là trả ngay | supplier_pay_plan hiểu working/business days, "ngày làm việc" | SP101-103 |
| Dòng "Total"/dòng trống của file RFQ bị lưu vào lịch sử (5 dòng) -> tăng "Chờ PO" | quote_line_junk khi lưu, quote_log_junk khi tính tỷ lệ trúng/follow-up | QJ001-002 |
| 2 người/2 tiến trình lưu cùng lúc (khoá cũ chỉ trong 1 tiến trình) | khoá có hạn trên DB crm_save_locks (_SaveLock) | LK101-104 + tests-audit/staging_save_lock.py (2 tiến trình thật) |
| rls_auto_enable gọi được bằng anon | revoke (sql/20261108_khoa_luu.sql) | advisor staging |

## SQL
- Staging: đã chạy 20261108_khoa_luu.sql.
- Main (trước khi lên main): theo thứ tự trong sql/CHAY_TREN_MAIN.md.

## Dữ liệu thật cần anh quyết (không tự sửa)
- PO NCC 01APTC-8QGL5-1-1: đã trả 17.320.000 > giá trị PO NCC hiện tại 15.916.000.
- PO NCC 01APTC-KCHE4-1-1 (37,44tr, PO VTN00001451) chưa có lịch trả NCC.
- Kho: 14 nhóm dòng trùng y hệt (import 26/10, 29/10), 89 dòng không mã không tên.
- 1 outcome trùng cũ (gốc + R1) và 5 dòng Total cũ vẫn nằm trong DB; app đã bỏ qua khi tính.

## Check chéo
record_quote_wins (Lưu PO, nút TRÚNG ở Lịch sử), supplier_pay_plan (Đặt NCC, lịch trả, Việc của tôi), win_rate_table/quote_followups (Báo cáo, Trung tâm), khoá lưu (Lưu báo giá, Lưu PO). Guard: DATA_CHANGES + APPROVED_STAGING_CHANGES cập nhật.

## Đợt 2 (08/11 tối) – 4 rủi ro còn lại
| Rủi ro | Kết quả |
|---|---|
| Sửa PO NCC sau khi đã trả (thật: 01APTC-8QGL5-1-1) | `supplier_po_pay_guard`: chặn giảm dưới số đã trả / bỏ NCC đã trả / lưu trữ PO có PO NCC đã trả; tăng giá thì lưu + cảnh báo chỉnh lịch trả. Kiểm TRƯỚC khi ghi (`ncc_pay_check`), XÁC NHẬN PO không còn lưu dở |
| Cùng nguyên lý cho PO khách | `customer_po_pay_guard`: không giảm PO dưới số đã xuất HĐ / đã thu (nút XÁC NHẬN PO và Chỉ lưu doanh số) |
| Kho "14 nhóm trùng" | Kiểm lại main: các dòng khác mã khách (hev_code) hoặc giá bán -> KHÔNG phải trùng, không dọn. 88 dòng tên nằm ở Specs: index báo giá khớp được |
| Tên khách gõ tay ở Kho | `kho_sales_customers` gom về Master khi chỉ khác dấu cách / gạch (SIFLEX, 4PHP) hoặc là chữ đầu tên công ty (Foxlink, Sunhouse). Lỗi chính tả (Haesung…) không tự đoán |
| Tốc độ khi dữ liệu lớn | Đo dữ liệu gấp 5 lần: kho_sales_orders 0,42s, po_register_groups 0,24s – tăng tuyến tính, chưa cần sửa |
Test: tests-audit/test_k_supplier_pay_guard.py (14), tests-audit/apptest_k_paid_po.py (người dùng thật: chặn, DB không đổi; P=400000: lưu + cảnh báo).
