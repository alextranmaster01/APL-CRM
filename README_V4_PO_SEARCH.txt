V4 — Tìm PO bằng nội dung bất kỳ của item trong Kho

Tại tab Kho hàng:
1. Mở “Đổi số PO đồng bộ” hoặc “Tạo báo giá từ PO trong Kho”.
2. Nhập mã hàng, tên hàng, Specs, khách hàng hoặc số PO (không cần dấu).
3. Chọn PO chính xác từ danh sách gợi ý; nhập tên tự do mà không chọn sẽ không gửi PO.
4. Để tạo báo giá: chọn chế độ giá, bấm “Tạo bản nháp báo giá →”, kiểm tra rồi mới Lưu báo giá.
5. Trong bảng Kho, nếu đủ quyền xem chi phí, có phím tắt “📄 BG” bên phải item.

PATCH này đã giữ các file của gói V3 và chỉ thay đổi thêm: lists.ts, PoSearchSelect.tsx, kho/page.tsx.
Không cần SQL mới. Chưa xác nhận build hay kiểm thử Supabase/Vercel production.
