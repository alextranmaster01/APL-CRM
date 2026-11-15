# HANDOFF 15/11 – Chuẩn hoá bố cục nút mọi tab + sửa ↻ 🔍 🔔 bấm không ăn

## Quyết định anh Alex
- Bố cục nút làm theo 1 quy tắc cố định, chỉ quy định 1 lần: **docs/QUY_TAC_BO_CUC.md** (đọc trước khi đặt nút ở tab nào).
- ↻ 🔍 🔔 phải bấm lần đầu là ăn.

## Đã làm (streamlit_app.py)
- CSS thanh đầu: `stToolbar` (Streamlit Cloud vẽ Share/☆, rộng 100%, pointer-events auto) phủ trong suốt lên ↻ 🔍 🔔 khi cuộn trang xuống → `pointer-events:none`, chỉ button/a của Streamlit nhận click; nút thanh đầu bỏ translate khi hover.
- Hàm chung: `action_bar(key)` → (trái, phải); `more_menu(box)` → popover ⋯; `page_head(..., both=False)` nay vẽ tiêu đề 1 hàng riêng + thanh hành động (key ASCII tự sinh từ tiêu đề, vd crm_bar_quan_ly_giao_nhan_bao_hanh). CSS `.st-key-crm_bar_*` (8px, nút 36px, phải căn phải, tự xuống hàng).
- Áp: Báo giá (Xoá bảng → ⋯, "Lịch sử báo giá"), Quản lý PO (`render_po_register(bar=)`: tab con + Lọc + Nhập PO mới cùng 1 thanh, Xoá bảng → ⋯), Kho, Tracking (PO cần giao), Dự án + Giao nhận (ô có thì mở vào TRÁI thanh), Master data (thanh mỗi danh mục; Reset toàn bộ → menu trái `sb_danger_tools`).
- Bỏ các cặp `st.columns` tiêu đề|toolbar (gây lệch hàng khi màn hẹp).

## Kiểm chéo
- Không thêm lần gọi DB (apptest_o_tim_chung đếm truy vấn: ĐẠT). Giữ ô 🔍 chung, open_or_new, tick mới mở, xổ xuống.
- Hàm mới đã thêm vào tests-erp/test_sti_reference_visual_100.py.

## Test
- `tests-audit/e2e_bo_cuc/e2e_thanh_hanh_dong.js` (Node Playwright; server serve.py với STREAMLIT_CLIENT_TOOLBAR_MODE=viewer để giả lập thanh Cloud): 13 tab không lỗi, ≤1 nút chính/thanh, nút căn phải, không nút xoá ngoài ⋯, Báo giá 1 hàng nút, ⋯ có Xoá bảng, PO tab con cùng hàng, Lọc mở được, ↻ 🔍 🔔 9/9 điểm bấm trúng sau khi cuộn + bấm 1 lần ăn ngay. ĐẠT. Bản cũ: 3/9 điểm.
- pytest tests tests-erp tests-audit: 3993 pass (test ancestor chỉ lỗi do clone nông trong cloud).
- Ảnh trước/sau: /mnt/project-files/audit/bo_cuc_nut_20261115/.

## Còn / lưu ý
- Tab Chi phí: chờ PR #264 (Đối soát chi phí) merge rồi sắp phần đầu theo action_bar (Năm + Lọc khách trái; nút phải).
- Dashboard chưa đổi (bố cục riêng kiểu thẻ).

## Đợt 2 – tab Chi phí (nhánh claude/bo-cuc-chi-phi, nối sau PR #264)
- erp_expenses.render: `st.header` → tiêu đề crm-sec + ⓘ; hàng Năm/Lọc khách (st.columns lệch, chữ xuống dòng) → thanh `crm_bar_chi_phi` TRÁI: "Năm: …" 150px · Lọc khách hàng · ô chọn khách 360px. Key widget giữ nguyên (expense_year, expense_cus_on, expense_cus).
- Test: pytest 3999 pass, apptest_chi_phi_rev2 FAIL 0, e2e_thanh_hanh_dong ĐẠT. Ảnh audit/bo_cuc_nut_20261115/chi_phi_truoc_sau.png.
