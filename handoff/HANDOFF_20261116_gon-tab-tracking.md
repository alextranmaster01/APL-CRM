# HANDOFF 16/11 – Gọn lại tab Tracking

## Yêu cầu anh Alex
1. 2 ô tìm ("Tìm PO / item / Specs để cập nhật" + "Nhận hàng: gõ số PO NCC") gộp thành 1; gõ part number, PO, name, spec, mã đơn đều ra data liên quan.
2. Bảng Theo dõi full khung như các bảng khác, có nút mũi tên ẩn/hiện.
3. Kiện hàng & HQ, Đếm ngược: bỏ các thanh dài full chiều ngang, thiết kế lại nút/dòng chức năng gọn đẹp.
(Phần Sửa chữa & bảo hành do thread khác làm.)

## Đã làm (streamlit_app.py)
- `_erp_section_fold(label, key, expanded, box=None, short=None)`: có `box` → nút nhỏ ▾/▴ trong 1 hàng (`fold_row(key)`), nhãn ngắn `short`, nhãn dài vào help; state key giữ nguyên `_erp_section_<key>` (focus / one_job / QC tự mở vẫn chạy). CSS `.st-key-crm_fold_on_*` (đang mở: viền + nền xanh), `crm_fold_off_*`, `crm_folds_*`.
- 🚛 KIỆN HÀNG & HQ: 1 hàng 5 nút 📦 Kiện hàng & nhận hàng · 📑 Tờ khai HQ · 🧮 Giá khai HQ · 🔎 Mã HS & thuế NK · 🧪 QC; mục nào mở thì vẽ bên dưới (Giá khai/Mã HS có tiêu đề `sec`). Chưa mở mục nào: "Bắt đầu bằng: …".
- ⏱️ ĐẾM NGƯỢC: 2 nút ⏱️ PO đến hạn (mở sẵn – rule 16/11 danh sách hiện đủ) · 🚚 Biên bản giao. `render_po_follow`: nút nhóm hạn giao (Quá hạn · n …) thành 1 hàng nút gọn `pf_buckets` + "✕ Bỏ lọc"; radio Chưa giao/Đã giao + Lọc khách cùng 1 hàng (`pf_viewbar`, multiselect rộng 320).
- 📦 THEO DÕI: bỏ cột trái + 2 ô tìm. Hàng nút: ▴ 📋 Bảng theo dõi · n PO (ẩn/hiện bảng) · 🚚 Bill / AWB (trước là expander) · chip 🔍 · ✖ Bỏ chọn. Tìm = ô 🔍 chung (`search_box("trk_q")`), lọc bằng `_trk_index` (dòng Tracking + db_supplier_orders theo po_number/customer_po + crm_purchases + db_customer_orders → part no, name, specs, mã đơn, bill; không dấu qua `norm_key`, có `pn_parse` cho số in trên kiện). Bảng full ngang, cao tới 640px. Tick 1 dòng → khung `trk_form` ngay dưới bảng (Trạng thái · ETA · Ngày thực tế cùng 1 hàng). PO NCC (đã đặt) → phần nhận hàng `_trk_receive(pn)` nằm trong form (SL nhận từng dòng + 📦 Xác nhận ĐÃ VỀ KHO, giữ key `btn_rcv_qty`, `btn_rcv_pn`, `rcv_ed_<pn>`). Tìm KHÔNG tự mở form (rule 15/11 tick mới mở).
- Học 1 biết 10: `render_gsearch_results` nay nằm trong khung cố định `gs_results_slot` → bảng kết quả 🔍 hiện/ẩn không đẩy lệch st.tabs (trước: tìm ở tab con Tracking/… thì nhảy về tab đầu) – áp cho mọi trang có st.tabs.

## Kiểm chéo
- Không thêm gọi DB: `_trk_index` chỉ đọc `fetch_all_rows` (cache), chỉ chạy khi có chữ tìm.
- Giữ: pick_view (chỉ còn dòng đã tick, Esc), one_job Tracking, workflow_focus_selection("tracking"), QC tự mở sau nhận hàng (`_erp_section_tracking_qc=True`), chặn chốt PO đã chia kiện (`shipment_order_managed`), màu dòng `po_stage_style` (#304/#305).
- Không dùng `po_search_ui` trong app (tests-erp/test_streamlit_po_search_startup.py).
- docs/HUONG_DAN_SU_DUNG.md mục Tracking + robot chụp lại 4 ảnh (tracking_theo_doi, giao_hang_1/2, hai_quan).

## Test
- tests-audit/e2e_gon_tracking/e2e_gon_tracking.py (Playwright, server tests-audit/e2e_tu_an_sau_xong_viec/serve.py cổng 8591, dữ liệu bản chụp staging TEST-R chép vào tests-audit/realdb – không commit): 41/41 ĐẠT – không còn 2 ô tìm cũ; bảng ≥95% ngang; ▴/▾ ẩn hiện; tìm PO khách/PO NCC/part no/specs/name không dấu đều ra đúng PO; tìm không tự mở form; tick PO NCC → form + nhận hàng → Xác nhận đã về kho → bảng đổi "Hàng đã về kho"; 5 nút HQ cùng 1 hàng, nút ≤320px, mở/đóng từng mục không lỗi; Đếm ngược nút nhóm ≤260px, Bỏ lọc, Biên bản giao.
- e2e_chi_con_dong (Tracking, PORT=8597) PASS. pytest tests tests-erp tests-audit: xem PR.
- Ảnh trước/sau: /mnt/project-files/audit/gon_tracking_20261116/.

## Lưu ý
- tests-audit/staging_full_chain_advance.py: nhận hàng nay đặt `sel_po_act=pn` (không còn `rcv_pn`), gán bill cần `_erp_section_tracking_bill=True`.
- Hàm top-level mới `fold_row` đã thêm vào tests-erp/test_sti_reference_visual_100.py. Muốn gom expander dài ở tab khác thành hàng nút: dùng `fold_row` + `_erp_section_fold(..., box=, short=)`.

## Đợt 2 (16/11 23:51, PR #311)
- Anh Alex: không cần ô tìm riêng trong tab, chỉ ô 🔍 chung góc trên phải ("ô vạn năng", mọi tab 1 hàm). Giữ `search_box("trk_q")` (chip), không thêm text_input.
- Nút ẩn/hiện bảng rõ chữ: "▴ Ẩn bảng PO · n" / "▾ Hiện bảng PO · n".
- erp_global_search.FIELDS thêm `ref_no` (bill_no, decl_no, awb đã có). e2e thêm ca tìm mã bill/AWB (lọc bảng + bảng Kết quả tìm kiếm).
- Lưu ý: tin anh báo "ô search dưới bảng, không có mũi tên" là bản cũ – Streamlit Cloud chưa nạp #310 lúc đó (cần Reboot nếu vẫn cũ).
