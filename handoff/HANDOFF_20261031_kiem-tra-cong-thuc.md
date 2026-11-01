# HANDOFF 31/10–01/11/2026 – Kiểm tra công thức giá & lưu dữ liệu (web ↔ Streamlit)
**Mục tiêu (anh Alex):** chắc chắn web giống Streamlit về công thức giá, cột + thứ tự cột, lưu/sửa/update báo giá và giá mua vào DB; tìm sai / conflict.

## Kết quả kiểm
| Mục | Kết quả | Ghi chú |
|---|---|---|
| Công thức AP/Unit/Total/GAP/chi phí/Lãi/% | Đã sửa → KHỚP | test 1.500 báo giá ngẫu nhiên, 3.756 dòng: khớp 100% |
| Làm tròn giá bán | SAI → đã sửa | web làm tròn cả giá gõ tay (1.234.567 → 1.240.000); Streamlit chỉ làm tròn giá bán tính bằng công thức |
| 🎯 Tính giá theo % LN | SAI → đã sửa | web đọc chữ công thức như số ("=AP*1.2" → 1.2); nay tính trên số đã giải, xóa công thức như Streamlit, round() kiểu Python |
| Apply AP/Unit tự tham chiếu | Lệch nhỏ → đã sửa | web làm tròn AP về số nguyên; Streamlit giữ đủ số lẻ, Unit làm tròn theo cấu hình |
| Công thức lỗi / thiếu tỷ giá | SAI → đã sửa | web lặng lẽ cho = 0 và vẫn lưu; Streamlit báo lỗi + khóa Lưu → web nay báo "⚠️ Công thức không hợp lệ: <cột>" và khóa Lưu |
| Chữ cảnh báo | Lệch → đã sửa | "🔴 AP > GIÁ BÁN", "⚠ Chưa nhập AP, chưa tính được GAP" (Streamlit lọc cảnh báo cũ theo đúng chữ này; chữ cũ của web bị cộng dồn khi mở ở app cũ) |
| Profit(%) | Lệch 0,01% ở số .xx5 → đã sửa | pctStr làm tròn như Python |
| Cột + thứ tự: Báo giá (gọn/đủ cột) | OK | đúng QUOTE_SHEET_LABELS + compact |
| Cột: Nhập PO | OK | đúng cols_show |
| Cột: Kho | OK | đúng KHO_FORM + item_code cạnh SKU; Vừa màn hình/Đủ cột (Streamlit có thêm trạng thái giữa "không vừa, không đủ" – web không có, không ảnh hưởng dữ liệu) |
| Cột: Lịch sử BG / Lịch sử PO | OK | đã làm ở #139 |
| Lưu báo giá: payload crm_quotations_log | Đã sửa → KHỚP | `cust_item_code` web để trống → nay = Item code 2; lọc dòng như quote_row_active |
| Lưu báo giá: full_data | Đã sửa | web lưu `__formulas: {}` → mở lại mất công thức ở cả 2 app; nay lưu công thức + `__explicit_unit_formula`, mở lại khôi phục ô công thức; thêm "Mã khách hàng" |
| Số bản sửa -R (plan_quote_save) | Đã sửa → KHỚP 2 chiều | web so chữ ký thiếu cấu hình/công thức; nay giống quote_content_sig. Test: web lưu lại bản Streamlit không đổi → không tạo -R; Streamlit lưu lại bản web không đổi → không tạo -R |
| Giá mua mới vào kho (crm_purchases) | OK (cùng code Python) | sửa nhỏ: gửi tỷ giá dòng như Streamlit |
| Nhập PO: đọc số gõ tay | SAI → đã sửa | PoNew `f()` đọc "1.200.000" = 0; nay dùng parse_number (toFloat) |
| Ngày lưu Streamlit | SAI → đã sửa | Streamlit Cloud chạy giờ UTC: lưu BG/giá mua/kết quả TRÚNG từ 0h–7h sáng VN bị ghi ngày hôm trước, số BG tự sinh lệch ngày với web → đổi sang vn_now() (10162, 10985, 11165, 11175, 11222, 11569 ngày PO mặc định, 4962) |
| Conflict 2 app ghi cùng dòng | OK | crm_quotations_log chỉ thêm (không ghi đè), crm_quote_outcomes cùng khóa item_key + cộng dồn PO như nhau |

## Còn rủi ro (chưa sửa, cần quyết định nếu muốn)
- Khóa lưu báo giá của Streamlit chỉ có tác dụng trong app Streamlit; web và Streamlit lưu CÙNG số BG trong cùng ~1 giây có thể ra 2 bản cùng số -R. Muốn chặn tuyệt đối cần unique index/RPC trên Supabase.
- Web không "ghi nhớ mã khách" (learn_aliases) khi lưu vì web chưa có cột SKU trên dòng báo giá.
- Đọc bảng theo trang (Supabase 1000 dòng) không ORDER BY ở cả 2 app – rủi ro thấp.
- Còn ~45 chỗ datetime.now() khác trong Streamlit (dashboard, hóa đơn, ETA…) ngoài phạm vi báo giá/giá mua – chưa đổi.
- PO dòng cũ (không cấu hình BG) dùng Math.round, Streamlit round() – chỉ lệch khi đúng .5 đồng.

## File đã sửa – PR #143 (branch claude/kiem-tra-cong-thuc; Claude bị chặn tự merge → anh Alex bấm merge)
- web/lib/quoteCalc.ts: calcLine (làm tròn chỉ khi Unit là công thức, cảnh báo đúng chữ, `bad` = lỗi công thức/thiếu tỷ giá), applyTarget, pyRound, roundPrice, pctStr, badFormulas/resolveFx.
- MỚI web/lib/quoteRecs.ts: phần thuần của Lưu báo giá (quoteRecords, fullData, quoteSig, planSave, rowActive, lineFormulas). quoteSave.ts dùng lại + loadQuote khôi phục công thức.
- web/components/QuoteEditor.tsx: Apply AP/Unit, % LN, khóa Lưu khi lỗi, gửi Mã KH. PoNew.tsx: toFloat, pctStr. quoteMatch.ts: tỷ giá.
- streamlit_app.py: datetime.now() → vn_now() 7 chỗ (backup: backup/streamlit_app_v20261031-kiem-tra-cong-thuc_truoc-sua.py).
- MỚI tests-parity/ (run.sh, py_side.py, run.mjs, py_check.py): test so khớp tự động.

## Cách test
- `cd web && npm ci` rồi `N=1500 tests-parity/run.sh` → "KHỚP 100%" cả 2 chiều. Sửa công thức ở Streamlit/web xong chạy lại.
- `MOCK=1 npx next build` OK; Playwright MOCK /quotes/new: giá gõ 1.234.567 + làm tròn 10.000 giữ nguyên; =AP*1.2 ra 1.080.000; công thức lỗi → nút Lưu khóa; 0 lỗi trang.
- test_dot1 Streamlit: 79 PASS; d07 FAIL khi chạy cả bộ nhưng PASS khi chạy riêng ở CẢ bản cũ lẫn bản mới (lỗi phụ thuộc thứ tự test có sẵn, không do PR này); d82–d101 chạy riêng.

## Lưu ý lần sau
- Đổi công thức giá ở 1 bên → bắt buộc chạy tests-parity/run.sh.
- Không thêm file web/api/*.py (giới hạn function Vercel; #141 gộp vào /api/py).
