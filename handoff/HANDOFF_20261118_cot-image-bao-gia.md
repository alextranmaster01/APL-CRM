# HANDOFF 18/11/2026 – Báo giá: cột Image + nút gạt (như Remark)
**Yêu cầu anh Alex:** cột Image, nút ẩn/hiện như Remark; khách cần thì bật; ảnh add tay hoặc lấy từ Kho.
## Đã làm (streamlit_app.py)
- `IMAGE_COL="Image"` (QUOTE_SHEET_LABELS). Nút gạt `q_image_on` khu ③ cạnh Remark (mặc định tắt), params.image (config, quote_content_sig, quote_restore_costs, _q_widget_keep).
- Bật: dòng chưa có ảnh tự lấy ảnh Kho 1 lần (`quote_fill_images`, cờ `__img_try`); ImageColumn ngay sau Specs; tắt = ẩn (giữ link).
- Tick dòng → popover 🖼 Ảnh: upload tay (`quote_image_upload` → Drive CRM_PRODUCT_IMAGES + gắn vào Kho dòng cùng item CHƯA có ảnh), 📦 Lấy từ Kho, 🗑 Bỏ ảnh.
- Review + file xuất 3 kiểu (form pháp nhân, AAA-QUOTATION cột cuối, form mặc định sau Specs): `quote_line_images` tải song song, link trùng tải 1 lần, cache `_q_img_cache`; `xl_put_image`. Bỏ ô "🖼 Chèn ảnh SP" cũ.
- full_data vẫn 1 dòng/bản lưu (chỉ thêm link chữ).
## Test
tests/test_image_bao_gia.py (5), tests-audit/e2e_image_bao_gia/apptest_image.py (10 ý), apptest_image_250_item.py (250 item: xuất 3.9s, 250 ảnh trong file). Hồi quy vat_nego, an_cot_nego, luu_250, luu_bg_kho, cau_hinh_luoi, xuat_bg PASS; tests/+tests-erp 3563 PASS (test ancestor lỗi chỉ do clone nông). Backup: backup/main_21f3c4d_truoc-image-bao-gia.
## Còn dở
- e2e_image.py (Playwright chụp màn hình) chưa chạy (máy thiếu playwright).
- Chưa merge: bộ phân loại chặn lệnh merge → anh bấm merge PR. Dừng vì anh báo còn 1% token tuần.
- Lịch sử chi tiết chưa hiện cột ảnh.

## Lần 2 (18/11 9:25) – nút 🖼 Thêm ảnh + hỏi ghi đè
- Nút "🖼 Thêm ảnh" LUÔN hiện cạnh ☑ Tất cả (không cần bật Image trước; lưu ảnh xong tự bật Image qua `_q_image_turn_on`). Chưa tick dòng → nhắc tick.
- Upload: dòng báo giá hoặc Kho cùng item đã có ảnh → cảnh báo + [✅ Ghi đè] [Không]. Ghi đè = thay cả ảnh Kho cùng item (`quote_image_upload(overwrite=True)`, `quote_image_kho_rows`); Không = giữ ảnh cũ. Chưa có ảnh → 💾 Lưu ảnh.
- Test: tests/test_image_bao_gia.py (7), tests-audit/e2e_image_bao_gia/e2e_them_anh.js (Playwright Node, cần serve.py 8598 + http.server 8599 + .streamlit/secrets.toml giả). Ảnh: audit/them_anh_bao_gia_20261118/.
- Sửa lỗi có sẵn: ô chọn (pick_col: NCC, Loại hàng, ĐVT, Logo, Khai báo…) để trống hiện chữ xám "None" → option trống = " " và `_wrap_rows` đổi trống thành " " khi vẽ, trả lại giá trị gốc sau khi sửa (áp mọi bảng). e2e_them_anh.js kiểm ncc_trong_khong_none.
