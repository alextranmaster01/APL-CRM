# HANDOFF 13/11/2026 – Audit toàn bộ code (token tối thiểu)

## Mục tiêu
Audit Streamlit main 586b0b4 so với staging 3e345b1: toàn vẹn tiền (giá vốn, công nợ, Net Profit, trừ trùng), liên kết PO khách ↔ PO NCC, quyền theo vai, lệch main/staging. Không làm phần đổi số PO, không sửa web, DB main chỉ đọc.

## Cách làm (rẻ token)
1. `git diff main origin/staging --stat`: staging = main + đúng phần đổi số PO (erp_po_rename_router.py, SQL V6, test). Không có lệch nào khác.
2. `ruff --select F821,F811,E9,B006,B008…` trên mọi .py: 6 cảnh báo, đều là false positive (biến có guard `in globals()`, import xoá sau dùng).
3. Chạy test có sẵn (cần `pip install hypothesis`; `.streamlit/secrets.toml` giả có `[supabase]` + `[google_oauth]` cho AppTest): main 4004 PASS, staging 4026 PASS. `tests-erp/test_sti_reference_visual_100.py` cần git history (clone shallow thì bỏ qua).
4. Đọc đúng hàm rủi ro: supplier_po_pay_guard, customer_po_pay_guard, item_landed_cost, po_profit_actual, report_data, Dashboard lợi nhuận sau phí, erp_expenses (cost_report, profit_adjustment, normalize, panel đối soát), can/ROLE_PAGES/NAV_PAGES, render_po_delete.
5. DB main CHỈ ĐỌC: 14 RPC code gọi đều có; trả NCC > PO NCC = 0; HĐ > PO khách = 0; lịch trả không có PO NCC = 0; PO NCC trỏ PO khách không tồn tại = 0; dòng PO khách trùng = 0; sổ chi phí main đang rỗng.

## Kết quả
| Lỗi | Mức | Đã sửa | PR |
|---|---|---|---|
| Đổi hạch toán dòng chi phí ĐÃ LƯU bỏ qua quy tắc lúc nhập: vận chuyển gắn PO đổi sang "Chi bổ sung" → trừ trùng (tạm tính trong lãi PO + chi bổ sung) | Cao (tiền) | Có | staging (xem dưới) |
| Đổi phân loại dòng đã lưu: "Vận chuyển thực tế đã chốt PO" đổi sang Taxi/Khác vẫn thay cước tạm tính; "Khác" gắn PO đổi sang Vận chuyển khi đang Chi bổ sung → trừ trùng | Trung bình | Có | như trên |
| Lỗi quy tắc ở "Lưu phân loại" bị nuốt thành câu chung chung | Thấp | Có | như trên |

Đã kiểm, KHÔNG lỗi: chặn giảm PO NCC dưới đã trả / PO khách dưới đã xuất HĐ (chỉ 1 đường lưu, có guard); Net Profit tab Chi phí = Dashboard (công thức thay tạm tính 1 lần); quyền: Kế toán không thấy giá vốn/lãi, trang ngoài vai bị trả về trang mặc định, xoá PO cần quyền danger + mật khẩu + bản chụp khôi phục.

## Sửa
- `erp_expenses.py`: thêm `scope_rule()` (1 quy tắc chung) + `check_saved()`; `normalize`, "Lưu phân loại", "Ghi nhận đối soát" cùng gọi. Không đổi SQL, không đổi DB.
- Test: `tests/test_company_expenses_ledger.py` (4 case SavedRowRules); `tests-audit/apptest_chi_phi_rev2.py` thêm 3 bước bấm nút thật (chặn + không gọi RPC; hợp lệ vẫn gọi RPC).

## Còn dở / lưu ý
- Lên main: chỉ cherry-pick commit sửa erp_expenses.py + 2 test (file giống hệt giữa main và staging), KHÔNG merge staging nguyên khối (còn phần đổi số PO chưa duyệt).
- Nên thêm cùng ràng buộc vào SQL `crm_reconcile_company_expenses` / `crm_classify_company_expenses` (chặn ở DB) – cần anh chạy SQL trên main, chưa làm.
- Khớp khách ở sổ chi phí là so chữ chính xác (casefold), khác `customer_match` (alias) ở giá vốn; hiện an toàn vì lúc lưu đã bắt khớp đúng tên trong lịch sử PO.
