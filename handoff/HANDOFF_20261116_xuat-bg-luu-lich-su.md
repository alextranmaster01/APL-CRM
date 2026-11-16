# HANDOFF 16/11/2026 – Báo giá Torex có trên Drive nhưng không có trong Lịch sử (thread "Hiện dữ liệu mọi user cho admin", phần 2)

## Nguyên nhân (rà main chỉ đọc + Google Drive)
- Drive `QUOTATION_HISTORY/TOREX/2026/NOV/`: 3 lần XUẤT báo giá `APL-APL20261116-1-20261116` (xlsx + pdf) lúc 07:06–07:07 VN 16/11.
  DB `crm_quotations_log` không có dòng TOREX nào, crm_audit không có lần lưu nào → người làm chỉ bấm **📤 XUẤT BÁO GIÁ**, không bấm **💾 LƯU LỊCH SỬ**.
- Code cũ: nút Xuất chỉ tạo file + đẩy lên Drive, KHÔNG ghi DB → Drive có, app không có.
- PO: mọi file PO trên Drive từ 23/10 (ngày DB main bắt đầu dùng) đều có trong DB, trừ PO đã xoá (USER INTERFACE PO-UIT20261026, CHEMTRO CHEM261028-1 → Quản lý PO › 🗑 Đã xoá; PO TEST AJAX đã xoá 10/11).
  File trên Drive trước 23/10 (tạo 2025-12 → 19/10/2026) là dữ liệu app cũ / file test, chưa từng có trong DB hiện tại.
- Lưu PO khách: ghi DB trước rồi mới lên Drive (đúng). Các chỗ upload Drive khác (ảnh SP, chứng từ, dự án, giao nhận) đều gắn link vào DB.

## Đã sửa (streamlit_app.py, khối nút báo giá)
- Bấm 📤 XUẤT BÁO GIÁ → đặt `_q_autosave` + `_q_export_next` → chạy đúng logic nút 💾 LƯU LỊCH SỬ (kiểm khách, mã khách, số BG, trùng số…).
  Lưu xong (hoặc không đổi so với bản đã lưu) → `_q_export_go` → lần chạy sau mới xuất file + Drive với số BG vừa lưu (-R1… nếu sửa đổi).
  Lưu lỗi (thiếu mã khách, trùng số khách khác…) → KHÔNG xuất, báo lỗi như nút Lưu → Drive và Lịch sử luôn khớp.
- Không thêm đọc DB (dùng lại khối lưu sẵn có).

## Test
- `tests-audit/e2e_xuat_bg_luu_lich_su/apptest_xuat_bg.py` (DB giả RAM): chưa lưu → bấm Xuất → có 1 bản trong Lịch sử, file xuất; Xuất lần 2 không đổi → không lưu trùng, vẫn xuất. Bản cũ: FAIL (`xuat_tu_luu_lich_su=false`).
- pytest tests-audit + tests: 746 pass.

## Việc còn dở
- Báo giá TOREX 16/11 chưa có trong Lịch sử: nạp lại bằng Master data › "Upload file báo giá đã làm" với file trên Drive (chờ anh Alex đồng ý mới ghi main).
