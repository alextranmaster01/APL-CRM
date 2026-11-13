# HANDOFF 13/11/2026 – Đổi số PO khách khi nhập sai (đích MAIN)

## Mục tiêu
Nhập sai số PO khách → đổi được số PO; mọi bảng liên kết (PO NCC, Tracking, Follow, thanh toán KH/NCC, chứng từ/file, chi phí, lịch sử báo giá, ECUS) đổi theo trong 1 giao dịch. Không đổi tiền/số lượng/số PO NCC.

## Gốc lỗi "đổi xong báo lỗi"
Nút đổi PO ở tab Kho (popover) và PO hub gọi `crm_rename_unlinked_stock_po` (RPC chỉ dành cho PO kho chưa liên kết) cả khi PO đó là PO khách đã liên kết → `P0001: Không có dòng kho khớp chính xác khách và PO`. Đã tái hiện trên staging (TEST-R-PO114). Main còn tệ hơn: cả nút ở Quản lý PO cũng gọi RPC kho.

## Đã làm
- `streamlit_app.py`: 1 đường duy nhất `rename_customer_po(..., stock_only=None)` → `is_customer_po()` đọc thẳng DB (không cache): có trong `db_customer_orders` → RPC `crm_rename_linked_customer_po` (V7), không có → RPC kho. PO hub bỏ gọi RPC trực tiếp. `rename_err()` cho câu lỗi gọn. Nhãn nút: "✏️ Đổi số PO".
- PR #217 (base main): merge main 586b0b4 (giữ #214/#218/#220), + các sửa trên + `sql/MAIN_20261113_DOI_SO_PO_V7_CHAY_TREN_MAIN.sql`.
- PR staging (branch fix/po-rename-one-route-staging-20261113): cùng sửa + SQL V7/test như #217.
- PR #216 đóng (trùng, 2 code path). Router `erp_po_rename_router.py` (#215, chỉ staging) không được app gọi; không đưa lên main.

## Test (staging, như người dùng thật, user test_rename / Giám đốc)
- Offline: main 4.110 PASS, staging 4.119 PASS (11 skip, 0 fail).
- Quản lý PO → Công cụ hồ sơ PO → Đổi số PO: TEST-R-PO102 → TEST-R-PO102-SUA: xem trước 36 tham chiếu, Lưu không lỗi; 8 bảng/36 dòng chỉ đổi cột PO (+follow_key), mọi cột khác giữ nguyên; registry + crm_po_change_log có; tìm PO mới ra đúng trạng thái "Đã xác nhận 4/4 PO NCC, Đã nhận đủ"; PO cũ hết.
- Tab Kho → Đổi số PO: TEST-R-PO114 → TEST-R-PO114-SUA (có dòng kho test id 4841): lưu không lỗi (trước sửa là P0001), 9 bảng đổi đúng.
- Mở 12 tab sau khi đổi: không exception (lỗi Google Drive ở Hóa đơn là do máy test không có OAuth).
- Chặn đúng, báo câu rõ: PO đã giao (TEST-R-PO103), số mới trùng PO có sẵn (PO130→PO110).

## DB main (đọc, không ghi)
Đủ 32 bảng V7 cần, không có cột PO chưa phân loại, pgcrypto ở schema extensions, chưa có 2 hàm V7. Ca thật 4P HP / PO 2611-59 Apollo: 2 dòng PO, Follow chưa giao, Tracking KH → V7 đổi được.

## Việc anh làm để lên main
1. Chạy `sql/MAIN_20261113_DOI_SO_PO_V7_CHAY_TREN_MAIN.sql` trên DB main (chỉ tạo hàm, không sửa dữ liệu; có bảng backup catalog + lệnh gỡ).
2. Merge PR #217 vào main.

## Chờ anh quyết
PO đã giao/giao một phần: hiện CHẶN (giữ khóa bảo vệ). Phương án mở cần anh chọn.

## Lưu ý
- Số PO cũ thành alias, không dùng lại được (chặn đổi ngược về số cũ).
- Dữ liệu test staging: TEST-R-PO102-SUA, TEST-R-PO114-SUA, dòng kho id 4841, user test_rename, bảng bk_20261113_po_rename_v7_catalog (staging).
