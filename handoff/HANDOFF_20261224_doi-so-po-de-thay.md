# HANDOFF 24/12/2026 – Chỗ sửa số PO dễ thấy

## Mục tiêu
Anh Alex không tìm được chỗ sửa/update số PO.

## Gốc
- Quản lý PO: nút 🔢 Đổi số PO nằm trong ⋯ Thao tác khác (khó thấy).
- Kho hàng › Hồ sơ PO thống nhất: nút ✏️ Đổi số PO `disabled=not stock` → mờ với PO khách chưa có dòng kho.

## Đã làm (streamlit_app.py)
- `render_unified_po_hub`: bật nút khi là PO khách đã lưu (`order_name`), truyền tên khách gốc cho `rename_customer_po`.
- `render_po_workflow_actions`: 🔢 Đổi số PO (key `po_rename_actions` giữ nguyên) ra thanh chính, ngay sau ↻ Repeat order.
- Sửa 2 câu hướng dẫn trỏ đường mới. Không đổi SQL/RPC.
- PR #648 staging ĐÃ MERGE; #649 main chờ anh duyệt (auto mode chặn tự merge). Backup: backup/main-truoc-doi-so-po-de-thay-20261224, backup/staging-truoc-doi-so-po-de-thay-20261224.

## Test
apptest_doi_so_ncc.py + apptest_repeat_order.py PASS; AppTest Kho: Giám đốc PO-DS (không dòng kho) nút bật, gọi đúng RPC V8; Sales vẫn mờ.

## Kiểm conflict/nối
Dùng chung 1 đường `rename_customer_po` (V7/V8) + `render_supplier_po_rename` (PO NCC). Không thêm chức năng riêng.
