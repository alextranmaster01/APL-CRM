# HANDOFF 27/11 – Đánh số PO NCC (task #566 = PR #416, CHỈ STAGING)

**Mục tiêu (anh Alex 27/11):** PO NCC mới có số `<mã kín khách>-<nhóm số PO khách>-<mã kín NCC>-<i>/<n>-<dd/mm/yy>` (vd `HS-2611-38-SKM482-1/2-27/11/26`); PO NCC đã có số giữ nguyên. Mã kín khách = crm_customers.cust_code (thiếu → báo lỗi, staging+main đủ 100%).

**Đã làm (PR #416 merge vào staging d22ebe0, backup `backup/staging-truoc-so-po-ncc-20261127` = 2bb5c33):**
- `supplier_po_reference.py`: `numeric_customer_po` giữ các nhóm toàn số + gạch nối, bỏ nhóm có chữ (anh Alex 27/11: HP-APOLLO-2611-38 → 2611-38, HMV2-261123-02 → 261123-02; chỉ có nhóm dính chữ → lấy phần số; không có số → báo lỗi), `supplier_po_intro` (Service → "please help me repair", Service+hàng mới → "Please help me order and repair", còn lại/trống → "Please help me order"), `supplier_po_refs(start,total)`, `parse_supplier_po_ref`.
- `streamlit_tab_po.py`: `check_customer_payment` → `prepare_supplier_pos` (kiểm hết TRƯỚC khi ghi) → `create_supplier_pos`. NCC đã có số giữ số; NCC thêm sau lấy số tiếp theo (không đánh lại số cũ, bỏ cảnh báo "đánh lại thứ tự").
- `streamlit_app.py`: `pn_parse`, `pn_find`, `ncc_children`, `is_ncc_of`, `po_ncc_matching`, `bill_candidates`, `ncc_parent_po` hiểu số mới (bill/email dò được số mới, không nhầm PO khách theo tiền tố).
- Claude sửa thêm (27/11) 3 chặn của Codex: PO khách nhiều dãy số (7/17 PO thật trên main bị chặn), Service+hàng mới, thêm/bỏ NCC sau khi cấp số.

**Quyết định anh Alex:** 27/11 main OK, KHÔNG động main; đổi số PO NCC chỉ staging, lên main phải anh duyệt riêng. Lấy số PO khách: chỉ nhóm toàn số, không lấy chữ để không lộ tên khách (PR sau #416).

**Test:** pytest tests-erp tests tests-audit: 4.302 PASS, 1 FAIL do clone nông (test_backup_reference_is_an_ancestor…, staging cũng vậy). 4 bước AppTest của CI PASS. `python tests-audit/apptest_supplier_po_reference.py` PASS. CI GitHub KHÔNG chạy được: tài khoản GitHub lỗi thanh toán/hết hạn mức Actions.

**Còn dở:** test bấm thật trên app staging (apl-crm-test.streamlit.app) chưa làm: cloud không vào được streamlit.app, máy anh offline nên không lấy được key staging. Phiên test `claude_test` đã tạo trên staging (hết hạn 28/11).

**Lưu ý:** mã NCC staging (01APTC, 03KAMI…) khác mã kín main (S+2 chữ+3 số). Tên file/Drive dùng `safe_fname` (số có dấu "/").
