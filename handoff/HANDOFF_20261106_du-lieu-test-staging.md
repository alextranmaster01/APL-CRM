# Handoff 06/11/2026 – Dữ liệu giả TEST-S để test staging

**Mục tiêu (anh Alex):** mỗi tab ~5 issue giả để tự bấm thử, đánh giá app Streamlit staging. CHỈ Supabase staging (qxmmqwrnbfibhvdimusl), không đụng main.

## Cách chạy
- Nạp lại (tự dọn TEST-S cũ, ngày tính theo hôm nay giờ VN): `python tests-audit/staging_seed_issues.py`
- Dọn sạch: `python tests-audit/staging_seed_issues.py --clean` hoặc dán `sql/TEST_S_DON_SACH_STAGING.sql` vào SQL Editor staging.
- Key: `SEED_SECRETS=<toml>` (mặc định `~/.streamlit/secrets_staging.toml`). Host khác staging -> script dừng.
- Nạp 100 dòng / 17 bảng. Khách: TEST-S KHÁCH A/B · NCC: TEST-S NCC 1/2. Nối chuỗi: PO khách ↔ PO NCC (customer_po, line_key) ↔ tờ khai (supplier_pos, supplier_line_key) ↔ công nợ/trả NCC.

## Danh sách bấm thử (đã kiểm bằng hàm thật của app: compute_alerts, erp_guardrails, po_reconcile, data_orphans)
| Tab | Mã | Issue | Mong đợi |
|---|---|---|---|
| Tracking | TEST-S-N01 | PO NCC chờ đặt 30 giờ | 🔴 Chưa xác nhận đặt NCC |
| Tracking | TEST-S-N02 | PO NCC chờ đặt 21 giờ | 🟠 Sắp quá hạn đặt NCC (còn ~3 giờ) |
| Tracking | TEST-S-N03 | NCC ETA trễ 5 ngày | NCC giao trễ |
| Tracking | TEST-S-PO01 | Giao khách trễ 3 ngày | Giao khách quá hạn |
| Tracking | TEST-S-PO04 | PO NCC N04 đã về kho | Hàng sẵn cần giao (+ sắp hạn giao 2 ngày) |
| Đếm ngược giao hàng | TEST-S-PO01 / PO02 / PO03 | hạn −3 / hôm nay / +5 ngày | quá hạn / hôm nay / sắp đến hạn |
| Đếm ngược giao hàng | TEST-S-PO04 | chưa có ngày phải giao | PO chưa có hạn giao |
| Đếm ngược giao hàng | TEST-S-PO94 | dòng không có PO khách | mồ côi (Kiểm tra liên kết) |
| Hóa đơn & Chứng từ | TEST-S-PO04 | đã giao, Đợi xuất HĐ | Đã giao chưa hóa đơn |
| Hóa đơn & Chứng từ | TEST-S-PO05 (INV05) | quá hạn thu 15 ngày | Công nợ quá hạn |
| Hóa đơn & Chứng từ | TEST-S-PO10 (INV10) | hạn thu còn 3 ngày | Công nợ sắp hạn |
| Hóa đơn & Chứng từ | TEST-S-PO08 (INV08) | Đợi thanh toán, chưa có hạn | Chưa rõ hạn khách trả |
| Hóa đơn & Chứng từ | TEST-S-PO06 (INV06) | Đã thu nhưng thiếu ngày nhận | Đã thu thiếu ngày nhận (+ quá hạn) |
| Hóa đơn & Chứng từ | 7 PO TEST-S | không có biên bản / file HĐ | Hồ sơ chưa đủ |
| Trả NCC | TEST-S-N03 | đợt 70% quá hạn 6 ngày; đợt 30% đã trả thiếu số UNC | Quá hạn trả NCC + Trả NCC chưa đủ thông tin |
| Trả NCC | TEST-S-N02 | hạn trả còn 4 ngày | Sắp đến hạn trả NCC |
| Trả NCC | TEST-S-N10 | lịch trả không có ngày | Chưa xác minh hạn trả NCC |
| Trả NCC | TEST-S-N01 | PO NCC chưa có lịch trả | PO NCC chưa có lịch thanh toán |
| Invoice(HQ) / Kiện & HQ | TEST-S-AWB01 | thiếu invoice + đơn vị khai | Bộ hồ sơ NK cần kiểm tra |
| Invoice(HQ) | TEST-S-AWB02 | có invoice CI02 nhưng chưa có tờ khai | cần liên kết tờ khai ECUS |
| Invoice(HQ) | TEST-S-AWB03 + TEST-S-TK01 | tờ khai chưa có ngày thông quan, thiếu file; dòng 2 chưa nối dòng PO NCC; dòng 3 trỏ khóa đã xóa | cảnh báo HQ + phí dòng 2 chia theo trị giá + mồ côi |
| Invoice(HQ) | TEST-S-TK02 / TK03 | TK02 thiếu invoice, gắn PO NCC N93 không tồn tại; TK03 chưa gắn PO NCC | cảnh báo HQ + mồ côi |
| Báo cáo › Đối soát công nợ | TEST-S-PO01 / 04 / 05 / 07 | chưa lịch trả; lịch trả 2tr ≠ PO NCC 3,6tr; giao 12tr > PO 10tr; thu chưa có số HĐ + trả NCC 2,6tr > 2tr | cột Cảnh báo có cờ |
| Báo cáo › Kiểm tra liên kết | N90, N91, PO92, TK02, TK01 #3, PO94, N95 | 7 loại mồ côi | đủ 7 dòng |
| Quản lý PO | TEST-S-PO09 | cùng số PO cho 2 khách | cảnh báo trùng PO khác khách |
| Quản lý PO | TEST-S-PO08 | chưa tạo PO NCC | trạng thái Chờ đặt hàng NCC |
| Báo giá › Lịch sử | TEST-S-BG01 | báo giá 120 ngày chưa PO | ⌛ Trượt (hết hạn 90 ngày) |
| Báo giá › Lịch sử | TEST-S-BG02 | A1 trúng PO01, Q2/Q3 còn lại | ⏳ Chờ đợt sau |
| Báo giá › Lịch sử | TEST-S-BG03 | BG 5 ngày | ⏳ Chưa có PO |
| Báo giá → PO | TEST-S-BG04 / TEST-S-ITEM-KHO1 | giá BG 1.000.000 vs Kho 1.250.000 | hỏi chọn giá mua BG/Kho (d49) |
| Kho hàng | TEST-S-ITEM-KHO2 / KHO3 / KHO4 | thiếu khách; trùng mã 2 giá; giá 0 | thấy dòng cần xử lý |
| Issue (Việc hôm nay) | 5 issue khách TEST-S | Open / In Progress, theo dõi | 5 dòng mở |
| Giao nhận & sửa chữa | TEST-S-SC01..05 | quá hẹn nhận về; chưa gửi sửa; sửa xong chưa trả; bảo hành; không sửa được | trạng thái + cảnh báo quá hẹn ở SC01 |
| Dự án | TEST-S-DA01..05 | bước tiếp quá hạn / hôm nay / thiếu việc tiếp; task quá hạn | hiện trong danh sách theo dõi |

Trung tâm công việc gom tất cả nhóm trên (bấm từng nhóm → đúng PO).

## Kiểm chéo / lưu ý
- Không sửa code app. Chỉ thêm script seed + SQL dọn. Không ghi crm_documents (bảng có trigger chống xóa).
- Cảnh báo "Chưa đặt NCC 24h" tính theo giờ thật: chạy lại script để làm mới (N02 sẽ chuyển 🔴 sau ~3 giờ).
- Báo giá BG04/Kho, Kho, Issue, Sửa chữa, Dự án: kiểm bằng dữ liệu, chưa kiểm tự động bằng hàm UI (cần anh bấm thử).
- Dữ liệu TEST-WQ-/TEST-E2E-/TEST-V4- có sẵn từ trước, không đụng.
- Script kiểm cảnh báo (chạy cục bộ): đọc REST rồi gọi compute_alerts / erp_guardrails / po_reconcile / data_orphans – xem mục "Danh sách" trên.
