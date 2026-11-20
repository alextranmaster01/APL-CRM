# HANDOFF 20/11/2026 – Hiện lại biểu tượng Running vàng
**Mục tiêu:** mọi tab, khi bấm lệnh và đang chạy, phải thấy người chạy Running vàng ("Stop · Đang chạy…") ở đầu trang.
**Nguyên nhân:** `.streamlit/config.toml` `[client] toolbarMode="minimal"`. Streamlit 1.52 ở minimal chỉ vẽ thanh trên (chứa stStatusWidget) khi có mục menu từ app hoặc từ Cloud (Share/☆). App không khai menu_items → Cloud không gửi nút là mất luôn Running. Không phải do CSS (#319/#325/#318/#342 không liên quan).
**Đã làm:** streamlit_app.py `st.set_page_config(..., menu_items={"About": "APL CRM"})`; test tests-erp/test_running_icon_visible.py. Staging PR #345, main PR #347 (merged 96ca89f). Backup: backup/main-truoc-hien-running-20261120 (8a0148c), backup/staging-truoc-hien-running-20261120 (b3aa58b).
**Test:** serve_cham.py chạy KHÔNG override toolbarMode (dùng config thật) → trước sửa không có stStatusWidget; sau sửa 13/13 tab menu trái hiện Running (1280x577, vị trí 1046,10). Bố cục không đổi.
**Lưu ý:** test chụp Running trước đây dùng `--client.toolbarMode viewer` nên che mất lỗi → bỏ override khi test. Không xoá menu_items khi còn toolbarMode=minimal (test sẽ đỏ).
