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
