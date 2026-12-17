# APL ERP – Web Grid (Chặng 2)

Mở: chạy `backend_api\START_API.bat` rồi vào http://127.0.0.1:8000/ (tự chuyển tới /grid/).

- Tab Báo giá: lưới kiểu Excel (bôi đen vùng, Ctrl+C / Ctrl+V nhiều ô từ Excel, double-click để sửa, gõ công thức `=BUY*1.3`).
  Mỗi lần sửa -> /api/quote/calculate (quote_calculate + estimate_after_tax gốc). Mở báo giá cũ từ crm_quotations_log. Xuất Excel/PDF theo form QUOTE-<pháp nhân>.
- Tab Quản lý PO: danh sách PO (db_customer_orders), bảng chi phí (crm_shared_history.full_data), tính lại bằng /api/po/calculate, Lãi thực = /api/cost-recalc/snapshot, File PO chuẩn.
- Giao diện KHÔNG tự tính công thức nghiệp vụ; chỉ đọc DB (PostgREST :3000, GET). Chưa ghi/lưu vào DB.
- Thư viện lưới: Tabulator 6.3.1 (MIT) để sẵn trong vendor/ – chạy offline.
