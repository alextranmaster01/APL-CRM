# APL CRM — ERP SIMPLE WORKFLOW V2 — 02/11/2026

## Mục tiêu & ranh giới
- Người mới thấy công việc cần làm, hạn, rủi ro, nút **Mở đúng nghiệp vụ**; không có hai nơi chốt cùng một giao dịch.
- Dữ liệu không được tự đánh dấu “đã đủ / đã xong” khi thiếu bằng chứng hoặc không đọc được bảng.
- Không thay đổi cấu trúc SQL, công thức giá, tỷ giá, thuế, lợi nhuận, công nợ, hạn trả và thuật toán tài chính.
- Giữ `.streamlit/config.toml` / theme hiện tại. Không đổi tên bảng, không import lại dữ liệu.

## Các thay đổi mới
1. `Trung tâm công việc`: bổ sung kiểm tra **PO chưa có hạn giao**, **trả NCC quá hạn, sắp đến hạn, chưa có lịch / chưa xác minh đã trả**, **công nợ khách thiếu hạn/thiếu ngày thu**, **chứng từ giao/hoá đơn chưa kiểm chứng**, **hồ sơ nhập khẩu đang xử lý HQ còn thiếu hoặc chưa liên kết tờ khai**.
2. Năm bộ lọc: Tất cả / Đặt NCC / Giao hàng / Chứng từ & Tiền / Nhập khẩu. Ưu tiên cao nhất luôn ở trên. Cảnh báo chỉ để đọc, không tự ghi dữ liệu.
3. Mỗi thẻ công việc chỉ có **một nút mở đúng tab nghiệp vụ**, full-width cho thao tác cảm ứng; hiển thị bước tiếp theo bằng tiếng Việt.
4. Checklist 5 bước dành cho người mới nằm trong màn hình chính; 13 bước cũ giữ ở phần mở rộng.
5. `Tracking › Đếm ngược`: chỉnh hạn giao trong bảng **chưa lưu ngay** — phải bấm nút Xác nhận lưu. Giao cả PO không còn được tick sẵn; mặc định chỉ giao những item đã chọn.
6. `Quản lý PO`: diễn đạt đúng thao tác lưu trữ. RPC hiện có **thực sự xóa các dòng hoạt động rồi giữ snapshot trong `crm_po_archive`**. Phải xem cảnh báo + mật khẩu + tick xác nhận. Không gọi đây là chỉ ẩn hiển thị.
7. Dashboard xóa điểm quản lý PO trùng; quản lý PO tập trung 1 chỗ. Những đường tắt trạng thái bypass QC/chứng từ bị khoá ở Streamlit và Vercel; đồng bộ quyền thao tác.
8. Các nút đã xử lý đưa người dùng đến hướng dẫn đúng tab. Không mở thêm bảng/chức năng nhập liệu trùng.

## Các file cần thay vào repository (từ PATCH ZIP)
```text
streamlit_app.py

erp_control_center.py
erp_workflow.py
erp_guardrails.py
web/lib/progress.ts
web/app/(app)/progress/page.tsx
```
**Quan trọng:** thay các file giữ nguyên cây thư mục; KHÔNG chỉ thay `streamlit_app.py`. Không thay source `web/` nếu dùng bản Streamlit riêng mà muốn giữ Vercel chưa cập nhật; nếu cả 2 cùng dùng Supabase thì cần đồng bộ hạn chế cập nhật nhanh ở web để tránh đường tắt.

## Triển khai an toàn
1. GitHub tạo nhánh `staging` từ đúng commit production hiện tại.
2. Streamlit staging phải trỏ về **Supabase staging**; đảm bảo bảng dữ liệu staging không chứa thông tin bí mật của production.
3. Thay các file như trên; không chạy SQL mới, không sửa secrets production.
4. Kiểm tra cổng ứng dụng, đăng nhập mỗi vai trò; vào `Trung tâm công việc`, kiểm tra thông báo đọc lỗi nếu chưa có bảng SQL.
5. Kiểm tra 4 kịch bản: PO quá hạn / PO thiếu ngày, chứng từ nhập khẩu thiếu trường, PO đã giao thiếu BBGH & invoice file, lịch trả NCC quá hạn / chưa có UNC.
6. Kiểm tra thao tác sửa hạn (phải bấm Lưu), giao một item (không chốt cả PO), chốt giao có bằng chứng, phiếu HĐ / thanh toán, lưu trữ và khôi phục PO test.
7. Trên desktop và Android, kiểm tra từng nút không chạy sang nhầm PO; kiểm tra layout điện thoại không che nút xác nhận.
8. Chỉ chuyển sang production sau khi có biên bản nghiệm thu staging và backup.

## Test ở bản này
```bash
python -m py_compile streamlit_app.py erp_workflow.py erp_guardrails.py erp_control_center.py
python -m unittest discover -s tests-erp -v
```
Kết quả offline: **19/19 bài kiểm thử thành công**, bao gồm kiểm định AST hash 23 hàm tài chính với mã nguồn ZIP gốc ngày 01/11/2026. Chưa khẳng định đã chạy live với Supabase/Google Drive trên staging, chưa chạy build Next.js vì môi trường kiểm thử không có `web/node_modules`.

## Các rủi ro nghiệp vụ CHƯA sửa (không thể nói '0 lỗi' ở bản này)
- `crm_po_follow` và `crm_tracking` có thể chưa thống nhất trạng thái 100%; một số tab cũ vẫn dùng bảng riêng. Trung tâm gom cảnh báo nhưng chưa có RPC chuẩn hoá trạng thái thống nhất.
- `crm_archive_po` đang xóa các dòng hoạt động trước khi lưu vào bảng archive trong một DB transaction; cần review khả năng khôi phục các mối liên kết/phát sinh bảng mới (Loan, dịch vụ, thuế...) trước khi cho phép lưu trữ hàng loạt.
- Luồng chỉnh PO khách có đường `DELETE` rồi `INSERT` các dòng trong code cũ; chưa chuyển sang transaction nguyên tử. Không được coi thao tác là an toàn khi mạng đứt.
- Chưa có xác minh lịch cảnh báo đẩy ra Telegram khi **không ai mở ứng dụng**; các cảnh báo trên giao diện không đủ để cam kết không bao giờ trễ đơn. Cần kiểm thử việc gửi/nhắc lại/escalation ở staging.
- Thiếu bằng chứng nhập khẩu không thể tự suy luận từ PO NCC chưa đánh dấu loại nhập khẩu. App chỉ cảnh báo dựa trên kiện hàng ở phase HQ và tờ khai đã ghi; các trường hợp không có record phải kiểm tra bằng nghiệp vụ.
- Cảnh báo hồ sơ hiển thị **chưa xác minh**, không thay việc kiểm tra pháp lý invoice, packing list, CO/CQ, giấy phép đặc thù theo từng lô hàng.
- Bộ test offline không bao trùm toàn bộ tương tác Streamlit, không xác nhận giao diện thật mọi kích thước màn hình, cũng không thay được test liên động hệ thống trên staging.

## Rollback
Revert commit patch trên nhánh staging hoặc production (sau khi đã có rollback plan). **Không xóa hoặc reset database**. Giữ snapshot trước triển khai, không trộn bản vá này với thay đổi SQL đang thử nghiệm.
