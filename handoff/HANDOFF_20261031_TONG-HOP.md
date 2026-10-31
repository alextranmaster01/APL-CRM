# HANDOFF TỔNG HỢP – APL CRM (31/10/2026, 18:15 VN)
> Đọc file này TRƯỚC khi làm tiếp. Chi tiết từng phần: handoff/HANDOFF_*.md (grep tên hàm/PR).

## 0. Hệ thống
- **App cũ:** Streamlit `streamlit_app.py` (repo alextranmaster01/APL-CRM, Streamlit Cloud). Vẫn dùng bình thường.
- **Web mới:** `web/` Next.js 14 + Tailwind trên Vercel (Root Directory = web). Cùng Supabase. Đăng nhập bảng `crm_users` (pbkdf2 như Streamlit).
- **Python trên Vercel:** `web/api/*.py` dùng lại hàm Streamlit, TỰ SINH bằng `web/api/_extract.py` / `_extract_q.py` (_qm.py báo giá, _po.py Nhập PO, _img.py ảnh kho, _bb.py biên bản…). Sửa logic → sửa `streamlit_app.py` rồi sinh lại, KHÔNG sửa tay.
- **Test web:** `MOCK=1 SESSION_SECRET=x npx next start -p <cổng>`; user demo/sale/ketoan/admin, mk `demo1234`. Test Streamlit: `tests-shared/` (test_dot1 d01–d100, test_crm_v4 34, test_scenarios 38).

## 1. Yêu cầu phần mềm & quy tắc cố định
1. **Web phải GIỐNG Streamlit:** phần nào đã có form/mẫu (quote form, cột bảng báo giá, thứ tự cột, mẫu in, form PO NCC) thì follow y nguyên. KHÔNG tự nghĩ cột/trường mới.
2. **Đơn giản:** ít bước, ít nút, chữ rõ, mặc định hợp lý, không bắt nhập thừa.
3. **Hệ thống thống nhất:** cái sau nối vào cái trước (Báo giá → PO → NCC → hàng về → giao → biên bản → hóa đơn → chứng từ → thanh toán). Chỉ 1 điểm chốt giao. Trước khi sửa: rà handoff, kiểm conflict, có chức năng tương tự thì nối vào.
4. **Vercel Hobby giới hạn deploy/ngày** → gộp thay đổi vào ít PR; nhánh `claude/*` đã tắt preview (vercel.json).
5. Mỗi thread xong phải ghi `handoff/HANDOFF_<YYYYMMDD>_<tên>.md`. Mỗi việc báo giờ dự kiến xong (giờ VN). Không tự dừng khi chưa được anh Alex đồng ý. Lỗi phát hiện phải chuyển thread phụ trách sửa.
6. Ghi dữ liệu từ web phải có audit + đúng quyền như Streamlit (ROLE_PAGES, Sales chỉ thấy khách của mình, ẩn giá/lãi theo see_price/see_cost).
7. Lưu ý kỹ thuật: tên field form trong server action dùng ASCII; không `pkill -f`; hàm dùng ở server không để trong file "use client"; auto mode không cho Claude tự merge → anh Alex merge.

## 2. Yêu cầu cải tiến của anh Alex (đã giao)
- Giao diện 3D "STI CRM 3D Glass" → làm lại bằng React trên Vercel, chạy song song app cũ.
- Đưa ALL tab lên web, ưu tiên Dashboard + Báo giá dùng hằng ngày; đối chiếu đủ 100% chức năng Streamlit từng tab (bảng: `doi-chieu/DOI_CHIEU_WEB_STREAMLIT_20261031.md`).
- Báo giá: lịch sử chỉ năm nay (tick hiện năm trước); số BG tự sinh; bảo hành 3/6/12/24 tháng (mặc định 12); mẫu báo giá đúng quote form; tạo báo giá từ dự án.
- Gọn Streamlit: menu 14→12 trang, HĐ&CT 4 tab, giao hàng thống nhất 1 điểm, Thanh toán chuyển sang HĐ&CT.
- Giao gấp trước bằng hàng sẵn có, NK chính ngạch về mới bù hóa đơn.
- PO khớp báo giá phải có Total báo giá; ưu tiên khớp dòng BG cùng giá PO; cảnh báo BG lệch (vd N210130983AB, PO 261030 APL-SPARE PARTS).
- Khép kín 13 bước + báo cáo quản trị + MISA + Hải quan (ECUS).

## 3. Đã làm (đã merge)
**Web (React/Vercel) #61–#134:**
- #61 nền 3D + Dashboard; #63 Việc hôm nay + Hồ sơ PO; #67–#71 phân quyền, Trả NCC, Tracking, Báo giá (đọc), Kho, tìm kiếm toàn cục, ghi tiến độ (RPC crm_update_progress).
- #72–#78 Dashboard cộng doanh số Kho; Làm/sửa báo giá, dán Excel, in, TRÚNG/TRƯỢT, công thức ô, nhập .xlsx, báo giá Sửa chữa & Dịch vụ.
- #79–#81 Master KH/NCC, Người dùng, Issue. #88–#97 Dự án, Xác nhận PO, Báo cáo quản trị, Trả NCC, Kiện hàng/Invoice HQ, Hóa đơn, Giao hàng, lịch trả NCC, PO chỉ doanh số.
- #98–#121 Google Drive, xuất HĐ gộp, chốt giao + ảnh bằng chứng, Chứng từ, UNC, PO NCC form QUOTE-APL, upload file, /repair, /qc, /customs (ECUS), Kho import/sửa/xoá dòng, Quản lý PO, Người dùng/nhật ký/sao lưu, Master data, xuất Excel báo giá.
- #115/#118/#122/#123 tinh chỉnh Báo giá (lọc năm, số tự sinh, bảo hành, cấu hình thu gọn, quote form đúng mẫu, cột theo QUOTE_SHEET_LABELS, dán nhiều dòng, Matching kho + 💲 lưu giá mua mới).
- #124/#127 import SKU/Giá cũ/MISA, Thông báo email, Telegram gửi thử + tổng hợp.
- #125/#130 đối chiếu đợt 1–3: menu 12 trang + tab con, Tracking đủ, HĐ&CT, biên bản giao, Dự án 5 tab, Dashboard (mục tiêu, tỷ lệ trúng), Kho đủ cột + xuất Excel.
- #128/#131 Quản lý PO đủ + Nhập PO mới (đọc PDF) + Mở sửa PO.
- #134 doanh số theo tỉnh, công cụ Kho (tìm ảnh, mã nội bộ, dọn trùng).

**Streamlit:** #48 dọn gọn đợt 1; #52 giữ thông báo lưu BG; #66 SQL RPC (`sql/CRM_LIFECYCLE_RPC.sql`) + matching PO NCC; #82 giao 1 phần / bỏ đã giao / tiền phiếu chờ HĐ; #83 giao hàng thống nhất + qc_confirm; #84 HĐ&CT 4 tab + báo thiếu chứng từ; #85 menu 14→12; #86 UNC trả NCC; #87 giao gấp bù HĐ.

## 4. Chưa làm / để lại app cũ (chủ ý)
- **OCR PDF scan / ảnh** (Vercel không có tesseract) → dùng app cũ.
- **Xoá sạch kho, XÓA SẠCH LỊCH SỬ** (nguy hiểm) → app cũ.
- Đọc bill từ ảnh/email DHL, đồng bộ PO từ Sheet, ảnh/tài liệu dự án lên Drive, xoá hẳn chứng từ + ZIP, sửa trực tiếp ô bảng kho → app cũ.
- Email tự động vẫn do Streamlit gửi. PDF trên web = trình duyệt In (không có LibreOffice).
- **Chưa test dữ liệu thật:** tìm ảnh Bing/DDG (sandbox chặn), PO 261030 dòng N210130983AB, template Drive + Supabase thật cho Xem/In báo giá, Matching, ECUS, Kho Excel, Nhập PO thật, ghi tiến độ, linkCustInfo.
- Đề xuất gọn thêm (chưa làm): Issue gộp vào Việc hôm nay; gộp Kiện hàng + Invoice HQ 1 chỗ.

## 5. PR chờ merge (kiểm bằng gh lúc 18:10 VN)
| PR | Nội dung | Trạng thái |
|---|---|---|
| #132 | Web Nhập PO: cột Total báo giá + khớp theo giá PO | Mở, sẵn sàng merge |
| #133 | Streamlit PO: cùng sửa như #132 | Draft – bấm Ready rồi merge |
| #129 | Web: tạo báo giá từ dự án (?prj=) | Draft – bấm Ready rồi merge |
| #134, #130, #87 | | ĐÃ MERGE |

## 6. Việc anh Alex cần làm
1. Merge #132, #133, #129 (gộp 1 lần cho đỡ lượt deploy).
2. Vercel → Settings → Environment Variables: `SMTP_USER`, `SMTP_PASSWORD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (rồi Redeploy).
3. Dán Google OAuth client MỚI (client id, secret, refresh token) vào Streamlit Secrets (xem `handoff/SO_TAY_KET_NOI_GOOGLE.md`).
4. Domain: đặt `apl-crm.vercel.app` trong Vercel → Domains.
5. Gửi file MISA (đợt F chờ file).
6. Xác nhận người gửi/ký biên bản giao hàng.
7. Chạy `chung-tu/CRM_DOCUMENTS.sql` trên Supabase SQL Editor (chạy lại an toàn).
8. Xác nhận doanh thu 2026 = **30,46 tỷ** có đúng không (so Dashboard web vs Streamlit).
9. Test bằng file thật: 1 báo giá (Xem/In + Matching), 1 PO PDF, PO 261030 dòng N210130983AB, tìm ảnh kho, ECUS, Kho Excel. Lỗi thì chụp màn hình gửi.

## 7. Cách làm tiếp lần sau
1. Mở project APL CRM, bảo: "đọc handoff/HANDOFF_20261031_TONG-HOP.md rồi làm tiếp mục …".
2. Claude đọc file này + handoff liên quan (grep), KHÔNG đọc lại toàn bộ code.
3. Kiểm PR mở: `gh api "repos/alextranmaster01/APL-CRM/pulls?state=open"`.
4. Sửa Streamlit: backup vào `backup/streamlit_app_v<ngày>-<việc>_truoc-sua.py`, thêm test vào tests-shared, chạy hồi quy. Nếu hàm dùng cho web → sinh lại `web/api/_*.py`.
5. Sửa web: branch từ origin/main → `npx next build` → MOCK + Playwright → 1 PR gộp.
6. Ưu tiên tiếp: (a) nghiệm thu dữ liệu thật mục 6.9 rồi sửa lỗi; (b) đợt F MISA khi có file; (c) gọn thêm mục 4.
