# HANDOFF 20/11/2026 · Quản lý PO: Inverse Guard (ẩn danh sách khi nhập/xem/sửa PO)

## Mục tiêu (anh Alex)
Đang xem/sửa PO cũ, tạo tay, upload/nhập nháp PO → danh sách PO cũ + bộ lọc phải mất hẳn. 1 cờ duy nhất, luật ghi vào CLAUDE.md.

## Đã làm (PR #358 staging, #359 main)
- `streamlit_app.py`: `is_po_workspace_active()` (cờ duy nhất: `_po_editor_open` · `_po_reg_selected` · `_po_from_quote` · `po_main_df` có dòng),
  `po_workspace_reset()` (← Quay lại: huỷ nháp/file/chọn PO), `po_resolve_focus_select()` (mở PO từ việc khác), `render_po_workspace_detail()` (hồ sơ 1 PO, không bảng).
  `render_po_register` giờ chỉ là DANH SÁCH (bỏ khối chi tiết + chọn sẵn `_po_focus_select`).
- `streamlit_tab_po.py`: cờ False → tiêu đề + ＋ Nhập PO mới + `render_po_register` rồi return. Cờ True → header ← Quay lại; xem PO cũ → `render_po_workspace_detail`; còn lại → editor.
- `CLAUDE.md` (mới): luật Inverse Guard cho mọi tab + quy trình.
- Giữ nguyên upload/parsing/widget key/theme. Bộ lọc giữ giá trị khi ẩn (`keep_widget_values(register_keys)`).

## Điểm nối / conflict
- Thay luật cũ "tick 1 dòng → bảng chỉ còn dòng đó" (pick_view) ở Quản lý PO: nay tick = mở chế độ làm việc, danh sách ẩn hẳn.
- Nền là bố cục 3c9c11e (`_po_editor_open`, Gate 1) đã có trên staging + main. Upload lấy giá mua từ BG/Kho/PO NCC (#350/#351/#355) không đụng; test xác nhận Nozzle lấy giá Kho.

## Test
- `tests-audit/e2e_an_ds_po_khi_nhap/apptest_an_ds_po.py` 11/11.
- Playwright: `serve.py` (cổng 8598) + `e2e_3_man.py` → ảnh /mnt/project-files/audit/an_ds_po_20261120/ (1 danh sách · 2 vừa upload · 3 xem PO cũ · 3b sửa PO cũ).
- pytest toàn bộ PASS trừ 2 lỗi có sẵn (test_torex_export_check: NameError rerun_local ở Báo giá; test_backup_reference_is_an_ancestor: clone nông).

## Còn dở / lưu ý
- Merge #358, #359 bị chặn quyền tự merge → anh merge.
- Áp luật Inverse Guard cho các tab khác (Báo giá lịch sử, Tracking, Hóa đơn, Chi phí…) khi sửa tới: theo CLAUDE.md.
