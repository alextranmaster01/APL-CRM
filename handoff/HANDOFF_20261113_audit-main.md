# HANDOFF 13/11/2026 – Audit code MAIN (586b0b4)

## Mục tiêu
Audit nhánh main (không phải staging): tiền, liên kết PO khách ↔ PO NCC, quyền theo vai, xoá/khôi phục PO, code gọi đúng bảng/hàm DB main. Không làm phần đổi số PO. DB main chỉ đọc.

## Cách làm (rẻ token)
- Main vẫn = 586b0b4, đúng bản thread audit trước đã kiểm (HANDOFF_20261113_audit.md): không làm lại phần đã phủ (pay guard, giá vốn, Net Profit, erp_expenses, ROLE_PAGES, render_po_delete). Chỉ rà phần chưa phủ.
- DB main (eqrfcbsiwqyplqrdstub) chỉ đọc: đủ 58 bảng + 14 RPC code gọi; RPC chỉ service_role; danh sách bảng crm_recover_data = TABLES của crm_recovery.py; total_price = qty×giá, total_vnd = qty×giá mua; không mồ côi thanh toán/lịch trả; line_key PO NCC khớp hết PO khách; không trùng line_key/tracking/hoá đơn.
- Đã đọc kỹ: crm_recovery (plan_delete) + SQL crm_recover_data (đối chiếu baseline, khoá bảng, chặn CASCADE, chặn khôi phục khi PO đã tạo lại) → không lỗi.
- ruff F821/F811/B023/F841: chỉ false positive (lambda dùng ngay trong vòng lặp, biến có guard).

## Kết quả
| Lỗi | Mức | Đã sửa | PR |
|---|---|---|---|
| Sales (không có quyền xoá) vẫn khôi phục được PO lưu trữ cũ (Quản lý PO > Lưu trữ) bằng mật khẩu của mình → ghi lại PO + thanh toán vào sổ. Main đang có 4 bản lưu trữ chưa khôi phục | Trung bình (quyền + tiền) | Có: chỉ Giám đốc/Admin (`can("danger")`) | xem PR |
| Giao dịch theo kỳ: 2 khách trùng số PO → dòng PO NCC lẻ (cước, phụ kiện) của khách thứ 2 bị bỏ khỏi giá mua → lãi gộp cao ảo | Thấp-TB (tiền báo cáo) | Có | xem PR |
| Giao dịch theo kỳ: dòng khách không khớp line_key lấy theo mã hàng cả dòng NCC đã gắn line_key dòng khác → 1 dòng ôm giá mua dòng khác | Thấp | Có | xem PR |
| Lưu mục tiêu doanh số: xoá bản cũ rồi mới ghi → lỗi mạng giữa chừng mất mục tiêu | Thấp | Có: ghi mới trước, xoá id cũ sau | xem PR |

## Sửa
- `streamlit_app.py` render_po_manager: chặn khôi phục nếu không `can("danger")`; render_sales_targets: ghi mới → xoá id cũ.
- `erp_period_report.py` period_trade_report: lượt 2 xét theo cặp (PO, khách); fallback mã hàng bỏ dòng NCC mang line_key khác.
- Test: `tests-erp/test_period_report.py::test_same_po_two_customers_and_line_key` (FAIL trước sửa 110≠117, PASS sau); `tests-audit/apptest_restore_quyen.py` (app thật, Sales/Kế toán/GĐ; FAIL trước sửa với Sales, PASS sau).
- Toàn bộ test: tests + tests-erp 3544 PASS; tests-audit + test_*.py gốc 472 PASS, 11 skip.

## Còn dở / đề xuất
- SQL `crm_restore_po` chưa kiểm vai người gọi (app dùng service_role nên chặn ở app là đủ); nếu muốn chặn ở DB cần thêm tham số actor như crm_recover_data → cần anh chạy SQL main.
- Đặt mục tiêu doanh số: Sales/Kế toán (có see_price) đều đặt được mục tiêu công ty. Chưa đổi (quyết định sản phẩm), hỏi anh nếu cần chỉ Giám đốc.
- Vẫn còn đề xuất của audit trước: ràng buộc SQL crm_reconcile/classify_company_expenses.
