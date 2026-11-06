# HANDOFF 06/11/2026 – Kiểm toán toàn bộ code & dữ liệu (Streamlit staging)
**Mục tiêu (anh Alex):** kiểm toán APL-CRM theo master prompt (dữ liệu → nghiệp vụ → tin cậy → bảo mật → hiệu năng → UI), sửa lỗi P0/P1 trên staging, có bằng chứng. Phương án B (Supabase staging), khoảng 250 test thật + property test.
**Báo cáo đầy đủ:** audit/BAO_CAO_KIEM_TOAN_20261106.md (01–08). Bằng chứng: audit/evidence/.

## Quyết định của anh Alex
- Chỉ làm Streamlit; không động main; được tự merge vào staging nhưng phải backup trước ("hàng của GPT lúc trước" = backup/hang-cua-GPT-luc-truoc-STAGING-20261106).
- Sửa gì cũng phải kiểm chéo liên động các tab. Nguyên tắc: một dữ liệu gốc, truy vết được (giá vốn item, phí NK theo dòng tờ khai, PO khách ↔ PO NCC, công nợ).

## Đã sửa (streamlit_app.py, po_quote_identity.py)
po_profit_actual (P1 tính trùng thuế/cước, PO NCC dùng chung); db_replace_rows + save_declaration + lưu PO khách/NCC/chi phí ghi trước xóa sau (P1 mất dữ liệu); _po_save_lock (2 người lưu cùng PO); safe_math_eval strict; allocate_freight phần dư lớn nhất; record_quote_wins gộp item; receivable_aging cột "Chưa có hạn TT"; _rank chặn NEW/USED, ORIGINAL/COPY; plan_quote_save không phân biệt hoa/thường; db_insert_each; escape tên dự án.
tests-erp/test_financial_immutability.py: thêm APPROVED_STAGING_CHANGES (3 hàm, kèm lý do), các hàm tài chính khác vẫn bị khóa.

## Kiểm chéo liên động (nơi gọi → kết quả)
po_profit_actual → report_data (Báo cáo quản trị): tổng lãi thực khớp tổng thuế tờ khai. eval_cell_formula → 5 nơi gọi đều đã xử lý None. record_quote_wins → Lưu PO + nút Ghi TRÚNG ở Lịch sử BG. plan_quote_save → Lưu BG + Nhập BG hàng loạt. receivable_aging → aging_digest (Telegram) + render_aging. match_quote_line → 4 chỗ Nhập PO. allocate_freight, match_quote_line có bản sao ở web/api (web ngừng, KHÔNG sửa → 2 bản lệch nhau).

## Cách test
- `python -m pytest tests-audit -q` → 294 PASS + 1 xfail (SP09 chờ anh quyết).
- `python -m pytest tests-erp -q` → 101 FAIL có sẵn (test giao diện so AST cũ, đã báo thread giao diện).
- Staging thật: tạo ~/.streamlit/secrets.toml (environment="staging", [supabase] key staging, [google_oauth] giả, auto_image=false) → `AUDIT_PW=... python tests-audit/staging_apptest_smoke.py` (56 ca) và `python tests-audit/staging_db_write.py` (9 ca, tự dọn AUDIT).
- 4 user audit_* trên staging (mật khẩu ở scratchpad phiên này); xóa nếu không cần nữa.

## Còn dở / cần anh quyết
AUD-P2-10 Pillow 13; P2-12 + mục 08 (dòng tờ khai ↔ dòng PO NCC, item_landed_cost, khóa ngoại, view đối soát công nợ); P2-14 po_follow không xóa dòng PO đã bỏ; P3-16 điều khoản >100%; anon key để kiểm RLS; Playwright cho luồng nhập liệu.
