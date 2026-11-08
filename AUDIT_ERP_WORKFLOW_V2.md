# Audit liên động — APL CRM 02/11/2026

| Mục kiểm tra | Kết quả | Phương án |
|---|---|---|
| Công thức báo giá, thuế, tỷ giá, lợi nhuận, hạn thanh toán, báo cáo | 23 hàm có AST nguyên vẹn so với ZIP gốc 01/11 | Test hash bất biến |
| Dashboard có chức năng quản lý/xoá PO trùng | Đã tách khỏi Dashboard | Một nơi quản lý là Quản lý PO |
| Nút chốt Delivered/Paid/Received nhanh bỏ qua QC/chứng từ | Đã vô hiệu hóa đường cập nhật nhanh ở 2 client | Thao tác ở tab nghiệp vụ chính |
| Nút xóa payment/tracking riêng lẻ | Đã bỏ nút dễ gây mất liên kết | Chuyển về sửa/đối chiếu tại nghiệp vụ chủ |
| Khoảng trống `crm_po_follow`/`crm_tracking` | Có rủi ro 2 nguồn chưa đồng nhất | Gom cảnh báo, chưa đụng schema / SQL |
| PO chưa có ngày giao | Đã cảnh báo Chưa xác minh | Vào Đếm ngược giao hàng nhập hạn |
| Giao cả PO mặc định | Đã tắt mặc định | Chỉ giao item tick, muốn giao toàn bộ phải chủ động chọn |
| Sửa hạn trong data editor tự ghi ngay | Đã thêm xác nhận lưu | Không ghi khi người dùng chỉ sửa UI |
| Chưa có lịch trả / trả NCC trễ / thiếu số UNC | Đã cảnh báo read-only, giới hạn theo quyền | Mở tab Trả NCC; ghi UNC, ngày trả đúng |
| Thiếu biên bản giao, file hóa đơn | Đã cảnh báo từ `crm_documents` + `crm_payments` | Không coi vắng bản ghi là hoàn tất |
| Kiện đang làm thủ tục HQ thiếu invoice/tờ khai | Đã kiểm tra theo phase HQ + tờ khai liên kết | Không suy đoán PO nội địa là nhập khẩu |
| Chốt tất cả bước trong 1 màn hình | Không thực hiện vì rủi ro xung đột | Chỉ nút điều hướng, không có form ghi dữ liệu trùng |
| Ẩn quá nhiều tính năng nâng cao | Vẫn giữ chức năng, thu gọn menu | Không xóa dữ liệu/bảng để gọn UI |

**Kết luận:** Đây là phiên bản nâng cấp workflow/UI và giảm rủi ro thao tác, **không phải** chứng nhận 100% không xung đột. Cần kiểm tra thực tế staging toàn bộ luồng PO khách → NCC → nhập → giao → chứng từ → thu/trả và thử đồng thời 2 người dùng. Các thay đổi tương lai phải có test bất biến tài chính và không sửa trên production trực tiếp.
