# HANDOFF 06/11/2026 – UX đợt A: gọn màn hình (staging, branch claude/ux-dot-a)
**Mục tiêu (anh Alex):** hết rối mắt, mỗi màn 1 mục đích, giữ nguyên logic tính. Anh giao Claude tự thiết kế + PDCA.
**Đã làm (streamlit_app.py):**
- Màn đầu = "☀️ Việc của tôi" (`render_my_work`, thay `render_today` trong trang Việc hôm nay; `render_today` giữ lại không xoá). 1 danh sách việc gom từ cảnh báo, BG chờ, trả NCC, PO cần chốt, QC, chứng từ (`my_work_items`), chia 3 nhóm Quá hạn / Hôm nay / Sắp tới, 4 cột PO · Đối tác · Việc · Làm. Bấm dòng: việc Giao/Đặt NCC/Thu tiền mở thẳng form tiến độ; việc khác mở hồ sơ PO.
- Header: chỉ logo · ô tìm thật (`gsearch`) · chuông · tài khoản. Bỏ 5 popover menu (trùng thanh bên) và nút Trang chủ.
- Thanh bên: chỉ còn menu trang; bỏ nút "Tìm hồ sơ PO" (đã có ô tìm), khối tình trạng hệ thống (vẫn ở popover tài khoản), taskbar staging.
- Mặc định mở Việc hôm nay (Admin không có quyền → Trung tâm công việc).
- Hồ sơ PO: chi tiết chia 3 tab Item / Các bước / Lịch sử.
**Kiểm chéo liên động:** quyền ROLE_PAGES/NAV_ORDER không đổi; `_pending_nav`, `_pending_unified_po`, `_progress_target` giữ nguyên luồng; Trung tâm công việc V4 vẫn vào được từ menu; module erp_workspace_taskbar không còn gọi (file giữ). Tests-erp: 2 test chụp thiết kế cũ (header popover, cấm ô tìm) cập nhật theo bố cục mới; còn 101 lỗi giống staging gốc. CI AppTest 2 bước OK. Smoke 4 vai trò + 9 trang 0 exception.
**Còn dở (đợt B/C):** Đơn hàng gộp Tracking/HQ/Giao thành bộ lọc; Tài chính 3 tab; Báo giá danh sách + nút ＋; chụp màn hình thật để PDCA.
