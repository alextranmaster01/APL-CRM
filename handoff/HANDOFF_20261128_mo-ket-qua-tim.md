# HANDOFF 28/11/2026 – Nút "Mở ..." trong popup 🔍 Kết quả tìm kiếm

**Mục tiêu (anh Alex 27/11):** 🔍 KLJ-MC245-00 → kết quả Báo giá NEXGA VTN00001461 → bấm "Mở Báo giá" không hiện gì. Cần mở đúng báo giá, sửa/update được như mở từ Lịch sử báo giá; sửa liên động các nút "Mở ..." khác.

**Nguyên nhân:** dòng báo giá nhập từ Kho/Sheet (`history_id` `IMP-…`) bị ẩn có chủ đích ở danh sách Lịch sử báo giá; nút cũ chỉ lọc danh sách theo số BG → "Không tìm thấy báo giá phù hợp". Dòng IMP không có `config_data.full_data` → kể cả mở được cũng chỉ là bảng chỉ đọc.

**Đã sửa:**
- `streamlit_app.py` `_gs_open_record`: Báo giá → đặt thẳng `qh_sel` (khoá "ngày | khách | Quote: số") qua hàm mới `gs_quote_display(row, logs)` (đúng history_id, else cùng số BG + khách, mới nhất). Quản lý PO → `po_open(po)` mở thẳng hồ sơ PO.
- `streamlit_tab_quote.py`: `quote_log_full_data(rows)` dựng bảng item từ các dòng log khi không có full_data → có ✏️ Sửa nhanh, ↻ Nạp lại, 📋 Nhân bản, chọn item trúng PO như BG thường.
- Danh sách Lịch sử BG vẫn ẩn dòng IMP (giữ quyết định cũ); chỉ mở trực tiếp từ 🔍.
- Kho hàng, Tracking: đã kiểm, mở đúng tab và thấy đúng dòng (không cần sửa).

**Test:** `tests-audit/e2e_mo_ket_qua_tim_20261128/apptest_mo_ket_qua.py` (app thật + DB RAM, dữ liệu thật VTN00001461; cần ~/.streamlit/secrets.toml giả). Trước sửa: FAIL 3 bước; sau sửa: ĐẠT HẾT 12 bước. `tests/test_global_search_wiring.py` thêm 2 test. `pytest tests tests-erp`: 3638 passed.

**Lưu ý:** dòng IMP sửa xong bấm LƯU → thành bản báo giá thường (-R) có full_data; dòng IMP gốc giữ nguyên.

## Lần 2 (28/11, sau #463/#464): anh Alex bấm Mở Báo giá trên main vẫn không có gì
- **Gốc thật:** `st.dialog` là fragment → nút `on_click=_gs_open_record` chỉ vẽ lại popup, KHÔNG chạy lại cả app → `_pending_nav` không áp, popup đứng yên. AppTest không bắt được (AppTest luôn chạy lại cả script).
- **Sửa:** `gsearch_record_dialog`: `if st.button(...): _gs_open_record(hit); st.rerun()` (rerun cả app, đóng popup).
- **Test trình duyệt thật:** `serve.py` (DB RAM, `?gsrec=1` mở sẵn popup từ Kho hàng) + `robot.js`. Trước sửa FAIL (popup còn mở), sau sửa PASS (sang Báo giá, thấy VTN00001461 + Sửa nhanh). Ảnh /mnt/project-files/audit/mo_ket_qua_tim_20261128/.
- **Bài học:** nút điều hướng trong `st.dialog`/fragment phải `st.rerun()` cả app; nghiệm thu bằng trình duyệt thật, không chỉ AppTest.

## Lần 4 (28/11 chiều): popup 🔎 "ô siêu rộng" khi mở báo giá NHÁP
- **Gốc:** popup in thô `projection(row)` thành bảng Thông tin/Giá trị; nháp (`crm_quote_drafts`) có cột `data` chứa cả bảng item → 1 ô khổng lồ, chỉ thấy `draft_key`, không có nút mở đúng nháp.
- **Sửa:** `erp_search_card.card(table, row, raw)` (thuần) → nhãn tiếng Việt (Số BG, Khách, Ngày, Số item, Người soạn, Cập nhật…), cắt 140 ký tự, ≤5 dòng item, ẩn id/draft_key/history_id/config_data. `gsearch_record_dialog` vẽ thẻ gọn; `gs_raw_record` lấy bản ghi gốc của nháp. Nháp: nút "Mở nháp báo giá" → `_q_open_draft` → streamlit_tab_quote mở bằng `_open_draft` (chỉ nháp của chính mình; nháp người khác ghi chú, không có nút).
- **Test:** apptest_mo_ket_qua.py thêm nháp + mọi loại kết quả (ĐẠT HẾT); tests/test_search_card.py; robot_nhap.js (popup cao 405px, mở đúng nháp) PASS. Ảnh /mnt/project-files/audit/mo_ket_qua_tim_20261128/nhap_*.png.
