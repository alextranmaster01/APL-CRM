# Reset tab / xoá PO có khôi phục

Backup code: backup/main_c16316e_truoc-reset-moi-tab (main c16316ec7651dfa84fe628b0ba73889e593a6c82).
Backup staging: backup/staging_5a54dd6_truoc-reset-moi-tab (5a54dd6632ec6414ac2b983602df6a98229d39c3).

- 8 tab dùng chung planner + RPC transaction: xem phạm vi → xác nhận + mật khẩu → lưu snapshot → xoá con trước cha. Khôi phục cả snapshot, không ghi đè PO mới đã tạo lại.
- Xoá PO khách/NCC ở Quản lý PO và Tracking; xác định theo đối tác đầy đủ, giữ nguyên phân biệt dấu câu trong số PO.
- Chứng từ được chuyển vào thùng rác hiện có (DB cấm DELETE vật lý); bị khóa khỏi sửa/khôi phục/purge riêng lẻ trong khi snapshot chưa được khôi phục. File gốc được giữ làm backup, không dùng tiếp để ghi số liệu.
- Chứng từ/kiện/tờ khai dùng chung phải chọn đủ nhóm PO. Chưa xác định rõ liên kết thì chặn, không xoá dở.
- Phiên UI cũ được dọn sau xoá/khôi phục; request ghi có generation header và DB kiểm trong transaction. Inbox nhận email Apps Script được giữ tương thích, không áp generation guard cho kênh nhập nền đó.
- Master chỉ reset danh mục và dữ liệu import theo phạm vi hiển thị, không mặc định xoá mọi PO lịch sử mang tên đối tác. Mọi quan hệ FK ngoài bản chụp sẽ chặn transaction.

Kiểm thử: test_recovery.py (19), test_recovery_ui.py (3 tương tác AppTest riêng), test_recovery_transport.py (2 SDK MockTransport), 12 trang AppTest không exception. Regression release (audit + planner + UI subprocess + transport): 458 PASS; 12 skip (11 phụ thuộc OCR và 1 runtime POSIX timezone trên Windows). 3 lỗi harness cũ được đối chiếu với baseline main, đã sửa loader offline/ngữ cảnh auth và skip runtime tzset không hỗ trợ. Đã bấm xoá/khôi phục trên trình duyệt localhost với backend giả: 2 PO → 1 PO (giữ khách khác cùng số PO) → khôi phục đủ 2 PO. Không claim browser staging thật từ AppTest.
SQL staging: test_recovery_sql.sql + test_recovery_guards_sql.sql chạy transaction ROLLBACK, không giữ fixture: xoá/khôi phục xuyên PO-NCC-kiện-lịch trả, snapshot thiếu con, preview cũ, retry, conflict PO tạo lại, stale write/fresh write, khoá chứng từ và khôi phục toàn bộ.

Triển khai: chạy sql/recoverable_delete.sql, sau đó deploy code cùng 3 module crm_recovery*.py. SQL là bổ sung, giữ cơ chế cũ và bảng backup. Trước lần xoá đầu tiên, kênh HTTP cũ không header vẫn được nhận để tránh gián đoạn rolling deploy; sau đó yêu cầu code mới cho thao tác UI.
Rollback: chạy sql/rollback_recoverable_delete.sql để tắt guard mới, revert PR/code về branch backup trên. Không xoá bảng backup; dùng crm_recover_data('restore', actor, UUID) để phục hồi các thao tác đã thực hiện nếu cần. Không tự tải/xoá dữ liệu Google Drive.

