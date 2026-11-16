# HANDOFF 16/11 – Dashboard bấm lại lỗi "content: T is not in list"

**Mục tiêu:** lỗi sẵn do thread Tăng tốc (#297) phát hiện: AppTest tab Dashboard lỗi ở lần chạy lại.

**Nguyên nhân:** không phải lỗi app. Ô Kỳ `st.segmented_control(key="pt_kind")` (chọn 1) có giá trị str "Tháng này". AppTest Streamlit 1.52
(`element_tree.ButtonGroup.value/indices`) coi mọi ButtonGroup là chọn nhiều → lặp từng ký tự ("T") → ValueError. Trình duyệt thật không lỗi
(Playwright: mở Dashboard, đổi Kỳ 4 lần, F5 – 0 lỗi, URL giữ `pt_kind`).

**Đã làm:** `tests-audit/_ramdb.py` → `_fix_apptest_single_select()` (vá AppTest: giá trị đơn → [v], None → []), chạy khi import _ramdb
(mọi AppTest/bench dùng DB giả). Test mới `tests-audit/e2e_dashboard_ky/apptest_dashboard_bam_lai.py` (trước vá FAIL, sau vá PASS).
Không sửa streamlit_app.py → không đổi tốc độ/số lần gọi DB.

**Rà tương tự:** segmented_control/pills chọn 1 khác: `po_flow_bar` st.pills (9877), NCC Nội địa/Nhập khẩu (9926) – cùng được vá.
Các st.multiselect (15 chỗ) đều nhận list, không dùng default ngoài options → không cùng lỗi.

**Test:** apptest mới PASS; page_load_bench 14 tab × 3 lần chạy 0 EXC; apptest_restore_quyen PASS.
**Lưu ý:** AppTest mới không import _ramdb mà có segmented_control/pills chọn 1 → import `_ramdb` (hoặc gọi `_fix_apptest_single_select`).
