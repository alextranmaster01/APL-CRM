# HANDOFF 16/11 – Tăng tốc tải trang (anh Alex: "load trang rất chậm")

**Kết luận đo:** các PR 276–291 KHÔNG làm tăng số lần gọi DB/HTTP khi tải trang hay mỗi cú bấm (so bản trước #276, bản 14/11 sau #255, main): 14 tab bằng nhau, RAM ~290 MB, ~170–270 KB gửi về trình duyệt/lần bấm như cũ, How to use (Gemini) không gọi Google khi tải trang (chỉ khi bấm Hỏi).
Chậm thật nằm ở **lần mở đầu** (sau mỗi deploy – hôm nay ~20 lần merge – và mỗi phiên mới/F5):
1. Streamlit "magic" biến đổi cây cú pháp của streamlit_app.py (1,6 MB) mỗi lần biên dịch lại: **~6,5 s** (tăng theo cỡ file; các commit sáng 16/11 đẩy từ ~3 s lên 6,5 s).
2. Phiên đầu sau khởi động đọc DB **lần lượt** 20–30 bảng (~0,3 s/lượt trên Supabase thật, xem log edge Supabase) + đọc lặp: kiểm "bảng có tồn tại" 2 lượt/bảng, mỗi phiên mới lại kiểm 4 bảng, Master data đọc danh sách backup 6 lần.

**Sửa (PR này):**
- `.streamlit/config.toml`: `[runner] magicEnabled = false`. Đã so cây giao diện 14 tab bật/tắt magic: y hệt; quét tĩnh không có dòng biểu thức trần nào cần magic.
- `_table_probe`: nhớ trong tiến trình (`_app_memo("table_ok")`), bảng đã đọc được thì 0 lượt; `supplier_pay_rows`, `receipt_rows`, `decl_rows`, `fx_ledger_rows` dùng chung `_table_probe` (trước: mỗi phiên 1 lượt/bảng).
- `_list_backups`: 1 truy vấn chung `cached_query("backups:all")` rồi lọc phạm vi trong bộ nhớ (trước: mỗi ô Khôi phục 1 lượt, Master data 6).
- `PREFETCH_SEED` (trang → bảng, đo bằng tests-audit/perf): `prefetch_tables` tải SONG SONG ngay lần mở đầu sau deploy (trước chỉ song song từ lần thứ 2). Thêm/bớt bảng của trang chỉ ảnh hưởng tốc độ, không sai dữ liệu.
- `_recovery_gen_fresh()` (đặt trước khi tạo client): phiên mới dùng phiên bản dữ liệu đang nhớ ≤30 s cho RPC/ghi đầu tiên, bớt 1 RPC; an toàn ghi giữ nguyên (trigger DB).

**Số đo (tests-audit/perf/page_load_bench.py, DB giả RAM + dữ liệu staging 10/11, trễ 0,3 s/lượt):**
| | trước | sau |
|---|---|---|
| Biên dịch + chạy lần mở đầu (CPU) | 6,6 s | 1,65 s |
| Mở app sau deploy (Trung tâm công việc) | 12,6 s | 3,6 s |
| Master data mở | 6,1 s (20 lượt) | 1,6 s (11) |
| Việc hôm nay mở | 4,0 s | 2,9 s |
| Tổng lượt gọi DB lần mở 14 tab | 129 | 104 |
| Mỗi cú bấm | 0–1 lượt, 0,03–0,15 s | như cũ |
E2E trình duyệt thật (streamlit run + Chromium, trễ 0,3 s): mở lần đầu 10,0 → 5,9–8,3 s; mỗi tab (tải lại trang) 3,2 → 1,7 s; không lỗi mới.

**Test:** pytest tests-erp tests tests-audit test_recovery_ui.py: 4146 đạt (còn `test_backup_reference_is_an_ancestor…` – chỉ do clone nông). Đã duyệt vào danh sách hàm trong tests-erp/test_sti_reference_visual_100.py: 8 hàm mới từ commit sáng 16/11 của anh (quote_autofit_sheet, fill_entity_quote, _gs_*…) – trước PR này main đỏ 101 test. AppTest ô Khôi phục: đúng phạm vi, bỏ bản đã khôi phục, 1 lượt đọc dùng chung Master data + Quản lý PO.
Lỗi sẵn (chưa sửa, báo coordinator): AppTest Dashboard bấm lại lỗi multiselect "content: T not in list" (có từ trước #255); e2e_xoa_po.py lỗi thời (không còn ô placeholder "Gõ số PO").

**Kiểm chéo:** `_table_probe` → `_stock_table_ok`, `_opt_rows` (đối soát chi phí), `_erp_optional_rows` (cảnh báo ERP); `_list_backups` → mọi ô Reset/Khôi phục (render_box/render_restore); `prefetch_tables` chỉ làm ấm cache; RecoveryClient → mọi ghi + RPC chi phí.
**Lưu ý:** thêm hàm top-level mới → thêm tên vào danh sách duyệt. Đo lại: `LAT=0.3 python tests-audit/perf/page_load_bench.py . out.json` (cần tests-audit/realdb + ~/.streamlit/secrets.toml giả). Backup: branch backup/main-truoc-tang-toc-tai-trang-20261116.
