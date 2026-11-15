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

## Lỗi phát hiện khi test
- ĐÃ SỬA (anh Alex duyệt 15/11): `report_data` biến "a" che ngày đầu kỳ → Báo cáo quản trị văng TypeError khi có tiền thu; đổi thành amt + cập nhật hash test_financial_immutability.

## Đợt 2 (PR thanh-8-buoc, base main 6126af8) – anh Alex duyệt 15/11
- `erp_po_flow.py` (logic thuần, test `tests/test_po_flow.py`): 8 bước `STEPS` = Báo giá · PO khách · Đặt NCC · Hàng về/HQ · Giao khách · Biên bản · Hóa đơn · Thu tiền/Trả NCC. `build()` từ `po_timeline` + cờ `po_master` → mức done/doing/todo/bad/skip/na + phần lẻ theo item (đặt NCC x/n, nhận qty, giao dòng). `pct`, `score` (x/n, bỏ bước không áp dụng), `missing`, `fix_list`, `apply` (skip/unskip/close/reopen/kind), `guess_kind`/`kind_of`.
- Lưu quyết định: 1 dòng `crm_settings` key `po_flow` (JSON: po[KHÁCH|SỐ PO].skip/closed, ncc_kind[NCC]) → KHÔNG cần SQL mới. Đọc `po_flow_data()` qua fetch_all_rows (cache theo phiên bản bảng); ghi `po_flow_save()` đọc thẳng DB rồi upsert + `_bump` + audit trước/sau.
- `po_flow_bar(g, key, steps, fl, actions)` (streamlit_app.py): st.pills tô màu bằng CSS theo key (xanh lá/xanh dương/xám/đỏ/tím), "Tiến độ x%" + st.progress; bấm bước → `_flow_go` đặt `_workflow_focus` + mở đúng trang (`_FLOW_GO`). Popover "⋯ Bỏ qua bước / Đóng PO": ⏭ Bỏ qua (lý do chọn sẵn/gõ tay; bước trước chưa xong hỏi Bỏ qua/Làm bù; bước tiền chỉ "Ghi chênh lệch"; ↩ Hoàn tác) · 🔒 Đóng PO (chặn khi bước tiền chưa xong; mỗi bước thiếu chọn Cần bù/Không cần + lý do; ↩ Mở lại) · 🏷 Loại hàng theo NCC.
- Thay thanh cũ `stage_bar_html` ở: hồ sơ PO (`po_dossier`), khung item Việc của tôi (`po_items_peek`, không có nút hành động); thêm vào Quản lý PO khi tick PO. `stage_bar_html` còn giữ (không nơi gọi) để test cũ không vỡ.
- ✅ Hoàn tất = Closed HOẶC đóng tay; cột "Hoàn tất" (✅ Đủ / 🟡 x/n) cạnh Số PO; PO đóng tay rời danh sách PO khách. PO NCC có cột "Loại hàng" (tự đoán: có RMB/ngoại tệ/tracking quốc tế = Nhập khẩu, còn lại Nội địa; đổi tay nhớ theo NCC).
- Việc của tôi: mục "🟡 Bước cần làm bù · n" (bấm mở hồ sơ PO).
- Đợt 3 (PR loc-cong-doan, base main f7a6ed6): (a) Quản lý PO › PO khách mặc định chỉ hiện PO còn việc ở công đoạn này = `placing_level(g["placing"]) != "done"` hoặc PO "Chỉ doanh số" (tính từ trường sẵn của nhóm PO, không dựng timeline từng PO); PO đã đặt đủ NCC ẩn, có công tắc `po_reg_all_stage` "Hiện cả n PO đã đặt đủ NCC". Bỏ lọc khi: gõ tìm, lọc tình trạng/việc, đang có `_workflow_focus`/one_job/`_po_focus_select`. (b) Bước "Hàng về / HQ": nội địa chỉ tính nhận hàng; nhập khẩu = nhận 50% + tờ khai 50% (`import_decl_pos(decl_rows())`, PO NCC nhập khẩu chưa gắn tờ khai → bước chưa xong, ghi "Nhập khẩu · tờ khai x/n"); chưa có bảng tờ khai thì không xét. `PF.active(fs)` = các công đoạn PO đang nằm (chưa dùng ở UI). `_flow_ctx` lọc sẵn báo giá trúng. e2e_cong_doan.py 6/6 (serve.py thêm PO AN-3 đã đặt đủ NCC giá RMB).
- Lưu ý: PO nhập khẩu cũ đã Closed nhưng chưa gắn tờ khai sẽ hiện 🟡 x/n ở ✅ Hoàn tất (đúng thực tế thiếu tờ khai; bỏ qua bước nếu không cần).
- Test: pytest 4011 PASS (2 lỗi sẵn như main); e2e tests-audit/e2e_sap_xep_workflow: e2e_lich_su 11, e2e_bien_ban 5, e2e_thanh_8_buoc 12, e2e_loai_hang 13 – ALL PASS. serve.py vá upsert crm_settings theo key (DB giả mặc định chỉ thêm dòng).
- Không thêm gọi DB khi bấm: crm_settings đọc qua cache bảng; ngữ cảnh timeline dựng 1 lần/lần chạy (`_RUN_CACHE["_flow_ctx"]`).
