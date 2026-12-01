# HANDOFF 01/12/2026 – Master data › GIÁ TARGET

## Mục tiêu (anh Alex)
Tab con GIÁ TARGET giống Giá cũ: upload giá mục tiêu, nhập tay vài item, tra ngay; Báo giá RFQ nhiều item tự khớp giá target.

## Đã làm
- SQL `sql/20261201_gia_target.sql`: bảng `crm_target_prices` (cột như crm_quotations_log rút gọn). ĐÃ CHẠY staging + main.
- `streamlit_tab_master.py`: thẻ hub `targets`; `render_price_history_import(target=True)` dùng chung code Giá cũ (key `tg_*`, lô `TGT-`, tên không ghép khách = giá chung ''); `render_target_table()` bảng sửa (🔍 search_box `md_tgt_q`, thêm dòng = nhập tay `TGT-TAY`, xoá dòng cần mật khẩu del_ok, ⬇ Xuất Excel); Reset `md_tgt`.
- `streamlit_app.py`: `TARGET_TABLE`, `target_price_records` (bọc price_history_records – hàm tài chính KHÔNG sửa, test_financial_immutability), `target_price_index` (giá của khách trước, giá chung sau), `fill_target_prices`; Master data truyền `target_price_records`; reset data chung + sao lưu (tab Người dùng) thêm bảng.
- `streamlit_tab_quote.py` (trước toggle "Giá target"): điền ô Giá target (VND) còn trống theo khoá giá cũ (SKU / mã / tên+quy cách / mã đầu tên); khớp được → tự bật cột + bump editor_ver; xoá tay không điền lại (`_q_tgt_done`).
- `crm_recovery.py`: ROOTS master + `md_tgt`.
- PR #502 staging (CI xanh), #503 main. Backup: backup/staging-truoc-gia-target-20261201, backup/main-truoc-gia-target-20261201.

## Điểm nối / conflict đã kiểm
- Cột "Giá target (VND)"/"Loại giá target" có sẵn trong Báo giá (nhập tay, tra ở Kho) → nối vào đó, không thêm cột mới. Loại giá target để trống khi tự điền.
- Khớp dùng chung price_history_index + find_old_price (như Giá đã báo).

## Test
tests/test_gia_target.py; full 4.356 (staging) / 4.362 (main) pass. App staging thật: upload 3 dòng, nhập lại bỏ trùng, nhập tay 1 dòng, BG khách JMT upload RFQ 4 item → 3 dòng tự điền.

## Lưu ý
- Excel: ô Khách trống lấy theo dòng trên (như Giá cũ, ô gộp). Muốn giá chung: bỏ cột Khách hoặc ghép "— giá chung —".
- Ô Giá target trống hiện chữ "None" trên lưới Báo giá (có từ trước, không do thay đổi này).
- 01/12 chiều: đổi đơn vị giá target VND -> USD (TARGET_PRICE_COL = "Giá target (USD)", định dạng $ 2 số lẻ; cột DB vẫn tên total_price_vnd nhưng giá trị USD). Master data: khách trống hiện "(giá chung)". PR #504 staging/#505 main.
- Dữ liệu test TGT-CLAUDE-* (4 dòng crm_target_prices staging) chưa xoá được (SQL xoá cần anh xác nhận).
