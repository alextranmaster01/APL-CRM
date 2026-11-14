# HANDOFF 14/11 – Tìm nguyên nhân app chậm
**Mục tiêu:** anh Alex thấy mở app / bấm chậm hơn trước.

**Đo** (AppTest + Supabase giả RAM + bản chụp staging 10/11, trễ giả 60 ms/truy vấn; script tạm, không commit):
- Mở trang (cache lạnh/ấm): main 16bd187 ≈ trước #245 (1c3732c) ≈ 12/11 (1082239); chênh +1–8 truy vấn (chuông "Đã xem" +1/phiên, Master data +8). Không phải nguyên nhân chính.
- **Mỗi lần bấm (rerun)**: main đọc thẳng `crm_data_backups` 1 lần/trang (Master data 6 lần) vì ô "↩ Khôi phục từ backup" nằm trong popover Reset tab ở menu trái (#248) + expander Lưu trữ – Streamlit chạy thân popover/expander MỖI lần bấm.

**Sửa (PR này):** `crm_recovery_ui.list_backups_raw` + tham số `list_backups` cho `render_box`/`render_restore`; `streamlit_app._list_backups` dùng `cached_query(..., ("crm_data_backups",))` – `recovery_invalidate` đã tăng phiên bản bảng sau xoá/khôi phục nên danh sách luôn đúng.
- Kết quả: truy vấn mỗi lần bấm Master data 8→2, các tab khác 2→1 (Dự án, Hóa đơn 3→2). Với độ trễ thật Streamlit Cloud↔Supabase (~150–250 ms) tiết kiệm ~0,2 s/bấm, Master data ~1 s/bấm.

**Test:** test_recovery_ui.py + tests-erp/test_sti_reference_visual_100.py PASS (106); e2e trình duyệt tests-audit/e2e_xoa_po_tick/e2e_xoa_po.py 10/10 (xoá PO → bản chụp hiện ngay ở Khôi phục → khôi phục về).
Lưu ý: e2e_xoa_po.py báo sai 'AN-1_het_trong_ds' nếu có tests-audit/realdb (dữ liệu thật trùng chữ AN-1) – chạy không có realdb.

**Kiểm chéo:** render_box (reset_box mọi tab), render_restore (Quản lý PO › Lưu trữ), quick_delete không đổi; Chi phí không đụng.

**Còn lại (chưa làm, tiết kiệm token):** mỗi lần bấm vẫn còn 1 RPC `crm_recovery_generation` (kiểm an toàn, giữ); Dashboard đọc `crm_company_expense_snapshot` 2 lần/lần mở (erp_expenses – thuộc thread Chi phí); mở phiên mới ~11–15 truy vấn tuần tự. Nhiều lần merge/ngày làm Streamlit Cloud khởi động lại → lần mở đầu sau mỗi deploy chậm (~5 s), cache trống.

## Đợt 2 (anh Alex: "giải quyết triệt để all tab") – PR sau #253
Đo: mỗi lần bấm/chọn item ở MỌI tab vẫn gọi DB tuần tự 1–3 lần: RPC `crm_recovery_generation` (kiểm phiên dữ liệu, từ #211) mỗi lần chạy; Việc của tôi bấm 1 dòng = 3 lần chạy = 3 RPC; Hóa đơn thêm `crm_recovery_locked_documents`; Master data/Kho thêm `crm_settings.stock_negative`.
Sửa (streamlit_app.py):
- `recovery_generation_now()`: phiên bản dữ liệu dùng chung trong tiến trình ≤ `RECOVERY_GEN_TTL`=30 s; `recovery_invalidate()` xoá ngay sau xoá/khôi phục. An toàn ghi giữ nguyên: trigger DB `crm_recovery_write_guard` (sql/recoverable_delete.sql) từ chối ghi khi header phiên bản cũ. Phiên khác bị xoá/khôi phục ngoài tiến trình: tự làm mới sau ≤ 30 s.
- Thùng rác Hóa đơn: danh sách chứng từ khoá nhớ theo phiên bản dữ liệu (`_app_memo("recovery_locked_docs")`); thao tác khôi phục/xoá hẳn vẫn kiểm thật qua `protect_recovery_documents()`.
- `stock_setting_mode()` dùng `cached_query("setting:stock_negative", ("crm_settings",))`.
Kết quả (bấm lại trang, DB gọi/lần bấm): 10/13 tab 1–2 → 0; Dự án, Chi phí còn 1 (sổ chi phí – thread Chi phí sửa); Người dùng 1 (danh sách user, giữ tươi). Chọn item Việc của tôi 3–4 → 1 (lần đầu xem tiến độ PO), Quản lý PO/Tracking/Hóa đơn → 0.
Test: pytest tests-erp tests tests-audit test_recovery_ui.py 3987 PASS (trừ test kiểm lịch sử backup – chỉ lỗi do clone nông, CI chạy đủ); e2e xoá/khôi phục PO khách + PO NCC PASS; AppTest đổi phiên bản dữ liệu: ≤30 s phiên cũ tự làm mới.
Backup: /mnt/project-files/backup/main_4ba82f6_truoc-tang-toc-moi-tab/.
