# HANDOFF 01/11/2026 – Upload PO → tự cập nhật Trúng/Trượt báo giá (web + Streamlit)

**Yêu cầu anh Alex:** lưu PO khách mà item khớp báo giá thì báo giá tự Chờ phản hồi → Trúng; trúng 1 phần (8/10) thì ghi rõ item trúng / trượt.

**Đã có trước:** record_quote_wins (Streamlit) / recordOutcome (web) ghi TRÚNG từng item có `_quote_no` (Báo giá nguồn, matching Đối chiếu BG).

**Đã làm (branch claude/po-auto-trung-bg):**
- Streamlit `record_quote_wins`: khoá item theo BÁO GIÁ (`_bg_key` = quote_item_key của dòng báo giá khớp, thêm vào res_po) thay vì mã PO (mã PO có thể khác). Sau đó item của báo giá KHÔNG có trong PO và CHƯA có kết quả → `lost`, reason "Khác", note "Không có trong PO <số> (tự động)". PO đợt sau có item đó → ghi đè thành won (logic cũ).
- `quote_result()` → cột "Kết quả" trong danh sách Lịch sử báo giá: ✅ Trúng / 🟡 Trúng a/b / ❌ Trượt / ⏳ Chờ phản hồi. `outcome_label` hiện thêm note.
- Web: `lib/quoteSave.ts autoLost()` gọi trong `poSave.confirmPo` (cả Nhập PO mới và Báo giá › Trúng PO – item không tick = trượt). `lib/quoteResult.ts` (quoteResult, resultCat); `lib/lists.ts` tính kết quả theo từng item; trang /quotes thêm lọc "Trúng một phần"; /quotes/view hiện note trượt.

**Conflict/nối:** dùng chung bảng crm_quote_outcomes, winrate tự tính đúng (item tự trượt tính là trượt). Không đổi công thức giá.
**Test:** chạy thử record_quote_wins với DB giả (2 won + 3 lost → 🟡 2/5; PO2 có item c → 3/5). tsc + MOCK build OK.
**Lưu ý:** cột `note` của crm_quote_outcomes đã có (web dùng từ trước); thiếu thì db_insert tự bỏ.
