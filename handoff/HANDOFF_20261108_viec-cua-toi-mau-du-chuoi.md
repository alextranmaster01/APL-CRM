# 08/11 – Sửa tab Việc của tôi + mẫu test staging đủ chuỗi (BG → PO → PO NCC → chứng từ)

**Mục tiêu (anh Alex):** "sửa tab công việc hôm nay"; PO NCC TEST-WQ-NCC-003 không có dữ liệu liên quan → phải có mẫu hoàn thiện (đủ PO, báo giá, chứng từ) mới test thật được.

## Dữ liệu staging (anh duyệt xoá 08/11)
- Backup trước khi dọn: `/mnt/project-files/backup/staging_mau-test_20261108/truoc-don_TEST-rows.json` (mọi dòng TEST-*/TR*-/DEMO-TEST của 31 bảng).
- Đã dọn mẫu chắp vá: TEST-WQ-*, TEST-S-* (PO/PO NCC/tracking/thanh toán/BG/tờ khai), TEST-E2E-*, TEST-R-T* (100 dòng tracking mồ côi, không rõ script sinh), TEST-R-PO001…099 cũ (không có BG), TEST-V4/HUB. Chứng từ cũ → Thùng rác (`deleted=true`, DB cấm xoá cứng).
- GIỮ: master data TEST-R-KH*, TEST-R-NCC*, kho TR-ITEM-*, và Issue / Dự án / Sửa chữa TEST-S (tab khác, chưa nối lại mẫu mới). 1 dòng crm_po_registry TEST-HUB còn lại (khoá ngoại).
- Bộ mới (sinh bằng nút thật, AppTest đăng nhập audit_gd):
  - Báo giá TEST-R-BG101…140: nhập tay mã/tên/specs/SL → 🔗 Matching → ✅ Áp giá kho → 🎯 % LN → 💾 LƯU LỊCH SỬ (ngày BG lùi về trước ngày PO 3–15 ngày).
  - PO TEST-R-PO101…140: từ BG qua ĐƠN BÁN (`_po_from_quote`, đúng gói nút btn_qh_to_po) → chọn Logo/Khai báo "áp cho cả PO" → ✅ XÁC NHẬN PO. Kiểm: PO khách gắn quote_ref = BG, item TRÚNG, PO NCC theo NCC, file PO NCC, tracking, đếm ngược.
  - TEST-R-BG900…907: BG chưa có PO (việc "Báo giá chờ khách phản hồi").
  - Đẩy trạng thái: `staging_full_chain_advance.py` (đặt NCC → bill → về kho → QC → giao + biên bản → HĐ + file HĐ → thu tiền), mức ngẫu nhiên seed cố định.
- Chạy lại: `SAMPLE_TOKEN=<token GĐ> CHAIN_JSON=/tmp/x.json python tests-audit/staging_full_chain.py --bg --n 10 --start 141 --seed 9 [--bg-only N]` rồi `python tests-audit/staging_full_chain_advance.py` (cùng CHAIN_JSON). Chạy song song nhiều dải --start được.

## Sửa code (streamlit_app.py › `my_work_items`)
1. 1 PO NCC nhiều đợt Trả NCC tới hạn → 1 dòng "Trả NCC (n đợt) · hạn đợt gấp nhất" (trước: lặp 2 dòng giống hệt).
2. PO NCC sắp đến hạn NCC giao về → "NCC sắp đến hạn giao về · Hỏi NCC" (trước: "Sắp đến hạn giao · Chuẩn bị giao" như giao khách).
3. PO NCC còn "Chờ đặt hàng" mà đã/sắp tới ETA → "PO NCC chưa đặt hàng… · Đặt NCC" (gấp) và gộp 1 dòng với cảnh báo chưa đặt (trước: "NCC giao về trễ · Hỏi NCC" – chưa đặt thì không hỏi NCC được).
- Không đổi `compute_alerts` (dùng chung chuông/Trung tâm/Dashboard) – chỉ đổi cách tab Việc của tôi diễn đạt + điều hướng.

## Kiểm chéo
| Sửa | Nơi dùng | Kết quả |
|---|---|---|
| my_work_items | render_my_work, WORK_ACTIONS/open_work_item (route theo "Làm": Đặt NCC → Quản lý PO 🏭, Hỏi NCC → form tiến độ) | test_h_login_focus LH10–17 đạt |
| không đổi compute_alerts | chuông, Trung tâm, Dashboard, render_focus_bar | giữ nguyên |

## Test
- `tests-audit/test_k_my_work.py` MW01–04 (chạy đúng hàm của app với dữ liệu giả): code cũ lỗi 3/4, code mới đạt.
- pytest tests-erp + tests-audit/test_h_login_focus + test_i_row_pick_search + test_k: 3656+ đạt (cần fetch origin/main + lịch sử staging).
- Trình duyệt thật (Playwright, staging, audit_gd): `/mnt/project-files/test-robot/pw/sc_mw.js` 19/19 đạt – đọc đủ 185 dòng (cuộn bảng), không dòng lặp, không mẫu chắp vá, PO NCC không bị gán việc giao khách; 7 loại việc đang có trên staging (Giao hàng, Xuất HĐ, Trả NCC, QC, Hỏi NCC, Chuẩn bị giao, Gọi hỏi lại) bấm 1 dòng → đúng chỗ + đúng PO.
- Sinh mẫu: 55 PO + 8 BG đạt 63/63; đẩy trạng thái ~700 bước kiểm DB, 1 lỗi thật (PO126: HĐ trùng file) → đã sửa doc_link_po, chạy lại đạt.
- Loại việc hiện chưa có dòng trên staging (do dữ liệu, không phải lỗi): Đặt NCC (PO NCC chưa đặt sẽ hiện sau 24h), Thu tiền/Nhắc thu (HĐ chưa tới hạn), Bổ sung, Tạo PO NCC – đã có test đơn vị LH12–17.

## Lưu ý lần sau
- Robot bấm bảng glide: đo chiều cao dòng bằng đường kẻ canvas (dòng tự xuống dòng nên cao 68–76px, không phải 35px).
- AppTest: number_input `_grid_detail_*` trong popover 📖 làm AppTest lỗi KeyError → generator bỏ qua ô đó.
- Việc còn dở: nối lại mẫu Issue / Dự án / Sửa chữa vào bộ TEST-R (hiện vẫn trỏ TEST-S đã xoá).
