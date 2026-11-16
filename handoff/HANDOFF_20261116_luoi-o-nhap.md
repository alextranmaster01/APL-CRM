# HANDOFF 16/11 – Căn hàng lối ô nhập mọi tab

**Mục tiêu (anh Alex):** form Sửa chữa & bảo hành ô dài ngắn lệch nhau (hàng 3 ô, 4 ô, 2 ô) → căn theo 1 quy chuẩn, rà mọi tab.

**Đã làm**
- `erp_grid.py` mới: `grid_row(*spans, n=4, valign, st)` – cột chia theo lưới n cột đều; CSS đặt bề rộng chính xác từng cột (st.columns theo tỉ lệ lệch vài px khi có ô span 2). Marker `<span class="grm-…">` ẩn, không tốn DB.
- Áp cho: Sửa chữa & bảo hành (4×4 + 2 ô), Chi phí › Nhập chi phí (erp_expenses.py, 4 cột: Ngày/Khách/PO/Khoản chi · Nội dung(2)/SL/Đơn giá · Hạch toán/Số bill/Ảnh bill(2)), Thu tiền, Trả NCC trực tiếp, Sổ quỹ ngoại tệ, Biên bản giao hàng (n=3), Tạo mã hàng (n=8), Dự án tạo/sửa (n=3), Chứng từ (n=3).
- docs/QUY_TAC_BO_CUC.md thêm mục 5 "Lưới ô nhập".
- Không đụng Tracking (luồng khác).

**Kiểm conflict/liên động:** chỉ đổi bố cục, giữ nguyên key widget, thứ tự lưu, validate. Chi phí: Khoản chi lên hàng 1 (scope tính sau cat/po như cũ). 4148 test PASS (1 fail sẵn do clone shallow: test_backup_reference_is_an_ancestor). Quét 13 tab + tab con: 0 lỗi.

**Test:** `TZ=ICT-7 streamlit run tests-audit/e2e_luoi_o_nhap/serve.py --server.port 8599 --server.headless true` → `python3 tests-audit/e2e_luoi_o_nhap/e2e_luoi.py`: mép cột khớp ở 1440/1100 (Sửa chữa 5 hàng, Chi phí 3 hàng) + lưu phiếu sửa chữa thật → PASS. Ảnh: /mnt/project-files/audit/luoi_o_nhap_20261116/.

**Lần sau:** form mới dùng `grid_row`, không `st.columns` lẻ trong form.
