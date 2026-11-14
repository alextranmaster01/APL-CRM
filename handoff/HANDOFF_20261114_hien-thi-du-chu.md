# HANDOFF 14/11/2026 – Hiển thị đủ chữ ở zoom 100%

**Mục tiêu:** zoom 100% (laptop, bề ngang ~1100–1300 px) chữ bị cắt "…": ô số Dashboard, dropdown Năm/Tháng hiện "2…", nút Kỳ dựng đứng. Rà mọi tab.

**Đã làm (PR main):**
- `streamlit_app.py` CSS chung (khối "HIỂN THỊ ĐỦ CHỮ", trước khối ĐIỆN THOẠI): st.metric nhãn/số/delta xuống dòng, không "…"; cỡ số clamp(18px,1.45vw,42px); danh sách dropdown rộng tối thiểu 170px, lựa chọn không cắt; hàng cột có selectbox/ô nhập/metric/segmented tự xuống dòng khi cột < 8.5rem (trừ thanh đầu crm_header).
- `render_period_trade`: thanh Kỳ (segmented) lên hàng riêng; Năm/Tháng/Khách/NCC/Tìm ở hàng dưới.
- `erp_v4_style.py`: luật ẩn cột thanh đầu (viết cho thanh đầu 11 cột cũ) chỉ áp khi có ≥8 cột. Trước đó màn <1190 px mất 🔔 chuông + 👤 tài khoản. Thêm luật cho thanh đầu 4 cột co giãn.

**Kiểm conflict:** thanh đầu loại khỏi luật xuống dòng; mobile ≤768 giữ như cũ; trang chủ v4 không đổi. Test cũ test_period_report_xlsx / test_h_login_focus / test_t_dashboard_kpi / test_l_ready_main: 27 PASS.

**Test:** secrets giả ở .streamlit/secrets.toml; `TZ=ICT-7 streamlit run tests-audit/e2e_hien_thi_du/serve.py --server.port 8598 --server.headless true`; `W=1100 python3 tests-audit/e2e_hien_thi_du/quet_chu_bi_cat.py` → 12 tab, 0 chỗ cắt ở 1100/1280/1536 (trước sửa: 3 chỗ ở Dashboard). Ảnh trước/sau: /mnt/project-files/audit/hien_thi_20261114/.

**Lưu ý:** sửa module erp_*.py phải restart streamlit (module được cache). Backup: backup/main_1357280_truoc-hien-thi-du-chu/.
