# APL CRM – luật bắt buộc khi sửa code (đọc trước mọi thay đổi)

## 1. Inverse Guard – DANH SÁCH vs CHẾ ĐỘ LÀM VIỆC (anh Alex 20/11/2026, áp MỌI tab)
Mỗi tab có danh sách + chi tiết phải có **1 cờ duy nhất** `is_<tab>_workspace_active()`.
- Cờ = True khi đang làm việc chi tiết: xem/sửa bản cũ · tạo mới tay · upload/nhập nháp từ file · mở từ việc khác.
- **Cờ True → CẤM render** bảng danh sách và thanh lọc/tab con phía trên. Chỉ hiện header có nút
  **`← Quay lại danh sách …`**; bấm = reset MỌI trạng thái chọn/tạo/upload về False (huỷ bản nháp).
- **Danh sách CHỈ được render khi cờ = False** (1 chỗ gọi duy nhất, sau `if not active: … return`).
- KHÔNG viết điều kiện "khi nào thì ẩn danh sách" rải rác. Trạng thái làm việc mới → thêm vào ĐÚNG hàm cờ.
- Giữ giá trị bộ lọc khi ẩn: `keep_widget_values(register_keys)` (Streamlit xoá state widget không render).
- Mẫu chuẩn: tab Quản lý PO – `is_po_workspace_active`, `po_workspace_reset`, `po_resolve_focus_select`,
  `render_po_workspace_detail` (streamlit_app.py) + `streamlit_tab_po.py`.
- Nghiệm thu bắt buộc bằng Playwright (giao diện tối thật), chụp đủ: danh sách · vừa upload/tạo mới · xem/sửa 1 bản cũ.
  Mẫu: `tests-audit/e2e_an_ds_po_khi_nhap/` (serve.py + e2e_3_man.py + apptest_an_ds_po.py).

## 2. Quy trình
- Không test trên main: nhánh mới + backup → staging → ổn mới đưa sang main (main/staging đồng bộ code + SQL).
- Bố cục nút: `docs/QUY_TAC_BO_CUC.md`. Thêm hàm top-level trong streamlit_app.py → thêm tên vào
  `tests-erp/test_sti_reference_visual_100.py`.
- Xong việc ghi `handoff/HANDOFF_<YYYYMMDD>_<ten>.md`.
