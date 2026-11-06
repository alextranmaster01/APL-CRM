# Handoff 06/11/2026 – Sửa lỗi khi test thật staging

**Mục tiêu (anh Alex):** (1) sau đăng nhập vẫn thấy form đăng nhập mờ đè màn "Việc của tôi"; (2) Kế toán › PO TEST-WQ-PAY-004 › xem chứng từ ra "4 chứng từ" cho 1 PO.

## Nguyên nhân
1. **Form mờ:** `require_login()` vẽ form ở vị trí riêng; lượt chạy sau đăng nhập không ghi gì vào đúng vị trí đó cho tới khi tải xong dữ liệu (vài giây–lâu) → Streamlit giữ phần tử cũ ở dạng mờ (stale). Tái hiện bằng app mini + Playwright.
2. **"4 chứng từ":** KHÔNG phải 4 chứng từ của PO. Kiểm Supabase staging: `crm_documents` có **0** dòng cho TEST-WQ-PAY-004. Bảng anh thấy là tab **📋 Theo PO (4 thiếu)** = danh sách **4 PO** còn thiếu chứng từ (E2E-001, E2E-002, WQ-PAY-004, WQ-PAYSOON-005). Lỗi thật: nút "➡️ Đi tới Hóa đơn & Chứng từ" trong popup Cập nhật tiến độ **không mang theo PO** → rơi vào danh sách chung.

## Đã sửa (streamlit_app.py)
- `require_login`: tạo `_login_box = st.empty()` ở đầu hàm (mọi lượt chạy), form nằm trong `_login_box.container()`, đăng nhập xong `_login_box.empty()` → lượt sau ghi ô rỗng đúng vị trí, form biến mất ngay.
- `render_progress_update`: nút "Đi tới …" đặt `_workflow_focus = {po, customer, kind}` → trang đích mở sẵn đúng PO (Thanh toán: tự chọn dòng PO qua `workflow_focus_selection("payment")`; Tracking: `"tracking"/"follow"`), thanh việc 🎯 hiện 3 bước.
- Trang Hóa đơn & Chứng từ › Theo PO: giữ lọc PO bằng `_doc_po_focus` (vì tab Thanh toán đã pop `_workflow_focus`), nhận cả `kind == "payment"`; tự bỏ lọc khi đóng thanh việc / rời trang hoặc bấm "← Xem toàn bộ".
- Test: `tests-audit/test_h_login_focus.py` (LH01–04); thêm 2 hàm vào danh sách sửa có chủ đích trong `tests-erp/test_sti_reference_visual_100.py`.

## Kiểm chéo liên động
| Sửa | Nơi dùng | Kết quả |
|---|---|---|
| `_workflow_focus` từ popup | render_focus_bar, workflow_focus_selection (payment/tracking/follow), trang Hóa đơn (_focus_fin), Tracking (_tk_default) | Playwright staging thật: chọn đúng TEST-WQ-PAY-004, Theo PO chỉ còn PO này |
| `_progress_target` | erp_control_center.py pop | không đổi |
| `require_login` | gọi 1 chỗ (CURRENT_USER) | resume ?s=token vẫn vào thẳng, không còn form |
- tests-erp + tests-audit: PASS hết (3970). tests-shared (test_dot1/crm_v4/scenarios): xem PR.

## Lưu ý
- Thread "Tăng tốc x2" đang sửa cùng streamlit_app.py trên staging → rebase trước merge.
- Đã tạo 1 token phiên `crm_sessions` cho user alex trên staging để test (hết hạn sau 10 giờ).
- Backup: /mnt/project-files/backup/staging_5cc9e3d_truoc-sua-login-mo-chung-tu-po/
