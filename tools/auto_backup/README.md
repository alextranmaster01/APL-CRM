# APL Auto Backup

Backup Supabase + Google Drive (cây thư mục CRM `root_folder_id` + Sheet "TC -Part Order") về máy, 5 phút/lần, **chỉ khi có thay đổi**. Chỉ đọc nguồn, không ghi/xoá gì trên Supabase/Drive.

- Supabase: hàm `apl_backup_fingerprint()` (sql/20261122_backup_fingerprint.sql) trả số đếm insert/update/delete từng bảng → chỉ tải bảng có số đổi, so hash nội dung rồi mới ghi. Chưa chạy SQL thì tải đủ tối đa 1 lần/giờ.
- Drive: lần đầu chụp toàn bộ cây; sau đó dùng Drive Changes API, chỉ tải file mới/đổi. Sheet/Doc xuất .xlsx/.docx.

## Cài (Windows)
`powershell -ExecutionPolicy Bypass -File tools\auto_backup\install_windows.ps1` → dán Secrets Streamlit vào `%USERPROFILE%\APL_Backup\secrets.toml`. Tự chạy ngầm mỗi lần đăng nhập (shortcut trong Startup).

## Dữ liệu (`%USERPROFILE%\APL_Backup\data`)
- `supabase/latest/<bảng>.json.gz` bản mới nhất; `supabase/history/<giờ>/` bảng đã đổi ở lần đó.
- `drive/latest/...` bản sao Drive; `drive/versions/<giờ>/` bản cũ trước khi bị sửa; `drive/deleted/<giờ>/` file đã xoá trên Drive.
- Lịch sử giữ `keep_days` (mặc định 30 ngày). Log: `backup.log`, trạng thái: `status.json`.

Gỡ: xoá shortcut "APL Auto Backup" trong `shell:startup`, tắt `pythonw.exe` trong Task Manager.
