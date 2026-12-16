# APL ERP • Pilot Google Drive + MEGA

Phạm vi: xuất XLSX và PDF của **khách thử nghiệm QA-LM-QC-1211** trên Staging, thư mục riêng `0 APL CRM DATABASE/drive/ERP_EXPORTS/STAGING`. Không chuyển file cũ, không thay DB, không tạo link công khai, không sao file khách thật. Drive là nơi chính; người dùng vẫn tải file được nếu MEGA lỗi. Tắt bằng cách bỏ `APL_MEGA_MIRROR_PILOT`.

## Cấu hình trong môi trường Staging

- Rclone được cài bằng `packages.txt`. Quản trị viên tạo remote **aplmegaqa** loại **mega**, dùng một tài khoản MEGA riêng cho QA. Cấu hình trực tiếp trong kho bí mật của môi trường, không nhập qua chat, không commit, không đưa thông tin đăng nhập lên log.
- Giữ nguyên các thư mục `database`, `storage` và `versions`. Từ tài khoản chủ sở hữu, đối chiếu mã thư mục của đúng thư mục Staging đã được duyệt, rồi lưu mã đó dưới tên `APL_MEGA_STAGING_FOLDER_ID`. Trước khi bật cờ, kiểm tra chỉ có một thư mục `STAGING` ở đúng vị trí và tài khoản dịch vụ nhìn thấy cùng mã. Pilot từ chối thư mục trùng tên khác mã, trùng tên nhiều lần hoặc thiếu mã. Với thư mục được chia sẻ vào tài khoản QA, không tạo một cây cùng tên trong tài khoản đó nếu backend hiện tại không thấy thư mục gốc; cần xác nhận giải pháp kết nối theo mã thư mục. Không tạo link công khai. Chỉ sau các kiểm tra trên mới đặt `APL_MEGA_MIRROR_PILOT = "1"`. [Tài liệu backend](https://rclone.org/mega/) và [Secrets trên Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).
- Chưa bật ở Main. Với pool nhiều worker hoặc yêu cầu tự thử lại sau khi restart, phải có hàng chờ bền và khóa liên tiến trình; pilot thử trực tiếp, không có cam kết tự retry. File trùng tên khác SHA-256 báo xung đột, không ghi đè.

## Nghiệm thu

1. Dùng báo giá mẫu riêng, chọn ngày nghiệp vụ khác tháng hiện tại. Bấm xuất thật, tải Excel/PDF, kiểm cùng cấu trúc thư mục và tên ở hai kho.
2. Tải file từ MEGA qua quyền của tài khoản QA. So SHA-256 từng file với bytes ERP xuất. Xuất lại *cùng bytes* phải trả “Đã có bản sao khớp”; tồn tại đúng một file mỗi tên. Không đồng nhất “tái tạo PDF” với cùng bytes.
3. Ngắt kết nối test: Drive và tải tay vẫn hoạt động, không hiện báo MEGA thành công. Kiểm quyền bên ngoài không vào được thư mục.
4. Kiểm một khách khác không phát sinh bản sao; lúc chưa cấu hình, luồng Drive hoạt động như cũ.
5. Trước khi nhân sang PO, BBGH, chứng từ và Main, cần kiểm hết các luồng xuất, xử lý ghi đè có phiên bản, giới hạn file, báo trạng thái riêng theo từng kho và mở file/thư mục có quyền.
