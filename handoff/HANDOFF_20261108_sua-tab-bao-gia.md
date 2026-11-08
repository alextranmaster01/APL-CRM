# 08/11 – Sửa tab Báo giá: bấm ô Tên hạng mục bị treo (PR #201)
**Triệu chứng (anh Alex):** bấm ô trong bảng báo giá, cả trang treo (không cuộn được) một lúc rồi mới bôi đen/copy được.
**Nguyên nhân:** `grid_focus_keeper()` (JS, streamlit_app.py) mỗi pointerdown/keydown/scroll/wheel quét mọi div trong bảng + đọc scrollWidth → ép tính layout cả trang; scroll bắn liên tục → nghẽn. Server không chạy lại khi bấm (đã đo: 0 frame websocket).
**Sửa:** `scrolls()` chỉ lấy `.dvn-scroller`; scroll/wheel gom 1 lần/khung hình; listener passive; console.warn `[crm-grid]` khi >50ms; khoá `__crmGridKeeperV3` (tab cũ cần F5).
**Liên động:** hàm dùng chung mọi bảng (Báo giá, PO, Kho, Tracking…); giữ chức năng cũ: giữ cuộn/ô sau khi sửa (đã test).
**Test:** robot /tmp scratch j.js (Playwright, staging, audit_gd): 4/4 PASS. pytest tests-erp 3517 pass; test_financial_immutability lỗi sẵn (cũng lỗi trên code cũ).
**Còn dở:** mỗi lần sửa ô bảng báo giá chạy lại 2 lượt (quote_sync → st.rerun) – có thể bỏ 1 lượt nếu anh còn thấy chậm.
**Backup:** /mnt/project-files/backup/staging_*_truoc-sua-treo-bam-o/.
