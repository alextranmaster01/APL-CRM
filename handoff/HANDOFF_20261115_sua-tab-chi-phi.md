# HANDOFF 15/11 – Sửa tab Chi phí (chuyển sang thread "Sửa tab Chi phí ver1")
Đọc trước: handoff/HANDOFF_20261114_sua-tab-chi-phi.md (Đợt 1–4).

## Đã merge main
- #256 bảng chi phí theo khách ẩn/hiện, tick khách → PO → item.
- #257 chưa tick thì không mở (Trả NCC, Quản lý PO, danh sách cảnh báo thu gọn).

## PR #258 (nhánh claude/tu-nap-module) – CHƯA MERGE, chờ anh Alex nhắn "Duyệt merge PR #258 vào main"
1. ĐÃ PUSH, CI xanh: `reload_changed_modules()` đầu streamlit_app.py. Sau deploy, module erp_*.py tự nạp bản mới, không cần Reboot app.
2. ĐANG LÀM (commit WIP trên cùng nhánh, chưa chạy đủ test):
   - Lỗi anh Alex báo: bảng Chi phí theo khách bị cắt dòng cuối. Nguyên nhân: CSS ép thanh cuộn ngang 14px, mà auto-height của Streamlit không trừ phần này.
   - Sửa trong `_wrap_rows`: khi người gọi không đặt height, đặt `height = (min(n,10)+1)*row_height + 19`. Từ 11 dòng trở lên thì cuộn dọc. Áp cho MỌI bảng.
   - Đã đăng ký `_wrap_rows` trong DATA_CHANGES (tests-erp/test_sti_reference_visual_100.py).
   - Ảnh trước/sau (Chromium chạy với ignore_default_args=["--hide-scrollbars"] mới thấy thanh cuộn) ở /mnt/project-files/audit/chi_phi_20261115/.
   - VIỆC CÒN LẠI:
     a) Chạy `pytest tests tests-erp` và tests-audit/test_i_row_pick_search.py. Lưu ý: tests-audit/test_a_quote_formula.py báo ERROR khi thu thập test, cần kiểm xem lỗi có từ trước (chạy trên main) không.
     b) Chạy e2e tests-audit/e2e_chi_phi/e2e_chi_phi.py (server cổng 8597).
     c) Thêm robot kiểm chiều cao bảng ≥ (dòng+1)*row_height + 16 khi có thanh cuộn ngang.
     d) Kiểm các bảng con PO/item cùng cơ chế: chúng đều đi qua `_wrap_rows` nên tự áp dụng, nhưng vẫn cần chụp ảnh xác nhận.
     e) Push, chờ CI xanh, xin anh duyệt merge #258.

## Thread "Sửa tab Chi phí ver1" (15/11) – ĐÃ XONG phần chiều cao bảng
- Giữ nguyên sửa `_wrap_rows` (cao = (min(n,10)+1)*row_height+19; >10 dòng cuộn dọc). Áp mọi bảng không tự đặt height.
- Test: pytest tests tests-erp tests-audit/test_i_row_pick_search.py tests-audit/test_a_quote_formula.py → 3430 PASS
  (clone nông thì phải fetch origin/main + lịch sử mới chạy được test ancestor/AST; test_a cần `pip install hypothesis`, CI có cài → không phải lỗi code).
- Robot mới tests-audit/e2e_chi_phi/e2e_bang_cao.py (server MANY=12 thêm 12 khách giả, cổng 8598): 13/13 PASS – bảng khách 15 dòng cao 10 dòng + cuộn dọc, bảng PO/item cao đủ dòng, không cắt dòng cuối, không thừa khoảng trống, bỏ tick ẩn hết bảng con.
- e2e_chi_phi.py 21/21 PASS. Ảnh: /mnt/project-files/audit/chi_phi_20261115/bang_khach_nhieu.png, bang_po_item.png.
- Server e2e cần .streamlit/secrets.toml giả ([supabase] url/key, [google_oauth] root_folder_id) – file bị gitignore.
- Không thêm lần gọi DB nào (chỉ tính chiều cao từ số dòng đã có).
- CÒN: anh Alex duyệt merge #258 ("Duyệt merge PR #258 vào main").
