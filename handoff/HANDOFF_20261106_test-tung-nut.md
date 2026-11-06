# HANDOFF 06/11/2026 – Tự test từng nút (staging, branch claude/test-tung-nut)
**Yêu cầu anh Alex:** tự bấm từng chức năng/nút, kiểm chạy được, lưu data, hợp lý; PDCA đến khi đúng.
**Công cụ:** robot AppTest `crawl.py` (scratch, dựa tests-shared/test_crm_v4 + fake_backends): mỗi nút chạy trên app mới (seed dữ liệu giả), phân loại EXC / ERR (thông báo nhập thiếu) / WRITE (ghi DB) / NAV / UI / MSG / noop / TIMEOUT / DISABLED. Đăng nhập test: seed crm_users + session auth_user (staging bỏ auto-login).
**Kết quả vòng 1 (Giám đốc, 149 nút, 13 trang):** 0 exception. 31 nút báo thiếu dữ liệu đúng cách. 4 nút TREO + 3 nút bấm không có tác dụng → đã sửa:
- erp_v4_home.py: bấm thông báo 🔔 trên Trung tâm công việc → home đặt `_pending_nav` = chính trang đó + `st.rerun()` → lặp vô hạn. Sửa: bật `_v4_full_alerts` tại chỗ, không rerun (3 giây, mở đúng danh sách).
- erp_v4_home.py `_open_all`: "Tất cả →", "+N việc →", "📄 Cần hoàn thiện hồ sơ" trước chuyển sang chính trang đang mở (= không làm gì). Giờ đặt `_v4_open_all` → streamlit_app mở danh sách chi tiết (render_control_center); nút "Thu gọn" xoá cờ.
- Nút còn "noop" đã soi tay, hợp lý: tạo số PO tạm (điền ô Số PO), Làm mới, Xoá bộ lọc khi chưa lọc, Apply cấu hình khi bảng trống, mở QC khi không có hàng chờ QC.
**Kiểm chéo:** `_erp_alert_open_group` vẫn do render_control_center pop như cũ; CI THEME-R1 (home không tự mở chi tiết khi bấm KPI/việc) OK; tests-erp 3623 pass.
**Còn dở:** kết quả 3 vai trò Sales/Kế toán/Admin (xem dưới); test với dữ liệu staging thật cần chạy trên máy có key.
