# HANDOFF 01/11/2026 – Dán Excel nhiều cột ở Báo giá (PR #150)

**Mục tiêu (anh Alex):** (1) dán vùng Excel nhiều cột × nhiều dòng vào bảng hạng mục Làm báo giá như Excel – web + Streamlit; (2) cột Giá vốn: nhập giá mua RMB, tự × tỷ giá (Cấu hình) ra giá vốn VND.

**Đã làm**
- `web/lib/pasteRows.ts`: thêm `parseTSV` (chuẩn clipboard Excel, ô nhiều dòng trong "…"), `headKey` (tên cột VN/EN/nhãn web/Streamlit → trường Line, thêm buyVnd/ap/rmb/rate/supplier), `isTotalRow`. `parsePaste` (nút Dán từ Excel/RFQ) dùng chung.
- `web/components/QuoteEditor.tsx` `pasteGrid`: dán từ ô bất kỳ → trải xuống/sang phải theo đúng cột đang hiện (cột tính toán bị bỏ qua như ô khóa Excel), tự thêm dòng, gọi `link()` điền mã KH/NCC. Có dòng tiêu đề → ghép theo tên cột. Cột đầu là STT 1,2,3 khi dán vào Part number → bỏ. Dòng Total/Tổng cộng → bỏ.
- Web bảng gọn: thêm cột "Giá mua (RMB)" trước "Giá vốn (VND)"; `autoBuy`: có RMB + tỷ giá → ô Giá vốn hiện RMB×tỷ giá, khóa (công thức quoteCalc đã đúng từ trước, không đổi).
- `streamlit_app.py`: `quote_rescue_paste` (trước `quote_sync_editor`) – vùng dán đè lên dòng TOTAL thành dòng mới (trước đây mất 1 dòng), bỏ dòng Total chép từ Excel. Bảng gọn thêm "Buying price(RMB)" nhãn "Giá mua (RMB)". Streamlit đã tính VND = RMB × tỷ giá (quote_calculate, params rate) từ trước.

**Kiểm conflict/nối:** nối vào pasteGrid/parsePaste sẵn có; không đụng công thức → tests-parity N=300 KHỚP 100%. _qm.py không đổi (hàm mới không nằm trong extract).

**Test:** `MOCK=1 next build` OK; Playwright MOCK /quotes/new: dán STT+7 cột+Total, dán có tiêu đề đảo thứ tự, dán từ cột Q'ty, RMB 100 × 3.600 = 360.000; 0 lỗi trang.

**Còn dở / lưu ý**
- Merge PR #150 bị bộ phân loại auto mode chặn → anh Alex bấm merge.
- Streamlit khi nguồn không phải "Nhập tay" bảng là num_rows="fixed" → dán không tự thêm dòng (giữ như cũ).
- Chưa test dán thật trên Streamlit Cloud (data_editor native paste); logic rescue đã test unit.
