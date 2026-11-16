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

## Đợt 2 – rà mọi tab (anh Alex: "giải quyết triệt để cho all tab")
- Quy tắc: danh sách dữ liệu đã lưu MẶC ĐỊNH HIỆN ĐỦ; lọc bớt chỉ khi người dùng bật (công tắc ghi số dòng sẽ còn).
- Rà mọi `st.toggle`/lọc mặc định: sửa Hóa đơn › Theo PO "Chỉ PO còn thiếu (n)" mặc định TẮT (trước bật khi có PO thiếu → ẩn PO đủ chứng từ). e2e_xo_xuong PASS hết.
- Giữ nguyên (có chủ đích, không phải mất dữ liệu): Sales mặc định "Khách của tôi" (GĐ/Admin xem hết – mine_default), dự án đã đóng / issue đã xong (bật để xem), Tracking ACTIVE (PO giao đủ ở ✅ Hoàn tất), ô tìm chung trả tối đa 30 PO khớp.
- Không chụp được dữ liệu thật để chạy app (proxy chặn REST Supabase từ container và máy anh); đối chiếu bằng SQL chỉ đọc: main 11 PO khách, 4P HP 2 PO đều có PO NCC → trước bị ẩn, nay hiện.

## Đợt 3 – trạng thái PO (ban đầu cột "Đang ở tab", 16/11 19:10 anh đổi sang Ô MÀU + thang màu: `PO_STAGE_SCALE`, `po_where` trả "🟨 Hàng về", `po_stage_legend()` trên bảng; 19:15 anh chốt: TÔ MÀU CẢ DÒNG PO (Styler nền màu 30%), bỏ cột chữ, cột ẩn `_stage`) (anh Alex: PO chuyển công đoạn phải ghi rõ đã sang tab nào)
- `po_where(g, closed)` (streamlit_app.py, cạnh po_timeline): chỉ dùng trường sẵn của nhóm PO (placing/receiving/delivery/stage) → "Quản lý PO · đặt NCC" / "→ Tracking · chờ hàng về" / "→ Tracking · giao khách" / "→ Hóa đơn & Chứng từ · thu tiền" / "✅ Hoàn tất". Cột thứ 2 bảng PO khách (cả ✅ Hoàn tất). Không thêm gọi DB.
- Test: tests-audit/test_po_where.py, e2e_cong_doan ALL PASS (ảnh audit/po_dang_o_tab_20261116/).

## Đợt 4 – màu dòng mọi bảng PO (anh duyệt phạm vi 16/11 19:28: Quản lý PO, Tracking, Hóa đơn, Việc của tôi + PO NCC; Kho/Master data/Chi phí để trơn)
- `po_stage_colors()` {po_key(PO khách + PO NCC con): màu} từ cached_po_groups; `po_stage_style(df, cols, legend)` trả Styler nền đậm chữ trắng + thang màu (legend=True mỗi bảng; chuỗi = 1 lần/nhóm, work_list dùng "work").
- Gắn: work_list + bảng việc Việc của tôi (cột PO), Trả NCC (PO khách/PO NCC), Tracking ACTIVE (po_no), Hóa đơn › Theo PO (`erp_expenses._picked(style=)`), Quản lý PO › PO NCC (`_stage` riêng: chưa xác nhận = Đặt NCC, chưa nhận đủ = Hàng về, nhận đủ = theo PO khách gốc).
- e2e có sẵn lỗi cũ (cả trên main, không do đợt này): e2e_tu_an_sau_xong_viec/e2e_tick_moi_mo.py + e2e_quan_ly_po.py timeout locator (bố cục đã đổi), e2e_chi_con_dong "FAIL 0 []". Đã báo coordinator.
