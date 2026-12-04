# HANDOFF 04/12/2026 – Màn kết quả 🔍 gọn theo luồng

**Mục tiêu** (anh Alex): màn kết quả ô 🔍 (vd HEL-3R9GS) loạn – 2 cột lệch, tiêu đề khối bị bảng che, dòng trống thừa, cột rỗng, dòng "HANA" như lặp.

**Đã làm** – PR #518 (staging) / #519 (main). Backup: backup/main-truoc-ket-qua-tim-gon-20261204, backup/staging-truoc-ket-qua-tim-gon-20261204.
- `erp_search_view.py`: `TYPES` xếp theo luồng BG → PO khách → PO NCC → Tracking → Hóa đơn/chứng từ → Kho → Sửa chữa → Dự án → Chi phí → Master. Thêm `view_row`/`view_table`: cột Số / mã · Khách / NCC · Nội dung, không lặp chữ giữa cột, gộp dòng trùng, ẩn cột trống.
- `streamlit_app.py` `render_gsearch_results`: 1 cột; tiêu đề + nút "Mở danh sách ▸" trong `st.container(horizontal)` (`gs_head_i`); bỏ `_gs_view_row`. `_wrap_rows` nhận `_crm_fit=True` → row 36px, cao = (n+1)*36+3 (không thêm dòng trống). Bảng item (render_item_history) cũng dùng `_crm_fit`.
- Gốc dòng "HANA": bản ghi crm_po_files / crm_supplier_payments không có số trong nhãn → nay hiện "File PO · <file>", "Thanh toán NCC · Đã trả" + số PO khách.
- Gốc tiêu đề bị che: stMarkdownContainer có margin-bottom −14px → tiêu đề dùng div padding-bottom 14px.

**Nối/kiểm conflict**: giữ rule "mỗi lúc 1 màn" (gs_mode tab/full/open, #471/#472), popup mở kết quả (#463–#482) không đổi; `_gs_table_pick` nhận danh sách entry sau gộp nên chỉ số dòng khớp.

**Test**: tests/test_search_view.py (+test_flow_order, test_view_table_no_repeat_no_empty_col), tests-erp/test_sti_reference_visual_100.py, tests-audit/e2e_o_tim_chung/apptest_o_tim_chung.py, tests-audit/e2e_mo_ket_qua_tim_20261128/apptest_mo_ket_qua.py → đạt. Ảnh thật: `streamlit run tests-audit/e2e_ket_qua_tim_gon_20261204/serve.py --server.port 8599` + `node robot.js anh.png [rộng] [nav]` (ảnh truoc/sau/sau_po/sau_390 trong thư mục đó).

**Lưu ý**: `_crm_fit` cố định 1 dòng/ô (chữ dài cắt ≤90 ký tự) – chỉ dùng cho bảng tra cứu ngắn.
