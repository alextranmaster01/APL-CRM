# HANDOFF 17/11 – Áp màu công đoạn cho mọi bảng và thanh

## Yêu cầu anh Alex
Ảnh chi tiết PO trong Quản lý PO (bảng item, thanh 8 bước, nút, gợi ý kênh NK, bảng Sửa PO) chưa có màu như yêu cầu 16/11. "check all tab rồi cái nào có thể apply thì apply hết".

## Đã làm (streamlit_app.py)
- `STEP_STAGE` (8 bước → công đoạn), `STAGE_RGB`, `stage_chip(name, extra)` (chip khối nổi giống thang màu).
- `po_stage_colors()` memo 1 lần/lần chạy (`_RUN_CACHE["_stage_colors"]`) → trước đây mỗi bảng tô màu tính lại; nay nhanh hơn, 0 gọi DB thêm.
- `po_tint(df, po)`: bảng con của 1 PO mang màu công đoạn của PO đó. `_num_fmt`: Styler làm mất column_config format → tự định dạng 1,234,567 (số lẻ 2 chữ số), None → trống.
- `po_stage_style`: ô chứa nhiều PO ("A, B") lấy PO đầu có màu; tự định dạng số.
- `po_flow_bar`: mỗi bước màu theo công đoạn (xong = gradient đặc, đang làm = đặc + viền sáng / đỏ nếu trễ, chưa tới = nhạt viền đứt, bỏ qua/không cần = xám); thanh % màu công đoạn hiện tại; chip "Hàng về · đang ở Tracking" cạnh Tiến độ. Áp ở Quản lý PO, hồ sơ PO, Việc của tôi (peek).
- Chi tiết PO (Quản lý PO): bảng item, matching PO NCC, chi tiết dòng PO NCC, Hóa đơn·thu tiền, bảng PO NCC đang chọn.
- `po_items_table(..., po=)` (hồ sơ PO, Việc của tôi peek).
- Sửa PO khách: data_editor không tô dòng được (Styler chỉ áp cột khoá) → khung bảng (`st.container(key="po_edit_tint")`) viền màu công đoạn khi sửa PO đã lưu.
- Thêm màu: Tracking › theo dõi PO (`render_po_follow` bảng Số PO + bảng tracking liên quan), tờ khai (`render_customs_decl`), QC lỗi (`render_qc`), Hóa đơn › công nợ đang mở + ✅ Đã thu xong + Phiếu thu + ⚡ Giao gấp, Trả NCC › đã trả, Việc hôm nay › trả NCC sắp tới hạn, hộp chọn PO (`po_dialog`), 🔍 tìm chung › Dữ liệu liên quan.
- Thang màu (legend) chỉ hiện 1 lần/nhóm trang: "trk" Tracking, "hd" Hóa đơn, "work" Việc. Bảng con chi tiết PO không lặp thang màu.
- docs/HUONG_DAN_SU_DUNG.md: đoạn màu thanh 8 bước.

## Không tô (đúng quy tắc anh chốt 16/11)
Kho, Master data, Chi phí, Dashboard, Dự án (luồng riêng, không phải công đoạn PO), Đã xoá (PO đã xoá không có công đoạn), Tuổi nợ (theo khách).

## Kiểm chéo
- Không thêm gọi DB; `po_stage_colors` nay tính 1 lần/lần chạy.
- Styler bọc data trong st.dataframe vẫn chạy với on_select/selection_mode (Quản lý PO, po_dialog, tìm chung) – e2e tick/chọn PASS.
- PO không có công đoạn (vd PO NCC mồ côi) → bảng trơn như cũ.

## Test
- tests-audit/test_mau_cong_doan.py (mới, 3 ca). pytest tests-erp + tests-audit: 3977 PASS (1 lỗi do clone shallow: test_backup_reference_is_an_ancestor).
- e2e: e2e_cong_doan ALL PASS, e2e_kenh_nk PASS hết, robot chụp Quản lý PO/Tracking/Hóa đơn/Việc của tôi/PO NCC không lỗi Python.
- e2e lỗi CÓ SẴN (cả trên main cũ, không do đợt này): e2e_thanh_8_buoc "PO khách (đang làm) chỉ còn 1 PO" (kỳ vọng cũ trước quy tắc hiện đủ 16/11), e2e_bien_ban (locator Tracking cũ), e2e_sua_po_chi_phi (không tick PO trước khi Sửa – quy tắc tick mới mở 15/11). Đã báo coordinator.
- Ảnh: /mnt/project-files/audit/mau_cong_doan_20261117/ (truoc_sau_chi_tiet_po.png …).

## Lưu ý lần sau
- Bảng mới có cột PO → bọc `po_stage_style(df, (cột PO,), legend="<nhóm>")`; bảng con 1 PO → `po_tint(df, số PO)`.
- data_editor: không tô dòng; dùng khung màu như `po_edit_tint`.
