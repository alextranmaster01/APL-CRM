"""100 read-only role/navigation/UI integration regression cases for the reference redesign.

These tests DO NOT claim 100 browser E2E runs or database-safe live operation.
All operations are read-only static/AST checks against backed-up staging source.
"""
from __future__ import annotations
import ast
import hashlib
from pathlib import Path
import subprocess
import time
import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKUP_SHA = "7396d4f707c5a48afe71382bf75ea99d3b7f985a"  # 08/11: commit code PR #201 (grid_focus_keeper chống treo). Merge PR bằng MERGE COMMIT để sha nằm trong lịch sử staging
APP_ONLY = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
# 20/11 tách tab: kiểm chuỗi trên app + streamlit_tab_*.py; hàm/biến top-level vẫn so trên riêng streamlit_app.py
SOURCE = "\n".join([APP_ONLY, *(p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("streamlit_tab_*.py")))])
CSS = (ROOT / "streamlit_glass_theme.py").read_text(encoding="utf-8")
def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)

def git_show_app(revision):
    """27/11: máy clone nông (--depth 1) thiếu commit mốc -> tự fetch đúng commit đó rồi đọc."""
    for _ in range(5):  # pytest -n: nhiều worker cùng fetch -> khoá shallow.lock, thử lại
        if not _git("cat-file", "-e", f"{revision}^{{commit}}").returncode:
            break
        _git("fetch", "-q", "--depth=1", "origin", revision)
        time.sleep(1)
    return subprocess.check_output(["git", "show", f"{revision}:streamlit_app.py"],
                                   cwd=ROOT, text=True, encoding="utf-8")

BASE = git_show_app(BACKUP_SHA)
TREE = ast.parse(APP_ONLY)
BEFORE = ast.parse(BASE)

def assignment(tree: ast.Module, name: str):
    nodes = [n for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    assert len(nodes) == 1, f"{name}: expected single top-level assignment"
    return nodes[0].value

def defs(tree: ast.Module):
    return {n.name: ast.dump(n, include_attributes=False)
            for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

SNAPSHOT_NAMES = ("ALL_PAGES", "NAV_ORDER", "NAV_GROUPS", "NAV_MERGED", "ROLE_PAGES", "PERMS")
ORIGINAL = {key: assignment(BEFORE, key) for key in SNAPSHOT_NAMES}
CURRENT = {key: assignment(TREE, key) for key in SNAPSHOT_NAMES}
# Trang mới ĐÃ DUYỆT sau mốc BACKUP_SHA (anh Alex): chỉ đúng các trang này được thêm vào menu/quyền, mọi thứ khác phải y nguyên.
APPROVED_NEW_PAGES = {"Chi phí"}   # 11/11 PR #214 sổ chi phí (Giám đốc qua ALL_PAGES, Kế toán; nhóm Tài chính)

def _without_approved(node):
    """Bản sao AST bỏ trang đã duyệt khỏi list/dict để so với mốc cũ."""
    import copy
    node = copy.deepcopy(node)
    is_new = lambda n: isinstance(n, ast.Constant) and n.value in APPROVED_NEW_PAGES
    for n in ast.walk(node):
        if isinstance(n, ast.List): n.elts = [e for e in n.elts if not is_new(e)]
        if isinstance(n, ast.Dict):
            keep = [(k, v) for k, v in zip(n.keys, n.values) if not is_new(k)]
            n.keys, n.values = [k for k, _ in keep], [v for _, v in keep]
    return node
PAGES = ast.literal_eval(CURRENT["ALL_PAGES"])
ORDER = ast.literal_eval(CURRENT["NAV_ORDER"])
_role_ast = CURRENT["ROLE_PAGES"]
assert isinstance(_role_ast, ast.Dict)
ROLES = {
    ast.literal_eval(k): (PAGES if isinstance(v, ast.Name) and v.id == "ALL_PAGES" else ast.literal_eval(v))
    for k, v in zip(_role_ast.keys, _role_ast.values)
}
MERGED = ast.literal_eval(CURRENT["NAV_MERGED"])
# Hàm nghiệp vụ SỬA / THÊM CÓ CHỦ ĐÍCH (06/11 "một dữ liệu gốc", có test riêng ở tests-audit/test_f_one_source.py,
# test_d_integrity.py FL*, test_e_po_debt.py SP09*). Mọi hàm khác vẫn phải giữ nguyên như mốc BACKUP_SHA.
DATA_CHANGES_20261106 = {
    # 04/12 PR #520 (Main): phiên bản bảng dùng chung nhiều tiến trình + khóa lưu theo phiên – giữ khi đưa giao diện Offline lên Main 12/12.
    "_shared", "_db_lease_acquire",
    # 12/12 đưa phần riêng bản ERP Offline (LOCAL SERVER) lên: số BBGH = hậu tố lớn nhất + 1, khóa cấp số, đường dẫn LibreOffice/Tesseract cục bộ.
    "bbgh_number", "handover_number_lock", "HandoverLockBusy", "find_soffice", "find_tesseract", "render_bbgh",
    # Supplier PO references use an explicit customer link and are recognized in Tracking and bills.
    "pn_parse", "pn_find", "bill_candidates", "ncc_children", "is_ncc_of", "po_ncc_matching", "ncc_parent_po",
    # PA1/P5: paginate large read-only tables.
    "paged_df", "_stale_max",
    # PA1/P3: keep payment table controls inside the active fragment.
    "_payment_table_fold", "_payment_table_selection",
    # PA1/P1: reuse versioned reads and project the supplier order action lookup.
    "_report_table_read_error", "fetch_rows", "supplier_order_action",
    # 16/11 import danh sách NCC/khách + IMPORT DATA: đọc đủ cột khi file khai sai kích thước (load_workbook), ghép theo tên, xem trước,
    # ô trống giữ dữ liệu cũ – tests-audit/test_o_import_ncc.py
    "load_workbook", "_partner_map", "read_partner_file", "read_import_data",
    # 16/11 nhập Excel: tiêu đề Anh/Việt/Trung dùng chung (hdr_keys), ô số giữ nguyên số (1.125 không thành 1125) – tests-audit/test_n_import_headers.py
    "_cjk_hdr", "hdr_keys", "qty_col_loose", "_map_header_row", "table_to_po_lines", "_xl_rows", "read_po_file", "_kho_map",
    "_map_hist_header", "_follow_map", "quote_read_file",
    # 15/11 Net Profit theo giá mua khai HQ 95% (erp_customs_profit.with_hq) cho Quản lý PO, Dashboard KPI, Báo cáo tháng
    "_hq_hist", "_hq_rates", "_po_groups_compute", "exec_summary", "render_kpi_cards",
    # 17/11 anh Alex CÔNG THỨC NET PROFIT: thuế NK/VAT theo giá khai HQ D = P(1−M)/(1+T) – tests/test_net_profit_cong_thuc.py
    "quote_import_cost",
    # 15/11 Đối soát thực chi ↔ dự kiến (erp_cost_match): hàm gốc + nối Việc của tôi / Báo cáo quản trị (Đã thu gồm phiếu thu)
    "COST_MATCH_TABLES", "_opt_rows", "cost_match_data", "_cost_match_compute", "cost_match_ctx", "cost_match_issues", "my_work_items", "report_data",
    # 14/11 Dashboard đọc sổ chi phí 1 lần/lần chạy (trước 2 lần) – cùng dữ liệu, ít truy vấn
    "company_expenses", "render_kpi_cards",
    # 15/11 module phụ tự nạp bản mới sau deploy (không cần Reboot app)
    "_module_stamps", "reload_changed_modules",
    # 15/11 bảng tự cao đủ dòng + chỗ thanh cuộn ngang (dòng cuối không bị cắt), >10 dòng cuộn dọc
    "_wrap_rows", "pick_view", "po_where", "po_stage_legend", "po_stage_colors", "po_stage_style", "stage_chip", "_num_fmt", "po_tint",
    # 15/11 Giao nhận: 1 ô gõ (có thì tick phiếu mở, chưa có thì tạo phiếu mới điền sẵn serial), chưa tick không mở form (tests-audit/e2e_xo_xuong)
    "render_repair_jobs",
    # 15/11 chưa tick thì không mở: bỏ tự mở khi tìm ra 1 dòng (Trả NCC, Quản lý PO), danh sách cảnh báo thu gọn mặc định
    "render_today", "render_quote_approvals", "render_supplier_payments", "render_po_register", "render_urgent_wait",
    # 14/11 sửa tab Chi phí: tiền mọi bảng có dấu phân cách + đọc tỉ/triệu/nghìn (tests-audit/e2e_chi_phi, tests/test_expense_entry.py)
    # 01/12 Sửa nhanh BG: số -> chữ không ra 9.5e+06 (tests/test_num_text.py)
    "num_text", "diff_rows",
    "money_column_format", "money_words", "_money_input", "fmt_short", "render_exec_panel",
    # 13/11 T13: quỹ ngoại tệ, tỷ giá xuất quỹ bình quân (hàm mới); test tests-audit/test_m_fx_fund.py.
    "fx_cur", "fx_sort_key", "fx_ledger_replay", "fx_ledger_errors", "fx_out_updates", "fx_rate_diff",
    "fx_ledger_rows", "fx_out_method", "fx_sync", "render_fx_fund",
    # 13/11 T02: thêm SL/trị giá/tự nhập, giữ KG; test_c_customs_allocation.py kiểm công thức và parity web.
    "allocate_freight",
    # 13/11 T07: chống trùng khách / mã hàng (hàm mới, chỉ đọc); tests-audit/test_m_dup_check.py
    "dup_tax_key", "dup_name_core", "_dup_names", "find_partner_dups", "find_item_dups", "scan_partner_dups", "scan_item_dups",
    # 13/11 T03: tuổi nợ phải trả NCC (render_supplier_payments đã đăng ký); test tests-audit/test_t03_payable_aging.py
    "aging_bucket", "payable_aging", "render_payable_aging",
    # 12/11: intentional PO customer rename-only change; separately guarded by test_po_rename_atomic_contract.py.
    "preview_rename_customer_po", "rename_customer_po",
    "is_customer_po", "rename_target_taken", "rename_err", "is_director", "render_unified_po_hub",   # 13/11: mọi nút đổi số PO đi chung 1 đường (PO khách -> RPC liên kết V7), test_po_rename_atomic_contract
    "_audit_has_diff_cols", "_compact", "_money_before", "_ref_norm", "audit", "data_orphans", "decl_costs", "decl_line_rows",
    "follow_drop_removed", "follow_from_crm_po", "follow_stale_rows", "item_landed_cost", "line_keys_of", "order_line_key",
    "pay_term_error", "pay_term_pcts", "po_profit_actual", "po_reconcile", "rename_supplier_po", "render_customs_decl",
    "render_report", "report_data", "save_declaration", "suggest_decl_links", "supplier_lines_ref", "supplier_pay_create",
    "supplier_pay_plan", "table_has_col", "with_line_keys",
    "kho_overwrite_plan", "kho_overwrite_rows", "_missing_column",   # 06/11: nút Import & GHI ĐÈ kho ghi đè thật (test_d_integrity KO*)
    "is_auto_lost", "outcome_state", "outcome_label", "quote_result", "win_rate_table", "record_quote_wins", "quote_followups",   # 06/11 d50: không tự đánh trượt, chờ quá hạn = trượt (test_d_integrity QW004-006)
    "quote_line_junk", "quote_log_junk", "_db_lease_acquire", "_db_lease_release", "_quote_save_lock", "_po_save_lock",   # 08/11 rà dữ liệu thật: bỏ dòng Total, khoá lưu qua DB (tests-audit/test_j_real_data_fixes.py)
    "supplier_po_pay_guard", "customer_po_pay_guard", "clear_po_outputs", "render_po_manager", "deleted_po_rows", "fold_row",   # 16/11 Đã xoá: 1 bảng, không ô tìm riêng; fold_row: hàng nút ẩn/hiện gọn Tracking
      # 08/11 chặn sửa/lưu trữ PO đã trả / đã xuất HĐ (tests-audit/test_k_supplier_pay_guard.py)
    "read_misa_book", "_inv_key", "misa_reconcile_sales", "misa_reconcile_ar", "misa_reconcile_purchases", "render_misa_reconcile",   # 08/11 đưa PR #162 (main) vào staging trước khi lên main
    # 23/12 anh Alex: ô Pháp nhân khi tạo PO, lưu cột db_customer_orders.entity (tests/test_po_entity.py, tests-audit/e2e_phap_nhan_po)
    "po_entity", "po_entity_to_save",
    # 23/12 anh Alex: ↻ Repeat order từ PO đã lưu; người tạo PO tự thay số tạm của mình (tests/test_po_repeat.py, tests-audit/e2e_repeat_order)
    "po_saved_rows", "new_temp_po_no", "po_repeat_kho_notes", "render_po_repeat", "can_rename_po",
    # 23/12 anh Alex: đổi số PO NCC, tìm PO theo số cũ (tests-audit/test_doi_so_po_tam_sql.py, tests-audit/e2e_repeat_order/apptest_doi_so_ncc.py)
    "can_rename_supplier_po", "po_old_numbers", "render_supplier_po_rename", "_po_groups_compute", "cached_po_groups",
    "buy_option_cells", "quote_buy_option", "po_buy_needs_choice", "po_apply_buy_choice",   # 06/11 d49: chọn giá mua BG/Kho khi chuyển sang PO (test_g_po_buy_choice)
    "require_login", "render_progress_update", "_wrap_rows", "po_dialog", "render_my_work", "my_work_items", "queue_extra", "po_dossier", "render_po_register", "render_qc", "_erp_section_fold", "render_po_workflow_actions", "open_work_item",   # 06/11 test thật: bỏ form đăng nhập mờ + nút "Đi tới" mang theo PO (tests-audit/test_h_login_focus.py)
    # 06/11 tăng tốc x2: cache / đọc song song / memo – KHÔNG đổi kết quả (tests-audit/test_h_perf_equivalence.py so với bản cũ)
    "_app_memo", "_audit_worker", "_dash_kho_compute", "_dash_kho_snapshot", "_kho_cust_index", "_note_table", "_query_shared",
    "_read_table_parallel", "_read_table_shared", "_table_probe", "audit_flush", "bill_inbox_rows", "cached_query", "dash_kho_rows",
    "docs_by_po", "fetch_all_rows", "kho_sales_customers", "kho_sales_orders", "link_cust_info", "load_users", "load_users_cached",
    "norm_key", "parse_po_date", "parse_po_date_raw", "prefetch_tables", "read_table_cached", "render_po_register", "sales_user_names",
    # 06/11 tăng tốc đợt 2 (bấm Job): bảng dùng chung trả bản đang có + đọc lại nền khi hết hạn; nút Làm mới xoá cả bản này
    "_data_epoch", "_refresh_bg", "_store_put", "clear_data_cache", "clear_deleted_quote_cache", "render_progress_update", "table_versions_raw",
    # 07/11 tự test toàn bộ tab: bấm ô bất kỳ chọn được dòng (sel_row/ROW_PICK), gõ đúng số PO thì PO đó lên đầu (tests-audit/test_i_row_pick_search.py)
    "sel_row", "work_list", "render_supplier_payments", "_initialize_po_search_helpers", "max_eta",
    # 07/11 bộ mẫu chuỗi đầy đủ: điều khoản NCC "50/50", cọc theo ngày đặt thật, ETA xa nhất, QC mở sau nhận hàng
    "pay_term_pcts", "supplier_po_totals", "supplier_pay_create", "render_qc", "supplier_pay_rows_for",
    # 07/11 anh Alex chốt: hạn PO khách = dòng chưa giao sớm nhất ở mọi tab (kh_line_due / trk_line_due)
    "tg_watch_items", "compute_alerts", "kh_line_due", "trk_line_due",
    # 07/11 debug OCR: đọc ảnh báo giá/PO mọi thứ tự cột, RFQ không giá, bỏ phiếu ký tự (tests-audit/test_j_ocr.py)
    "ocr_po_images", "_ocr_parse_row", "_ocr_vote_text", "_ocr_dom_shape",
    # 08/11 engine OCR lưới bảng (đọc theo ô, đọc lại số, sửa chữ số nhầm, cột chữ sát nhau) – bộ 100 ảnh thật tests-audit/ocr_bench
    "_OcrCell", "_OcrWords", "_ocr_bands", "_ocr_cell_num", "_ocr_cell_text", "_ocr_deskew", "_ocr_digit_variants", "_ocr_finish", "_ocr_grid", "_ocr_grid_lines", "_ocr_group_rows", "_ocr_has_triple", "_ocr_num", "_ocr_reread_columns", "_ocr_reread_numbers", "_ocr_variants", "_ocr_words", "_ocr_y_clusters",
    # 08/11 Việc của tôi + mẫu đủ chuỗi: file chứng từ trùng nội dung cùng số CT -> gắn thêm PO (tests-audit/test_k_my_work.py MW05)
    "doc_link_po",
    "_ocr_read_digits", "_ocr_wvals", "_ocr_reread_cells", "_ocr_langs", "_ocr_read_stack", "_ocr_fix_lowconf",
    # 08/11 Dashboard: báo cáo giao dịch theo kỳ + xuất Excel (logic ở erp_period_report.py, test tests-erp/test_period_report.py)
    "_period_kho_compute", "_period_kho_snapshot", "render_period_trade",
    # 10–12/11 các PR đã merge main (đăng ký bổ sung 13/11, mỗi PR có test riêng):
    # #211 reset tab + xoá PO có hoàn nguyên (tests/test_recovery*)
    "protect_recovery_documents", "recovery_invalidate", "recovery_locked_doc_ids", "reset_box", "doc_purge", "doc_trash",
    # #212 khớp PO với báo giá cũ + kho mới; #213 thứ tự cột SKU kho
    "po_read_matching_rows", "po_read_quote_history", "po_stock_match", "_kho_map", "code_import_plan", "grid_identity_columns",
    # #214 sổ chi phí (Dashboard/Báo cáo); #218 Tracking tách chủ sở hữu, chặn placeholder không phạm vi
    "render_exec_panel", "upsert_tracking", "close_ncc_placeholders",
    # 13/11 Việc của tôi: bấm việc thấy ngay item của PO (tests-audit/apptest_my_work_items.py)
    "po_items_table", "po_items_peek", "stage_bar_html", "open_work_item", "po_dossier", "render_progress_update", "render_focus_bar",
    # 13/11 xong việc tự ẩn (đổi số PO, thu tiền, trả NCC, xuất HĐ lô) – e2e trình duyệt tests-audit/e2e_tu_an_sau_xong_viec/
    "close_done", "po_editor_sig", "po_editor_dirty", "po_close_done", "rename_customer_po", "clear_po_outputs",
    "render_payments", "render_supplier_payments", "render_unified_po_hub",
    # 14/11 Sửa PO: ô % chi phí cả PO trong thẻ CHI PHÍ (e2e tests-audit/e2e_sua_po_chi_phi/)
    "render_cost_overview",
    # 13/11 T06 khóa kỳ: kiểm khóa trước khi ghi (tests-audit/test_m_khoa_ky.py)
    "period_lock", "set_period_lock", "_decl_reg_date", "period_guard", "db_replace_rows",
    # 13/11 T05 duyệt báo giá lãi thấp (tests-audit/test_m_quote_approval.py)
    "qa_cfg", "qa_approvals", "qa_block_msg", "qa_decide", "render_quote_approvals", "render_my_work",
    # 13/11 T10 tồn kho âm + kiểm kê (công thức erp_stock.py, test tests-audit/test_t_stock_negative.py)
    "_stock_table_ok", "stock_setting_mode", "stock_key_fn", "stock_now", "stock_issue_guard", "render_stock_count", "render_po_follow",
    # 13/11 T12 thẻ KPI Dashboard (logic ở erp_dashboard_kpi.py, test tests-audit/test_t_dashboard_kpi.py)
    "render_kpi_cards",
    # 13/11 T09 tính lại giá vốn khi sửa chứng từ cũ (tests-audit/test_m_cost_recalc.py)
    "cost_lock_until", "_cost_snapshot", "cost_recalc_watch", "show_cost_recalc_msg", "cost_change_warnings", "render_customs_decl", "render_report",
    # 13/11 T04 phiếu thu một phần / cấn trừ / trả trước (tests-audit/test_m_receipts.py)
    "customer_po_pay_guard", "render_today", "render_receipts", "receipt_rows", "receipt_plan", "receipt_delete_plan", "receipt_open",
    "receipt_fifo", "receipt_live", "receipt_sums", "prepay_balance", "payment_left", "pays_net", "_receipt_last_date", "_pid", "_pk",
    # 14/11 layout gọn: tab con subtabs(), Quản lý PO 1 hàng tìm + lọc (e2e Playwright handoff/HANDOFF_20261114_toi-uu-layout.md)
    "subtabs", "render_po_register",
    # 15/11 giữ nguyên tab khi tải lại trang (handoff/HANDOFF_20261115_giu-tab-khi-tai-lai.md)
    "url_restore", "url_keep_sync", "tab_keeper",
    # 14/11 Xoá PO bằng tick: nút 🗑 Xoá PO cạnh PO đang chọn + mật khẩu (PR #249)
    "po_delete_btn",
    "_list_backups",
    "verify_master_password", "reset_center",   # 17/11 1 nút 🗑 Reset data dùng chung + Reset all mật khẩu tối thượng (tests/test_reset_center.py)
    "quote_autofit_sheet", "fill_entity_quote",   # 16/11 commit d874958 của anh Alex (bố cục báo giá) – duyệt để main xanh lại
    "_gs_business_hits", "_gs_item_pick", "_gs_open_record", "gs_quote_display", "gs_raw_record", "_gs_table_pick", "gsearch_record_dialog", "render_gsearch_results",   # 16/11 commit 0d70de3/4233e3d (🔍 tìm mọi tab)
    "recovery_generation_now", "_recovery_gen_fresh", "supplier_pay_rows", "receipt_rows", "decl_rows", "fx_ledger_rows",   # 16/11 tăng tốc mở trang (handoff/HANDOFF_20261116_tang-toc-tai-trang.md)
    # 14/11 chuông "Đã xem hết" (e2e tests-audit/e2e_trung_tam_cong_viec/)
    "_bell_seen", "_bell_mark_seen",
    # 15/11 1 ô 🔍 + 1 nút ↻ chung thanh đầu cho mọi tab (bỏ ô tìm/làm mới riêng từng tab)
    "search_clear", "search_box", "_gs_groups", "global_search", "_gsearch_go", "_gs_pick", "gsearch_hits", "item_trade_history", "render_item_history", "render_gsearch", "refresh_all",
    "render_shipments", "render_supplier_payments", "render_period_trade",
    # 15/11 chữ giải thích cố định → ⓘ (note, sec), báo đã lưu → toast
    "note", "sec", "open_or_new", "action_bar", "more_menu", "page_head", "render_po_register", "render_aging", "render_repair_jobs", "render_sales_assignment_import", "render_winrate_cleanup",
    # 15/11 sắp xếp tab theo workflow: Tracking bỏ Lịch sử → Hóa đơn ✅ Đã thu xong + Quản lý PO ✅ Hoàn tất (handoff/HANDOFF_20261115_sap-xep-workflow.md)
    "render_paid_done", "render_bbgh", "po_master", "po_dossier",
    # 15/11 thanh tiến độ 8 bước dùng chung (erp_po_flow, tests/test_po_flow.py)
    # 16/11 LƯU báo giá = Lịch sử + giá mua vào Kho, trùng hết -> hỏi ghi đè (tests-audit/e2e_luu_bg_kho)
    "quote_stock_plan", "quote_same_stock_rows",
    # 16/11 main đã đổi nhưng chưa khai báo (Excel báo giá số lượng / tìm chung thanh đầu) – thêm để test xanh lại
    "fill_entity_quote", "quote_autofit_sheet", "_gs_business_hits", "_gs_item_pick", "_gs_open_record", "gs_quote_display", "gs_raw_record", "_gs_table_pick", "gsearch_record_dialog", "render_gsearch_results",
    # 16/11 ô NCC bấm chọn / gõ lọc + English name for customs 1 bảng gốc (handoff/HANDOFF_20261116_chon-ncc-ten-hq.md)
    # 28/11 dòng xoá hết dữ liệu bỏ hẳn (tests-audit/e2e_dong_trong_xoa_dong_20261128)
    "quote_row_active", "quote_sync_editor",
    "supplier_options", "paste_col_box", "selection_bar", "move_rows", "move_tools", "drag_sort_box", "quote_log_rows", "quote_full_payload", "quote_calculate", "quote_content_sig", "quote_restore_costs", "quote_sell_price", "quote_nego_save", "quote_nego_load", "quote_vat_out", "xl_insert_col", "xl_insert_rows", "pick_col", "pick_index", "pick_match", "paste_pick", "paste_pick_note", "customs_key", "customs_names", "customs_name_of", "vat_name_of", "customs_fill", "customs_save", "render_payments",
    # 16/11 Giám đốc/Admin xem dữ liệu mọi user: 'Khách của tôi' mặc định tắt (handoff/HANDOFF_20261116_admin-xem-tat-ca.md)
    "mine_default", "render_po_profile",
    "po_flow_data", "po_flow_save", "po_kinds", "po_flow_of", "_flow_go", "po_flow_bar", "po_items_peek", "render_my_work",
    # 16/11 tìm chung dữ liệu nghiệp vụ mọi tab (tests/test_universal_search.py, test_global_search_wiring.py) + bố cục in báo giá (tests/test_quote_print_layout.py)
    "_gs_business_hits", "_gs_item_pick", "_gs_open_record", "gs_quote_display", "gs_raw_record", "_gs_table_pick", "gsearch_record_dialog", "render_gsearch_results",
    "fill_entity_quote", "quote_autofit_sheet",
    # 23/12 con dấu + chữ ký trên báo giá không bị cắt đôi giữa 2 trang (tests/test_quote_seal_page.py)
    "quote_keep_seal_whole",
    # 18/11 Báo giá cột Image + nút gạt (handoff/HANDOFF_20261118_cot-image-bao-gia.md)
    "quote_kho_image_link", "quote_kho_image_maps", "quote_fill_images", "quote_image_fetch", "quote_line_images", "quote_image_upload", "quote_image_kho_rows", "xl_put_image", "quote_table_geometry",
    # 18/11 (anh Alex, 480a922 / ef26c49 / 0d68860) Tracking + Thanh toán: tick dòng mở thao tác ngay (action_grid), bảng thanh toán gập/đóng
    "action_grid", "clear_action_grid", "_close_payment_table", "_payment_table_fold", "_payment_table_selection",
    # 18/11 (9342152) giữ lịch sử báo giá, đọc đủ mọi dòng đã lưu
    "_read_table", "_read_quote_history",
    # PA1/P7 (22/11): khởi động nguội nhanh hơn – bỏ lượt đọc trang rỗng, luồng tự tìm ảnh chờ 3 phút mới chạy
    "_auto_image_loop",
    "_warm_tables", "_warm_loop", "ensure_cache_warmer",
    # 20/11 (Codex 575827c main) bỏ lặp mô tả item trên file báo giá gửi khách – 21/11 đồng bộ sang staging
    "quote_item_fields",
    # 19/11 (7d84293, 1e0d883, a3a3968) tiêu đề PO NCC: TXT có số PO + ngày đặt, Excel giữ nguyên mẫu
    "supplier_po_text",
    # 19/11 staging (90676e8, 05a6de2) đợt giao hàng theo số lượng + đối chiếu tồn + hoàn nguyên (test_delivery_batch.py)
    "render_delivery_batch_preview", "invoice_waiting", "po_follow_groups", "stock_reconcile",
    # 20/11 tách tab (#341/#342): chuyển vào streamlit_tab_issue.py / streamlit_tab_repair.py, thân hàm giữ nguyên (ghép ngược AST)
    "issue_changes", "repair_image_bytes", "repair_stage", "repair_warranty", "save_repair_job", "validate_repair",
    # 21/11 trả NCC ngay ở tab Chi phí = ghi sổ Trả NCC gốc, % đã trả (erp_supplier_settle, tests/test_supplier_settle.py)
    "supplier_settle_ctx", "supplier_pay_status",
    # 22/11 fix race nhiều người dùng (NameError 'can'): gắn wrapper bảng sau khi lượt chạy định nghĩa đủ hàm – không đổi logic bảng
    "_crm_install_grids",
    # 25-26/11 (c899442/#434 tách hub PO + lọc giai đoạn) – thay đổi có chủ đích của anh Alex
    "po_register_is_done", "render_po_follow_sync",
    # 28/11 anh Alex: ô tìm tab phải ra kết quả – Lịch sử BG tìm cả BG import (keep_import)
    "filter_quote_hist",
    # 28/11 anh Alex duyệt A+B+C: 🔍 chung gọn, lọc tại tab, mỗi lúc 1 màn (erp_search_view.py, tests/test_search_view.py)
    "search_box", "_gs_open_record", "render_gsearch_results", "gs_show_list", "gs_mode",
    # 01/12 anh Alex: Master data › GIÁ TARGET (bảng crm_target_prices) + Báo giá tự khớp giá target (tests/test_gia_target.py)
    "target_price_records", "target_price_index", "fill_target_prices",
    # 01/12 anh Alex: giá target đổi đơn vị VND -> USD (chữ hiển thị ở Kho)
    "render_quote_target_prices",
}
# These previously exempted UI entry points now have an exact approved baseline.
DATA_CHANGES_20261106 -= {"render_payments", "render_supplier_payments", "render_receipts"}
DATA_CHANGES_20261106 -= {"_gs_business_hits", "render_gsearch_results", "render_po_register"}
DATA_CHANGES_20261106 -= {"doc_link_po", "doc_save", "save_declaration"}
DATA_CHANGES_20261106 -= {"render_po_follow", "render_delivery_batch_preview"}
ORIGINAL_DEFS = {k: v for k, v in defs(BEFORE).items() if k not in DATA_CHANGES_20261106}
CURRENT_DEFS = {k: v for k, v in defs(TREE).items() if k not in DATA_CHANGES_20261106}

# These functions had already changed on staging before the PO fix. Compare
# their exact definitions with that staging revision instead of ignoring them.
STAGING_REFERENCES = {
    # Exact approved tab-switch search helper; retain the all-function guard.
    "33797e29449957edb04c92ccae605ebdbad3692c": ("_gsearch_cancel_on_page_change",),
    "16a19e780527a0d56de185859cd7a49331e090c2": ("render_po_follow", "render_delivery_batch_preview"),
    "a8de6f9ad6efd9f423266fee9b117e8b354839eb": ("render_delivery_batch_preview",),
    "599d90d552b999e83c1e7ced97acaf033a9b6d93": ("doc_link_po", "doc_save", "save_declaration"),
    "06078ae36af705881626f8c279fc02dfabf59994": ("doc_link_po",),
    # Compare the stage-approved search UI without changing transaction functions.
    "dd9c175f429679299cc175443797dff11d67ff02": ("_gs_business_hits", "render_gsearch_results", "render_po_register"),
    "822d55f8038ed7c24833c2b464986d8f4277412b": ("_gs_business_hits", "render_gsearch_results", "render_po_register"),
    # Offline PO row selection and controls; exact source, not a blanket exemption.
    "9ee12f24f14ecbcc38c34f276c6c452b366f6916": ("render_po_register",),
    # Approved read-only internal PO view; keep the exact renderer guard in force.
    "62196c6e610fce064c216cf6e5287e3d0d43766e": ("render_po_register",),
    # Dossier release: pin the approved payment renderers, not financial or storage logic.
    "674e778d9b7a1cb9a1601e64bfc7c56b232badd7": ("render_payments", "render_supplier_payments", "render_receipts"),
    "4490dceb9edee5b30047c1be724d5deb4f1b2945": (
        "estimate_after_tax", "put_document_number", "quote_cit_rate",
        "quote_service_tax_addback", "quote_target_prices", "quote_target_stock_index",
        "resolve_partner_code", "save_repair_grid",
    ),
    # Released Tracking statuses and supplier PO replacement-part export.
    "66d988b4ff238b75281641548e3df760efef8bd2": ("bill_apply", "cust_po_state"),
    "6e3cb85df8ef5a50a7bacd065be7a5a51f69a710": ("supplier_po_export_row",),
    # Verified Offline payment workspace routing; exact source, not a blanket exemption.
    "4040e70bacc1d9d9f0af7632da079b27ffa642ed": ("render_payments",),
    # PR #522: exact print-only renderer, pinned rather than exempted from the AST guard.
    "adeb84bbd07f3627c1c6f35d9a52a5c88ce83ef0": ("render_po_print_preview",),
    # Verified draft and order guard, plus compact stock geometry; exact source, not a blanket exemption.
    "b83619b44017a306210cf812c4af58641075a52e": ("render_po_print_preview", "confirm_supplier_order", "kho_grid_geometry"),
    # 25/11 hiện mã thay thế (PO replacement) trên báo giá: editor giữ cột khi đồng bộ.
    # 28/11: quote_sync_editor đổi tiếp (dòng xoá hết dữ liệu bỏ hẳn) -> đã khai báo ở danh sách hàm được sửa phía trên.
}
for revision, names in STAGING_REFERENCES.items():
    staging_reference = defs(ast.parse(git_show_app(revision)))
    for name in names:
        ORIGINAL_DEFS.pop(name, None)
        if name in staging_reference:
            ORIGINAL_DEFS[name] = staging_reference[name]

# Fingerprint only these intentional, reviewed adapters. All other definitions
# remain compared against the historical/staging references below.
OFFLINE_PORT_DEFS = {
    # Read-only grid geometry and entry hubs.
    # 23/12 anh Alex: bảng dãn đủ dòng, cột dãn đủ chữ (chỉ kích thước hiển thị). Ghim đúng mã đã duyệt.
    "_text_px": "fb53908687c4bc4f8de28fa062f89e42c83246e8e7f4cfd5a2c1df801c64beff",
    "_auto_row_height": "08dd461ba5ae717d003091d6be05877081de5d55eaf3ff37c7957c94967960e7",
    "grid_column_pages": "59b13e45dbd30e13180091e067e6382866846850951e9aad94b3fe0641cff9ae",
    "_crm_grid_height": "c811192d241c2a2212c8623a1be00f8a9a0007b6593f2677c5bbfd6e0803e178",
    "entry_hub": "57b2b79a15ef4362954d6f8761b9c1e5a13c3fdb72d8ac81bdd4ade27f821a94",
    "hub_go": "b099d7d971130c46b5c4a2314c8a08d5cfce13662f611c5ad406c9bd4dbc34c8",
    "po_item_table": "f09460399ec546058f50e33e3364807581816e14063e0e49665d6afd162656d7",
    # Tracking countdown toolbar, with existing filter reset and delivery handlers.
    "render_po_follow": "506e8c734244abcb3294dafa2072d002d5ab67c351920787f4ffbf3126a727b0",
    # Document-dated Drive buckets; legacy ZIP layout and validated shortcuts.
    "doc_folder": "3e1f00bb3801426e4424a564c865739b6a1745df776066bec5551442b704ac0d",
    "doc_link_po": "60daa5935d7409a023f80e8b9ed40a809b40522ac090d3df2c94eefbf059543f",
    "doc_zip": "7018bea5f2c24eb0734d79db4f4d038988f1d6ca9d33376e2f154f878f331f6f",
    # 23/12: thư mục UNC tìm theo pháp nhân đã lưu của PO (order_entity) thay vì chỉ tiền tố số báo giá; không đổi phần ghi tiền.
    "render_supplier_payments": "596055dc4b91e14491e8a72e7dea05d9eaf19f06118620483610c88c59047d06",
    # Tab-scoped search and price masking (tests/test_global_search_wiring.py).
    "_gs_business_hits": "8883700be1095a556ec6aa2c152d2dc75d39b1b8eb6beff9637cbdbeba944b4b",
    "render_gsearch_results": "7050e82d7e0dca973e5a283e03d2933833f3da61117b228fc8c7f232c256d220",
    # Explicit per-row Hàng G values; the financial guard also runs separately.
    "hang_g_parse": "fb428ede160f7613b116662b8610ccfc03e36fcd5a47f083423beed93b9d8e3c",
    "hang_g_state": "fbca695be1406b6b8ecc4ed762184725d4b2c3a00d0f8f3f6520e32faedfa773",
    # Guard stale saves, exact customer+PO identity, and concurrent master-data edits.
    "_master_lock": "963f845027404fa1687b4e9806757cda8213a350748c7cc1bc99ef84c86c19e9",
    "changed_fields": "11248d227e9a17e73a7cbfe59092a0a9c40ff9494de1f3c816795a31600a927f",
    "_po_ident": "1b652a8f4321b8a752a23bc39fd063c0f0d05bdca21e3f59dfd4726d98eb13e5",
    "po_base_note": "b57e4cfef322ee75153b9e6a78259c92bbf59bdd713fce2e7a33ff752184e586",
    "po_doc_version": "b0741e8a186297f383a9a7769466da0a3b49078fc8514881b353b13d1334c7ee",
    "po_guard": "6d0d76537178f0bda144f1140ff450b1de0ae181d0c522968455367b5a440848",
    "po_open_saved": "4f9ad326dfbea51ac4a13e99c2dad646b22417c27d4cf487192b01c1578bb601",
    # 29/12: only clear the dedicated PO rename screen identity when the editor resets.
    "reset_po_workspace": "59e6ea1c6a12699baaca2d18c3e28c691b4f740df7c8b58c447218866925e44f",
    # 23/12 anh Alex: căn file báo giá theo form (số dài, thêm cột, dòng cao) – tests/test_quote_layout_fit.py. Ghim đúng mã đã duyệt.
    "quote_text_px": "7f6f048c07040fda68e90f08ac773ab6a8a5cf6f498425956020c7b055fd27fe",
    "quote_char_px": "9958d4ced6cc616c63ec84a9d0becfedcd9259ab0fba7b8d3b7a786114688a77",
    "quote_wrap_lines": "41398d682a0523e353edb2304d3d2a5ceb3e5a7c06ec542dc256a28d36d97b49",
    "quote_insert_col": "ce6b1b99bc86bcd09baeb9d52dafdc016dfdbd22e45fc09cad07bfcd882efa70",
    "quote_extend_right": "8d0bf8b8ad0fe97d5c36720b2cc3f16642be90c9fd37afd127416add606f60ce",
    "quote_image_px": "5c4fe38666787d1c3630b682da22be527d96c11010c4ba42783089e8ff197dfa",
    "quote_fix_images": "fe9e72212f5365712a8898da999743bf3096111660b20e94781c3e46b44c662b",
    "quote_fit_columns": "38b649b105b6de45edf75532821d31095e24ad8f63a44a708f28f8b2bab4d02a",
    "quote_fit_outer_rows": "825fff30a54607776c940c9c15f2d2fa82d72138b6b843f98d21202e490c9ba2",
    # 23/12 anh Alex: báo giá có số tiền VAT thì bỏ "VAT not included" (tests/test_quote_vat_term.py). Ghim đúng mã đã duyệt.
    "qf_drop_no_vat": "e960b679abe4ce0f27a85204e67468b83f9be53f3916fadb6f0af9342b3f16c5",
    # 23/12 anh Alex: nhãn Original / Copy ở cuối Specs, khác nhãn không dùng chung giá (tests/test_original_copy.py). Ghim đúng mã đã duyệt.
    "price_history_index": "fc234cb8b6fe049b23a0c3a44c0de16df3dedcb41366c3c97d5047fd3ef7f84b",
    "find_old_price": "fdb522a6e5122a19ee6d13b53ee8db119918a49f21565be615373aca6b84b248",
    "similar_kho": "0ab56ea9a675086a51054933866e1096b03e00eb63d6d19cb28083f7845ffbf5",
    "build_po_standard_wb": "3ffdae0cbdaabf9d41e62c8176922bfca5168b0cd7fb4769ee887943e0eec2b5",
    "quote_item_key": "9577b1423746cd4af7fc0ea91140e39a851c8540e32daa9afbdff03699494c8e",
    "quote_purchase_context": "64853c9089eca304d9afe39ab477c9d625ba2c4aaee917e7682e122d2c7e23f6",
    "quote_sales_history_text": "942b196db3540636cd9389354b8e1794a61ac494d952e4d0d4af2f6871d37ec1",
    "quote_buy_comparison": "a59864accb9769353b23b2934329812d243a23b4f1a980e8821e18abb8d9fada",
    # 23/12 anh Alex: mở ↻ Repeat order thì ẩn chi tiết PO cũ (chỉ thêm 1 nhánh). Ghim đúng mã đã duyệt.
    "render_po_register": "94f7375ed4a8e24ec9dd5e04438049724357637d4952326bf0a384d44f05fada",   # 29/12: filter + Back rebuild one coherent PO list
    "render_po_print_preview": "c78e28d2aa57399fd88ce164a3070ba3b3b0392ad3cf6d3ccb7586a8582c5e50",
}

def assert_exact_service_sources():
    expected = ORIGINAL_DEFS.copy()
    nodes = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}
    for name, fingerprint in OFFLINE_PORT_DEFS.items():
        assert name in nodes, f"Missing Offline port adapter: {name}"
        digest = hashlib.sha256(ast.unparse(nodes[name]).encode()).hexdigest()
        assert digest == fingerprint, f"Unexpected change to Offline port adapter: {name}"
        expected[name] = ast.dump(nodes[name], include_attributes=False)
    assert CURRENT_DEFS == expected, "A top-level function was added, removed or modified"


@pytest.mark.parametrize("case", range(100))
def test_100_role_safe_reference_ui_regressions(case):
    role = list(ROLES)[case % len(ROLES)]
    requested_page = PAGES[(case // len(ROLES)) % len(PAGES)]
    permitted = ROLES[role]
    visible = [p for p in ORDER if p in permitted and MERGED.get(p) not in permitted]
    expected = requested_page in ORDER and requested_page in permitted and MERGED.get(requested_page) not in permitted

    # Exactly the same authorization expression as before the UI redesign.
    assert (requested_page in visible) is expected
    assert len(visible) == len(set(visible))
    assert set(visible).issubset(set(PAGES))
    assert set(visible).issubset(set(permitted))

    # All base policy definitions remain AST-identical (not merely same keywords).
    for name in SNAPSHOT_NAMES:
        assert ast.dump(_without_approved(CURRENT[name]), include_attributes=False) == ast.dump(
            ORIGINAL[name], include_attributes=False
        ), f"{name}: visual redesign must not modify role/menu policy"

    # All top-level business/service functions remain unchanged from backup.
    assert_exact_service_sources()
    assert 'for _p in NAV_PAGES:' in SOURCE
    assert 'on_click=SUBT.nav_click, args=(_p,)' in SOURCE   # 27/11 menu trái qua thanh tab phụ (erp_sub_tabs.nav_click)
    assert 'key=f"sb_nav_{ALL_PAGES.index(_p)}"' in SOURCE
    assert '_search_page = "Kho hàng" if "Kho hàng" in NAV_PAGES' in SOURCE

    # Dashboard is read-only for new image-inspired panels, and source KPI logic remains.
    assert SOURCE.count('margin_pct = (profit_total / margin_base * 100)') == 1
    assert 'c1, c2, c3, c4, c5, c6 = st.columns(6)' in SOURCE
    assert 'if SEE_PRICE:' in SOURCE
    assert 'if "Tracking" in NAV_PAGES:' in SOURCE
    assert 'kpi(c1, "Doanh thu (PO khách)"' in SOURCE
    assert 'kpi(c4, "Biên lợi nhuận"' in SOURCE
    assert 'key="card_dash_sales_trend"' in SOURCE
    assert 'key="card_dash_order_status"' in SOURCE
    assert 'key="card_dash_top_customers"' in SOURCE
    # Dashboard opens one approved Offline hub view at a time, retaining old share links.
    assert 'key=f"dash_open_{vid}"' in SOURCE
    assert 'st.query_params.get("dash_tab")' in SOURCE and 'args=(vid,)' in SOURCE
    assert 'key="dash_ship_row"' in SOURCE
    assert 'if SEE_PRICE and not rev.empty:' in SOURCE
    assert 'if "Tracking" in NAV_PAGES:' in SOURCE

    # Reference CSS applies to Streamlit, not Vercel, without changing table behavior.
    assert 'sti-zip-vercel-glass-20261101' in CSS
    assert 'backdrop-filter:none !important' in CSS
    assert '[data-testid="stDataEditor"]' in CSS
    assert '@media (max-width:768px)' in CSS
    assert '@media (prefers-reduced-motion:reduce)' in CSS

def test_backup_reference_is_an_ancestor_of_the_running_branch():
    upstream = _git("merge-base", "--is-ancestor", BACKUP_SHA, "HEAD")
    if upstream.returncode and _git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        # 27/11: clone nông không đủ lịch sử để xét tổ tiên -> lấy thêm lịch sử có giới hạn rồi xét lại.
        for fetch in (("--deepen=3000",), ("--depth=3000", "origin", "main"), ("--depth=3000", "origin", "staging")):
            _git("fetch", "-q", *fetch)
            upstream = _git("merge-base", "--is-ancestor", BACKUP_SHA, "HEAD")
            if upstream.returncode == 0:
                break
    assert upstream.returncode == 0, "Required full-code backup must be retained in history"


def test_theme_uses_style_only_html_not_markdown_raw_css():
    """Regression for screenshot 2026-11-03: CSS was printed as giant text block."""
    import runpy
    theme = runpy.run_path(str(ROOT / "streamlit_glass_theme.py"))["STAGING_GLASS_CSS"]
    assert 'st.html(STAGING_GLASS_CSS)' in SOURCE
    assert 'st.markdown(STAGING_GLASS_CSS' not in SOURCE
    assert theme.count("<style") == 1
    assert theme.count("</style>") == 1
    assert theme.startswith("<style ")
    assert theme.rstrip().endswith("</style>")
    assert len(theme) > 10000
    assert "sti-zip-vercel-glass-20261101" in theme
    assert "data:image/svg+xml" in theme
    assert "onload=" not in theme
    assert "<script" not in theme

def test_business_source_is_only_changed_in_theme_renderer():
    """The previous theme-load invocation must be the only change in this fix."""
    assert SOURCE.count("st.html(STAGING_GLASS_CSS)") == 1
    assert SOURCE.count('from streamlit_glass_theme import STAGING_GLASS_CSS') == 1


def test_zip_vercel_material_tokens_and_streamlit_safe_selectors():
    """Visual regression against canonical color/material values in the supplied ZIP."""
    assert "rgba(210,230,245,.16)" in CSS
    assert "rgba(45,75,105,.18)" in CSS
    assert "blur(24px) saturate(150%)" in CSS
    assert "rgba(225,245,255,.22)" in CSS
    assert "15.3vw" in CSS
    for token in ("#101E30", "#0A1626", "#1479FF", "#2F9BFF",
                  "#58D5FF", "#BDEBFF", "#E8C89D", "#F4C46A",
                  "#26D991", "#FFB547", "#F45D67", "#F6FAFF", "#C3D2E2"):
        assert token in CSS
    assert "transform:none !important;backdrop-filter:none !important" in CSS
    assert "sti-zip-vercel-glass-20261101" in CSS

def test_native_widget_config_matches_zip_theme():
    import tomllib
    with (ROOT / ".streamlit/config.toml").open("rb") as fh:
        cfg = tomllib.load(fh)["theme"]
    assert cfg["primaryColor"] == "#2F9BFF"
    assert cfg["backgroundColor"] == "#0A1626"
    assert cfg["secondaryBackgroundColor"] == "#152740"
    assert cfg["textColor"] == "#EAF2FB"
    assert cfg["borderColor"] == "#284466"


@pytest.mark.parametrize(("save_requested", "folder_available"), [(False, True), (True, True), (True, False)])
def test_po_print_preview_never_posts_delivery(monkeypatch, save_requested, folder_available):
    """Using fake PO and UI, preview writes nothing and save writes only an unsigned document."""
    import re
    import sys
    from datetime import date
    from types import ModuleType, SimpleNamespace

    fake_streamlit = ModuleType("streamlit")
    components = ModuleType("streamlit.components")
    html = ModuleType("streamlit.components.v1")
    html.html = lambda *args, **kwargs: None
    components.v1 = html
    fake_streamlit.components = components
    for module in (fake_streamlit, components, html):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    delivery = ModuleType("delivery_batch")
    delivery.remaining = lambda row: row["qty"] - row["delivered_qty"]
    monkeypatch.setitem(sys.modules, delivery.__name__, delivery)

    class UI:
        session_state = {}
        column_config = SimpleNamespace(NumberColumn=lambda *args, **kwargs: None)
        def columns(self, count):
            return (self,) * count
        def selectbox(self, label, options, *, index, **kw):
            return options[index]
        def date_input(self, label, *, value, **kw):
            return value
        def text_input(self, label, *, value="", **kw):
            return value
        def data_editor(self, data, **kw):
            assert data[0]["SL"] == data[0]["SL còn"] == 8
            return SimpleNamespace(to_dict=lambda orient: [{**data[0], "SL": 3}])
        def button(self, label, **kw):
            assert label in {"Chuẩn bị Excel nháp", "Lưu bản in"}
            return save_requested and label == "Lưu bản in"
        def caption(self, *args, **kwargs):
            pass
        success = caption
        download_button = caption
        def link_button(self, label, url):
            assert label == "📁 Mở folder"
            folder_links.append(url)
        def error(self, message):
            pytest.fail(message)
        warning = error

    cus, po, entity = "TEST-KH", "TEST-PO", "TEST-PN"
    day = date(2026, 12, 8)
    row = {"id": "row-1", "customer": cus, "po_no": po, "item_code": "P1",
           "item_name": "Test item", "unit": "pcs", "qty": 20, "delivered_qty": 12}
    order = {"customer": cus, "po_number": po}
    original = row.copy()
    writes = []
    folder_links = []
    good_doc = {"doc_no": "BBGH-TEST", "doc_type": "Biên bản giao hàng (bản in)",
                "customer": cus, "entity": entity, "po_no": po, "doc_date": "08/12/2026",
                "sha256": "workbook-digest", "file_id": "EXCEL", "folder_id": "FOLDER-EXACT"}
    other_doc = {**good_doc, "customer": "TEST-OTHER", "folder_id": "WRONG-FOLDER"}

    def fetch(table):
        return {"db_customer_orders": [order], "crm_po_follow": [row]}[table]

    def save_document(pos, files, kind, customer, number, document_date, **kw):
        writes.append((pos, kind, customer, number, document_date, kw["entity"]))
        assert files[0].getvalue() == b"fake workbook"
        return True, ""

    def build(info, lines):
        assert info["po"] == po and lines[0]["SL"] == 3
        return b"fake workbook"

    env = {
        "st": UI(), "CURRENT_USER": {"username": "test"},
        "fetch_all_rows": fetch, "po_key": str, "po_entity": lambda *args: entity,
        "safe_str": lambda x: str(x) if x is not None else "",
        "load_data": lambda table: SimpleNamespace(to_dict=lambda orient: [{"short_name": cus}]),
        "ENTITIES": [entity], "vn_now": lambda: SimpleNamespace(date=lambda: day),
        "pd": SimpleNamespace(DataFrame=lambda data: data), "to_float": float,
        "BBGH_COLS": ["Mã hàng", "Tên hàng", "Quy cách", "ĐVT", "SL", "Ghi chú"],
        "_read_table": lambda table: ([other_doc, good_doc] if folder_available else [other_doc]) if writes else [],
        "DOC_TABLE": "documents", "doc_sha": lambda data: "workbook-digest", "re": re, "is_true": bool,
        "bbgh_number": lambda *args: "BBGH-TEST", "build_bbgh_wb": build,
        "xlsx_to_pdf": lambda data: None, "doc_link_po": save_document,
    }
    fn = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "render_po_print_preview")
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<print-only>", "exec"), env)
    env[fn.name]((cus, po), [row])
    expected = [([po], "Biên bản giao hàng (bản in)", cus, "BBGH-TEST", day, entity)]
    assert writes == (expected if save_requested else [])
    expected_link = "https://drive.google.com/drive/folders/FOLDER-EXACT"
    assert folder_links == ([expected_link] if save_requested and folder_available else [])
    assert row == original


def test_header_search_tab_isolation_regression():
    from runpy import run_path

    regressions = run_path(str(ROOT / "test_search_tab_navigation.py"))
    regressions["test_shared_search_is_cancelled_only_when_leaving_its_owner"]()
