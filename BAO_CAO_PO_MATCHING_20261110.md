# PO không matching lịch sử/Kho — 10/11/2026

- Main trước sửa: a741e94f7703b3bf325402fa436a80ac12079c88. Backup: backup/main_a741e94_truoc-sua-po-matching-20261110.
- Đã đọc DB production chỉ đọc: 5 mã brush có lịch sử AJAX (Item code ở bản cũ chứa cả mô tả + code), và 6HDSGLGEW-289 có ở Kho. Không xoá/sửa dữ liệu DB.
- Tái hiện RED bằng test_ajax_history_embedded_part_number_matches_loaded_po: missing thay vì matched. Nguyên nhân: so sánh cả mô tả trong cột mã với mã tách riêng trước khi xét model. Thêm chuẩn hóa mã model duy nhất trong mô tả, giữ chặn hai mã thật khác nhau, quy cách mâu thuẫn, NEW/USED và ORIGINAL/COPY.
- Chuẩn hóa ký hiệu đường kính Ø10 mm / ø 10 mm / 10mm để không báo mâu thuẫn giả.
- Luồng tải PO hiện đọc fresh snapshot Kho có phân trang/order, dùng chung cho OCR và matching; bỏ cache Kho trong lần tải rõ ràng này. Lỗi đọc phải dừng, không biến thành New Item hàng loạt. Khi cột code bị cắt nhưng mô tả có model đầy đủ, fallback Kho dùng cùng matcher bảo thủ.
- Đồng bộ phần thay đổi tương ứng sang web/api/_po_quote_identity.py, giữ nguyên các khác biệt bảo vệ đã tồn tại ở hai nền tảng.
- Kiểm thử: test_po_reported_matching.py 11test/5subcases; suite po_matching_release_final.log 469PASS,12skip; thêm 2 case stock-prefix trong tests-audit/test_po_stock_reported.py. po_matching_apptest.py: đường đọc CSV + bấm tải PO thật qua AppTest, chỉ uploader/DB giả; 5quote khớp giá/NCC, glove chọn lần mua mới nhất trong 2 dòng Kho được thêm sau lần đọc cache rỗng, giữ giá bán PO; không New Item. Kết quả po_matching_apptest_result.json. Không claim đã thử đúng file PO gốc hoặc UI Cloud thật.
- Không SQL migration trong bản sửa này. Người dùng cần tải lại PO để tính matching lại; bảng PO đang mở sẵn không tự áp giá mới.

- Review độc lập đã bắt và sửa thêm: không bỏ qua quy cách nằm trong cột Item code; mã bị cắt phải có model đầy đủ cùng prefix ở chính mô tả đầu vào; các lần mua Kho khác ngày không bị coi là các dòng mâu thuẫn của cùng một snapshot báo giá. Không còn blocker trong phạm vi review.

