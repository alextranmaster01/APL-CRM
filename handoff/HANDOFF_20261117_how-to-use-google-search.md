# HANDOFF 17/11 – ✨ How to use bật Google Search (Gemini grounding)
Backup: /mnt/project-files/backup/main_9380842_truoc-google-search/ (erp_help_ai.py, erp_hs_suggest.py).

## Anh Alex yêu cầu
Bật Google Search + Gemini cho trợ lý: thông minh, tiện, rất nhẹ, KHÔNG làm chậm tải app. Không dùng Bing (Microsoft tắt API 08/2025).

## Đã làm
- `erp_web_search.py` (mới, HÀM DÙNG CHUNG): `web_search(q, system=SYS)` → {text, sources[(tên, url)], chips, src:'web'} hoặc {err}. Gemini REST + `tools: [{"google_search": {}}]`, cùng `GEMINI_API_KEY`, thử model 2.5-flash → flash-latest → lite; cache 1 ngày (`_cached`). `show(a)` vẽ chữ + "🌐 Nguồn: domain" + chip gợi ý tìm của Google (Google bắt buộc hiện khi dùng grounding).
- `erp_help_ai.py`: PROMPT thêm luật – câu hỏi KHÔNG phải cách dùng app thì Gemini trả đúng chữ `WEB` → `answer()` gọi `web_search`. Gemini nói "chưa có trong hướng dẫn" và từ khoá cũng không ra mục nào → cũng tìm Google. Lỗi Google → quay về tìm từ khoá + báo lý do (`why`). Hộp hỏi: nút `🌐 Tìm thêm trên Google` (tertiary) dưới câu trả lời app, chạy lại chỉ hộp (fragment).
- Ưu tiên giữ nguyên: câu hỏi cách dùng app vẫn trả từ docs/HUONG_DAN_SU_DUNG.md (không đụng Google).
- docs/HUONG_DAN_SU_DUNG.md mục Thanh đầu: thêm 1 câu về tìm Google.

## Nhẹ / tốc độ
- `erp_web_search` import lười (chỉ khi hỏi); test `test_web_module_lazy` đỏ nếu bị import lúc tải app.
- Lượt Google chỉ gửi câu hỏi (≤500 ký tự), KHÔNG gửi file hướng dẫn, không dữ liệu DB.
- Đo `LAT=0.3 tests-audit/perf/page_load_bench.py`: 14 trang trước/sau bằng nhau (số gọi DB y hệt, thời gian lệch ≤0,05s do nhiễu).

## Test
- tests/test_help_ai.py 27 PASS (thêm 4: câu ngoài app → google_search + nguồn + cache; câu app không gọi Google; Google lỗi → từ khoá; import lười).
- e2e tests-audit/e2e_ask_apl/e2e_ask.py 22/22 PASS (serve.py Gemini giả thêm trả `WEB` khi hỏi "cân nặng" + kết quả grounding giả). Ảnh: /mnt/project-files/audit/google_search_20261117/ask_3_google.png
- pytest tests + tests-erp 3398 PASS (test_sti_reference_visual_100 cần full git history – lỗi sẵn do clone nông, không đổi streamlit_app.py).
- CHƯA thử Google thật: không có GEMINI_API_KEY ngoài Streamlit Secrets. Lỗi thì app tự quay về tìm từ khoá + hiện lý do.

## Lưu ý lần sau
- Thread "Tư vấn chọn kênh nhập khẩu" / tra spec, cân nặng theo part number: `import erp_web_search as W; W.web_search("Weight of <part no> <hãng>", system=<chỉ dẫn riêng, vd trả JSON>)`.
- Hạn mức Google Search grounding bản free có giới hạn/ngày → cache 1 ngày giữ lại; 429 hiện "hết hạn mức".

## Đợt 2 (17/11) – anh Alex gõ "J70650978C" → "Chưa tìm thấy", "dịch vụ Gemini tạm thời lỗi hoặc quá tải"
- Nguyên nhân: model chính (gemini-2.5-flash) trả 5xx (503 quá tải) → `ask_gemini` ném lỗi ngay, không thử model khác; mã hàng không có trong hướng dẫn nên rơi về "Chưa tìm thấy".
- Sửa `erp_help_ai.py`: 429/5xx của 1 model → thử model lite kế tiếp (`busy`); Gemini hướng dẫn lỗi + từ khoá không ra gì → thử Google. `is_code(q)` (chuỗi ≥4 ký tự có cả chữ + số, ≤8 từ) và không có mục hướng dẫn khớp rõ (`_strong`) → đi THẲNG Google (1 lần gọi). `model_diagnostics` thử đúng model app dùng + google_search, hiện lỗi thật (st.json mở sẵn).
- `erp_web_search.py`: 429/5xx → thử model khác; chỉ dẫn riêng cho part number (hãng, mô tả, thông số, cân nặng, kích thước, xuất xứ, còn SX/ngừng, mã thay thế).
- Test: test_help_ai 37 PASS (+10), e2e_ask 24/24, tests+tests-erp 3417 PASS. Ảnh /mnt/project-files/audit/google_search_20261117/ask_4_part_number.png
- Nếu vẫn lỗi trên app: anh (Admin) bấm "Kiểm tra kết nối Gemini" → mục probes ghi status + lỗi Google của từng model.

## Đợt 3 (17/11) – app báo "Gemini hết hạn mức miễn phí" (429)
- Hết hạn mức (429): `mark_quota` nhớ trong tiến trình (`_QUOTA`): hạn mức ngày → nghỉ 1 giờ, theo phút → 60s; trong lúc đó `answer`/`web_search` KHÔNG gọi API (0 lần), trả từ khoá + nút `🔎 Mở Google tìm: <câu hỏi>` (link google.com/search, `google_url`). Lý do hiện: `QUOTA_MSG` (gợi ý Admin bật billing ở aistudio.google.com).
- Bớt gọi: 429/5xx chỉ thử thêm 1 model dự phòng rồi dừng (cả hỏi đáp lẫn Google). Part number vẫn 1 lần gọi (đi thẳng google_search).
- Mã hàng không có trong hướng dẫn → "Mã hàng này không có trong hướng dẫn app – bấm 🔎 Mở Google".
- Test: test_help_ai 39 PASS; e2e_ask 26/26 (serve.py `QUOTA=1` cổng 8594 giả 429). Ảnh ask_5_het_han_muc.png.
- Muốn dùng không giới hạn: anh bật billing cho project của GEMINI_API_KEY (aistudio.google.com → API keys → Set up billing).
