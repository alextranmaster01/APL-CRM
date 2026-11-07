# 07/11 – Làm mới / bỏ chọn báo giá → bảng trống (và lỗi cùng kiểu ở tab khác)

**Mục tiêu (anh Alex):** Làm báo giá › Lịch sử & tra cứu: bấm ↺ Làm mới hoặc bỏ chọn báo giá thì bảng phải trống, không còn BG cũ (vd NEXGA-BG-20261102) + nút ĐƠN BÁN/ĐƠN MUA.

**Nguyên nhân:** Làm mới chỉ xoá `quote_df`, không xoá `qh_sel` (BG đang chọn) → preview + nút vẫn hiện. Bỏ chọn dòng chỉ xoá `_qh_sel_seen`. Ô Số BG giữ số cũ → lưu báo giá mới sẽ thành bản -R của BG cũ.

**Đã sửa (streamlit_app.py):**
- `QUOTE_HIST_SEL_KEYS` + `clear_quote_history_selection()` (xoá qh_sel, qh_sum, preview qh_pick_/qh_pono_/qh_delete_). Dùng chung: `clear_deleted_quote_cache`, ↺ Làm mới, bỏ chọn dòng lịch sử.
- ↺ Làm mới báo giá: thêm xoá Số BG (`_pending_q_no = ""`; dòng nạp `_pending_q_no` đổi sang `is not None`).
- Bỏ chọn dòng lịch sử: nếu bảng tính đang là đúng BG đó → làm trống bảng tính + Số BG.
- Nối PR #193: `FOCUS_RESET_KEYS += QUOTE_HIST_SEL_KEYS` (mở việc mới cũng bỏ BG cũ).
- Quản lý PO ↺ Làm mới: bỏ luôn PO đang chọn ở bảng tra cứu (`_po_reg_selected`, `_po_tools_identity`, `_po_action_panel`, tăng `_po_reg_version`). KHÔNG đặt vào `reset_po_workspace` vì hàm đó còn gọi khi mở PO để sửa / lưu trữ.
- Tracking › THEO DÕI: bỏ chọn dòng bảng → đóng form PO (`_tracking_grid_changed` callback, sentinel `_tracking_pending_grid_po = ""`). Dùng callback để bảng đổi dữ liệu sau khi lưu không tự đóng form.
- Đã rà: work_list / mw_* / po_dlg_list / choose_po (đã xử lý bỏ chọn sẵn); Trả NCC giữ PO focus khi bỏ chọn (cố ý, chế độ 1 việc).

**Test (trình duyệt thật, Supabase staging, user audit_gd):** robot `/mnt/project-files/test-robot/pw/sc_q.js`, `sc_po.js` (PORT=8601). Code cũ lỗi 5/11, code mới đạt 11/11, không lỗi. pytest tests-erp + test_h_login_focus + test_i_row_pick_search: 3653 passed (cần fetch origin/main + lịch sử staging cho test bất biến).

**Lưu ý:** BACKUP_SHA trong test_sti_reference_visual_100 = commit code của PR này. Backup: /mnt/project-files/backup/staging_2040771_truoc-xoa-bang-cu-lam-moi/.
