# HANDOFF 16/11 – ✨ Ask APL CRM (hỏi cách dùng app bằng AI)
Backup: /mnt/project-files/backup/main_7f21f44_truoc-tro-ly-hoi/ (streamlit_app.py, QUY_TAC_BO_CUC.md).

## Anh Alex quyết định
- Dùng AI (Google Gemini bản miễn phí) để không tốn token Claude. Key: Streamlit Secrets `GEMINI_API_KEY` (lấy ở https://aistudio.google.com/apikey). Tuỳ chọn `GEMINI_MODEL` để đổi model.
- Nút tên "✨ Ask APL CRM" (không dùng ❓), dạng NÚT NỔI góc dưới phải, bình thường mờ + thu về ✨, rê chuột/bấm mới rõ chữ.
- Gemini phải hiểu rõ app → hướng dẫn viết chi tiết mọi tab/tab con/nút.

## Đã làm
- `erp_help_ai.py` (mới): `load_guide` (cache theo mtime), `search` (từ khoá bỏ dấu + độ hiếm), `ask_gemini` (httpx POST generateContent, key ở header, cache 7 ngày theo câu hỏi + tab, model `gemini-flash-latest` → `gemini-2.5-flash` khi 404), `answer` (lỗi / hết hạn mức / không key → tìm từ khoá), `_ask_dialog` (st.dialog = fragment: bấm Hỏi không chạy lại cả app), `render` (nút nổi `crm_ask_fab` + CSS).
- `docs/HUONG_DAN_SU_DUNG.md` (mới): mục `## <khoá trang> | <tiêu đề>`; khoá trang = ALL_PAGES (để nút ➡ Mở tab đúng trang), "-" = chung. CHỈ cách dùng, không dữ liệu thật (gửi kèm mỗi câu hỏi lên Gemini).
- `streamlit_app.py`: import `erp_help_ai as HELP`; gọi `HELP.render(NAV_PAGES, NAV_LABELS, _nav)` ngay sau thanh đầu. Không thêm hàm top-level.
- `docs/QUY_TAC_BO_CUC.md`: thêm luật nút nổi duy nhất ✨ Ask APL CRM.

## Kiểm chéo / conflict
- Thanh đầu (↻ 🔍 🔔 👤) giữ nguyên; nút nổi không đè chuông (test 1440/1100/390px). Không thêm ô tìm riêng.
- Không đọc DB; mỗi lần chạy app chỉ đọc file hướng dẫn từ cache. Gemini chỉ gọi khi bấm Hỏi; hỏi lặp lại cùng tab dùng cache.
- Bảo mật: chỉ gửi câu hỏi (≤300 ký tự) + tên tab + file hướng dẫn. e2e kiểm không có tên khách/PO/giá/username trong body gửi đi.
- Quyền: nút ➡ Mở tab chỉ hiện khi vai trò có trang đó (NAV_PAGES).

## Test
- `tests/test_help_ai.py` 18 PASS: mọi trang có hướng dẫn (thêm tab mới quên viết → đỏ), tìm từ khoá 13 câu đúng tab, payload Gemini, fallback 404/429/không key, cache.
- e2e `tests-audit/e2e_ask_apl/` (serve.py cổng 8596 Gemini giả, 8595 NO_GEMINI=1): e2e_ask.py 15/15 PASS. Ảnh: /mnt/project-files/audit/ask_apl_20261116/.
- pytest tests tests-erp tests-audit/test_*.py: 4032 PASS; test_customs_quick chỉ lỗi khi chạy chung cả bộ (giống main), chạy riêng PASS.

## Lưu ý lần sau
- Thêm/sửa tab hoặc nút → sửa mục tương ứng trong docs/HUONG_DAN_SU_DUNG.md (Gemini chỉ biết những gì ghi ở đây).
- Bản miễn phí Gemini: Google được dùng dữ liệu gửi lên → không bao giờ đưa dữ liệu DB vào prompt.
- Chưa test với Gemini thật (chưa có key): khi anh thêm key, hỏi thử 1 câu; lỗi thì app tự quay về tìm từ khoá, không văng.

## Đợt 2 (16/11, PR #284 + PR ảnh)
- Anh Alex: đổi tên nút → **✨ How to use**; mỗi lần mở là hộp trống (ô hỏi key mới `help_q{_help_open}`, xoá `_help_ans`; cache API vẫn giữ).
- Gemini thật chưa chạy lần thử đầu (trả lời bằng từ khoá): `_secret` nay tìm `GEMINI_API_KEY` cả trong các mục `[..]` Secrets; lỗi Google hiện lý do dưới câu trả lời (`why`: key sai / hết hạn mức / bị chặn / không kết nối). CHỜ anh thử lại sau Reboot để biết lý do nếu còn lỗi.
- Ảnh thật từng bước: `static/huong_dan/*.jpg` (27 ảnh, ~1.4MB, dữ liệu GIẢ, khoanh đỏ + số thứ tự bấm, bỏ menu trái). Dòng `![chú thích](tên.jpg)` trong mục hướng dẫn; ảnh KHÔNG gửi lên Gemini. Gemini trả thêm dòng `MỤC: <tiêu đề>` → app hiện ảnh của đúng mục (từ khoá: ảnh mục khớp nhất). Hộp hỏi `st.dialog(width="large")`.
- Robot chụp: `tests-audit/e2e_ask_apl/chup_anh_huong_dan.py` (server serve.py 8596; serve.py thêm PO AN-1 chờ xuất HĐ). Đổi giao diện → chạy lại robot (không tốn AI); nút đổi tên thì sửa nhãn trong robot (vd #276 đổi "Apply cấu hình chi phí" → "✓ Apply chi phí").
- Test: test_help_ai 20 PASS (ảnh tồn tại <200KB, không lọt vào chữ gửi Gemini, ảnh đúng mục Gemini chọn); e2e_ask 18/18; pytest toàn bộ 4065 PASS (2 lỗi sẵn như main: ancestor cần full history; test_customs_quick chỉ lỗi khi chạy cả bộ).
- Lưu ý: kill server test bằng `pkill -f "[s]treamlit run"` (không tự giết shell).

## Đợt 3 (16/11 chiều) – lỗi "The read operation timed out"
- Nguyên nhân: model Flash mới có chế độ suy nghĩ → trả lời quá 25s.
- Sửa `erp_help_ai.py`: `_think()` tắt suy nghĩ (2.5: thinkingBudget 0; 3.x/latest: thinkingLevel minimal), model không nhận → `_post` tự gửi lại không kèm. Timeout 40s (kết nối 8s), quá chậm thì dừng ngay (không thử model khác) và báo "Gemini trả lời quá chậm". Nhớ model chạy được (`_GOOD`) và model 404 (`_DEAD`) theo tiến trình. maxOutputTokens 1024.
- Test: tests/test_help_ai.py 22 PASS (thêm test_thinking_off_retry_and_timeout), e2e tests-audit/e2e_ask_apl ALL PASS.

## Đợt 4 (16/11 tối) – Gemini trả "Chưa có trong hướng dẫn" dù có mục
- Ca anh Alex: "chưa có biên bản giao hàng cần làm gì?" (mục Tracking | Giao hàng cho khách và biên bản giao có sẵn).
- Sửa `erp_help_ai.py`: Flash trước lite (MODELS), 3 mục khớp từ khoá đưa lên đầu prompt ("MỤC LIÊN QUAN NHẤT"), prompt hiểu câu hỏi dạng tình huống; Gemini vẫn nói "chưa có" mà từ khoá tìm ra mục → hiện mục đó + ảnh (`_no_info`).
- Test: tests 171 PASS (thêm test_gemini_says_no_info_but_guide_has_it), e2e_ask_apl ALL PASS.
