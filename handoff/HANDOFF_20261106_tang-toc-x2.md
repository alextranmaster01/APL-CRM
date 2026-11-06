# HANDOFF 06/11/2026 – Tăng tốc app Streamlit x2 (STAGING, branch claude/tang-toc-x2-staging)

**Yêu cầu anh Alex:** "tốc độ xử lý rất chậm, tăng tốc lên 2 lần". Chỉ staging, không đổi logic/số liệu.

## Kết quả đo (app THẬT + Supabase staging, vai trò Giám đốc, 12 trang; `tests-audit/perf/`)
| Tình huống | Trước | Sau | Nhanh hơn |
|---|---|---|---|
| Mỗi lần bấm (rerun), tổng 12 trang | 7,64s | 1,82s | **x4,2** |
| Mở trang (cache ấm), tổng | 18,0s | 8,7s | **x2,1** |
| Mở trang lúc cache hết hạn (mỗi 90s), tổng | 61,2s | 34,4s | **x1,8** |
| Dashboard 1 lần bấm | 2,67s · 8 query | 0,29s · 0 query | x9 |
| Quản lý PO 1 lần bấm | 1,11s | 0,08s | x14 |
| Trung tâm công việc 1 lần bấm | 0,74s · 4 query | 0,11s · 0 query | x7 |
Số liệu là thời gian chạy script phía server (AppTest, đã loại phần dịch file .py mà server thật chỉ làm 1 lần). Nội dung hiển thị 12 trang (metric, bảng, chữ) trước/sau **giống hệt** (chỉ khác giờ đồng hồ).

## Nguyên nhân chậm & cách sửa (streamlit_app.py)
1. **Đọc lặp không cache**: `docs_by_po` đọc thẳng crm_documents 7 lần/lần bấm; crm_bill_inbox, crm_users, crm_sales_targets, crm_notify_recipients, crm_audit(2000), 3 lệnh "kiểm bảng tồn tại" chạy mỗi lần bấm.
   → `read_table_cached()` (dùng chung cache fetch_all_rows), `cached_query(key, tables, fn)` (cache theo phiên bản bảng + CACHE_TTL), `_table_probe()` (cache_resource 600s, chỉ nhớ khi CÓ bảng), `load_users_cached()` (chỉ để hiển thị tên; đăng nhập / kiểm quyền 60s / mật khẩu vẫn đọc thẳng `load_users()`).
   → crm_audit: `_audit_worker` / `audit_flush` gọi `_bump("crm_audit")` sau khi ghi ⇒ tab Nhật ký luôn thấy dòng mới.
2. **Memo bị xoá mỗi lần bấm**: `_NORM_KEY_MEMO`, `_PARSE_DATE_MEMO` là dict cấp module ⇒ Streamlit chạy lại file là mất. → `_app_memo(name)` (lưu ở sys.modules, sống qua rerun). Thêm memo `parse_po_date` (khóa = chuỗi, ym, năm hiện tại; hàm gốc đổi tên `parse_po_date_raw`), đường nhanh `norm_key` cho chuỗi đã có trong memo.
3. **Doanh số Kho tính chậm**: `kho_sales_customers` chuẩn hoá lại cả Master khách cho TỪNG dòng Kho (3.555 × 155). → `_kho_cust_index()` chuẩn hoá 1 lần, truyền `idx` (kho_sales_orders, link_cust_info).
4. **Tính lại mỗi lần bấm**: `render_po_register` dùng `cached_po_groups()` (đúng các đầu vào cũ); Dashboard dùng `dash_kho_rows()` (cache `_dash_kho_snapshot`, đầu vào giống hệt cũ = load_data bỏ cột id; gán lại `kho_sales_orders.dups`).
5. **Đọc bảng tuần tự**: `_read_table_parallel()` – trang 1 có count, các trang sau tải song song (cùng range, cùng thứ tự; có người thêm dòng thì đọc tiếp tuần tự như cũ). `prefetch_tables((vai trò, trang))` – nhớ các bảng mỗi trang đã đọc (`_note_table`), lần sau tải SONG SONG trước khi vẽ (chỉ làm ấm cache, lỗi bỏ qua để lần đọc thật báo lỗi như cũ).

## Kiểm chéo liên động (hàm sửa → nơi gọi → kết quả)
- kho_sales_customers / kho_sales_orders / link_cust_info → Dashboard, Quản lý PO, Việc hôm nay (`_po_groups_compute`), Báo giá (link_cust_info) → so với bản cũ trên dữ liệu staging thật 4.805 dòng + dòng giả DRT/HEV/IMV: **giống hệt** (7.225 dòng doanh số, 655 dòng trùng) – `tests-audit/perf/staging_equiv.py`.
- parse_po_date / norm_key (dùng toàn app) → test PF03/PF04 so với bản cũ chép nguyên văn.
- fetch_all_rows / _read_table_shared → mọi trang; lỗi đọc vẫn hiện thông báo như cũ; ghi qua `supabase` proxy vẫn `_bump` ⇒ cache mới ngay.
- Bảng mới đưa vào cache: crm_documents, crm_bill_inbox, crm_users, crm_sales_targets, crm_notify_recipients, crm_audit – đã grep: mọi lệnh ghi các bảng này đi qua proxy (`db_insert/db_update/supabase.table`) hoặc đã thêm `_bump` (crm_audit). Thay đổi NGOÀI app (Apps Script ghi crm_bill_inbox, sửa thẳng Supabase) hiện sau tối đa CACHE_TTL=90s – như các bảng khác từ trước.
- Ghi nhận khi LƯU (chống trùng chứng từ `_read_table(DOC_TABLE)` trong lưu, khóa PO) vẫn đọc thẳng DB – không đổi.
- tests-erp/test_sti_reference_visual_100.py: thêm các hàm tối ưu vào danh sách "sửa có chủ đích" (kèm test tương đương).

## Test
- `python -m pytest tests-erp` 3.623 PASS · `python -m pytest tests-audit` (có test mới `test_h_perf_equivalence.py` 26 ca) PASS.
- Đo lại: `python tests-audit/perf/staging_bench.py <thư mục app> > sau.json` (cần ~/.streamlit/secrets.toml staging), so: `python tests-audit/perf/bench_cmp.py truoc.json sau.json`.
- tests-shared (/mnt/project-files/tests-shared): test_dot1 103/103, test_crm_v4 34/34, test_scenarios 38/38 PASS (cần jinja2).

## Lưu ý lần sau
- Đọc bảng để HIỂN THỊ: dùng `fetch_all_rows` / `read_table_cached` / `cached_query`, KHÔNG gọi `supabase.table(...).select` trực tiếp trong phần vẽ trang (mỗi lần bấm sẽ gọi DB).
- Dict memo cấp module bị xoá mỗi lần bấm → dùng `_app_memo("tên")` (chỉ cho hàm thuần).
- Lần mở đầu tiên sau khi server khởi động vẫn ~5-10s (nạp thư viện + đọc ~15 bảng lần đầu), các lần sau nhanh.
- Backup: /mnt/project-files/backup/staging_5cc9e3d_truoc-tang-toc-x2/.
