# HANDOFF 16/11 – Dashboard: biên lợi nhuận −90% + chia 3 tab con

## Mục tiêu (anh Alex)
1. Biên lợi nhuận Dashboard −90.3% (Lợi nhuận sau phí âm 266,7tr trên 295,4tr) → kiểm công thức cho chuẩn.
2. Dashboard chia 2–3 tab, mỗi tab vừa 1 màn hình, không kéo xuống.

## Nguyên nhân −90%
DB main (chỉ đọc): sổ chi phí công ty TRỐNG → không phải do chi bổ sung. PO NEXGA-AJAX / VTN00001451 lưu 8 dòng crm_shared_history,
MỖI dòng mang CẢ bảng full_data 8 item. `erp_customs_profit.with_hq` cộng chênh giá khai HQ theo full_data của từng dòng → cộng 8 lần.
Số main: lãi lý thuyết 98,16tr; chênh HQ bị nhân = −364,9tr → −266,8tr (khớp ảnh). Tính 1 lần = −145,3tr → lãi HQ −47,2tr (−16,0%).
Lãi theo giá mua thật (bảng chi phí PO) = 98,16tr / 295,4tr = 33,2%.
Cùng lỗi nhân bản ở: `erp_expenses._items` (cost_report tab Chi phí), `erp_cost_match.full_of` (đối soát thực chi), `po_profit_actual` (lãi thực PO), `po_view`.

## Đã làm
- `erp_customs_profit.po_items(rows)` (mới, hàm gốc): gộp item các dòng cùng PO, bảng full_data trùng y hệt chỉ lấy 1 lần.
  Dùng ở `po_view`, `erp_cost_match.full_of`, `streamlit_app.po_profit_actual`; `with_hq` + `erp_expenses._items` bỏ bảng trùng cùng PO.
- KPI Dashboard: "Lợi nhuận sau phí"/"Biên lợi nhuận" vẫn theo giá khai HQ (rule 15/11), dòng phụ hiện thêm "theo giá mua thật X / Y%".
- Dashboard 3 tab con `subtabs(..., "dash_tab")`, `DASH_TABS`, thêm `dash_tab` vào URL_KEEP (F5 giữ tab):
  - 📊 Tổng quan: Năm/Kho/Kiểm tra PO 1 hàng, 1 dòng tổng chi phí (thay st.metric to), 6 KPI, 3 biểu đồ (cao 200).
  - 🧭 Điều hành & phân tích: Báo cáo quản trị (chuyển từ trên đầu trang vào đây), 5 chỉ số điều hành, KPI dòng tiền (công tắc), 1 hàng Hàng về/Tracking, các mục gập 01 Mục tiêu · 03 Khu vực · 05 Trúng BG · 06 Sales.
  - 🧾 Giao dịch theo kỳ: render_period_trade (không nạp dữ liệu Dashboard → nhanh hơn).
  - Bỏ (trùng chỗ khác): hàng 6 nút tắt (= thanh trái), bảng PO gần đây (= Giao dịch theo kỳ), Hoạt động/cảnh báo (= 🔔), thẻ "Xem công việc cần xử lý".

## Test
- tests/test_hq_dedupe_full_data.py (trước sửa 4 FAIL, sau PASS). tests-erp/test_sti_reference_visual_100.py cập nhật khung mới.
- e2e: tests-audit/e2e_dashboard_ky/serve_dash.py (DB giả NEXGA 8 dòng lặp) + e2e_dashboard_tab.py: 3 tab không lỗi, biên −18,2% (trước −172,4%), F5 giữ tab – ALL PASS.
- Đo 1440×900: Tổng quan ~930px, Điều hành ~830px, Giao dịch theo kỳ ~830px (trước 1 trang ~3000px).
- Ảnh: /mnt/project-files/audit/dashboard_tab_20261116/.

## Kiểm chéo
| Sửa | Nơi dùng | Kết quả |
|---|---|---|
| with_hq | Dashboard, Quản lý PO, exec_summary, KPI lợi nhuận gộp, Trang chủ v4 | chênh HQ 1 lần/PO |
| _items | cost_report tab Chi phí, profit_adjustment | không nhân bản item |
| full_of / po_profit_actual | Đối soát thực chi, lãi thực PO | không nhân bản |
| Dashboard | DB: không thêm lần gọi; tab Giao dịch theo kỳ bỏ nạp 5 bảng Dashboard |

## Còn mở – CHỜ ANH
Theo giá khai HQ (giá khai = giá bán × (95% − thuế%)), lãi gần như = 5% − các phí (End user, Buyer, quản lý, VAT, cước) nên âm (main −16%).
Theo giá mua thật = +33,2%. Anh chọn Dashboard hiện số nào làm số chính (đã hỏi trong thread). Đổi: KPI c3/c4 trong khối `if _dt == DASH_TABS[0]`.
Dữ liệu: nên lưu PO kiểu chuẩn (full_data chỉ ở dòng đầu) – code giờ chịu được cả 2 kiểu.

## Đợt 2 (16/11 23:35) – anh Alex chọn số chính THEO GIÁ MUA THẬT
KPI "Lợi nhuận sau phí"/"Biên lợi nhuận" Dashboard: số chính = `profit_th`/`margin_th` (bảng chi phí PO, cùng chi bổ sung), dòng phụ = theo giá khai HQ.
Main: +33,2% (phụ −16%). Các màn khác (Chi phí, exec_summary, KPI lợi nhuận gộp) vẫn theo HQ như rule 15/11 – chưa đổi.
e2e: biên chính 40,2% / phụ −18,2% (dữ liệu mô phỏng) PASS; 4152 PASS.

## Đợt 3 (16/11 23:45) – anh Alex CHỐT 2 mức lãi
1. Theo báo giá = profit thật (Profit(VND) bảng chi phí PO) → SỐ CHÍNH Dashboard.
2. Sổ sách = giá bán − giá khai HQ − thuế NK theo giá khai (≈ %profit, mặc định 5%, chỉnh được ở Bảng giá khai NK).
   End user, Buyer, GAP, phí quản lý, VAT NK, cước, payback KHÔNG là chi phí sổ sách → không trừ.
- `erp_customs_profit.gap` = (bán − khai − thuế khai) − Profit → with_hq/hq_item/po_view/Dashboard/Quản lý PO/exec_summary dùng chung.
- `erp_expenses.BOOK_EXCLUDED`: cost_report (tab Chi phí) đặt các khoản trên = 0 ở Net sổ sách, ghi chú "Không phải chi phí sổ sách"; net_theory giữ lãi báo giá.
- Main: báo giá 98,2tr / 295,4tr = 33,2%; sổ sách 18,2tr = 6,2%.
- Test: test_expense_cost_report cập nhật; tests/test_hq_dedupe_full_data.py::test_book_profit_excludes_enduser_buyer_gap; 4153 PASS; e2e ALL PASS (chính 40,2%, sổ sách 5,8%).
- Còn: điều chỉnh vận chuyển thực tế (ship_delta) và chi bổ sung vẫn áp cho cả 2 mức Net ở tab Chi phí.
