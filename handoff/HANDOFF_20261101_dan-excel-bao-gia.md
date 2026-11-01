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

## Bổ sung: cột Nhà cung cấp ở bảng gọn (PR #151)
- Anh Alex: bảng báo giá phải hiện + điền NCC ngay để issue PO NCC.
- Web `COMPACT` thêm cột `supplier` "Nhà cung cấp" (sau Giá bán), gợi ý từ NCC trong Kho (`suppliers` prop từ crm_purchases ở quotes/new/page.tsx, datalist `sups`). Streamlit bảng gọn thêm "Supplier" nhãn "Nhà cung cấp".
- Lưu: đã có sẵn – web quoteRecs `supplier_name` / Streamlit `supplier_name` vào crm_quotations_log; Nhập PO mới lấy Supplier từ báo giá khớp. Không đổi logic → parity N=200 KHỚP 100%.
- Dán Excel có cột "Supplier/NCC/Nhà cung cấp" → ghép đúng cột.

## Bổ sung: chọn vùng + Ctrl+C như Excel (PR #152)
- Anh Alex: ô là input riêng nên không kéo chọn cả cột để copy được.
- `QuoteEditor.tsx`: state `sel` + `cellEv` (kéo chuột / Shift+click), bấm tiêu đề cột = chọn cả cột (Shift = nhiều cột), bấm số No = cả dòng; vùng tô xanh. Listener document: `copy` → TSV giá trị đang hiện (kể cả cột tính); `paste` khi đang chọn vùng → `applyPaste` từ ô trên-trái; Delete xóa vùng; Esc / click ngoài bỏ chọn. `pasteGrid` tách lõi thành `applyPaste(text,i,k)`.
- Streamlit: data_editor sẵn kéo chọn vùng + Ctrl+C, không đổi.
- Test Playwright MOCK: kéo 0:code→2:name chép 3×2; tiêu đề Q'ty chép cả cột; Shift tiêu đề nhiều cột; Delete + Ctrl+V vào cột NCC; click 1 ô vẫn gõ được.

## Bổ sung: nút Apply cấu hình chi phí + cột tiền chi phí (gộp PR #152)
- Anh Alex: cấu hình chi phí cần nút Apply tính ngay vào bảng; không thấy tiền End user/Buyer/VAT… (trước chỉ hiện ở "Đủ cột").
- Web: `applyCosts` (nút "✅ Apply cấu hình chi phí", khung Cấu hình mở sẵn) ghi end/buyer/tax/vatPct/mgmt/pay/ship (+ rate nếu dòng có RMB) xuống mọi dòng = giống Streamlit `apply_all_costs`. Bảng gọn thêm cột tiền End user, Buyer, Thuế NK, VAT, Vận chuyển, Quản lý, Payback (cost=true, ẩn với vai trò không xem giá vốn).
- Streamlit: đã có nút Apply; bảng gọn thêm 7 cột tiền tương ứng (nhãn ngắn).
- Công thức không đổi → parity N=200 KHỚP 100%. Playwright: End 5%, Buyer 3%, Thuế 10%, VAT 10%, VC 50.000 → 110.000/90.000/200.000/200.000/50.000 đúng.
