# Đối chiếu chức năng: Streamlit gốc ↔ Web Grid (29/11/2026)

Nguyên tắc: mọi công thức / thuật toán chạy **hàm Python gốc** (nạp nguyên văn từ `frontend`). Khối lệnh viết thẳng trong giao diện
(không phải hàm) được chép từng lệnh, gọi đúng hàm con gốc. ✅ = đã có · 🟡 = có một phần · ❌ = chưa có (chỉ dùng được ở "Bản cũ").

## Tab Báo giá

| Chức năng gốc | Web Grid | Ghi chú |
|---|---|---|
| Tính bảng giá: GAP, End user, Buyer, Thuế NK/VAT theo giá khai HQ, Quản lý, Ship, Payback, Lãi (`quote_calculate`) | ✅ | Đối chiếu 431/431 ô + 19/19 báo giá thật |
| Thuế TNDN: hàng mới (chi không hóa đơn) / dịch vụ có HĐ / không HĐ đầu vào (`estimate_after_tax`) | ✅ | |
| Công thức trong ô `=BUY*1.3`, tỷ giá RMB, làm tròn giá, Nego (chiết khấu), VAT trên báo giá | ✅ | |
| ⚙️ Cấu hình chi phí + ✓ Apply chi phí, % từng dòng | ✅ | Khung thu gọn được |
| Công thức giá: 🧮 Apply AP, 🧮 Apply Unit, 🎯 Theo % lãi | ✅ | |
| 🔗 Matching & tính giá tại bảng này (Kho, PO NCC, Lịch sử BG, giá đã báo cho khách) | ✅ | Chạy nguyên văn `match_working_quote` |
| ⚖️ Chọn giá mua tham khảo · ✅ Áp giá đã chọn · Không lấy giá kho | ✅ | |
| Chọn NCC theo dòng (danh sách) / điền hàng loạt | ✅ | Bôi đen dòng → 🏭 Áp NCC; dán cả cột từ Excel |
| Image: tự lấy ảnh Kho, hiện trên bảng, xuất file có ảnh | ✅ | |
| 🖼 Thêm ảnh (upload tay) / 🗑 Bỏ ảnh | ❌ | |
| Kéo thả / đổi thứ tự dòng (`move_rows`), ↕ Chuyển tới No | ✅ | Báo giá + PO |
| English name for customs / Tên VAT tự điền, Leadtime mặc định 2-4WKS | ✅ | |
| Cảnh báo AP > giá bán, thiếu AP, lỗ, lãi < mục tiêu | ✅ | |
| Duyệt báo giá lãi thấp: chặn Xuất khi chưa duyệt | ✅ | Huy hiệu trạng thái |
| 💾 LƯU LỊCH SỬ (+ lưu giá mua mới vào Kho, gửi duyệt, file lịch sử lên Drive) · ✅ Ghi đè | ✅ | |
| 📤 XUẤT BÁO GIÁ Excel theo form pháp nhân · 📄 PDF | ✅ / 🟡 | PDF cần cài LibreOffice |
| 📂 Mở báo giá cũ từ lịch sử | ✅ | |
| Upload RFQ (Excel / CSV / PDF / Ảnh, đọc OCR) · 🔍 Matching 3 biến tuyệt đối | ✅ | Khối gốc chạy nguyên văn |
| 📜 Giá cũ đã báo: ✅ Dùng giá cũ cho dòng đã chọn | ❌ | |
| 🔎 Giống kho: ✅ Dùng data kho cho dòng đã tick / hàng mới | ❌ | |
| 🔢 Số báo giá tự động | ✅ | |
| ＋ KH mới / 💾 Lưu khách hàng | ✅ | Khối gốc chạy nguyên văn |
| 📝 Nháp (tự lưu, mở lại, xoá nháp) | 🟡 | Nháp trình duyệt tự lưu/khôi phục; chưa có danh sách nháp trên DB |
| 🔍 REVIEW BÁO GIÁ (xem trước, sửa trên bản xem trước) | ❌ | |
| 📋 Nhân bản · 🗑 Xoá báo giá (xoá có bản chụp phục hồi) | ✅ | ⋯ menu; xoá = quick_delete gốc + mật khẩu, khoá khi đã TRÚNG |
| Kết quả báo giá: ✅ Ghi TRÚNG / ❌ Đánh dấu TRƯỢT · ↩️ Bỏ trạng thái | ✅ | ⋯ › 🏁 Trúng / Trượt (thân nút gốc chạy nguyên văn) |
| 🏭 ĐƠN MUA: đặt NCC từ báo giá · 📦 Lấy từ Kho (PO kho) | ❌ | |
| Giá target · Tên quy đổi · Bộ lọc lịch sử nâng cao | ❌ | |

## Tab Quản lý PO

| Chức năng gốc | Web Grid | Ghi chú |
|---|---|---|
| Tính bảng chi phí PO (`recalculate_po_logic_final`, `po_line_calc` = công thức Báo giá) | ✅ | |
| Đối chiếu dòng PO với báo giá nguồn (`po_quote_check`) | ✅ | |
| Thuế TNDN ước tính, cảnh báo AP > giá bán | ✅ | |
| 💾 Lưu chi phí (`save_cost` nguyên văn) | ✅ | |
| Khóa kỳ: khoá nút Lưu khi PO thuộc kỳ đã khóa | ✅ | |
| 📥 Tải form PO chuẩn | ✅ | |
| Lãi thực (giá vốn thực tế: PO NCC, tờ khai, chi phí – gồm mua bù hàng thiếu nhập ở tab Chi phí) | ✅ | |
| Lãi báo giá ↔ Lãi theo HQ (`po_view`) | ✅ | |
| Gợi ý mã HS + thuế NK % | 🟡 | Xem gợi ý; chưa có nút lưu HS vào mã hàng |
| Upload PO (Excel/CSV/PDF/Word/Ảnh) · 🚀 Tải PO & Load Lịch Sử (khớp PO ↔ báo giá) | ✅ | Khối gốc chạy nguyên văn; Multi PO ✅ (30/11) |
| 💾 Lưu PO (đầy đủ) · 💰 Chỉ lưu doanh số · 🏭 Đặt hàng NCC (tách PO NCC, Excel + TXT, Drive, Tracking) | ✅ | Đã ghi thử + xoá PO TEST-WEBGRID-990001 |
| ✅ Đã đặt hàng với NCC | ✅ | Khung PO NCC vừa tạo |
| Danh sách PO khách (`render_po_register` / `po_register_groups`), màu công đoạn (`po_where`), 4 tab con Item · PO NCC · Hóa đơn · File | ✅ | LIST_VIEW toàn màn hình: xổ 4 sub-tab tại chỗ + ngăn kéo hồ sơ (29/11 v3) |
| 🗑 Xoá PO (`po_delete_btn` → `quick_delete`: quyền + mật khẩu + RPC `crm_recover_data`, có bản chụp) | ✅ | ⋯ › 🗑️ Xóa PO trong màn sửa PO + hộp xác nhận; test TEST-WEBGRID-990001 đạt |
| 🏭 Quản lý PO NCC (danh sách, công đoạn, loại hàng, tiền mua VND/RMB, lọc trạng thái; khung ① nội dung ② file ③ ✅ xác nhận đặt; 🗑 Xoá PO NCC) | ✅ | 30/11: nút 🏭 PO NCC ở danh sách; chép render_po_register / render_po_workflow_actions gốc |
| 📁 PO Hoàn tất & Lưu trữ: ✅ Hoàn tất (cột 🟡 x/8, ⬇ Xuất Excel) · 🗑 Đã xoá + ↩ Khôi phục (mật khẩu) | ✅ | 30/11: deleted_po_rows + khối khôi phục render_po_manager gốc |
| Multi PO (file nhiều số PO): xem trước + Lưu PO mới vào doanh số | ✅ | 30/11: thân nút gốc chạy nguyên văn (legacy_blocks) |
| Cột bảng PO: Cảnh báo, English name for customs, Tên VAT, Loại hàng (chọn), Giá/Total báo giá; danh sách: Sale, Người lưu, Đặt NCC, Nhận, Giao, Thanh toán, Hạn giao, Cảnh báo, Nguồn | ✅ | 30/11: đúng thứ tự cols_show gốc |
| Cột Logo / Khai báo (+ áp cả PO) | ✅ | |
| Tư vấn kênh nhập khẩu (SH / OZ / DHL) | ❌ | |
| Ô % chi phí cả PO (po_apply_pct) | ✅ | |
| Giữ giá báo giá cho tất cả | ❌ | |
| Tên quy đổi · Ghi đè PO đã tồn tại | ✅ | |
| ＋ Nhập PO mới · Tạo số tạm | ✅ | |
