# HANDOFF 01/12/2026 – Sửa giá sai khi Sửa nhanh báo giá

**Mục tiêu:** Lịch sử BG → ✏️ Sửa nhanh: AP/giá bán ra 9, lãi âm (ảnh anh Alex: giá vốn 451,520,000, AP 9, lãi -451,519,996).

**Nguyên nhân gốc:** `streamlit_tab_quote.py` bảng "8 khoản chi phí" (`qh_cost_…`) đổi số sang chữ bằng `f"{v:g}"` → 9,500,000 = `9.5e+06`; `parse_number` đọc lại = 9 (520tr → 5). So với giá cũ lệch → coi như đã sửa → ghi đè AP, tính lại giá bán/lãi.

**Đã làm (PR #498 staging, #499 main):**
- `num_text()` mới (streamlit_app.py, top-level, đã thêm vào tests-erp/test_sti_reference_visual_100.py): 9500000 → `9,500,000`, 12.5 → `12.5`.
- Bảng chi phí Sửa nhanh dùng `num_text`.
- `diff_rows` bỏ `:g` (làm tròn 6 chữ số → sửa 12,345,678→12,345,679 không lưu).

**Kiểm conflict/nối:** chỉ đổi cách hiển thị số trong ô nhập; `parse_number`, `quote_calculate`, luồng Áp dụng → bảng soạn thảo giữ nguyên (logic main không đổi).

**Test:** `tests-audit/e2e_sua_nhanh_bg_20261201/apptest_sua_nhanh.py` (app thật, DB RAM, cần ~/.streamlit/secrets.toml giả có [supabase] url/key + [google_oauth]): trước sửa 2 FAIL, sau sửa PASS. `tests/test_num_text.py`. `pytest tests tests-erp`: main 3665 / staging 3660 passed.

**Lưu ý:** KHÔNG dùng `:g` để đổi tiền thành chữ cho ô nhập rồi đọc lại; dùng `num_text`. Backup: /mnt/project-files/backup/sua-gia-sua-nhanh-20261201/, branch backup/{main,staging}-truoc-sua-nhanh-bg-20261201.
