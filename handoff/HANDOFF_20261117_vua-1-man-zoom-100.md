# HANDOFF 17/11/2026 – Mọi tab vừa 1 màn ở zoom 100%

**Mục tiêu (anh Alex):** mỗi tab vừa mở (chưa nhập liệu) hiện hết chức năng trong 1 màn ở zoom 100%, không cuộn. Màn anh 1920x1080 + Windows phóng 150% = vùng thật **1280x577 CSS px**.

**Đã làm:**
- `erp_v4_style.py`: khối `<style id="apl-vua-1-man-20261117">` (chỉ máy tính ≥769px, không đổi màu): thanh đầu sát mép trên, chừa 150px phải cho Share/☆/✏ của Streamlit Cloud; khoảng cách khối 10→6px; nút 36→28-32px; tiêu đề tab 21→18px, nhãn nhóm cùng hàng; phần tử ẩn (stEmpty, iframe 0px, markdown chỉ có style/link) không chiếm khoảng cách; menu trái logo sát trên, tab 1 dòng, nhãn nhóm cách nhóm dưới 6px, nhóm trên 17px; Dashboard thẻ KPI cùng cao + 3 khối card_dash_* cùng cao; Trung tâm thẻ KPI thấp; caption sát khối nó mô tả.
- `streamlit_app.py`: Báo giá "Nhập tay|Import" + "N hạng mục…" + "Đủ cột" 1 hàng (container `q_src_row`, 2 ô điền ở phần bảng); Dashboard chữ giải thích chi phí → ⓘ trên thẻ "Lợi nhuận sau phí" (tab con khác vẫn caption), ô Năm bỏ nhãn ("Mọi năm"/"Năm 2026"), tab con biểu đồ "Theo tháng | Theo năm | Chi phí theo NCC | Cơ cấu" (trước "Cơ cấu" bị khuất); Người dùng form 2 cột, nhãn "Tên đăng nhập" + ⓘ.

**Kết quả đo** (`tests-audit/e2e_vua_1_man/do_cao.py`, W=1280 H=577 DSF=1.5): trước 8/13 tab tràn (Báo giá 948, Dashboard 923, Người dùng 904, Trung tâm 762…) → sau 13/13 ≤ 577. Ở 1920x950 cũng vừa. Robot chữ bị cắt: chỉ còn nút nổi "How to use" (có sẵn, cố ý). Test: 4075 PASS, 2 FAIL có sẵn trên main 293f8e6 (test_v4_concept_fidelity neon gradients, test_v4_home paint ZIP – do đổi màu của GPT, không liên quan bố cục).

**Kiểm conflict:** không đụng màu (khối GPT apl-*-contrast giữ nguyên); điện thoại ≤768px không áp; QUY_TAC_BO_CUC (1 thanh hành động) giữ; tick → hiện bảng con không đổi.
**Mô phỏng/ảnh trước sau:** /mnt/project-files/audit/vua_1_man_20261117/. Backup: branch backup/main-293f8e6-truoc-vua-1-man.
**Lưu ý:** comment trong khối CSS không được chứa chữ `<style>` (st.html bỏ cả khối). Giao diện mới phải đo ở 1280x577.

## Sau merge (17/11 chiều)
- Hotfix PR #324: app sập KeyError ở `from erp_v4_style import V4_STYLE` sau deploy. Nguyên nhân: `reload_changed_modules()` phiên này bỏ module khỏi sys.modules đúng lúc phiên khác đang import. Sửa: giữ `_ModuleLockManager(name)` trước khi bỏ + thử lại import CSS chung khi KeyError. Test `tests-erp/test_reload_race.py` (cũ 17 lỗi, mới 0).
- Anh Alex chốt GIỮ màu GPT: 2 test màu (test_v4_concept_fidelity, test_v4_home) bỏ qua các khối palette đã duyệt (`APPROVED_PALETTE_BLOCKS`). Khối palette mới phải thêm id vào danh sách này.
- Thanh đầu APL-CRM: dài bằng nội dung (width 100%, chừa 158px phải cho Share/☆ bằng padding), margin-top 2px để thấy đủ viền 4 góc, cao 42px chứa hết "APL-CRM / Xin chào, …". Bù chiều cao: thẻ KPI Dashboard 82px, lời chào 20px. 13/13 tab vẫn ≤577px; pytest 4092 PASS, 0 FAIL.

## 17/11 tối: hiện lại thanh Streamlit (Running/Stop/Share)
- Nguyên nhân: khối vừa-1-màn ép stHeader cao 0 → nút Streamlit (người chạy, Stop, Share) bị cắt.
- Sửa (khối `apl-thanh-streamlit-20261117` cuối erp_v4_style.py): stHeader fixed 46px trong suốt, chỉ nút nhận chuột; thanh APL-CRM `position:sticky top:0` (dính trên khi cuộn bảng dài), chừa 400px bên phải cho nút Streamlit → không đè ô/cột, không tốn chiều cao. Khi chạy: huy hiệu cam "🏃 Đang chạy… Stop".
- Test: 13 tab đo lại không đổi (≤577). Chụp Running: tests-audit/e2e_vua_1_man/serve_cham.py (chậm 3s/lần, --client.toolbarMode developer).

## 17/11 tối: điện thoại
- Khối `apl-dien-thoai-20261117` cuối erp_v4_style.py: huy hiệu Running cam ở MỌI cỡ màn (trước chỉ ≥769px); ≤768px Cấu hình chi phí & Công thức giá Báo giá xuống dòng 2 ô/hàng, ô công thức/VAT rộng 100%, ẩn hàng tiêu đề ①②③.
- Robot điện thoại 393x852: tests-audit/e2e_vua_1_man/dien_thoai.py (13 tab không tràn ngang).
