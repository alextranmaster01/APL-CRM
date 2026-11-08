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

---
# Phần 2 (06/11 tối) – Đi tay toàn bộ "Việc của tôi" như người dùng (staging thật)

**Anh Alex phê bình:** robot "test từng nút" chỉ kiểm bấm không lỗi + có chuyển trang, KHÔNG kiểm trang đích có đúng PO / có bước tiếp → lọt lỗi. Từ nay kiểm theo kịch bản người dùng: bấm dòng → popup/hồ sơ → bấm từng nút → kiểm trang đích chọn sẵn đúng PO, có 3 bước, lưu xong kiểm DB và việc biến mất.

**Cách đi:** Playwright trên staging thật (Supabase qxmmqwrnbfibhvdimusl), đăng nhập bằng phiên `crm_sessions` của tài khoản thật audit_kt (Kế toán), audit_sales (Sales), audit_gd (Giám đốc → hàng đợi Mua hàng / Giao nhận / Tất cả). Script: scratch `walk.js` (bấm từng dòng ≤8/nhóm, từng nút điều hướng trong popup/hồ sơ, ghi focus bar / "Đã chọn" / lỗi).

## Kết quả & lỗi đã sửa
| # | Vai | Bước | Lỗi | Sửa |
|---|---|---|---|---|
| 1 | Kế toán | Dòng "Nhắc thu" (Sắp tới) | Mở hồ sơ PO → "Không tìm thấy PO" (ngõ cụt) | Mọi việc có phiếu theo dõi (tracking/payment/follow) mở form tiến độ; `po_dialog` không thấy nhóm PO thì đọc phiếu thanh toán + nút "Mở thanh toán PO này" |
| 2 | Mọi vai | Bảng việc | 2 việc chỉ thấy 1 dòng (row_height tự tăng 68, height tính 36/dòng) | `_wrap_rows`: height ≥ 76 + row_height × số dòng (≤10) – áp dụng mọi bảng có height cố định |
| 3 | Kế toán | Dòng "Thiếu file HĐ · Bổ sung" | Hồ sơ PO dẫn sang "Ghi nhận thu tiền" | Đi thẳng Hóa đơn › Theo PO lọc PO + **form nộp file tại chỗ** (`doc_link_po`); đủ → báo ✅ + vẫn hiện PO. Đã nộp thật file HĐ cho TEST-E2E-PO-001 → crm_documents id 9, việc biến mất, Theo PO 4→3 thiếu |
| 4 | Sales | "➡️ Tạo PO NCC" | Mở Quản lý PO danh sách chung | `po_dossier` đặt `po_search_kw` + `_po_focus_select` → lọc + chọn sẵn PO, thanh 🎯 3 bước (Sửa PO khách → Đặt hàng NCC). Kiểm: Sửa PO khách nạp đúng PO, có nút 🏭 Đặt hàng NCC |
| 5 | Tất cả | Danh sách | Việc trái nhau: PO "Không theo dõi NCC"/hàng đã về vẫn bị "Chốt & tạo PO NCC"; 1 PO lặp ở 2 nhóm (Hàng đã về + Sắp đến hạn; Đặt NCC + Hỏi NCC) | `queue_extra` bỏ PO đó; `my_work_items` gộp theo (PO, loại việc giao/thu/ncc) giữ việc gấp nhất |
| 6 | Giao nhận | Dòng "QC 1 dòng" | Hồ sơ PO dẫn sang thu tiền | Đi thẳng Tracking › Kiện hàng › QC (tự mở, chỉ dòng của PO), thanh 🎯 3 bước |
| 7 | Mọi trang | Mục gập `_erp_section_fold` | Đến từ việc mới nhưng mục đã bị thu gọn lần trước → không mở | Mở lại 1 lần cho mỗi việc mới |
| 8 | CI staging | test_sti ancestor | #176 đặt BACKUP_SHA = commit nhánh (không thuộc staging) → đỏ | Đổi sang c340550 (squash #176, nội dung giống hệt). Đã báo coordinator |

Đã đạt (không lỗi): Thu tiền → Thanh toán chọn sẵn PO; Giao hàng/Đặt NCC/Chuẩn bị giao → Tracking chọn sẵn PO; Hồ sơ PO thống nhất → Kho chọn sẵn PO.

Ảnh: /mnt/project-files/screenshots/di-tay-viec-cua-toi-20261106/

## Chưa làm / lưu ý
- Chưa bấm Lưu QC / Đặt hàng NCC thật (ghi DB lớn trên dữ liệu test) – chỉ kiểm tới bước nút sẵn sàng đúng PO.
- Dữ liệu seed TEST-WQ có chỗ không nhất quán (PO NCC chưa đặt nhưng có cảnh báo NCC trễ) – app nay gộp 1 dòng.
- Vai Admin không có Việc của tôi theo hàng đợi → chưa đi.
- Load "Việc của tôi" lần đầu 5–8 giây (thread Tăng tốc lo).

---
# Phần 3 (06/11 khuya) – Bấm việc dẫn SAI ĐÍCH (video QUA_HAN_DAT_HANG_NCC)

**Lỗi:** dòng "PO NCC chưa đặt hàng" (TEST-WQ-NCC-003) mở popup Cập nhật tiến độ, chỉ có "Hẹn lại" / "Đi tới Tracking". Anh Alex: phải dẫn tới CHỖ ĐẶT HÀNG NCC; nút "đã đặt" mà không có thao tác đặt = làm giả.

**Nguyên nhân gốc:** `render_my_work` chọn đích theo việc dòng có phiếu Tracking (`_t`) hay không, chứ không theo LOẠI VIỆC. Mọi việc có phiếu Tracking (Đặt NCC, Hỏi NCC, Giao, Thu…) đều rơi vào cùng form tiến độ.

**Giải pháp chung:** bảng gốc `WORK_ACTIONS` + `open_work_item(r)` (streamlit_app.py, trên render_my_work). Mỗi loại việc có đúng 1 thao tác:
| Loại việc | Đích |
|---|---|
| Đặt NCC | Quản lý PO › PO NCC chọn sẵn → khung 🏭: ① item/SL/giá ② file PO NCC gửi NCC ③ tick "đã gửi & NCC xác nhận" → mới bấm Xác nhận. PO NCC chưa có item (seed TEST-WQ) → báo rõ + nút sang PO khách → 🏭 Đặt hàng NCC |
| Hỏi NCC / Giao hàng / Chuẩn bị giao / Xuất HĐ / Thu tiền / Nhắc thu | form tiến độ tại chỗ + Đi tới trang chốt chọn sẵn PO |
| Trả NCC | Hóa đơn › 🏦 Trả NCC chọn sẵn đợt của PO |
| Gọi hỏi lại | Báo giá › Lịch sử lọc đúng số BG |
| QC | Tracking › Kiện hàng › QC lọc PO |
| Bổ sung | Hóa đơn › Theo PO + form nộp file |
| Tạo PO NCC / loại lạ / thiếu quyền trang | Hồ sơ PO (không đoán) |
- Popup tiến độ của PO NCC chưa đặt: bỏ nút xác nhận tắt, thay bằng "➡️ Mở màn đặt hàng NCC của PO này" (gọi open_work_item).
- Chuông / Trung tâm công việc: đã route theo `ALERT_TYPES` (erp_workflow.py) + `__target_kind` (cảnh báo trả NCC mang kind supplier_payment) → không sai đích; LH17 khoá lại.
- Test: tests-audit/test_h_login_focus.py LH12–LH17 (`_route()` chạy thật open_work_item với session giả; LH15: mọi loại việc phải có trong bảng).
- Kiểm thật staging (Playwright, audit_gd): NCC-003 → Quản lý PO › PO NCC + 🎯 3 bước + hướng dẫn; nút sang PO khách OK; TEST-E2E-NCC-001 khung ①②③ hiện đủ.
- KHÔNG bấm xác nhận đặt hàng thật (confirm_supplier_order gửi Telegram).
- Các tab còn lại rà theo cùng nguyên tắc: thread Cách mạng giao diện (đã gửi tên bảng/hàm).
- Backup: /mnt/project-files/backup/staging_d695dfd_truoc-sua-dan-sai-dich-dat-ncc/
