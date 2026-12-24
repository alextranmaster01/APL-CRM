# HƯỚNG DẪN DÙNG APL CRM
<!-- Trợ lý ❓ Hỏi cách dùng (erp_help_ai.py) đọc file này và gửi kèm câu hỏi lên Gemini.
     Mỗi mục: "## <khoá trang> | <tiêu đề>" (khoá trang = tên trong ALL_PAGES của streamlit_app.py, "-" = chung).
     CHỈ ghi cách dùng, KHÔNG ghi tên khách / giá / dữ liệu thật. Thêm/sửa tab hoặc nút → sửa mục ở đây; ảnh: dòng ![chú thích](tên.jpg) trong static/huong_dan/, chụp lại bằng tests-audit/e2e_ask_apl/chup_anh_huong_dan.py (ảnh không gửi lên Gemini) (test tests/test_help_ai.py báo đỏ nếu tab thiếu mục). -->

## - | Quy trình 8 bước của 1 PO (luồng chính của app)
Mỗi đơn hàng đi qua 8 bước, xem trên thanh 8 bước khi tick 1 PO (Quản lý PO, hồ sơ PO, Việc của tôi):
1. Báo giá (tab Báo giá) → 2. PO khách (Quản lý PO › PO khách) → 3. Đặt NCC (Quản lý PO › 🏭 Đặt hàng NCC) → 4. Hàng về / HQ (Tracking: nhận hàng; hàng nhập khẩu cần gắn tờ khai) → 5. Giao khách (Tracking › ⏱ Đếm ngược › 🚚 Giao hàng) → 6. Biên bản giao (Tracking › ⏱ Đếm ngược › 🚚 Tạo biên bản giao) → 7. Hóa đơn (Hóa đơn & Chứng từ › 💸 Thanh toán & xuất HĐ) → 8. Thu tiền / Trả NCC (💸 Thanh toán, 🏦 Trả NCC).
Bấm 1 bước trên thanh là mở đúng màn làm bước đó, đúng PO đó. Màu theo CÙNG thang màu công đoạn của mọi bảng PO: 🟦 Đặt NCC (Báo giá, PO khách, Đặt NCC) · 🟨 Hàng về · 🟧 Giao khách (Giao khách, Biên bản) · 🟪 Thu tiền (Hóa đơn, Thu tiền) · 🟩 Hoàn tất. Bước xong = khối màu đặc, đang làm = đặc có viền sáng (viền đỏ = trễ/thiếu), chưa tới = viền đứt nét nhạt, xám = bỏ qua / không cần. Cạnh "Tiến độ x%" có chip công đoạn PO đang ở và thanh % cùng màu. Bảng item, PO NCC, hóa đơn trong chi tiết PO và khung bảng Sửa PO cũng mang màu công đoạn của PO đó. "Tiến độ x%" tính theo item (vd đặt NCC 3/5 dòng).
Bước không cần (vd hàng nội địa không có tờ khai, khách không lấy biên bản): ⋯ Bỏ qua bước / Đóng PO › ⏭ Bỏ qua → chọn lý do; bỏ nhầm thì ↩ Hoàn tác. Bước trước chưa xong sẽ hỏi Bỏ qua hay Làm bù.
PO đã xong hết: ⋯ › 🔒 Đóng PO (bước tiền chưa xong thì không đóng được; bước còn thiếu chọn Cần bù / Không cần + lý do). Mở lại: ↩ Mở lại.
PO giao đủ + thu đủ hoặc đã đóng tự sang Quản lý PO › ✅ Hoàn tất.
![① Tick 1 PO trong bảng · ② Thanh 8 bước của PO đó: bấm 1 bước là mở đúng màn làm bước đó](po_khach_2.jpg)

## - | Thanh đầu app (↻ 🔍 🔔 👤), nút ✨ How to use và menu trái
Menu trái: chọn trang (tab lớn). Thanh đầu: ↻ = đọc lại dữ liệu mới nhất (khi người khác vừa sửa). 🔍 = tìm chung: gõ số PO, PO NCC, tên khách, mã hàng; lọc ngay tab đang mở và gợi ý kết quả ở tab khác, bấm là mở đúng chỗ. Mỗi tab không có ô tìm riêng, chỉ dùng 🔍. Gõ mã hàng hoặc tên hàng (từ 3 ký tự) ở 🔍 → khối 📦 Lịch sử mua bán hiện ngay: giá mua gần nhất + NCC (bấm "Giá mua (n lần)" xem hết các lần mua), đã bán bao nhiêu lần cho khách nào, giá bán, ở PO khách nào; bấm 📄 Mở PO để mở hồ sơ PO đó. Nhiều item khớp thì chọn item ở hàng đầu khối.
✨ How to use = nút nổi mờ ở góc dưới bên phải mọi trang, bấm vào để hỏi cách dùng app (trợ lý này); câu hỏi ngoài app (thông số, cân nặng part number, mã HS, tỷ giá…) tự tìm trên Google, có 🌐 Nguồn; nút "🌐 Tìm thêm trên Google" dưới câu trả lời để tìm thêm. 🔔 = thông báo và cảnh báo (số đỏ = chưa xem); bấm 1 dòng là mở đúng việc; "✓ Đã xem hết" để số về 0.
👤 = tài khoản: đổi mật khẩu, đăng xuất; Giám đốc/Admin có nút 👥 Người dùng & thông báo.
F5 hoặc rớt mạng vẫn giữ nguyên trang và tab con đang mở. Điện thoại: menu trang ở ☰.
![① ↻ đọc lại dữ liệu · ② 🔍 tìm chung · ③ 🔔 thông báo · ④ 👤 tài khoản · ⑤ nút nổi ✨ How to use](thanh_dau.jpg)

## - | Quy tắc thao tác chung (tick, lọc, xoá, xuất Excel)
Tick 1 dòng mới mở chi tiết bên dưới (item, hồ sơ, nút làm việc); bỏ tick là ẩn hết các bảng con. Tick 1 dòng thì bảng chỉ còn dòng đó, bấm Esc để hiện lại cả bảng. Mở từ cảnh báo / Việc cần làm thì app tự chọn sẵn đúng PO.
Mỗi tab có 1 thanh: bên trái là chọn/lọc (tab con, Khách, Năm, Tháng), bên phải là nút làm việc; nút xanh là nút chính; việc ít dùng (import, đồng bộ, sao lưu) và nút xoá nằm trong ⋯. ⬇ Xuất Excel luôn ở cuối thanh.
Xoá: tick dòng → nút Xoá → nhập mật khẩu. PO đã xoá khôi phục ở Quản lý PO › 🗑 Đã xoá. Chứng từ xoá vào thùng rác, khôi phục ở 📁 Chứng từ.
Tiền hiển thị dạng 1,234,567; ô nhập tiền hiện chữ tỉ/triệu/nghìn để kiểm tra. Báo đã lưu hiện góc màn hình rồi tự tắt. Dòng "Bước tiếp: … ▸" dưới tiêu đề cho biết việc kế tiếp. ⓘ cạnh tiêu đề là giải thích của tab.
Mọi sửa đổi đều ghi nhật ký (ai, lúc nào, trước/sau) ở Người dùng › Nhật ký thao tác.
![① Tick 1 dòng là mở chi tiết bên dưới (bỏ tick hoặc Esc là ẩn) · ② Các nút làm việc của dòng đó](po_khach_2.jpg)

## - | Vai trò và quyền
Giám đốc: thấy mọi trang, duyệt báo giá lãi thấp, khoá kỳ chứng từ. Sales: Báo giá, Quản lý PO, Dự án, Tracking, Kho, Hóa đơn & Chứng từ, Dashboard, Master data. Kế toán: Chi phí, Tracking, Hóa đơn & Chứng từ, Dashboard, Master data (không thấy giá vốn/lãi). Admin: Kho, Sửa chữa, Master data, Người dùng.
Trả NCC chỉ Giám đốc và Kế toán. Xoá dữ liệu / công cụ quản trị dữ liệu chỉ Giám đốc và Admin. Không thấy 1 trang hoặc nút = vai trò chưa có quyền, hỏi Giám đốc/Admin.
![Người dùng › ② Phân quyền: chọn trang mỗi vai trò được vào](nguoi_dung.jpg)

## Trung tâm công việc | Trung tâm công việc (cảnh báo toàn công ty)
Tổng hợp mọi cảnh báo theo nhóm: chưa đặt NCC, sắp phải đặt, NCC trễ hàng, thiếu chứng từ, chưa xuất hóa đơn, chưa thu tiền, đến hạn trả NCC, báo giá chờ khách, Google Drive lỗi…
Bấm 1 cảnh báo → app mở đúng PO và đúng màn thao tác thật (vd Chưa đặt NCC → màn Đặt hàng NCC của PO đó), làm theo 3 bước ghi sẵn, xong thì cảnh báo tự biến mất. Không có nút "đã làm" giả.
![① Bấm 1 nhóm cảnh báo → mở đúng PO + màn thao tác](trung_tam.jpg)

## Việc hôm nay | Việc của tôi (màn đầu tiên khi đăng nhập)
Các việc của riêng bạn chia theo hàng đợi (tab con). Bấm 1 việc → hiện bảng item của PO + thanh 8 bước, bước có việc viền đỏ ⚠; bấm nút trên đó để làm (Đặt NCC, Giao hàng, Thu tiền, Trả NCC…), xong việc tự ẩn.
Có mục: đợt trả NCC quá hạn / sắp đến hạn, báo giá chờ khách phản hồi (gọi/email hỏi lại), báo giá chờ duyệt, 🟡 Bước cần làm bù (PO bỏ qua bước nhưng cần làm lại), chi phí chưa đối soát.
Tab con 🐞 Issue: ghi lỗi / vấn đề phát sinh (khách khiếu nại, hàng lỗi…) và theo dõi đến khi xử lý xong.
![① Chọn hàng đợi (Sales, Mua hàng, Giao nhận, Kế toán, Tất cả) · ② Danh sách việc](viec_cua_toi_1.jpg)

## Dashboard | Dashboard và báo cáo quản trị
KPI lợi nhuận, dòng tiền, công nợ, tồn kho; doanh số từng tháng so với mục tiêu (💾 Lưu mục tiêu); doanh số theo tỉnh, theo pháp nhân & khách; biểu đồ trúng/trượt báo giá theo Khách hàng, Loại hàng, Người báo giá.
Giao dịch theo kỳ (tháng/quý/năm) có ⬇ Xuất Excel. Báo cáo quản trị (tab con): 📊 Lãi theo PO, 💸 Dòng tiền 8 tuần, 🧾 Đối soát công nợ PO, 🔩 Giá vốn từng item, 🔗 Kiểm tra liên kết (PO mồ côi, thiếu liên kết).
Lãi / Net Profit tính theo giá mua khai hải quan và chi phí chuẩn từng PO, khớp tab Chi phí. ⋯ Quản trị: kiểm tra PO / dòng nghi trùng, sao lưu / nhật ký.
![① Chọn kỳ (Tháng này, Năm nay…) · ② ⬇ Xuất Excel giao dịch theo kỳ](dashboard.jpg)

## Báo giá | Làm báo giá cho khách
1. Chọn chế độ 🆕 Hàng mới hoặc 🔧 Sửa chữa & dịch vụ, chọn khách (khách mới: 💾 Lưu khách hàng hoặc thêm ở Master data).
2. Thêm item: gõ, dán từ Excel, hoặc chụp/tải ảnh báo giá NCC để app tự đọc (OCR, cột thứ tự nào cũng được). Có thể tạo báo giá từ các dòng tick ở Kho hàng.
3. Bấm 🔗 Matching & tính giá: app tìm giá mua từ báo giá NCC hoặc Kho; chọn giá mua BG hay Kho cho từng dòng.
4. ⚙️ Cấu hình chi phí: End user, Buyer, thuế, vận chuyển, % lãi và công thức → ✓ Apply chi phí. App tự tính giá bán.
5. 💾 Lưu báo giá → 📥 Tải File (Excel theo form pháp nhân) hoặc 📄 Tải PDF gửi khách. Có thể 💾 Thêm giá mới vào kho để lần sau dùng.
Nháp tự lưu ở 📝 Nháp. 🗂 Lịch sử báo giá: xem / nạp báo giá cũ, tra cứu & kiểm tra trạng thái. Khách có PO: bấm Chuyển sang Quản lý PO (giữ giá mua). Khách từ chối: Xác nhận TRƯỢT + lý do. Quá 90 ngày không có PO thì tự tính là trượt.
Báo giá lãi dưới ngưỡng phải Giám đốc duyệt trước khi xuất file / chuyển PO (nếu Giám đốc đã bật ở Người dùng).
![① ＋ KH mới (khách chưa có) · ② 🗂 Lịch sử báo giá (xem / nạp báo giá cũ)](bao_gia_1.jpg)
![Nhập % chi phí → ✓ Apply chi phí, rồi ① bấm 🔗 Matching & tính giá tại bảng này](bao_gia_2.jpg)

## Quản lý PO | Nhập và sửa PO khách
Quản lý PO có tab con: PO khách · PO NCC · ✅ Hoàn tất · 🗑 Đã xoá.
Tạo PO khách: nên đi từ báo giá trúng (Báo giá › Lịch sử › Chuyển sang Quản lý PO) để giữ giá mua; hoặc ＋ PO mới / tải file PO khách (📥 Tải form PO chuẩn để điền) → kiểm item, SL, giá, ngày giao → 💾 Lưu.
Repeat order (khách đặt lại): PO khách → tick PO cũ → ↻ Repeat order → bỏ tick dòng không đặt lại, sửa SL → điền số PO mới → Tạo PO. Khách chưa gửi PO: bấm Tạo PO bằng số tạm, sau đó tick PO số tạm → ⋯ Thao tác khác → 🔢 Đổi số PO (người tạo tự đổi được). PO xuất cho NCC mang đúng số tạm; cũng ở 🔢 Đổi số PO, chọn PO NCC để đổi số NCC (app gợi ý số mới), rồi xuất lại file gửi NCC. Gõ số cũ ở ô tìm vẫn ra PO. Giá mua, giá bán, NCC, pháp nhân lấy theo PO cũ.
Sửa PO: tick PO → ✏️ Sửa PO khách; thẻ CHI PHÍ có ô % chi phí cả PO → 💾 Lưu chi phí (không ảnh hưởng PO NCC). Đổi số PO: tick PO → 🔢 Đổi số PO (tự đồng bộ mọi liên kết). Xoá PO: tick → 🗑 Xoá PO → mật khẩu.
🧭 Gợi ý kênh nhập khẩu (bảng PO khách, trên ô "Khai báo – áp cho cả PO"): app tự so tổng chi phí SH / OZ (phí ủy thác theo bậc trị giá 1 pcs + cước kg/m3, thuế NK ≈ 0) với DHL (cước + thuế NK theo mã HS) và lãi PO sau kênh → bấm ✅ Đồng ý để điền cột Khai báo cả PO, hoặc tự chọn kênh khác (kênh lỗ/đắt hơn sẽ báo đỏ/vàng). Thiếu cân nặng / mã HS: mở "Chi tiết so sánh" → ✨ Tìm cân nặng & HS (AI tra theo part number) hoặc gõ tay → 💾 Lưu cho mã hàng. ⚙️ Bảng phí SH / OZ / DHL sửa được.
Danh sách PO khách mặc định hiện mọi PO đã lưu (PO giao đủ + thu đủ ở ✅ Hoàn tất); bật "Chỉ PO chưa đặt đủ NCC" để chỉ xem PO còn phải đặt NCC. Cột Hoàn tất: ✅ Đủ / 🟡 x/n bước.
Hồ sơ PO (tick PO): 📦 Item, 🧭 Các bước, 🕘 Lịch sử, hóa đơn & thu tiền. Có bảng Tuổi nợ phải thu, Phiếu thu (thu một phần, cấn trừ nhiều hóa đơn → 💾 Ghi phiếu thu).
![① Tab con PO khách / PO NCC / Hoàn tất / Đã xoá · ② ☰ Nhập PO mới](po_khach_1.jpg)
![① Tick PO cần sửa · ② Thanh 8 bước; nút ✏️ Sửa PO khách ở ngay bên dưới](po_khach_2.jpg)

## Quản lý PO | Đặt hàng nhà cung cấp (PO NCC)
1. Quản lý PO › PO khách › tick PO → 🏭 Đặt hàng NCC.
2. Chọn NCC cho từng item, SL, giá mua → tạo PO NCC.
3. 📥 Tải file PO NCC (Excel / 📋 TXT) gửi NCC; ☁️ Lưu lại PO NCC lên Drive; tick "Đã gửi file PO".
4. NCC xác nhận → tick → ✅ Đã đặt hàng với NCC.
Tab con PO NCC: danh sách PO NCC, cột Loại hàng (Nội địa / Nhập khẩu, tự đoán theo ngoại tệ/tracking quốc tế, đổi tay được và nhớ theo NCC). Bảng Tuổi nợ phải trả NCC. Lịch trả tiền NCC theo đợt làm ở Hóa đơn & Chứng từ › 🏦 Trả NCC.
![Sau khi tick PO khách: ① thanh 8 bước (bước Đặt NCC chưa xong) · ② bấm ✏️ Sửa PO khách](dat_ncc_1.jpg)
![① Bấm 🏭 Đặt hàng NCC (sang chọn NCC cho từng item)](dat_ncc_2.jpg)

## Dự án | Dự án (từ yêu cầu đến nghiệm thu)
Tạo dự án: nhập tên, khách, ảnh dự án, tài liệu (bản vẽ, ảnh hiện trạng, yêu cầu khách) → 💾 Tạo dự án (tài liệu lưu vào thư mục Drive của dự án). 📌 Cả team theo dõi để mọi người thấy.
Trong dự án: ➕ Ghi nhật ký (kèm ảnh), 💾 Lưu công việc, ngân sách và 💾 Lưu chi phí. App tính thực tế = giá vốn PO NCC + chi phí gắn PO của dự án, chênh lệch so với ngân sách và % đã dùng.
"Hiện dự án đã đóng" để xem dự án cũ. 🗑 Xoá dự án cần xác nhận.
![① Trang Dự án: tạo dự án, tick dự án để xem PO, nhật ký, ngân sách](du_an.jpg)

## Tracking | Theo dõi hàng về và giao khách
Tracking có các tab con: 📦 Theo dõi · 🚛 Kiện hàng & HQ · ⏱ Đếm ngược.
📦 Theo dõi: gõ ở 🔍 thanh đầu (PO khách, PO NCC, part number, tên, specs, mã đơn, bill đều được) → bảng chỉ còn PO liên quan → tick 1 dòng → form cập nhật ngay dưới bảng → đổi trạng thái / ETA → 💾 LƯU TRẠNG THÁI. Nút ▴/▾ 📋 Bảng theo dõi để ẩn/hiện bảng. NCC trễ: nhập ETA mới + đính kèm email/ảnh NCC. Delivered cần ảnh/bằng chứng.
Nhận hàng: tick dòng PO NCC (gõ số in trên kiện ở 🔍) → bảng dòng hàng → 📦 Xác nhận hàng ĐÃ VỀ KHO (đủ hết) hoặc 💾 Lưu SL nhận (nhận thiếu / nhiều đợt).
🚛 Kiện hàng & HQ: 1 hàng nút 📦 Kiện hàng · 📑 Tờ khai HQ · 🧮 Giá khai HQ · 🔎 Mã HS & thuế NK · 🧪 QC – bấm để mở/đóng từng mục.
🚚 Bill / AWB (nút cạnh 📋 Bảng theo dõi): chụp/tải bill hoặc invoice → app tự đọc số PO + AWB → 💾 Gán bill vào PO NCC.
⏱ Đếm ngược: PO sắp đến hạn giao khách, sửa hạn giao (💾 Lưu hạn giao), lọc 👤 Khách của tôi.
![① Tab 📦 THEO DÕI · ② Tick dòng PO → cập nhật trạng thái / ETA → 💾 LƯU TRẠNG THÁI](tracking_theo_doi.jpg)

## Tracking | Giao hàng cho khách và biên bản giao
1. Tracking › ⏱ Đếm ngược → tick các dòng cần giao → 🚚 Giao hàng (tick "giao TẤT CẢ mặt hàng của PO" nếu giao hết).
2. Đính 📎 Bằng chứng giao hàng (ảnh, biên bản, phiếu xuất kho) → Xác nhận đã giao. Giao nhầm: ↩️ Bỏ đã giao.
3. Biên bản: mục 🚚 Tạo biên bản giao hàng → 📄 Tải PDF in cho khách ký (hoặc .xlsx) → khách ký → chụp/scan bản ký nộp lại (loại "Biên bản giao hàng").
⚡ Giao gấp: tick khi giao trước lúc hàng nhập khẩu về, app nhắc bù hóa đơn sau.
![① Tab ⏱ ĐẾM NGƯỢC · ② Mở danh sách PO đến hạn → tick dòng → 🚚 Giao hàng](giao_hang_1.jpg)
![① Mở 🚚 Tạo biên bản giao → chọn PO → tải PDF in cho khách ký](giao_hang_2.jpg)

## Tracking | Hải quan, tờ khai, QC, bảng giá khai nhập khẩu
🚛 Kiện hàng & HQ: hàng nhập khẩu chọn tờ khai → gắn tờ khai với PO → Lưu (bước Hàng về/HQ của hàng nhập khẩu chỉ xong khi đã nhận hàng + gắn tờ khai). Invoice(HQ) nằm ở đây.
🧪 QC: chọn Đạt / Lỗi từng dòng, nhập SL lỗi → Lưu QC.
Bảng giá khai nhập khẩu: chọn PO → nhập % → ⬇ Xuất Excel, không cần tạo lô. Giá khai HQ dùng tính Net Profit mọi tab.
🔎 Gợi ý mã HS & thuế NK (Tracking › Giao nhận): chọn hoặc gõ món hàng → app hiện mã HS đã khai trước đây (đã lưu theo mã hàng, tờ khai ECUS, IMPORT DATA) → bấm ✨ Hỏi AI mã HS & thuế; AI chưa chắc sẽ hỏi lại (chất liệu, công dụng…), gõ trả lời rồi bấm ✨ Trả lời & hỏi lại AI → kiểm Mã HS, Thuế NK % → 💾 Lưu cho mã hàng. Mã HS đã lưu tự hiện ở Bảng giá khai nhập khẩu và file Excel khai HQ.
![① Tab 🚛 KIỆN HÀNG & HQ: kiện hàng, tờ khai, giá khai nhập khẩu, QC](hai_quan.jpg)

## Giao nhận & sửa chữa | Sửa chữa & bảo hành
＋ Nhận hàng mới: ghi khách, hàng, tình trạng, ảnh hàng (tối đa 4 ảnh/lần) → 💾 Lưu phiếu giao nhận. Theo dõi tiến độ sửa, trả hàng, ↻ Tải lại phiếu.
Báo giá sửa chữa làm ở Báo giá › 🔧 Sửa chữa & dịch vụ.
![Trang Sửa chữa & bảo hành: ＋ Nhận hàng mới → nhập thông tin + ảnh → 💾 Lưu phiếu](sua_chua.jpg)

## Hóa đơn & Chứng từ | Xuất hóa đơn và thu tiền khách
Hóa đơn & Chứng từ có tab con: 📋 Theo PO · 💸 Thanh toán & xuất HĐ · 📁 Chứng từ · 🏦 Trả NCC.
💸 Thanh toán & xuất HĐ: tick PO → nhập số hóa đơn, ngày, 📎 file hóa đơn PDF/XML (bắt buộc, tự lưu vào chứng từ) → 💾 LƯU & CẬP NHẬT. Khách trả tiền: ghi ngày thu + số tiền. Thu một phần / cấn trừ nhiều hóa đơn: Phiếu thu ở Quản lý PO.
PO thu đủ chuyển xuống mục ✅ Đã thu xong; sửa nhầm: ⋯ Sửa trạng thái thu tiền… → Quay lại. ⟳ Đồng bộ PO khi danh sách chưa có PO mới.
💱 Quỹ ngoại tệ: tỷ giá xuất quỹ bình quân.
![① Tab 💸 Thanh toán & xuất HĐ · ② Ô tìm PO cần xuất hóa đơn](hoa_don_1.jpg)
![① Gõ số PO · ② Bấm đúng PO trong gợi ý](hoa_don_2.jpg)
![Nhập số HĐ, ngày, đính file hóa đơn → ① 💾 LƯU & CẬP NHẬT](hoa_don_3.jpg)

## Hóa đơn & Chứng từ | Chứng từ và hồ sơ PO
📋 Theo PO: kiểm từng PO đã đủ chứng từ chưa (số trong ngoặc = số PO còn thiếu); bấm PO → chọn loại còn thiếu → chọn file → 💾 Lưu vào hồ sơ PO này. "Chỉ PO còn thiếu" để lọc.
📁 Chứng từ: xem/tải mọi chứng từ (tick nhiều → ⬇ Chuẩn bị tải), 📤 Thêm để nạp chứng từ chưa có PO, 💾 Lưu sửa thông tin. Thùng rác: ♻️ Khôi phục; 🔥 Xoá hẳn phải tạo ZIP sao lưu trước. 📦 Tạo bản sao lưu ZIP toàn bộ.
Google Drive lỗi: bấm cảnh báo ☁️ trên 🔔 → Cách khắc phục → Kiểm tra lại kết nối Google Drive.
![① 📋 Theo PO: PO còn thiếu chứng từ · ② 📁 Chứng từ: xem / thêm mọi chứng từ](chung_tu.jpg)

## Hóa đơn & Chứng từ | Trả tiền nhà cung cấp
🏦 Trả NCC (chỉ Giám đốc, Kế toán): 1. chọn PO NCC → 🗓 Tạo lịch trả (các đợt, hạn trả). 2. Khi đã chuyển tiền: nhập VND thực trả + ngày + ④ đính kèm UNC / sao kê → Ghi nhận ĐÃ TRẢ.
📜 Đã trả: lịch sử các đợt; ✏️ Sửa số tiền đã trả cần mật khẩu → ✅ Lưu điều chỉnh. Đợt quá hạn / sắp đến hạn hiện ở Việc của tôi và 🔔.
![① Tab 🏦 Trả NCC · ② 🗓 Tạo lịch trả cho PO NCC chưa có lịch](tra_ncc_1.jpg)

## Chi phí | Chi phí và Net Profit
3 loại chi phí: theo đơn hàng (gắn PO), theo khách, chung công ty. Tab con: Sổ chi phí phát sinh · Nhập chi phí (Nhập tay hoặc Nhập Excel theo khách – khoản) → 💾 Lưu.
Bảng theo khách: tick khách → hiện PO (trị giá, End user, Buyer, chi phí) → tick PO → item; bỏ tick là ẩn. Tổng chi phí phải trả + Net Profit khớp Dashboard. Kế toán chỉ thấy sổ chi phí, không thấy giá vốn/lãi.
Thẻ 💸 Đối soát thực chi: so tiền thực chi với dự kiến theo tháng, gắn khoản chi vào đơn, xem lệch, chốt tháng; chưa đối soát quá 7 ngày sẽ báo 🔔.
![① Chi phí theo khách hàng · ② Thực chi & ghi nhận tháng (đối soát) · ③ Nhập chi phí](chi_phi_1.jpg)
![① Tab Nhập chi phí: chọn Nhập tay / Nhập Excel, loại chi phí → 💾 Lưu](chi_phi_2.jpg)
![① 💸 Thực chi & ghi nhận tháng: so thực chi với dự kiến theo tháng, chốt tháng](doi_soat.jpg)

## Kho hàng | Kho hàng và giá mua kho
Xem tồn kho, giá mua theo mã hàng (giá kho dùng làm giá vốn khi báo giá). Tìm bằng 🔍 thanh đầu.
Tick các dòng → 📄 Tạo báo giá từ dòng đã tick. 🖼 Ảnh hàng: thay/thêm ảnh → 💾 Lưu ảnh; 🖼 Tự tìm ảnh hàng tiêu chuẩn.
⋯ Công cụ: 📥 Import kho từ Excel (Upload → 🚀 Kiểm tra & Import; dòng lỗi báo riêng), 🔗 Tự gắn SKU (MISA), 🏷 Import mã nội bộ, ♊ Dọn dòng trùng (tải sao lưu trước), ⬇ Xuất Excel. Xoá sạch kho chỉ Giám đốc/Admin.
![① ⋯ Công cụ: Import kho từ Excel, gắn SKU, ảnh hàng, Xuất Excel](kho.jpg)

## Master data | Dữ liệu gốc: khách hàng, NCC, mã hàng
Tab con: KHÁCH HÀNG · NHÀ CUNG CẤP · MÃ HÀNG (SKU) · 📜 GIÁ CŨ · IMPORT MISA · TEMPLATE · IMPORT DATA.
Khách/NCC: ＋ Thêm → 💾 Lưu thay đổi; ⋯ Công cụ: 📥 Import từ Excel, 🔎 Rà trùng, 👤 Gán Sales phụ trách, 🔐 Cấp mã kín, ⬇ Xuất Excel. Thêm khách/NCC ở đây trước để các tab khác chọn được.
Mã hàng: ➕ TẠO MÃ HÀNG MỚI (khi chưa có trong MISA) → ✅ Tạo mã hàng; 🔎 Rà trùng mã; 🔗 MÃ BÍ DANH (mã của khách / mã NCC cho 1 mã hàng); 🔗 Gắn mã MISA cho bảng giá mua kho; ⬇ Xuất Excel mã mới cho MISA.
📜 GIÁ CŨ: nạp lịch sử giá (Google Sheet hoặc file Excel) → xem trước → ✅ NHẬP. IMPORT MISA: 🔄 Nhập danh mục hàng + tồn MISA. TEMPLATE: lưu form báo giá theo pháp nhân.
![① Tab KHÁCH HÀNG · ② Tab MÃ HÀNG (SKU); NCC, giá cũ, MISA ở các tab bên cạnh](master.jpg)

## Người dùng | Người dùng, phân quyền, sao lưu
Tab con: Tài khoản · Phân quyền · Nhật ký thao tác · Sao lưu dữ liệu · 📣 Thông báo. Chỉ Giám đốc và Admin vào được.
Tạo tài khoản (chọn vai trò) → 💾 Lưu; Đặt lại mật khẩu cho người quên. Nhật ký: ai sửa gì, trước/sau. 📣 Thông báo: danh sách email nhận báo, 📧 Gửi email thử.
🔒 Khóa kỳ chứng từ (chỉ Giám đốc). 🟡 Duyệt báo giá lãi thấp: bật + nhập ngưỡng → 💾 Lưu cấu hình duyệt.
Tự đổi mật khẩu: 👤 trên thanh đầu.
![① Tài khoản · ② Phân quyền · ③ Nhật ký thao tác](nguoi_dung.jpg)

## - | Câu hỏi hay gặp
Không thấy PO vừa nhập? Bấm ↻ trên thanh đầu, hoặc gõ số PO ở 🔍 (danh sách PO khách ẩn PO đã đặt đủ NCC và PO đã hoàn tất).
Nhập sai số PO? Quản lý PO › tick PO › 🔢 Đổi số PO. Xoá nhầm PO? Quản lý PO › 🗑 Đã xoá › tick PO › mật khẩu › ↩ Khôi phục PO (tìm bằng 🔍 trên thanh đầu, không có ô tìm riêng).
Cảnh báo không mất? Cảnh báo chỉ mất khi làm thao tác thật (đặt NCC, lưu chứng từ, ghi thu tiền…). Nếu bước không cần làm: ⋯ Bỏ qua bước.
Lãi khác nhau giữa các tab? Mọi tab dùng chung giá mua khai HQ + chi phí chuẩn PO; kiểm ở Dashboard › 🔩 Giá vốn từng item.
Không tải được file / Drive lỗi? Xem cảnh báo ☁️ trên 🔔 hoặc Hóa đơn & Chứng từ › Kiểm tra lại kết nối Google Drive.
