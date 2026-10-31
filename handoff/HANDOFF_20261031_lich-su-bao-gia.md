# HANDOFF 31/10/2026 – Sửa Lịch sử báo giá (web) + Lịch sử PO
**Mục tiêu:** Lịch sử báo giá web giống Streamlit; mặc định chỉ năm nay.
**Anh Alex (31/10 18:34 VN):** các dòng trong Lịch sử báo giá web là đơn hàng anh đã upload trước đây = lịch sử PO, không phải báo giá -> chuyển sang Lịch sử PO, có lọc năm/tháng/khách.

## Đã làm (branch claude/lich-su-bao-gia)
- `web/lib/lists.ts` `quotes()`: BỎ dòng `history_id` IMP-… (giá cũ/đơn đã upload; Streamlit `filter_quote_hist` vốn đã bỏ – web thiếu nên hiện lẫn). Lọc `c` Khách, `y` Năm (mặc định năm nay giờ VN, `all` = mọi năm; `old=1` cũ vẫn chạy cho /search), `m` Tháng, `r` Kết quả; tìm giống `quote_history_search` (không dấu, nhiều từ AND, cả config_data/full_data) + HEV/IMV code Kho.
- `web/app/(app)/quotes/page.tsx`: lọc Khách · Năm · Tháng · Tìm trong báo giá (như Streamlit); cột Ngày · Khách · Số BG · Số dòng · Tổng (VND) (+ Kết quả vì anh đã duyệt lọc kết quả ở #122) + Xem/Sửa. Bỏ cột Lãi, Người lập (Streamlit không có). Nút "🗂 Lịch sử PO".
- MỚI `web/app/(app)/pom/history/page.tsx` + `poHistory()` trong lists.ts: dòng IMP- theo từng item: Ngày, Khách, Số PO, Item code, Item name, Specs, Q'ty, Unit price, Total; lọc Khách/Năm (mặc định năm mới nhất)/Tháng/Tìm; Sales chỉ khách mình; ẩn giá theo see_price.
- `web/lib/mock.ts`: thêm 1 dòng IMP- để test.

## Quyết định / kiểm conflict
- KHÔNG chuyển dữ liệu sang bảng khác: dòng IMP- vẫn ở `crm_quotations_log` vì Streamlit + web dùng làm "giá đã báo"/matching khi làm báo giá và khớp PO (po_read.py). Chỉ đổi chỗ hiển thị.
- Tab PO do thread "Sửa tab Quản lý PO" giữ `pom/page.tsx` -> không sửa file đó; đã nhờ thread đó thêm tab/link "Lịch sử PO" -> `/pom/history`.
- Dashboard/today/territory đã bỏ IMP- từ trước -> không đổi số liệu.

## Test
- next build OK. MOCK Playwright: /quotes 8 dòng (ẩn IMP-, ẩn Q-25-777), ?y=all hiện Q-25-777, tìm "valve khd300" OK, /pom/history hiện dòng IMP-, 0 lỗi. Ảnh: screenshots/web-react_lich-su-bao-gia.png, web-react_lich-su-po.png.

## Còn dở
- Chưa thử dữ liệu thật: anh mở Báo giá xem còn đơn upload lẫn không; nếu có dòng upload KHÔNG mang IMP- (vd QIMP- = báo giá import theo pháp nhân, vẫn tính là báo giá) thì báo lại.
