# HANDOFF 17/11/2026 – Dán hàng loạt cột NCC (và mọi cột chọn) từ Excel

**Mục tiêu (anh Alex):** Báo giá 100 item phải copy-paste được cột Nhà cung cấp, không bấm chọn từng dòng; áp concept cho tab khác cần tương tự.

## Gốc lỗi
PR #276 đổi cột Supplier thành `SelectboxColumn` → ô chọn chỉ nhận đúng y tên trong danh sách, dán từ Excel (khác hoa thường/khoảng trắng, NCC mới) bị bỏ.

## Đã làm (1 bộ hàm chung, streamlit_app.py cạnh `supplier_options`)
- `pick_col(label, options, help, **kw)`: cột chọn = ô chữ (TextColumn) → Ctrl+V cả cột.
- `pick_index` / `pick_match`: khớp không phân biệt hoa thường/dấu/khoảng trắng/gạch; gõ ≥2 chữ đầu mà chỉ trúng 1 tên → tên đó ("hua" → HUAWEI TECH). Không khớp giữa tên, không đoán khi trùng nhiều.
- `paste_pick(df, {cột: danh sách})`: chuẩn hoá cả cột, KHÔNG khớp thì GIỮ chữ đã dán (không mất dữ liệu), trả danh sách lạ.
- `paste_pick_note(...)`: 1 dòng báo cho cả lô ("🆕 N NCC mới (chưa có trong danh sách): …").
- Áp dụng: Báo giá (NCC, Loại hàng, ĐVT); Quản lý PO › Sửa PO (NCC, Loại hàng, Logo, Khai báo – đổi xong bump editor để bảng hiện tên chuẩn); Dự án › hạng mục (ĐVT); Master data › Mã bí danh (Loại KH/NCC, Khách/NCC).
- Giữ: ô "🏭 NCC cho dòng đã chọn" (tick dòng → chọn từ danh sách/gõ NCC mới) để chọn kiểu dropdown.
- Không đổi: bảng nhỏ nhập tay 1-2 dòng (Trạng thái, Người làm, Vai trò, VAT %…), "Dòng PO NCC" tờ khai, ghép khách import giá cũ (đã tự ghép).

## Test
- `tests/test_paste_pick.py` (100 dòng, NCC mới, TOTAL, không đoán bừa, không còn SelectboxColumn ở bảng nhập).
- e2e `tests-audit/e2e_dan_cot_chon/`: `e2e_dan_100_ncc.py` (serve.py cùng thư mục: import 100 dòng, bấm 1 ô NCC, Ctrl+V 100 tên → khớp Master, NCC mới báo 1 dòng, dòng 100 có NCC) PASS; `e2e_dan_po.py` (serve của e2e_sua_po_chi_phi: dán 2 cột Logo+Khai báo "co logo/dhl" → Có logo/DHL, hết cảnh báo thiếu) PASS.
- Hồi quy: e2e_chon_ncc (sửa kỳ vọng: gõ "hua"+Enter → HUAWEI TECH), e2e_khong_mat_data, e2e_sua_po_chi_phi PASS; tests/ 206 PASS.

## Điểm nối / conflict
- Dữ liệu lưu không đổi kiểu (vẫn chuỗi tên NCC) → PO NCC, Kho, Tracking đọc như cũ. `supplier_options()` dùng memo cũ (0 gọi DB thêm).
- Rebase lên #319 (vừa 1 màn zoom 100%) – không đụng CSS.
- Backup: branch backup/main_293f8e6_truoc-dan-ncc.

## Lưu ý
- Bảng nhập nhiều dòng mới: dùng `pick_col` + `paste_pick`, KHÔNG dùng SelectboxColumn.
- PO cũ có NCC chưa có trong Master sẽ hiện 1 dòng 🆕 (đúng ý: đánh dấu để bổ sung Master data).
