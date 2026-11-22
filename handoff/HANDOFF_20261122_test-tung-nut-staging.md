# HANDOFF 22/11/2026 · Test từng nút staging rồi đưa lên main

## Mục tiêu
Anh Alex: test kỹ từng nút giao diện mới trên staging. Chỉ khi OK mới chuyển lên main.

## Đã làm
- Phát hiện #390 (10:40 VN) và #392 (13:44 VN) đã đưa staging lên main khi chưa test đủ. Anh chọn **đưa main về giao diện cũ** → PR #394 (main = cây 39b0f3d, giữ #375 #379 #385 #387). Backup giao diện mới: nhánh `backup/main-giao-dien-moi-truoc-rollback-20261122` (cac3160).
- Lỗi tìm thấy: **Trung tâm công việc lỗi đỏ** (`'tuple' object has no attribute 'startswith'`) vì `_RUN_CACHE` có khoá tuple (đọc theo cột, 05e0b07). Sửa: hàm `cache_errors()` trong `streamlit_tab_control_center.py` + test `tests-audit/test_control_center_cache_keys.py`.

## Đã test (staging c359b16 + sửa, Supabase staging thật, tài khoản claude_test)
- Quét 16 trang, mở mọi expander/menu/tab con: 0 exception (sau sửa).
- Báo giá: dán 2 dòng, 4 ô chi phí, VAT 8% giữ qua Apply chi phí/AP/Giá bán; số tiền đúng (100 RMB × 3600 = 360.000).
- Quản lý PO: Thông tin PO + tải PO-NEW-1.xlsx → Chỉ lưu doanh số → PO TEST-CLAUDE-PO-2111 1.840.000 vào danh sách.
- Tracking › Tạo đợt giao hàng (chạy st.fragment): tick 2 dòng, nhập SL 2 + 1 → giữ số, "2 dòng · Tổng SL 3".
- Chi phí › 🏦 Trả NCC thực tế: chọn PO → bảng NCC, % trả. Hoá đơn & Chứng từ: 7 tab mở đúng. Việc của tôi: danh sách việc đúng.
- Dashboard: KPI khớp giao diện cũ trên cùng dữ liệu (74,91 tỷ / 1,69 tỷ / 503,6 tr / 23,3% / 811,1 tr / 57).
- pytest tests-erp tests-audit tests: 4277 pass, 11 skip.

## Chưa test được (cần trên Streamlit Cloud staging)
- Mọi thao tác tải file lên Google Drive (bill Trả NCC, biên bản giao, file PO gốc): máy test không xác thực được Drive. Code Drive giống hệt bản cũ.
- Dashboard mới bỏ dòng phụ "sổ sách theo giá khai HQ" dưới Lợi nhuận/Biên (theo mockup đã duyệt) – hỏi anh có cần giữ.

## Đưa lên main (khi anh đồng ý)
Backup main → merge staging vào main (cây staging; mọi sửa riêng main đã có ở staging) → Cloud tự deploy → mở 16 trang kiểm. Rollback: revert về 6777535.

## Dữ liệu test để lại trên staging
PO TEST-CLAUDE-PO-2111 (TEST-R-KH1).
