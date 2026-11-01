# APL CRM V5 – báo cáo kiểm tra offline

## Phạm vi
FULL source đã cung cấp + PATCH V4 + bổ sung Customer trống. Kiểm tra toàn bộ **130 file TS/TSX** ở mức cú pháp TypeScript và mối liên kết import thông thường. Không có lỗi parse. Import `./globals.css` là CSS hợp lệ, không phải file TypeScript.

## 10 kịch bản mô phỏng (đạt)
1. 2 item cùng PO thiếu Customer → gán cả 2
2. PO có 1 item đã gán đúng khách, 1 item trống → chỉ gán item trống
3. Có item đã gán khách khác → chặn
4. PO liên kết khách khác ở tab khác → chặn
5. Không làm ảnh hưởng PO khác
6. Chọn khách không tồn tại danh mục → chặn
7. Chưa tick xác nhận → chặn
8. Sai/thiếu mật khẩu → chặn
9. Gán lặp lại → không ghi lại
10. PO nguồn không tồn tại → chặn

## Kiểm tra liên tab từ source
- Kho: tạo danh sách PO không loại Customer trống; tìm theo item/name/specs.
- Form Kho: thao tác gán Customer riêng biệt, đổi PO riêng biệt, không sửa một dòng PO.
- PO KH, PO NCC, Tracking, thanh toán, chứng từ, PO Follow, PO Files, quote outcomes: migration kiểm tra chủ sở hữu để chặn cross-customer.
- Báo giá: chỉ cho chọn PO có Customer; sau khi gán mới lập nháp đầy đủ item bằng `quoteDraftFromKho`.
- Quyền: form Kho chỉ hiển thị khi có quyền cost; server action kiểm tra quyền; mật khẩu được kiểm tra lại tại server.

## Giới hạn, rủi ro tồn tại
- Mô phỏng dùng kiểm tra hợp đồng, không chạy DB transaction/RPC thật. Schema Supabase có thể khác source.
- Chưa có Next.js build, chưa kiểm thử production, chưa rà soát hành vi tất cả tabs theo end-to-end.
- Các RPC đổi PO cũ và luồng Tracking/Hóa đơn còn rủi ro lịch sử đã nêu trong báo cáo audit trước; V5 không tuyên bố sửa toàn bộ hệ thống.
- Có thể có dữ liệu PO đã liên kết cột khách khác tên/số: phải review nếu migration từ chối.
- Không chạy migration trong Supabase bằng tool, người vận hành phải chạy SQL mới trước V5.
