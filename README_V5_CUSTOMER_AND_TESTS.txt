APL CRM V5 - GÁN CUSTOMER CHO PO THIẾU TÊN + TÌM ITEM/SPECS + TÁI SỬ DỤNG BÁO GIÁ

QUAN TRỌNG: V5 THAY THẾ HOÀN TOÀN V4. KHÔNG UPLOAD CẢ V4 VÀ V5.

CÁCH DÙNG
1) Supabase SQL Editor: chạy một lần sql/20261101_kho_assign_missing_customer.sql (SQL mới của V5).
   Đây không phải môi trường TEST, không cần thêm API key / JSON. Đọc SQL trước khi chạy.
2) Giải nén ZIP, copy đè đúng đường dẫn repository APL-CRM bằng GitHub Desktop.
3) Kiểm tra Changes; KHÔNG Push origin cho tới khi sẵn sàng dùng một lượt deploy.
4) Sau khi deploy, vào Kho: tìm item hoặc Specs -> nếu PO thiếu Customer, chọn 'Bổ sung Customer cho PO đang trống'
   -> tìm PO -> chọn khách chính xác có trong CRM -> mật khẩu + tick -> Gán khách hàng cho PO.
5) Sau khi gán thành công và reload: 'Đổi số PO đồng bộ' hoặc 'Tạo báo giá từ PO trong Kho'.

THIẾT KẾ AN TOÀN
- Customer trống vẫn hiện trong danh sách tìm PO.
- Không tự đoán khách hàng theo NCC / mã PO.
- Chỉ cập nhật Customer còn trống trong crm_purchases; không ghi đè Customer đã có.
- SQL dùng một giao dịch, kiểm tra khách hàng và xung đột với db_customer_orders, db_supplier_orders,
  crm_tracking, crm_payments, crm_documents, crm_po_follow, crm_po_files và crm_quote_outcomes.
- SQL KHÔNG sửa PO, báo giá cũ, tracking, hóa đơn. Gán khách xong mới dùng chức năng đổi PO riêng.
- Nếu PO có liên kết trái khách: chặn và báo lỗi, cần xử lý dữ liệu thủ công đúng khách.
- Lưu ý: chưa kiểm tra được một số loại bảng hoặc cách đặt tên cột trong Supabase thật.

KIỂM TRA OFFLINE THỰC HIỆN
- TS/TSX parse trên 130 file của source FULL + PATCH: không có parse errors.
- Kiểm tra định tuyến form -> server action -> lib -> SQL: đạt.
- 10 kịch bản mô phỏng bảo vệ Customer / PO: đạt; KHÔNG phải SQL integration tests.
- Chưa chạy Next.js build (thiếu dependencies cài được trong phiên làm việc).
- Chưa chạy database migration, RPC, login, ghi/sửa/xóa trên production.
- Chưa xác nhận tất cả tab có thể hoạt động đầy đủ; mọi kịch bản phụ thuộc dữ liệu thật cần hậu kiểm.

TRƯỚC KHI CHẠY
- Backup Supabase / xem lại SQL, đảm bảo bảng và cột tham chiếu còn đúng.
- SQL archive báo giá trong ZIP là từ bản V4, KHÔNG cần chạy lại nếu đã chạy.
- Các thao tác Kho, PO, báo giá, Tracking, Hóa đơn không được coi đã test live.
