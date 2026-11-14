# HANDOFF 14/11/2026 · Sửa tab Trung tâm công việc (Overview công ty)

**Mục tiêu (anh Alex):** tab bị ẩn → hiện lại; tab đang loạn, quá nhiều thông tin → đúng là tab OVERVIEW tình trạng công ty; tư duy 1 chạm; chuông có "Đã xem".
**Quyết định anh:** chốt "Dùng bố cục mới" (ảnh mô phỏng audit/ttcv_20261114/sau_mo_phong.png); việc ưu tiên dạng ▸ thu gọn; bỏ nút "Xử lý" chỉ chuyển tab.

## Đã làm
- streamlit_app.py: menu trái không còn giấu "Trung tâm công việc" (dòng UX B). Chuông: `_bell_seen()/_bell_mark_seen()` + nút "✓ Đã xem hết" → số về 0; lưu `crm_settings` key `bell_seen:<user>` (JSON key→text), thiếu bảng thì giữ trong phiên. Cảnh báo đổi nội dung (số PO đổi…) = cảnh báo mới → hiện lại.
- erp_v4_home.py `render_v4_home`:
  - Bỏ hàng 5 popover (Tìm nhanh/Thông báo/Việc của tôi/Nguồn/Lối tắt) – trùng ô tìm, chuông, menu.
  - Lỗi nguồn chỉ hiện khi có; Drive lỗi = 1 expander bấm là thấy cách sửa + "↻ Kiểm tra lại" (`v4_drive_warn`).
  - 4 ô số: Doanh số T, Lãi sau phí (+Biên), Phải thu, Phải trả NCC (bỏ Tiền mặt luôn "—").
  - Việc ưu tiên: mỗi mức (Quá hạn/Hôm nay/Sắp hạn/Cần hoàn thiện) 1 expander thu gọn, ≤5 việc, key `v4_kb_{gi}_{j}`, bấm → `_open_detail` (WORK_ACTIONS cũ).
  - Trạng thái đơn hàng: nhóm ▸, bấm PO → Tracking với `_workflow_focus` kind=tracking đúng PO (key `v4_track_group_{i}_{j}`).
  - Biểu đồ doanh số: nhãn T01..T12 (trước xếp sai T1,T10,T11,T2).
- erp_v4_style.py: CSS `.st-key-v4_urgent_list`.
- Test cũ khoá bố cục cũ đã sửa theo bố cục mới (tests-erp/test_v4_*, test_r1_accordion_overflow, CI AppTest bước THEME-R1).

## Kiểm chéo
- Bell/notify() dùng chung mọi trang: chỉ thêm cờ `_seen`, không đổi nội dung thông báo. render_control_center (danh sách đầy đủ "Tất cả →") giữ nguyên.
- Việc của tôi (today_queue) không đụng. one_job Tracking kind "tracking" đã có sẵn (lọc df_track_active theo PO).

## Test
- pytest tests-erp tests tests-audit: 3877 pass (bỏ test_sti_reference_visual_100: cần full git history).
- CI AppTest THEME-R1 chạy local PASS.
- E2E trình duyệt 1100px: `python tests-audit/e2e_trung_tam_cong_viec/mk_seed_ramdb.py` → serve `tests-audit/e2e_hien_thi_du/serve.py` cổng 8598 → `e2e_overview.py`: 21/21 PASS (menu, bỏ nút trùng, 4 ô, ▸ thu gọn, bấm việc mở đúng PO, Trạng thái đơn → Tracking đúng PO, Drive 1 chạm, chuông Đã xem giữ khi đổi trang). Vai trò Sales/Kế toán/Admin mở tab không lỗi. Xoá tests-audit/realdb sau khi test (pytest dùng _ramdb sẽ nạp nó).

## Lưu ý
- Thêm thông tin vào Overview: ưu tiên dạng ▸ thu gọn, bấm là tới đúng chỗ xử lý (1 chạm), không thêm nút chỉ chuyển tab.
