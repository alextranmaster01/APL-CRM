# HANDOFF 21/11/2026 · Giao diện mới trên staging – test từng tab so với main

## Mục tiêu (anh Alex 21/11)
Main giữ nguyên (bản 19/11 + Codex 575827c). Staging chạy giao diện mới (tách tab + bố cục 1 việc của GPT), lấy **chức năng main làm chuẩn**: tìm thiếu, ô không nhận số, tính sai, tự load lại.

## Hiện trạng
- Staging KHÔNG bị roll back: 0ce4e1e = main trước roll back (1cb1393, #356) + tính năng riêng staging (đợt giao hàng, HS). Backup: `backup/staging-truoc-test-giao-dien-moi-20261121`.
- Main không động vào.

## Lỗi tìm thấy & đã sửa (nhánh `giao-dien-moi-staging-20261121`)
1. **Gốc "ấn không nhận số / tính sai"**: d265985 chạy mỗi tab trong `st.fragment` → state widget bị xoá ở lần chạy fragment. Ví dụ Báo giá: dán hàng vào bảng rồi chọn VAT 8% → ô tự về 0 → lãi sai (-11,36% thay vì -18,96% như main). `crm_tab_fragment.py`: TẮT mặc định (chạy lại cả trang như main); bật thử bằng env `CRM_TAB_FRAGMENT=1`. `rerun_local` = `st.rerun()`.
2. **Quản lý PO**: nút "🏭 Đặt hàng NCC" chỉ hiện khi PO đã lưu, "💾 Lưu PO (đầy đủ)" ẩn khi đã đặt NCC → mất chức năng ghi đè / đặt NCC trước của main. Nay luôn có (vẫn trong "Thao tác khác").
3. **Đồng bộ main → staging**: 575827c (Codex 20/11, bỏ lặp mô tả item trên file báo giá gửi khách). Helper `quote_item_fields` ở streamlit_app.py, `customer_item_rows` ở streamlit_tab_quote.py; đăng ký tên trong tests-erp/test_sti_reference_visual_100.py.
4. Kèm PR #360 (test thiếu rerun_local) + test_fragment_quote_flow bật env.

## Đã kiểm (robot Playwright, main 575827c vs staging, cùng dữ liệu RAM)
- Báo giá: chọn khách, Số BG, dán 2 dòng, 4 ô chi phí + VAT, Apply chi phí/AP/Giá bán → số tiền & lãi từng ô khớp main; xuất Excel, lưu lịch sử, lịch sử có bản lưu, sửa nhanh giá → tổng xem trước đúng (6.948.000), áp vào bảng tính.
- Quản lý PO: Thông tin PO + tải file Excel → bảng 1.840.000 khớp; Lưu đầy đủ báo thiếu Logo/NCC giống main; Chỉ lưu doanh số → danh sách có PO-T1 đúng giá trị. Chọn PO cũ: đủ tiến độ, Xoá PO, Bỏ qua bước, PO NCC, hoá đơn.
- Kho: cùng 11 dòng, Đổi số PO / Công cụ / bộ lọc nằm trong menu.
- 13 tab: gõ "7" vào mọi ô nhập đều giữ, để yên 6 giây không tự chạy lại, không exception.
- pytest tests-erp tests tests-audit: 4250 pass; 1 fail `test_backup_reference_is_an_ancestor…` chỉ do clone rút gọn.
- Phát hiện khi test: `_read_quote_history` lặp vô hạn nếu `winrate_row_id` NULL (DB thật NOT NULL → an toàn; bản giả đã cấp số).

## Cách chạy lại
`tests-audit/e2e_giao_dien_moi/serve.py` (Supabase giả RAM + dữ liệu chuỗi đủ + đếm số lần chạy). Robot ở `/mnt/project-files/handoff/giao_dien_moi_20261121_tools/` (restart.sh dựng main:8601 + staging:8602; q6 báo giá, q9 lưu/xuất, q13 sửa nhanh, po3 PO, k2 kho, fuzz ô nhập, inv quét tab).
Robot gõ quá nhanh vào ô số của bảng (NumberColumn) có lúc mất số – gõ tốc độ người thì nhận; main dùng ô chữ nên không gặp.

## Còn dở / lưu ý
- Chưa test trên Streamlit Cloud staging với Supabase thật (máy anh offline, không lấy được secrets_staging.toml) → anh mở staging thử lại đúng thao tác hay lỗi.
- PR #358 (Inverse Guard PO staging) vẫn mở, chưa gộp.
- Khi đưa giao diện mới lên main: mang theo cả 4 sửa trên.

## Cập nhật 21/11 chiều: xoá / khôi phục
- Xoá PO → 🗑 Đã xoá → tick → mật khẩu → ↩ Khôi phục PO: OK trên main + staging (robot del.py).
- Xoá báo giá (Lịch sử báo giá) → ↩ Khôi phục báo giá đã xoá: OK trên staging. Main mất chức năng này do roll back 20/11 (commit 0424203) → PR #362 đưa lại riêng, robot qdel.py OK. SQL đã có sẵn ở cả 2 Supabase.
- serve.py giả lập RPC crm_recover_data (delete/restore + bản chụp); mật khẩu audit_gd = test123.
