# HANDOFF 16/11/2026 – Lưu báo giá = Lịch sử + giá mua vào Kho, trùng thì hỏi ghi đè (thread "Sửa tab Báo giá V2")

## Yêu cầu anh Alex
1. Lưu báo giá: mặc định lưu Lịch sử + lưu giá mua vào Kho. Giá mua + NCC giữ nguyên, không gì khác → hỏi "data đã tồn tại, không khác biệt, ghi đè?" OK → ghi đè, không → không lưu gì thêm.
2. Kho: cùng item có thể nhiều NCC / nhiều giá theo thời gian → đưa list cho người dùng chọn.

## Đã làm (streamlit_app.py, PR #294)
- Hàm thuần `quote_stock_plan(rows, purchases, rate)` → (giá mới cần thêm, No thiếu NCC, dòng trùng) dùng `quote_buy_comparison`; `quote_same_stock_rows` → id dòng Kho do Báo giá tạo ("Giá NCC mới…") trùng giá+NCC để ghi đè.
- Khối 💾 LƯU LỊCH SỬ: closure `_q_save_stock` thêm dòng `crm_purchases` (note "Giá NCC mới dd/mm/yyyy – BG …", audit "lưu giá mua từ báo giá") ở cả nhánh lưu mới/sửa đổi và nhánh `_QuoteUnchanged`.
- Nhánh không đổi + không có giá mới + không thiếu NCC → `_q_overwrite_ask` → thẻ `card_q_overwrite`: ✅ Ghi đè (crm_quotations_log.date = hôm nay + created_by; Kho created_at = bây giờ + note "· ghi đè"; audit trước/sau) / Không lưu. Bảng sửa hoặc đổi khách → câu hỏi tự hủy. Xuất báo giá (`_q_then_export`) không hỏi.
- Dòng Kho từ PO thật không bị ghi đè (chỉ dòng do Báo giá tạo).
- Bỏ nút "💲 Lưu giá mua mới vào kho"; khung điền NCC (`_q_newbuy_open`) chỉ tự mở khi còn dòng thiếu NCC.
- Yêu cầu 2: khung ⚖️ "Xác nhận giá mua từ kho" (buy_options / note_buy_options) đã có sẵn – mỗi NCC+giá 1 dòng, ngày giá, 🆕 mới nhất / 💰 thấp nhất; nới 6 → 12 mức.

## Test
- tests-audit/e2e_luu_bg_kho/apptest_luu_bg_kho.py (DB RAM, bấm nút thật): lưu → Lịch sử + Kho NCC A; lưu lại y hệt → hỏi; Không lưu → không đổi; Ghi đè → ngày hôm nay; đổi NCC B → thêm Kho, không hỏi; BG mới cùng mã → list chọn NCC A/B. 13/13 PASS.
- tests-audit 653 pass; tests + test_sti_reference_visual_100 274 pass. test_torex_export_check: thêm stub `_q_save_stock`.
- Allowlist test_sti_reference_visual_100 thêm hàm mới + 8 hàm main đã đổi trước đó chưa khai (fill_entity_quote, quote_autofit_sheet, _gs_*…) – main trước PR này test này đỏ 101 ca.
- Backup: branch backup/main-ef81df7-truoc-luu-bg-kho.

## Lưu ý
- Thêm DB đọc chỉ khi bấm Lưu/Ghi đè (_read_table crm_purchases), không thêm đọc mỗi lần bấm khác.
- Việc dở: lưới Cấu hình chi phí (8 ô 1 hàng, ô chọn không cắt chữ, Công thức giá thẳng mép) chưa làm.

## Phần 2 – Lưới Cấu hình chi phí (PR #299)
- Khối `q_cfg_box`: 3 hàng `st.columns(..., gap=None)` cùng thang 8 đơn vị trái + Công thức giá (_F=2.6) + nút (_B=1.4); `_cfg_rows` truyền ô/nút sang khối KHỐI FORMULA BUTTONS (c_form1..3). Padding cột 6px trong CSS thay gap → ô 2 đơn vị = đúng 2 ô 1 đơn vị, mép thẳng.
- Làm tròn hiện ngắn (format_func, giá trị lưu giữ nguyên); CSS select gọn, tag không cắt; <1250px ẩn nút x tag. Nút "🎯 Theo % lãi" (sửa staging_full_chain.py theo nhãn mới).
- Test tests-audit/e2e_luu_bg_kho/apptest_cau_hinh_luoi.py; đo mép Playwright 1440/1100: cột trùng nhau, 0 ô chọn bị cắt. Ảnh audit/cau_hinh_luoi_v2_20261116/.
