# HANDOFF 08/11/2026: Sửa OCR 2

**Mục tiêu (anh Alex):** 30 ảnh thật khác bộ cũ phải đọc đúng 100%.

**Kết quả:** 30 ảnh mới 19/30 → **30/30** (chạy 3 lần liền). 100 ảnh cũ 70 → 77/100, không ảnh nào tụt. 1 ảnh: 1,32 → 1,40 s.
Log + ảnh: `audit/ocr_20261108/` (thư mục dự án): LOG_30_ANH_MOI_*.md, LOG_100_ANH_THAT_SUA_OCR2.md, anh_30_moi/.

## Đã sửa (`streamlit_app.py`, engine lưới #197)
- `_ocr_read_digits` (mới): đọc lại số 3 lượt (cỡ 44/60, cỡ 36 nhị phân), các lượt chạy song song. `_ocr_reread_numbers` dùng nó, gán `w["reads"]`.
- `_ocr_grid_lines`: bỏ phiếu theo các lượt đọc; chọn bộ SL × Giá = Tiền được nhiều phiếu nhất; sửa 1 chữ số: thêm nhầm 2↔3/7, 7↔2/9, 9↔7; nhiều cách sửa thì chọn cách được ủng hộ nhiều nhất.
- Báo giá không cột Tiền (USD): dòng có ô SL/Giá đọc ra rác ('tae', 'v', '2F') vẫn giữ, đọc lại cả ô (`_ocr_reread_cells`), chữ giống số F→7, O→0… (`_OCR_LOOKALIKE`).
- `_ocr_fix_lowconf` + `_ocr_read_stack` (mới): ô chữ có từ tin cậy < 40 (ô tên 2 dòng, chữ Trung trước tên) → đọc lại riêng ô, gộp 1 lần gọi; chỉ nhận khi không mất chữ đã đọc chắc và không thêm ký tự rác. Có ký tự lạ → thử thêm `chi_sim` (cần `tesseract-ocr-chi-sim`, đã thêm packages.txt).
- `_ocr_group_rows`: dòng tiêu đề phải có ≥ 2 từ khoá cột (trước đây chữ 'code' trong tên làm mất tên dòng 1).
- Chọn cột tên khi không có tiêu đề: bỏ cột lặp 1 giá trị (Apollo…), dài gần bằng nhau thì lấy cột chữ đầu tiên.
- `_ocr_cell_text`: nối mã xuống dòng sau '-', bỏ cách sau chữ Trung.
- `_ocr_reread_columns`: đọc các cột song song.
- `tests-audit/ocr_bench/gen_real.py`: thêm biến SEED/NKHO/NHQ/FORMS/PFX/EXCLUDE để dựng bộ ảnh mới không trùng dòng cũ (mặc định vẫn ra đúng bộ 100 cũ).
- Allow-list `tests-erp/test_sti_reference_visual_100.py`: thêm 6 hàm mới.

## Test
- `SEED=8112026 NKHO=20 NHQ=10 FORMS=0 PFX=new EXCLUDE=<bộ cũ>/expected.json python3 gen_real.py OUT` rồi `JOBS=1 python3 bench.py OUT LOG.md`.
- test_j_ocr OC01–11 pass; `pytest tests-erp tests-audit` 4035 pass (cần fetch `origin/main` vào refs/remotes).
- Backup: `backup/staging_7d7d42e_truoc-sua-ocr-2/streamlit_app.py`.

## Còn yếu
- 8 ảnh báo giá NEXGA/AJAX chụp cả trang chữ ~7px, vài ảnh tên sai vài ký tự (bộ 100 cũ còn 23 ảnh lỗi).
- Máy chủ cần `tesseract-ocr-chi-sim` (đã có trong packages.txt). Thiếu thì chữ Trung ra rác, phần còn lại vẫn chạy.
