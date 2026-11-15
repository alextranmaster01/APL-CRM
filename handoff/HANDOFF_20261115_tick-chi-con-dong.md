# HANDOFF 15/11 – Chọn 1 dòng → bảng chỉ còn dòng đó (mọi tab)
## Yêu cầu anh Alex
Tick 1 dòng (vd khách AJAX) → các dòng khác trong bảng ẩn hết, chỉ còn dòng đó + bảng/mục liên quan; bỏ tick hoặc Esc → hiện lại cả bảng để chọn dòng khác. Áp mọi tab, test kỹ rồi mới bàn giao.
## Đã làm (nhánh claude/tick-chi-con-dong)
- Tab Chi phí: `erp_expenses._picked` (data_editor cột Chọn, nhớ dòng theo cột đầu), `_esc_hook` (script gắn vào trang chính, Esc bấm nút "✖ Bỏ chọn (Esc)" trong cùng), tắt bảng = bỏ chọn, tick khách thì ẩn mục Chi phí chung.
- Hàm chung `pick_view(df, ids, cur, clear_fn, key)` trong streamlit_app.py: trả (bảng 1 dòng, ids, one). Khi one=True người gọi đổi key bảng (+"_one") và coi bấm lại dòng đó = bỏ tick.
  Đã gắn: Quản lý PO (`_po_unpick`), Trả NCC (`_suppay_pick`), Tracking ACTIVE (`_trk_unpick` dùng cơ chế _tracking_pending_grid_po="" sẵn có), Báo giá lịch sử (`_qh_unpick`).
- Không áp: Việc của tôi / work_list / po_dlg_list (bấm dòng là chuyển sang hồ sơ PO, bảng không ở lại); Hàng trả (multi-row).
## Test
- pytest tests tests-erp tests-audit: 3994 PASS (pick_view đã thêm vào danh sách duyệt test_sti_reference_visual_100).
- e2e_chi_phi.py ALL PASS (thêm: tick → còn 1 dòng, bỏ tick → đủ 3 khách, Esc). e2e_tick_moi_mo 7/7, e2e_tra_ncc, e2e_quan_ly_po PASS.
- e2e mới tests-audit/e2e_tu_an_sau_xong_viec/e2e_chi_con_dong.py: Quản lý PO 4/4 (cổng 8599); Tracking + Báo giá lịch sử 8/8 (PORT=8597, server Chi phí chạy TRACK=1 để có PO tracking + lịch sử báo giá mẫu).
## Lưu ý
- Giới hạn Streamlit: dòng còn lại không hiện dấu tick (bảng mới); bấm lại dòng đó = bỏ chọn.
