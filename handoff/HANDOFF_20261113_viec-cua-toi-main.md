# 13/11 – Việc của tôi (main): bấm việc thấy ngay item của PO

**Yêu cầu anh Alex:** bấm vào PO bị cảnh báo trong Việc của tôi không thấy chi tiết PO, không biết PO gồm item gì.

## Đã làm (streamlit_app.py, PR vào main)
- `po_items_table(rows, price, ncc)`: bảng item dùng chung (tách từ `po_dossier`). PO khách: Mã/Tên/Specs/SL + Đơn giá/Thành tiền (quyền see_price). PO NCC: thêm NCC + Giá mua/Thành tiền (quyền see_cost).
- `po_items_peek(po)`: tìm PO qua `global_search` (PO khách, hoặc PO NCC → đúng dòng của PO NCC đó + PO khách cha).
- Gắn vào 2 nơi để MỌI loại việc đều thấy item (học 1 biết 10):
  1. `render_progress_update` (việc mở form tại chỗ: Giao hàng, Chuẩn bị giao, Xuất HĐ, Thu/Nhắc thu, Hỏi NCC).
  2. `render_focus_bar` (thanh 🎯 ở trang đích: Đặt NCC, Trả NCC, QC, Bổ sung…). Màn PO NCC đã có bảng item → khung thu gọn; Gọi hỏi lại (báo giá) bỏ qua.
  - Hồ sơ PO (Tạo PO NCC, việc lạ) vẫn dùng tab 📦 Item như cũ.
- Không đổi `my_work_items`/`WORK_ACTIONS`/`compute_alerts`: chỉ thêm hiển thị, không ghi DB.
- `tests-audit/_ramdb.py`: RPC chỉ đọc `crm_recovery_generation` trả giá trị giả (app mới kiểm khi mở).
- `tests-erp/test_sti_reference_visual_100.py`: đăng ký 5 hàm đổi có chủ đích.

## Test
- `tests-audit/apptest_my_work_items.py` (AppTest, đăng nhập audit_gd, dữ liệu bản chụp staging TEST-R 10/11 ở tests-audit/realdb – không commit; cần .streamlit/secrets.toml giả): chọn từng dòng như người dùng, 9 loại việc × tối đa 3 PO = 18/18 đạt: có khung item đúng số PO, đúng số dòng item, không lỗi, không ghi DB.
- pytest tests-audit + tests-erp: 4064 đạt; 1 lỗi chỉ do clone nông (ancestor BACKUP_SHA) – đã kiểm bằng fetch sâu: OK.
- Dữ liệu thật main: bộ phân loại chặn đọc hàng loạt DB main → test bằng bản chụp staging.

## Kiểm chéo
| Sửa | Nơi dùng | Kết quả |
|---|---|---|
| po_dossier → po_items_table | Hồ sơ PO (ô tìm, dialog) | bảng y như cũ |
| render_progress_update | Việc của tôi, Việc hôm nay, chuông | thêm khung item trong form |
| render_focus_bar | mọi trang có _workflow_focus | thêm expander item |

## Lưu ý
- Backup: branch `backup/main-8254eb6-truoc-xem-item-viec-cua-toi`.

## Bổ sung 13/11 (PR sau #228): thanh tiến độ workflow
- Anh Alex: trước bấm PO thấy giai đoạn (đã đặt hàng, đợi giao…), giờ không thấy. Nguyên nhân: không PR nào xoá; việc mở form tại chỗ / trang đích không mở hồ sơ PO nên không có `stage_bar_html`.
- `po_items_peek` thêm "Tiến độ: <giai đoạn>" + thanh 8 bước + cờ cảnh báo (`po_master_of`, cùng hàm với hồ sơ PO). Test apptest 18/18 kiểm cả thanh tiến độ; pytest 4065 đạt.
- Thêm: bước có việc cần xử lý viền đỏ ⚠ + cờ "Việc cần làm: …" (`ISSUE_STAGE` Làm → bước; `open_work_item` lưu `_mw_issue`). Trả NCC không thuộc bước khách → chỉ hiện cờ. Test 18/18 kiểm đúng bước + tên việc.
