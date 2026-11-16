# HANDOFF 16/11 – 🔍 Tra lịch sử mua bán khi tìm item
Backup: /mnt/project-files/backup/main_62fbe98_truoc-lich-su-item/streamlit_app.py

## Yêu cầu anh Alex (16/11, mục 2)
Search 1 item bất kỳ → biết giá mua, trước đây bán cho khách nào, giá bao nhiêu, trong PO/đơn hàng nào.

## Đã làm (streamlit_app.py)
- `item_trade_history(q, groups, purchases, pick)` (thuần): khớp mã (đúng > bắt đầu > chứa) hoặc tên; gộp theo mã (mã rác N/A, none… → theo tên, `ITEM_CODE_JUNK`). Trả items, buys (PO NCC `db_supplier_orders` + "Bảng giá Kho" `crm_purchases`, giá RMB×tỷ giá), sells (dòng PO khách + Kho cũ), mới nhất trước.
- `render_item_history(q)`: khối "📦 Lịch sử mua bán" đầu popover 🔍 (`render_gsearch`): giá mua gần nhất · NCC · ngày; "Đã bán n lần cho m khách · giá gần nhất"; bảng Ngày/Khách/PO khách/SL/Đơn giá; nút "📄 Mở PO …" (≤5 PO, không có cho Kho cũ) → `_gs_pick("po")` → hồ sơ PO; expander "Giá mua (n lần)". Nhiều item khớp → radio chọn item.
- Quyền: giá mua theo `see_cost`, giá bán theo `see_price` (PERMS: Sales có see_cost); Sales chỉ thấy PO khách của mình (MY_CUSTOMERS).
- docs/HUONG_DAN_SU_DUNG.md: thêm mô tả (cho ✨ Ask APL CRM). tests-erp/test_sti_reference_visual_100.py: thêm 2 hàm mới.

## Kiểm chéo
- Dùng chung `cached_po_groups` (cache theo phiên bản bảng) + `fetch_all_rows` → gõ 🔍 không thêm lần gọi DB (đo trong apptest: trước = sau). Không thêm ô tìm riêng (quy tắc #261). Gợi ý nhóm cũ (PO/NCC/HĐ/Khách/Mã hàng/Serial) giữ nguyên bên dưới.

## Test
- tests-audit/e2e_lich_su_item/apptest_lich_su_item.py [snapshot.json] (IH_CODE=mã): 14 kiểm ĐẠT với mẫu và với dữ liệu thật main (chỉ đọc, 16 dòng PO khách/11 PO NCC/11 Kho; mã 258787, XYLANHKH88, 7889). Snapshot ở scratchpad, không commit.
- Ảnh: /mnt/project-files/audit/lich_su_item_20261116/ (serve.py cổng 8597, SNAP=…).

## Lưu ý
- Main hiện mới có 16 dòng PO khách nên lịch sử còn mỏng; dữ liệu lịch sử của David/user khác chưa thấy là việc mục 3 (thread khác).
- Chưa lấy giá từ lịch sử báo giá (crm_shared_history); muốn thêm "đã báo giá cho ai" thì nối vào item_trade_history.
