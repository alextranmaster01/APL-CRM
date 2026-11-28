# HANDOFF 28/11 – Rà mọi ô tìm + sửa ô tab không ra kết quả (PR #469 staging / #470 main ĐÃ MERGE)

## Mục tiêu
Anh Alex: "nhiều ô search của tab không ra kết quả, ô search chung ra quá nhiều, loạn".

## Rà (AppTest app thật + Supabase staging, 9 màn × 5–8 từ khoá; probe: scratchpad probe.py, mẫu ở cuối)
Có 3 kiểu ô tìm chồng nhau: 🔍 chung (`render_gsearch`), ô tab ẩn nhận chữ từ 🔍 (`search_box`, chip ✕), "Tìm nhanh" ở màn hub (`data_hub`: Master, Chứng từ, Chi phí, Người dùng; Kho `ondemand_inventory_search`).
🔍 chung luôn bung bảng toàn hệ thống LÊN ĐẦU mọi tab (`render_gsearch_results` → `erp_global_search.search`: 40 bảng, khớp chuỗi con, không giới hạn, kéo thêm mọi dòng cùng mã/PO): 1 số PO 93–101 dòng, "3510" 442, "AP TC" 2.390, "HANSOL" 2.585.

## Lỗi ô tab đã sửa
- Lịch sử BG (`streamlit_tab_quote.py` ~752, `filter_quote_hist(keep_import=)`): ẩn BG import `IMP-` (721/795 BG) nên gõ HANSOL/1000253358 → "Không tìm thấy". Nay gõ tìm thì gồm BG import; không gõ vẫn ẩn.
- Đếm ngược (`render_po_follow`, pf_q): tìm sau khi lọc "Chưa giao"/nhóm hạn → PO đã giao không ra. Nay gõ tìm thì tìm mọi PO, từng từ, thêm specs.
- Master data khách/NCC (`render_partner_master`) + Import (`search_import_master`): str.contains thô → "cong ty" 0 dòng, gõ "(" lỗi regex. Nay norm_key từng từ.
- tests-erp/test_sti_reference_visual_100.py: thêm `filter_quote_hist` vào danh sách đổi có chủ đích.

## Ô tab chạy đúng (không sửa)
Quản lý PO (po_search_kw), Tracking Active (trk_q), Kho (search_pur), Trả NCC (suppay_q: chỉ tìm đợt CHỜ trả), Chứng từ (doc_q), Nhật ký (aud_q).

## Đề xuất chờ anh duyệt (chưa làm)
A. Trong tab: 🔍 chỉ lọc danh sách tab; kết quả nơi khác thu gọn 1 dòng "Có ở: Báo giá 3 · PO 2 · Kho 5 ▸".
B. Tìm toàn hệ thống: khớp chính xác mã/PO/BG lên đầu (1 bản ghi → mở luôn); nhóm theo đối tượng (1 PO = 1 dòng); mỗi nhóm ≤5 dòng + "Xem tất cả N ▸"; bỏ kéo dòng "cùng mã" ra danh sách chính.
C. Bỏ "Tìm nhanh" trùng ở hub, dùng 🔍.

## Test
pytest tests tests-erp 3635 (staging) / 3638 (main) đạt. Backup: backup/staging-truoc-o-tim-tab-20261128, backup/main-truoc-o-tim-tab-20261128, /mnt/project-files/backup/20261128_o-tim-tab/.
Lưu ý AppTest: rerun lỗi ButtonGroup `rc_tabs_*` (format_func) → vá `ET.ButtonGroup.indices` bắt ValueError/TypeError; đặt `gsearch` + `_gsearch_page` + `_gsearch_revision` trước run thay cho on_change.
