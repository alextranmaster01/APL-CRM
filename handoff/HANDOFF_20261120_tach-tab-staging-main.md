# HANDOFF 20/11/2026 · Đưa code tách tab (GPT) lên staging rồi main

## Mục tiêu
Áp bản GPT tách `streamlit_app.py` theo tab (file `/mnt/project-files/APL-CRM-streamlit-offline.7z`, giữ nguyên làm bản gốc) lên staging, test thật, rồi main. Không test trên main.

## Đã làm
- Backup: `backup/main-truoc-tach-tab-20261120` (= main b53de20), `backup/staging-truoc-tach-tab-20261120` (= staging 91e0e62).
- Nhánh `tach-tab-20261120` (từ main): lấy `streamlit_app.py` + 14 `streamlit_tab_*.py` của bản GPT/main. File khác giữ bản repo, vì zip GPT lấy TRƯỚC #335 (erp_customs_profit/valuation/expenses + 2 test cũ hơn). #332, #335, #336 còn đủ.
- Nhánh `staging-tach-tab-20261120`: merge nhánh trên vào staging. Xung đột duy nhất là khối `if t5:`; hunk staging "đợt giao hàng" (`table_has_col("crm_delivery_batches")`) chuyển vào `streamlit_tab_tracking.py` + thêm tham số `table_has_col`.
- KHÔNG lấy bản staging của GPT: nó dựa trên 12d0855 + thay đổi cục bộ chưa commit (khôi phục báo giá trong crm_recovery*.py) và thiếu #335.
- Test đọc mã nguồn (16 file) đổi sang đọc gộp `streamlit_app.py + streamlit_tab_*.py`; `test_dashboard_staging` đọc `streamlit_tab_dashboard.py`.

## Kiểm tra / nghiệm thu
- Ghép ngược AST (`inline_check.py`, xem dưới): ghép module vào lại = bản gốc, chỉ khác vị trí `issue_changes`/ISSUE_* (vào module Issue) và 5 hàm repair (lồng trong module Repair; không nơi nào khác dùng).
- symtable: không thiếu tên (NameError), không biến cục bộ nào mà code sau cần; Báo giá/PO chạy bằng globals của app, `_render` không có biến cục bộ.
- pytest tests-erp tests tests-audit: main 224 đỏ trước = 224 sau; staging 226 trước = 226 sau, 0 lỗi mới.
- Chạy app thật (streamlit run, Supabase staging qxmm…) bản cũ vs bản tách, đăng nhập audit_gd, mở 16 trang + bấm mọi tab con: chữ trên trang giống hệt 16/16, không exception. Lỗi "Không thể xác thực Google Drive" ở Hóa đơn có ở cả 2 bản (container không có Drive).
- Chưa thử thao tác ghi thật (lưu/xoá) trên staging; GPT đã test ghi bằng dữ liệu RAM.

## 14 điều kiện
Nhánh riêng ✓ · chỉ di chuyển code ✓ (AST) · CI: test không đỏ thêm ✓ (vẫn đỏ sẵn, xem dưới) · backup ✓ · handoff ✓ · reload module ✓ (`reload_changed_modules` quét mọi .py cùng thư mục) · giữ key widget ✓ (AST y nguyên) · cache ✓ · file lõi không import tab ✓ (chỉ streamlit_app import) · không đụng SQL ✓ · test app thật ✓ · không sửa song song ✓.

## Việc còn dở / lưu ý
- Test đỏ có sẵn đã sửa (nhánh sua-test-do-20261120): accordion (bảng kiện giờ là action_grid `prefix+'_overview_grid'`, vẫn cao theo số dòng); erp_workflow (Thanh toán chọn bằng bảng tick, focus `kind=payment` chọn sẵn đúng 1 dòng); sti_reference (đăng ký hàm đổi 18–20/11, SOURCE gộp tab, TREE riêng app); staging: test_hs_suggest viết lại theo luồng tra HS mới (biểu thuế nội bộ, không Gemini) + SỬA LỖI THẬT erp_hs_suggest: bấm "Nhập / sửa thủ công" khi còn kết quả tra cứu thì gõ 1 ký tự là mất ô nhập (nay ẩn kết quả khi nhập tay). Toàn bộ 4243 test xanh.
- Nhánh `codex/quote-revision-trash-staging` (GPT/anh, làm trên bản trước khi tách): khi merge phải chuyển các hunk nằm trong khối tab sang đúng `streamlit_tab_*.py` (+ thêm tham số nếu dùng tên mới). Claude không động vào nhánh này.
- Từ nay sửa tab nào thì mở `streamlit_tab_<tab>.py`. Thêm tên dùng mới trong tab → thêm tham số `def render(...)` + truyền ở chỗ gọi trong streamlit_app.py (Báo giá/PO dùng globals, không cần).
- Test kiểu đọc mã nguồn mới: đọc gộp app + streamlit_tab_*.py.
- Công cụ kiểm: `/mnt/project-files/handoff/tach_tab_20261120_tools/` (inline_check.py, scope_check.py, crawl.py).
