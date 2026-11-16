# HANDOFF 16/11/2026 – Giám đốc xem dữ liệu mọi user (thread "Hiện dữ liệu mọi user cho admin")

## Mục tiêu
Anh Alex (Giám đốc) không thấy lịch sử báo giá / PO / file Drive của David và user khác. Cần thống nhất, admin xem + sửa được hết.

## Rà DB main (chỉ đọc, 16/11)
- Code KHÔNG lọc dữ liệu theo người tạo; RLS không chặn theo user. Mọi user đọc chung 1 bảng.
- David (Giám đốc) đăng nhập lần đầu 16/11 06:57 (giờ VN), lưu đúng 1 PO: HANSOL `2026100127/MRO/HEV`, 5 dòng, 41.25 triệu, ngày PO 30/10/2026,
  bằng nút **"Chỉ lưu doanh số"** (không tracking, không PO NCC, không báo giá). crm_audit chỉ có 3 dòng của david (đăng nhập + 1 lần lưu).
- David chưa lưu báo giá nào (crm_quotations_log toàn bộ 11 dòng là của alex) → Lịch sử báo giá trống phần David là đúng.
- Không có lệnh xoá nào sau lần lưu của David → KHÔNG mất dữ liệu. Staging cũng không có dữ liệu david.
- Drive: file `PO_2026100127-MRO-HEV_HANSOL.xlsx` có ở `PO_KHACH_HANG/2026/HANSOL/10/2026100127-MRO-HEV/` (thư mục THÁNG 10 vì theo ngày PO 30/10,
  không phải ngày lưu). David không đính kèm file PO gốc nên chỉ có form PO chuẩn.

## Đã sửa (streamlit_app.py)
- `mine_default()`: "Khách của tôi" mặc định TẮT với Giám đốc/Admin (thấy mọi khách/mọi user), Sales vẫn BẬT. Dùng ở Tracking › Đếm ngược (`pf_mine`) và `render_po_profile` (`today_po_mine`; hiện `render_today` chưa được gọi).
- Quản lý PO › PO khách: thêm cột **Người lưu** (created_by các dòng PO). Gõ "david" ở 🔍 chung ra PO của David (search đã gồm mọi trường).
- Báo giá › 🗂 Lịch sử báo giá: thêm cột **Người lưu**.
- Sửa PO của user khác: không có chặn theo người tạo (đã test mở PO David có nút Sửa).

## Nối / kiểm conflict
- Không đổi đọc DB (0 lần gọi DB thêm; cột lấy từ dữ liệu đã có trong nhóm PO / bảng lịch sử).
- PO "Chỉ lưu doanh số" không có tracking nên không vào Tracking / Trạng thái đơn hàng ở Trung tâm (đúng thiết kế cũ, chỉ ở Quản lý PO + doanh số Dashboard).
- tests-erp/test_sti_reference_visual_100.py: thêm `mine_default`, `render_po_profile` vào danh sách đã duyệt.

## Test
- e2e: `tests-audit/e2e_admin_xem_tat_ca/` (serve.py cổng 8597 + e2e.py): alex thấy PO David + cột Người lưu=david, tìm "david" chỉ ra PO đó, mở PO có nút Sửa,
  Lịch sử BG thấy BG của martin; Tracking "Khách của tôi" alex TẮT / martin BẬT. Tất cả PASS.
- pytest tests-audit/test_*.py + tests: 742 pass; 2 lỗi `tests/test_customs_quick.py` có sẵn trên main khi chạy chung bộ (chạy riêng PASS) → đã báo coordinator.

## Việc còn dở / lưu ý
- Nếu David nói còn PO khác "đã lưu" → chưa hề vào DB/Drive (có thể bấm chưa tới nút lưu hoặc lỗi trước khi ghi). Cần David nhập lại.
- Thư mục Drive PO theo THÁNG CỦA NGÀY PO; tìm file theo số PO trên Drive cho nhanh.
