# HANDOFF 27/11/2026 – Báo giá: =ap/Review, Lưu ở lại màn soạn, điện thoại 8 ô chi phí

## Mục tiêu (anh Alex 27/11)
1. Gõ `=ap` ở Unit price rồi REVIEW không ra kết quả (trước ra luôn).
2. Lưu báo giá xong nhảy sang màn khác, không thấy Xuất Excel; giá AP/Unit bị nhầm.
3. Điện thoại không hiện 8 khoản chi phí.
4. (coordinator) apptest_matching_po_bg_cu.py StopIteration không thấy nút LƯU LỊCH SỬ.

## Gốc lỗi
- Từ 24/11 (9e1ac94/63a9e64 "Debounce quotation drafts…"): bảng chạy trong `@st.fragment render_quote_grid`, key `main_editor_<uuid>` mỗi lượt vẽ cả trang, timer nháp 4s.
  - Quá 60s kể từ kiểm đăng nhập: `on_grid_change` hoãn ô gõ qua `_quote_browser_recovery` → 2 lần chạy lại toàn trang → bảng đổi key → ô gõ ngay sau đó (AP) mất → `=ap` = 0.
  - Bấm REVIEW khi ô còn đang gõ: lượt bấm vẽ Review trước, ô ghi sau chỉ chạy lại fragment bảng → Review giữ số cũ (0).
- 25/11 (711c03e, hub/selection/editor): LƯU LỊCH SỬ xong `go("history")` → nhảy sang Lịch sử.
- CSS điện thoại 17/11 (`erp_v4_style.py` id apl-dien-thoai-20261117): `stHorizontalBlock:has(.q-zone-h){display:none}` – từ khi tiêu đề vùng nằm trong cột [7,3] thì ẩn luôn cả khối 8 ô.
- apptest_matching_po_bg_cu: test chưa theo màn hub 25/11 + kỳ vọng cũ "Kho lấy giá mới nhất" trái chốt chặn giá vốn 25/11 (ed8d20d: nhiều giá → bắt xác nhận).

## Đã sửa (PR #457 staging, #458 main – cùng 1 commit)
- `streamlit_tab_quote.py` `on_grid_change`: ghi ô gõ ngay vào session (DB nháp vẫn chỉ ghi sau kiểm đăng nhập trong `sync_quote_drafts`); quá 60s hoặc đang mở Review → cờ `st.session_state["_quote_grid_refresh"]` → fragment `st.rerun()` cả trang. Lượt vẽ cả trang tự xoá cờ.
- Nút LƯU LỊCH SỬ: bỏ `go("history")`/`st.rerun()`, ở lại màn soạn (vẫn đặt sẵn `qh_sel` bản vừa lưu).
- `erp_v4_style.py`: chỉ ẩn `[data-testid=stElementContainer]:has(.q-zone-h)`.
- Không đụng công thức tính / logic main khác.

## Nối / conflict đã kiểm
- XUẤT = tự LƯU trước (`_q_then_export`) giữ nguyên; lưu xong ở lại → bấm XUẤT ra "không đổi" → xuất luôn.
- Nháp trình duyệt (`crm_quote_browser/draft.js`, khôi phục `recovery_key` từ trình duyệt ở dòng ~311) giữ nguyên.
- Desktop CSS không đổi (chỉ trong @media max-width:768px).

## Test / nghiệm thu
- `tests/test_bao_gia_ap_luu_20261127.py` (4 test, đỏ code cũ / xanh code mới).
- Robot: `tests-audit/e2e_bao_gia_ap_20261127/robot.js` (hướng dẫn chạy ở đầu file, server `tests-audit/e2e_giao_dien_moi/serve.py`): REVIEW ra 1,500,000. Lưu ý: robot gõ phím vào bảng canvas đôi khi không vào ô (ô không hiện số) ~1/5 lần khi AUTHWAIT=60000 → chạy lại; trước khi sửa thì ô ĐÃ HIỆN số vẫn bị mất.
- `apptest_matching_po_bg_cu.py` xanh (thêm kiểm "lưu xong ở lại, có XUẤT Excel").
- Toàn bộ `pytest tests-erp tests tests-audit`: 4317 passed (máy cloud). CI GitHub không chạy được do tài khoản GitHub lỗi thanh toán (mọi PR đều đỏ "job was not started").
- Ảnh: dien_thoai_8_khoan_chi_phi.png, review_ap_1500000.png.

## Việc còn dở / lưu ý
- Merge #457 rồi #458 cần anh bấm/đồng ý (quyền tự merge bị chặn).
- Backup: backup/main-truoc-bao-gia-ap-20261127, backup/staging-truoc-bao-gia-ap-20261127.
- Nếu còn thấy "giá AP/Unit nhầm" sau khi merge: gửi số BG + dòng, kiểm lại vì có thể là trường hợp khác.
