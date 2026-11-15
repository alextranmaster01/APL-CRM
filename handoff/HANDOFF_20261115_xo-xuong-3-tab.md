# HANDOFF 15/11 – Áp bố cục xổ xuống cho Dự án, Giao nhận, Hóa đơn › Theo PO
Đề xuất + concept: /mnt/project-files/audit/xo_xuong_moi_tab_20261115/ (DE_XUAT.md, concept_4_tab.png). Anh Alex chốt 3 tab, BỎ Dashboard.

## Đã làm (streamlit_app.py, base main de6fcd2)
- Dùng chung `erp_expenses._picked` (tick 1 dòng → bảng chỉ còn dòng đó, ✖ Bỏ chọn/Esc hiện lại); thêm tham số `cfg=` (column_config thêm, vd ImageColumn). Không đổi hành vi tab Chi phí.
- **Dự án** (`if t7:`): bỏ popover "➕ Dự án mới" → hàm cục bộ `_new_prj_form(name0)`; gõ tên/mã chưa có ở ô tìm `prj_q` → form tạo mới điền sẵn tên; chưa có dự án nào thì gõ tên để tạo. Bỏ selectbox `prj_sel` → tick bảng (`prj_pick`, cột đầu = Mã). 5 tab con → 5 mục xổ xuống, chỉ Tổng quan mở sẵn; "Nguồn thực tế" expander lồng → popover. Tạo xong tự chọn dự án mới (`prj_pick__pick`) + xoá ô tìm (`_prj_q_clear`).
- **Giao nhận** (`render_repair_jobs`): bỏ selectbox "Mở phiếu" → tick bảng (`repair_tbl`). Chưa tick thì không hiện form. Gõ serial/số phiếu chưa có → form phiếu mới điền sẵn Serial; không gõ thì công tắc "＋ Nhận hàng mới". Lưu xong chọn đúng phiếu vừa lưu, xoá ô tìm (`_repair_new_close`).
- **Hóa đơn › Theo PO**: cột PO, Còn thiếu đứng đầu; PO thiếu xếp lên đầu; tick PO → expander "📎 Chứng từ còn thiếu · PO x" mở sẵn với form bổ sung (hàm chung `_doc_fill`, dùng cả cho thanh việc focus `f_doc_focus_add`). Đang ở chế độ focus thì không hiện form trùng.

## Kiểm chéo
- Giữ rule tick mới mở / bỏ tick ẩn hết (#257), tự ẩn sau khi xong (#230), focus Bổ sung chứng từ (test_h_login_focus LH06 sửa assert theo hàm `_doc_fill`).
- Không thêm lần gọi DB nào (chỉ đổi cách hiển thị dữ liệu đã đọc).
- tests-erp/test_sti_reference_visual_100.py: thêm `render_repair_jobs`.
- tests-audit/staging_sample_100.py tab_projects đọc bảng Dự án bằng `frames(a,"Mã")` – nay bảng là data_editor, nếu chạy lại trên staging cần đọc `at.data_editor`.

## Test
- pytest tests tests-erp tests-audit/test_*.py: 3994 pass.
- e2e trình duyệt thật: tests-audit/e2e_xo_xuong/ (serve.py cổng 8596 + e2e_xo_xuong.py) 15/15 PASS. Ảnh: audit/xo_xuong_moi_tab_20261115/*.png.
- Lưu ý test: bảng Dự án có cột Ảnh → dòng cao 64px (click_row rh=64).
