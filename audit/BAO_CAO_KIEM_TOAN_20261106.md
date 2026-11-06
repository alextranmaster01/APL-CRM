# BÁO CÁO KIỂM TOÁN APL-CRM (Streamlit staging) – 06/11/2026

Phạm vi: CHỈ Streamlit (anh Alex chốt 06/11, không kiểm web/Vercel). Baseline: branch `staging` f75be19, sau đó gộp thêm #163–#165 (edb867d).
Rollback: branch `backup/hang-cua-GPT-luc-truoc-STAGING-20261106` (= f75be19) và `backup/hang-cua-GPT-luc-truoc-20261106` (= main 6235486).
Dữ liệu: Supabase STAGING `qxmmqwrnbfibhvdimusl`. Production `eqrfcbsiwqyplqrdstub` KHÔNG được kết nối.
Lưu ý độc lập: chỉ có 1 AI. Em tách riêng 3 bước dựng, phản biện và kiểm thử, nhưng đây KHÔNG phải đánh giá độc lập thực sự.

---
## 01 – CODEBASE INVENTORY
| File | Dòng | Hàm | Ghi DB | Ghi chú |
|---|---|---|---|---|
| streamlit_app.py | ~16.000 | 667 | insert 21, update 19, delete 37, rpc 12; 28 bảng | Toàn bộ nghiệp vụ |
| erp_customs_valuation.py | 389 | 9 | qua callback | Định giá hải quan (AST an toàn) |
| erp_guardrails / erp_workflow / erp_po_hub / po_quote_identity / po_search_ui | 110–182 mỗi file | 8–11 | 0 | Hàm thuần |
| erp_v4_home / v4_drilldown / v4_style / alert_ui / control_center / workspace_taskbar / glass_theme | 64–1.691 | – | 0 | Giao diện |
| sql/*.sql | 11 file | – | – | 15 RPC trên staging |

Chi tiết: `audit/evidence/01_inventory.txt`. DB staging có 71 bảng và 15 RPC (đọc qua REST).
**Chưa kiểm** (NOT VERIFIED): `web/` (ngoài phạm vi), Apps Script `appscript/`, Google Drive (không có OAuth staging), Telegram, luồng worker nền (ảnh tự động, Telegram), RLS cho user thường (thiếu anon key), sao lưu/khôi phục DB.

## 02 – ALGORITHM AUDIT
| Thuật toán | Bất biến kiểm | Phương pháp | Kết quả |
|---|---|---|---|
| quote_calculate (giá, GAP, chi phí, lãi) | Lãi = công thức workbook; cảnh báo khớp số; tính lại không đổi; dòng độc lập | Oracle Decimal tính tay, 16 ca + 4 property (750 bộ sinh) | PASS |
| parse_number / eval_cell_formula | Số kiểu VN; công thức lỗi → None, không thành 0 | 30 + 14 ca | **Lỗi → đã sửa** (chia 0 / lũy thừa ra 0 âm thầm) |
| calc_formula hải quan | Không eval tùy ý; chặn injection | 18 ca | PASS |
| allocate_freight | Tổng phân bổ = tổng nguồn; dòng nặng không rẻ hơn | 6 ca + 2 property (500 bộ) | **Lỗi → đã sửa** (lệch do làm tròn) |
| po_profit_actual | Thuế/cước tờ khai không tính 2 lần; PO NCC dùng chung chia đúng phần | 5 ca | **P1 → đã sửa** |
| plan_quote_save (-R) | Số mới / không đổi / -R tăng đúng; tách khách | 10 ca | 1 lỗi P3 → đã sửa |
| record_quote_wins | 1 item = 1 kết quả; lưu lại không nhân; PO đợt 2 cộng dồn | 4 ca | **Lỗi → đã sửa** |
| cust_po_state | Bảng chân trị đủ tổ hợp 3 trạng thái cha × 0–2 PO NCC con | 108 ca | PASS |
| supplier_pay_plan | Tổng % = 100; hạn đúng | 10 ca | 1 ca chờ anh quyết (tổng >100%) |
| receivable_aging / payment_due_date | Biên nhóm tuổi nợ; không bỏ sót HĐ | 14 + 5 ca | **Lỗi → đã sửa** (HĐ chưa có hạn bị loại khỏi tổng nợ) |
| match_quote_line | Không ghép mờ; NEW/USED, ORIGINAL/COPY | 10 ca | **Lỗi → đã sửa** |
| cross_customer_conflicts / guardrails | PO trùng khách khác; cảnh báo thanh toán | 7 ca | PASS |

## 03 – DEFECT REGISTER
| ID | Mức | Vị trí | Nguyên nhân gốc | Tái hiện | Sửa | Trước → Sau |
|---|---|---|---|---|---|---|
| AUD-P1-01 | P1 | po_profit_actual | Tỷ lệ chia tờ khai chỉ tính PO NCC của PO khách đang xét → 1 tờ khai 2 PO tính 100% cho mỗi PO | PP003 | Chia theo trị giá TẤT CẢ PO NCC gắn tờ khai | FAIL → PASS |
| AUD-P1-02 | P1 | po_profit_actual | PO NCC phục vụ nhiều PO khách: tiền trả NCC tính hết cho 1 PO | PP004 | Nhân tỷ lệ phần của PO khách | FAIL → PASS |
| AUD-P1-03 | P1 | save_declaration, save_customer_po, create_supplier_pos, save_cost | XÓA bản cũ rồi mới GHI → lỗi giữa chừng mất tờ khai/PO | DI002, DI003, DBW-006 | `db_replace_rows`: ghi mới → xóa cũ; tờ khai: ghi dòng → cập nhật header → xóa dòng cũ; PO NCC lỗi giữa chừng → gỡ dòng mới + trả số tracking | FAIL → PASS (giả lập + Supabase thật) |
| AUD-P2-04 | P2 | Lưu PO | 2 người lưu cùng PO cùng lúc → 2 bộ dòng | DBW-007 (thật: 2 bộ) | `_po_save_lock` + đọc thẳng DB trong khóa | DBW-009 PASS (1 bộ) |
| AUD-P2-05 | P2 | safe_math_eval/eval_cell_formula | Lỗi biểu thức trả 0.0 → giá công thức = 0, lãi ảo | CF013/014 | strict=True cho công thức ô | FAIL → PASS |
| AUD-P2-06 | P2 | allocate_freight | round() từng dòng | CA003/007 | Chia phần dư lớn nhất | FAIL → PASS |
| AUD-P2-07 | P2 | record_quote_wins | 2 dòng cùng item trong 1 PO → 2 bản ghi TRÚNG | QW001 | Gộp theo item, cộng SL | FAIL → PASS |
| AUD-P2-08 | P2 | receivable_aging/aging_digest | HĐ chưa có hạn bị bỏ khỏi tổng nợ | AR12/13 | Cột "Chưa có hạn TT", không tính là quá hạn | FAIL → PASS |
| AUD-P2-09 | P2 | po_quote_identity._rank | Cùng mã NEW vs USED / ORIGINAL vs COPY vẫn ghép → khôi phục nhầm giá | ID08/09 | Chặn khi 2 bên ghi RÕ tình trạng khác nhau | FAIL → PASS |
| AUD-P2-10 | P2 | requirements.txt | Pillow <13 đang có 8 CVE (pip-audit), bản sửa 13.0.0 | pip-audit | **CHƯA SỬA**: cần thử deploy Pillow 13 | Mở |
| AUD-P2-11 | P2 | Trang Dự án | Tên dự án đưa vào HTML không escape (XSS lưu trữ) | review | _esc() | Đã sửa |
| AUD-P2-12 | P2 | po_profit_actual (thiết kế) | Thuế tờ khai chia theo trị giá PO, không theo dòng tờ khai (dòng tờ khai không có cột PO) | review | **Cần anh quyết**: thêm liên kết dòng tờ khai ↔ PO NCC | Mở |
| AUD-P2-13 | P2 | DB | Không có khóa ngoại/unique cho dòng PO, tracking, thanh toán; staging đã có dòng mồ côi | DB12/14/18 | Cần migration + dọn dữ liệu (đụng schema) | Mở |
| AUD-P2-14 | P2 | follow_sync / crm_po_follow | Sửa PO bỏ dòng thì dòng đếm ngược giao cũ không bị xóa, vẫn giao/xuất HĐ | review mã ("Không xóa dòng cũ") | **Cần anh duyệt** (đụng luồng giao hàng) | Mở |
| AUD-P3-14 | P3 | db_insert_each (chưa dùng) | Mất mạng sau khi ghi → thử lại = trùng | DI005 | Không thử lại khi không rõ kết quả | Đã sửa |
| AUD-P3-15 | P3 | plan_quote_save + kiểm số BG đã dùng | Phân biệt hoa/thường tên khách | QS009 | So không phân biệt hoa/thường | Đã sửa |
| AUD-P3-16 | P3 | supplier_pay_plan | Điều khoản tổng >100% tự thành "100% trả ngay" | SP09 (xfail) | **Cần anh quyết** | Mở |
| AUD-P3-17 | P3 | parse_number | "12.500" kiểu Anh (12,5) đọc thành 12.500 | PN029 | Ghi nhận (quy ước VN có chủ đích) | Mở |
| AUD-P3-18 | P3 | Nhập báo giá hàng loạt | Không qua `_quote_save_lock`, không kiểm số BG của khách khác | review | Chưa sửa | Mở |
| AUD-P3-19 | P3 | Lưu PO đủ bước | PO khách → PO NCC → chi phí là 3 bước riêng, không có transaction chung | review | Cần RPC Postgres | Mở |
| AUD-P3-20 | P3 | tests-erp | 101 test giao diện FAIL sẵn (so AST với bản chụp cũ; chuỗi CSS đã đổi). "1000 test" chủ yếu là 1 kịch bản lặp 100 lần | baseline | Đã báo coordinator chuyển thread giao diện | Mở |
| AUD-P3-21 | P3 | Nhiều st.markdown(unsafe_allow_html) | Khoảng 49 chỗ chưa escape; phần lớn là số liệu nội bộ | bandit/review | Rà tiếp | Mở |

## 04 – TEST EXECUTION REPORT
| Nhóm | Số ca | PASS | FAIL | BLOCKED/NOT RUN | Loại |
|---|---|---|---|---|---|
| tests-audit (unit + property + integrity giả lập) | 295 | 294 | 0 | 1 xfail (chờ anh quyết) | Thật, chạy code app |
| Trước sửa (cùng bộ test, code baseline) | 294 | 275 | 19 | – | Bằng chứng trước/sau: `evidence/tests_audit_before.txt` / `_after.txt` |
| E2E AppTest + Supabase staging thật (đăng nhập 4 vai trò, 40 trang, 12 lần cố vào trang không có quyền) | 56 | 56 | 0 | – | Chạy app thật, KHÔNG phải trình duyệt |
| Ghi thật trên Supabase staging (DBW) | 9 | 8 | 1 | – | DBW-007 = bằng chứng race khi KHÔNG khóa; có khóa (DBW-009) PASS |
| Bất biến dữ liệu staging (DB01–DB18) | 18 | 13 | 5 | – | Dòng mồ côi / thanh toán 0đ từ dữ liệu TEST cũ |
| Khởi động không secrets (gate CI) | 1 | 1 | 0 | – | |
| tests-erp (bộ cũ) | 3.917 | 3.816 | 101 | – | 101 FAIL có sẵn từ trước, là test giao diện (AUD-P3-20) |
| Static: bandit, pip-audit | 2 | – | – | – | 11 cảnh báo (SHA1 dùng làm id, không phải bảo mật; XML), 8 CVE Pillow |
| **BLOCKED / NOT VERIFIED** | | | | | Trình duyệt thật (Playwright) cho thao tác nhập liệu; RLS user thường; Google Drive; Telegram; sao lưu/khôi phục; luồng xuyên tab đủ RFQ → thu tiền qua UI |

## 05 – DATABASE INTEGRITY REPORT
- Quan hệ PO khách ↔ PO NCC ↔ tracking ↔ thanh toán **chỉ nối bằng chuỗi số PO**, không có khóa ngoại. Staging đã có tracking/thanh toán trỏ tới PO không tồn tại (DB12, DB14) và 1 khoản trả NCC lớn hơn giá trị PO (DB18).
- Unique đã có: số tờ khai (DBW-003 xác minh), tracking PO NCC (upper(po_no)), kho file PO, repair job. **Chưa có** cho dòng PO khách/NCC → đã chặn trong app bằng khóa (AUD-P2-04). Nếu nhiều tiến trình cùng chạy (web + Streamlit) thì khóa trong app không đủ.
- Transaction: ghi nhiều bảng không nằm trong 1 transaction. Đã đổi sang ghi mới trước, xóa cũ sau, có bù trừ khi lỗi, để không mất dữ liệu. Nếu lỗi giữa chừng thì có thể còn dòng thừa, nhưng không mất dòng.
- Phân quyền: app dùng 1 key secret (bỏ qua RLS) và phân quyền ở tầng app. E2E xác minh 12/12 lần cố vào trang không có quyền đều bị đưa về trang được phép. RLS cho anon/user: NOT VERIFIED (thiếu anon key).
- Audit trail: mọi lệnh ghi qua `_QueryProxy` đều ghi `crm_audit` (ai, bảng, mô tả). Chưa lưu giá trị trước/sau.
- Backup/restore: có RPC `crm_export_backup`, nhưng chưa thử khôi phục: NOT VERIFIED.

## 06 – FINAL RISK ASSESSMENT
**Đã loại bỏ:** mất PO/tờ khai khi lưu lỗi; tính trùng thuế/cước vào lãi thực; giá công thức thành 0 âm thầm; lệch tổng cước; trùng kết quả TRÚNG; bỏ sót nợ; ghép nhầm hàng NEW/USED; 2 người lưu cùng PO (trong 1 server); XSS tên dự án.
**Còn tồn tại:** AUD-P2-10, 12, 13; P3-16 đến 21.
**Chưa kiểm chứng được:** Drive, Telegram, RLS, backup/restore, nhập liệu qua trình duyệt thật.
**Rủi ro dài hạn:** dòng mồ côi tăng dần do không có khóa ngoại; bảng lớn đọc toàn bộ (`fetch_all_rows` đọc theo trang, cache 90s) sẽ chậm khi dữ liệu tăng; số PO là chuỗi tự do nên phụ thuộc chuẩn hóa hoa/thường/khoảng trắng.
**Để giảm rủi ro:** (1) migration khóa ngoại + unique, dọn dòng mồ côi trên staging; (2) RPC transaction cho lưu PO; (3) nâng Pillow 13; (4) anh cấp anon key để kiểm RLS; (5) Playwright cho luồng nhập liệu chính.

## 07 – RELEASE DECISION
**ACCEPTED FOR STAGING** (có điều kiện): không còn lỗi P1 đã biết, test trước/sau có bằng chứng, E2E app thật 56/56, không có regression mới ở tests-erp (101 FAIL là lỗi có sẵn, đã báo).
**Production: BLOCKED / INSUFFICIENT EVIDENCE**, vì còn các mục NOT VERIFIED và mở ở mục 06. Không merge main.

---
## 08 – MỘT DỮ LIỆU GỐC & TRUY VẾT (theo nguyên tắc anh Alex 06/11)
Kết luận: **chưa đạt "một dữ liệu gốc"**. Bốn mảng anh nêu hiện vẫn lưu rời rạc ở nhiều bảng, nối với nhau bằng chuỗi số PO và **chép số tiền** thay vì tham chiếu.

| Mảng | Đang lưu ở đâu (staging) | Rời rạc thế nào | Hậu quả | Đề xuất (cần anh duyệt, đụng schema) |
|---|---|---|---|---|
| Giá vốn thực tế từng item | crm_purchases (4.765 giá mua kho), crm_quotations_log.buying_price_vnd, db_supplier_orders.buying_price_*, crm_shared_history.config_data (JSON chi phí lúc chốt PO), crm_supplier_payments (tiền đã trả theo **PO NCC**, không theo item) | 5 nơi, không có bảng "giá vốn thực tế theo dòng" | Lãi thực chỉ tính được ở mức PO (po_profit_actual), không ra lãi từng item; sửa giá 1 nơi thì nơi khác không đổi | Bảng `item_landed_cost` theo **dòng PO NCC** (id dòng = khóa): giá mua thực + thuế NK + cước phân bổ + phí. Các tab chỉ đọc từ đây |
| Chi phí NK theo dòng tờ khai | crm_customs_decl (header, PO NCC lưu dạng chuỗi "A, B"), crm_customs_lines (**không có cột PO/dòng PO**), crm_customs_valuation_lines (có source_supplier_line_id, nhưng tách riêng), crm_import_data (thư viện HS) | Dòng tờ khai không nối được tới dòng PO NCC | Thuế và cước buộc phải chia theo trị giá PO (AUD-P2-12), không đúng thuế suất từng dòng | Thêm `supplier_line_id` vào crm_customs_lines (gán khi lưu tờ khai, gợi ý từ valuation lines), phân bổ thuế/cước theo dòng → ghi vào item_landed_cost |
| Liên kết PO khách ↔ PO NCC | db_supplier_orders.customer_po + customer (chuỗi), crm_po_registry + crm_po_quote_links (bộ V4, 5 dòng, chỉ 1 chỗ code dùng), crm_po_follow (**bản chép** dòng PO khách để đếm ngược giao, có thể nhập từ Google Sheet), crm_tracking (theo chuỗi po_no) | 3 bản danh sách dòng PO khách (db_customer_orders, crm_po_follow, registry) | Sửa/xóa dòng PO khách thì crm_po_follow **không xóa dòng cũ** (follow_sync "Không xóa dòng cũ"), nên vẫn giao và xuất HĐ cho dòng đã bỏ (AUD-P2-14, mở). Không có khóa ngoại nên có dòng mồ côi (DB12, DB14) | 1 bảng dòng PO khách có id; PO NCC và giao hàng tham chiếu `customer_line_id`; registry V4 dùng làm khóa PO duy nhất |
| Đối soát công nợ | crm_payments (phải thu, **số tiền chép** từ po_follow khi giao), crm_supplier_payments (phải trả theo PO NCC), crm_paid_history (0 dòng), crm_payment_tracking (cũ, 0 dòng) | Số tiền HĐ không tham chiếu giá trị PO; không có báo cáo PO value ↔ đã xuất HĐ ↔ đã thu ↔ đã trả NCC | Sửa giá PO sau khi giao thì công nợ không đổi; trả NCC vượt giá trị PO không bị chặn (DB18) | View đối soát 4 cột theo PO (giá trị PO / đã HĐ / đã thu / đã trả NCC) + cảnh báo lệch (quy tắc 10 phần 4) |
| Truy vết thay đổi | crm_audit (ai, bảng, mô tả ngắn), crm_po_change_log (1 dòng) | Không lưu giá trị trước/sau | Không truy được "ai đổi giá từ X sang Y" | Ghi before/after cho bảng tiền (PO, thanh toán, giá vốn) trong `_QueryProxy` |
| Bảng thừa | crm_orders, crm_po_list, crm_po_tracking, crm_quotes, quotes, quote_items, quotation_items, quotations, quote_history, crm_quote_items, customers, suppliers, products, crm_products, crm_items… đều 0 dòng | Schema cũ còn sót | Gây nhầm khi ai đó viết code mới | Dọn sau khi anh duyệt |

Thứ tự đề xuất (mỗi bước có test trước/sau, làm trên staging): (1) AUD-P2-14: đồng bộ xóa dòng PO → po_follow; (2) khóa dòng PO khách/NCC + khóa ngoại; (3) dòng tờ khai ↔ dòng PO NCC; (4) item_landed_cost; (5) view đối soát công nợ; (6) truy vết before/after.
