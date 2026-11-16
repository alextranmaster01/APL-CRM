# HANDOFF 16/11 – Sửa tab PO v2 (PO "mất")

## Yêu cầu anh Alex
"Các PO khác đã lưu đâu hết rồi… khôi phục lại", "PO của 4P HP đâu rồi?"

## Nguyên nhân
1. 10/11 14:42 VN tài khoản alex bấm ⚠️ Reset tab PO → bản chụp crm_data_backups b19ddfb9 (scope `po`, 6 PO/31 dòng). #298 `deleted_po_rows` chỉ đọc scope customer_po/supplier_po → không hiện ở Đã xoá.
2. 15/11 (đợt 3 sắp xếp workflow) PO khách mặc định ẨN PO đã đặt đủ NCC → 4P HP HP-APOLLO-2611-38/-59 (có đủ PO NCC) không hiện.
3. #297 `_list_backups` bỏ `identity` → cột Số PO ở Đã xoá thành "-".

## Đã làm
- Dữ liệu main: khôi phục 5 PO (CHEMTRO CHEM261028-1, USER INTERFACE UV-SMD-20261026/27, HAENGSUNG 20261030, NEXGA-AJAX VTN00001451) bằng bản chụp lọc mới (bỏ AJAX VTN00001722 đã nhập lại) + `crm_recover_data('restore')`; bản gốc đánh dấu restored_at (trigger crm_recovery_document_guard chặn nếu còn mở).
- PR #301: `render_po_register` công tắc đảo thành `po_reg_only_stage` "Chỉ PO chưa đặt đủ NCC (n)", mặc định hiện đủ. `deleted_po_rows` đọc thêm scope `po` (Loại "Reset tab PO", số PO từ `plan->deletes->db_customer_orders`, cached_query "backups:po_reset"). `_list_backups` select lại `identity:plan->identity`. `_ramdb` hiểu đường JSON nhiều cấp.
- docs/HUONG_DAN_SU_DUNG.md cập nhật câu mặc định danh sách PO khách.

## Kiểm chéo
- PO Closed vẫn ở ✅ Hoàn tất; gõ tìm/lọc như cũ. Không thêm gọi DB mỗi lần bấm.
- Khôi phục bản chụp Reset từ Đã xoá: RPC chặn nếu có PO đã tạo lại (báo lỗi, không ghi gì).

## Test
- tests-audit/test_da_xoa_reset.py (mới, đỏ trên code cũ), e2e_cong_doan ALL PASS (đổi kỳ vọng), e2e_xoa_po 15/15, pytest 4147 PASS.
