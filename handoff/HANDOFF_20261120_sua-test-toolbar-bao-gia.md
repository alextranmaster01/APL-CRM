# HANDOFF 20/11/2026 – Sửa test thanh công cụ Báo giá

**Mục tiêu:** test `tests-audit/test_torex_export_check.py::test_open_history_preserves_toolbar_container` đỏ từ 0b44267 (bố cục 1 việc soạn/lịch sử).

**Kết luận:** hành vi ĐÚNG, test lỗi thời. Sau 0b44267 thanh công cụ soạn BG là popover `_q_more` ("⋯ Thao tác khác") tạo trong nhánh `else` của `if _q_panel` (streamlit_tab_quote.py ~dòng 160); mở Lịch sử thì nhánh `if _q_panel:` (~457) `return` trước khi dùng `_q_more` (~793), nên không crash và không cần thanh soạn.

**Đã sửa:** chỉ test – tìm `_q_more = st.popover(...)`, kiểm `_q_more` chỉ gán 1 lần (chống lỗi cũ `_qa = qa_cfg()` đè container), nút "🔢 Số tự động" gắn đúng `_q_more`. Không đụng code app, không đụng streamlit_tab_po.py.

**Backup:** backup/staging-truoc-sua-test-toolbar-20261120.
**Test:** `python3 -m pytest -q tests-audit/test_torex_export_check.py` → 14 passed.
**Lưu ý:** main chưa có 0b44267 thì chưa cần đưa test này sang main (đưa cùng lúc khi bố cục mới lên main).
