# HANDOFF 15/11 – Sắp xếp tab theo đúng workflow
Đề xuất anh Alex duyệt: /mnt/project-files/audit/sap_xep_workflow_20261115/DE_XUAT.md. Backup: /mnt/project-files/backup/main_a299202_truoc-sap-xep-workflow/.

## Đợt 1 (PR A+B gộp 1 PR, base main a299202)
- Tracking: bỏ tab 📜 LỊCH SỬ (còn 3 tab). "Thanh toán đã hoàn tất" + nút "Quay lại Đợi thanh toán" → `render_paid_done()` = mục xổ xuống "✅ Đã thu xong (n PO)" cuối Hóa đơn › 💸 Thanh toán & xuất HĐ (gọi trong `render_payments`, dùng lại df_pay đã đọc).
- Quản lý PO: tab con `PO_REG_MODES` = PO khách · PO NCC · ✅ Hoàn tất (n) · 🗑 Đã xoá (đổi tên từ "Lưu trữ", giá trị cũ trong session/URL tự về PO khách). ✅ Hoàn tất = PO `stage == "Closed"` (giao đủ + thu đủ, tính sẵn trong `po_register_groups`), dùng chung bảng/tick/hồ sơ PO khách + ⬇ Xuất Excel; hồ sơ thêm bảng "Hóa đơn · thu tiền" (crm_payments đã cache). PO khách mặc định ẩn PO Closed (gõ số PO hoặc lọc Closed vẫn ra).
- 🚚 Tạo biên bản giao: tách thành `render_bbgh()`, chuyển từ Hóa đơn › 📁 Chứng từ sang Tracking › ⏱ Đếm ngược (mục xổ xuống `tracking_bbgh`, chỉ đọc DB khi mở). `po_master`: việc "Tạo biên bản giao" → Tracking, focus kind `bbgh` mở sẵn mục.
- Menu: `NAV_LABELS` chỉ đổi chữ hiển thị "Giao nhận & sửa chữa" → "Sửa chữa & bảo hành" (khoá trang/quyền giữ nguyên); tiêu đề trang đổi theo.

## Kiểm chéo
- Không thêm lần đọc DB khi bấm (bảng đều qua fetch_all_rows/read_table_cached; biên bản chỉ chạy khi mở mục).
- Giữ tick mới mở (#257), pick_view, giữ tab khi F5 (#271: e2e_giu_tab đổi Lịch sử → Kiện hàng, 9/9 PASS).
- Test cập nhật tên: apptest_restore_quyen, e2e_xoa_po (🗑 Đã xoá), e2e_thanh_hanh_dong.js / quet_chu_bi_cat / e2e_vi_tri_o_tim / e2e_xo_xuong (Sửa chữa & bảo hành). test_sti_reference_visual_100: thêm render_paid_done, render_bbgh, po_master, po_dossier.

## Test
- pytest tests tests-erp tests-audit/test_*.py: 4006 PASS (2 lỗi giống hệt main: ancestor cần full history; test_customs_quick chỉ lỗi khi chạy chung cả bộ, chạy riêng PASS).
- e2e: tests-audit/e2e_sap_xep_workflow/ (serve.py cổng 8597 có PO AN-2 Closed): e2e_lich_su.py 11/11, e2e_bien_ban.py 5/5; robot bố cục e2e_thanh_hanh_dong.js 56 PASS (sửa lỗi script `document` dòng 61). Ảnh: audit/sap_xep_workflow_20261115/.

## Lỗi phát hiện, CHƯA sửa (cần anh duyệt vì đụng hàm tài chính có khoá hash)
- `report_data`: `got = [a for d,_c,_po,a in _cm_colls(...) if a <= d <= b]` – biến "a" che ngày đầu kỳ → Dashboard › Báo cáo quản trị văng TypeError khi có ≥1 khoản đã thu. Sửa = đổi tên biến thành amt + cập nhật hash report_data trong tests-erp/test_financial_immutability.py.

## Còn làm (đợt 2)
- PR C: thanh tiến độ 8 bước chung (màu, %, bấm bước mở đúng màn), Bỏ qua/Làm bù, Đóng PO chưa đủ.
- PR D: loại hàng Nội địa/Nhập khẩu.
