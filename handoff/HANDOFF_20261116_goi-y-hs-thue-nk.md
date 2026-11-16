# HANDOFF 16/11 – Gợi ý mã HS + thuế NK (thread "Gợi ý mã HS và thuế NK")
Backup: /mnt/project-files/backup/main_62fbe98_truoc-goi-y-hs/ (streamlit_app.py, erp_customs_valuation.py, HUONG_DAN_SU_DUNG.md).

## Mục tiêu (anh Alex)
Phần khai hải quan: tự check tên hàng ứng với mã HS nào, thuế NK bao nhiêu; chưa rõ thì app hỏi lại, người dùng trả lời để ra mã/thuế chuẩn nhất.

## Đã làm
- `erp_hs_suggest.py` (mới): `candidates` (đã lưu theo mã hàng > tờ khai ECUS `crm_customs_lines` > IMPORT DATA `crm_import_data`, so trùng từ bỏ dấu, gộp trùng HS), `build_body`/`ask`/`_ask_cached` (Gemini qua `erp_help_ai._post`, JSON: hs_code, tax_pct MFN, tax_form_e_pct, confidence, reason, questions ≤3; cache 30 ngày), `parse`, `save` (upsert bảng gốc), `default` (điền sẵn: đã lưu > AI > mã đã khai giống nhất), `render`.
- Tracking › 🚛 Kiện hàng & HQ: mục thu gọn "🔎 Gợi ý mã HS & thuế NK" (chỉ người có trang Invoice(HQ)). Luồng: chọn/gõ hàng → mã đã khai hiện ngay (không gọi API) → ✨ Hỏi AI → AI hỏi lại → trả lời → ✨ Trả lời & hỏi lại AI → kiểm Mã HS/Thuế NK %/Ghi chú → 💾 Lưu cho mã hàng.
- Lưu vào 1 bảng gốc `crm_customs_names` (cùng English name for customs/Tên VAT, khoá c:<mã>): cột mới hs_code, import_tax_pct, hs_note. `customs_names()` đọc thêm 3 cột. English name gõ ở đây cũng lưu luôn.
- Bảng giá khai NK (`render_quick(..., hs_of)`): cột "Mã HS" + Excel khai HQ cột HS Code tự điền từ bảng gốc.
- docs/HUONG_DAN_SU_DUNG.md: thêm hướng dẫn (Tracking).

## SQL – CẦN CHẠY (main + staging): sql/20261116_customs_hs.sql (chỉ ADD COLUMN IF NOT EXISTS). Thread bị chặn quyền chạy SQL. Chưa chạy: mục vẫn mở, gợi ý vẫn chạy, bấm Lưu báo "Chưa chạy SQL …".

## Kiểm chéo / conflict
- `customs_save` (Báo giá/PO) upsert chỉ cột tên → không đè HS; `HS.save` không gửi vat_name → không đè Tên VAT.
- Không đổi thuế NK % dùng tính giá khai/Net Profit (vẫn lấy bảng chi phí PO / số đã lưu lô HQ) – HS lưu chỉ để tham chiếu + Excel. Muốn dùng thuế HS làm mặc định ô "Thuế NK %" Bảng giá khai → sửa `render_quick` (taxes).
- Lưu tờ khai ECUS vẫn tự học vào IMPORT DATA (save_declaration) → nguồn lịch sử tự lớn dần.
- Bảo mật: Gemini chỉ nhận tên/thông số/hãng/xuất xứ + Q/A + HS ứng viên; e2e kiểm không có khách/PO/giá/user/key.
- Hiệu năng: mục thu gọn = 0 lần gọi DB thêm; mở mục = 3 fetch_all_rows có cache (db_supplier_orders, crm_customs_lines, crm_import_data). AI chỉ khi bấm, hỏi y hệt dùng cache.

## Test
- tests/test_hs_suggest.py 9 PASS (ưu tiên nguồn, payload, parse, cache, lưu/thiếu cột, AppTest hỏi lại→lưu, AI lỗi → dùng mã đã khai, cột Mã HS + Excel).
- Toàn bộ tests + tests-erp + tests-audit/test_*: 4077 PASS (gồm test_sti_reference_visual_100 + test_customs_quick chạy chung bộ).
- Sửa lỗi test có sẵn: tests-audit/_load.py nạp streamlit_app để lại ngữ cảnh form đăng nhập trên st._main → AppTest chạy sau (test_customs_quick, test_hs_suggest) lỗi "button can't be used in st.form" khi chạy chung bộ. Nay _load xoá ngữ cảnh đó.
- e2e tests-audit/e2e_goi_y_hs (serve.py cổng 8594 Gemini giả + e2e_goi_y_hs.py): 12/12 PASS. Ảnh: project-files audit/goi_y_hs_20261116/.

## Lần sau
- Chưa test Gemini thật; thuế AI đưa có thể sai → người dùng kiểm Biểu thuế trước khi lưu.
