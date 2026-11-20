# HANDOFF 20/11/2026 – Lỗi rerun_local ở test xuất Báo giá

**Mục tiêu:** `tests-audit/test_torex_export_check.py::test_export_unchanged_does_not_duplicate` đỏ (NameError rerun_local) từ d265985 "Scope CRM item editing and saves to active page fragments" → CI validate-streamlit mọi PR staging đỏ.

**Kết luận:** app thật KHÔNG lỗi: `streamlit_tab_quote.py` import `rerun_local` ngay đầu `_render()` (dòng 14) và mọi chỗ dùng (610, 1817…) đều trong `_render`. Test chỉ chạy rời node lưu/xuất (AST) trong namespace giả nên thiếu tên.

**Đã sửa:** fixture `flow` thêm `ns['rerun_local'] = lambda st: st.rerun()` (giống nhánh dự phòng của hàm thật). Không đụng code app, không đụng streamlit_tab_po.py.

**Main:** origin/main 947a09c chưa có d265985/rerun_local, test này 14/14 xanh trên main → không cần đưa sang main. Khi d265985 lên main thì đưa kèm sửa test này.
**Backup:** backup/staging-truoc-fix-rerun-local-20261120.
**Test:** `python3 -m pytest -q tests-audit/test_torex_export_check.py` → 14 passed.
