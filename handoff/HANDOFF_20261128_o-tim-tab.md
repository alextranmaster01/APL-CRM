# HANDOFF 28/11 – Ô tìm: sửa ô tab (#469/#470) + gọn 🔍 chung A+B+C (#471/#472) – ĐÃ MERGE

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

## A+B+C – anh duyệt 28/11, ĐÃ LÀM (PR #471 staging / #472 main ĐÃ MERGE) + 2 ảnh anh báo "trên/dưới mỗi chỗ 1 data"
QUY TẮC: mỗi lúc chỉ 1 màn.
- `gs_mode(nav, q, prev)` (streamlit_app.py): lượt trước có `search_box` của trang (session `_sb_cur`) → "tab"; còn lại → "full"; giữ trong `_gs_mode=(trang, chữ, mode)` tới khi đổi chữ/trang.
  - tab: danh sách tab lọc + 1 dòng `gs_tab_line` ("có ở: Báo giá 3 ▸" → `gs_show_list`, 🔎 Toàn hệ thống).
  - full: CHỈ màn kết quả, `_GS_ONLY` → `st.stop()` ngay sau `SUBT.setup` (menu trái + tab đáy vẫn còn, phần trang không vẽ). ✕ Xóa tìm (`gs_table_clear`, shortcut Esc).
  - open: `_gs_open_record` (popup "Mở …") → chỉ trang đích + nút `gs_back_full` "← Kết quả tìm".
- `erp_search_view.py` (thuần): `build(q, gsearch_hits)` → (khớp chính xác, nhóm theo đối tượng ≤5 dòng); `TABLE_TYPE`, `ID_FIELDS`; bỏ record `direct=False`. `other_pages`.
- `GS_LIST`/`GS_LIST_GROUP` + `gs_show_list(page, q, group)`: mở đúng danh sách trang (BG lịch sử, Kho tồn kho, Chứng từ tra cứu, Tracking active, Master khách/NCC/SKU, PO list).
- Khớp chính xác đúng 1 bản ghi (PO/record) → tự mở (`_gs_auto`).
- C: bỏ form "Tìm nhanh" (`data_hub` hết tham số search; Kho `ondemand_inventory_search`).
- Ảnh: /mnt/project-files/audit/gon_o_tim_20261128/ (1 BG đang mở → 2 gõ HANSOL chỉ còn kết quả → 3 Xóa tìm về BG; 4 Tracking lọc tại tab; 5 trang chính).

## Lỗi test cũ (có sẵn, không do PR này)
- tests-audit/e2e_mo_ket_qua_tim_20261128/apptest_mo_ket_qua.py: AppTest không bấm được nút trong st.dialog → FAIL cả trên staging trước khi sửa.
- tests-audit/e2e_o_tim_chung/apptest_o_tim_chung.py: KeyError po_search_kw (Quản lý PO giờ có màn hub) → FAIL cả trước khi sửa.

## Test
pytest tests tests-erp 3635 (staging) / 3638 (main) đạt. Backup: backup/staging-truoc-o-tim-tab-20261128, backup/main-truoc-o-tim-tab-20261128, /mnt/project-files/backup/20261128_o-tim-tab/.
Lưu ý AppTest: rerun lỗi ButtonGroup `rc_tabs_*` (format_func) → vá `ET.ButtonGroup.indices` bắt ValueError/TypeError; đặt `gsearch` + `_gsearch_page` + `_gsearch_revision` trước run thay cho on_change.

Kịch bản người dùng A+B+C (AppTest + Supabase staging, tài khoản claude_test): scratchpad flow.py – mở BG rồi tìm → chỉ kết quả; Xóa tìm → về BG; danh sách BG + tìm → lọc tại tab; Toàn hệ thống; tìm số PO → Khớp chính xác; mở kết quả → chỉ BG + ← Kết quả tìm; Kho Mở danh sách → tồn kho lọc 3510. ĐẠT HẾT.
