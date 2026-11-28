# HANDOFF 27/11/2026 · Thanh tab phụ kiểu Chrome dưới đáy (STAGING)

## Mục tiêu (anh Alex 27/11)
Đang làm Báo giá (hoặc Quản lý PO / Chi phí) mà cần tra Master data, PO… thì mở thành **tab phụ** dưới đáy, không rời trang chính, không mất nháp. Giữ nguyên theme, tối ưu điện thoại. Chỉ sửa điều hướng + CSS, không đụng logic tính toán. **Chỉ staging, chưa lên main** (main đang OK).

## Đã làm
- `erp_sub_tabs.py` (mới): toàn bộ trạng thái + thanh tab + khung phụ + CSS. Không ghi DB.
  - State: `sub_tabs` (≤4), `active_sub_tab`, `sub_drawer_expanded`; `primary_tab` = bản sao `main_nav` (tab chính vẫn là `main_nav`, không đổi).
  - `nav_click` (menu trái): trang chính ∈ `PRIMARY_WORK` (Báo giá, Quản lý PO, Chi phí) → mở trang mới thành tab phụ; trang khác → đổi trang như cũ; bấm lại trang chính → thu gọn khung phụ.
  - `bar_click`: bấm tab đang mở = thu gọn/mở; tab khác = chuyển. `close_sub` (×): chuyển sang tab liền kề, hết tab → `None`. `promote` (⤢ Trang chính): đổi chỗ tab phụ ↔ trang chính.
  - `sanitize` mỗi lần chạy: bỏ tab trùng trang chính / không có quyền / "Việc hôm nay" (dùng chung st.tabs với Issue); nút chuyển trang **bên trong** app rời Báo giá/PO/Chi phí → trang cũ tự xuống thanh tab phụ (không mất). F5: thanh tab giữ qua URL `?sub=` (khung phụ thu gọn).
  - `page_slot`: `for _ in _page_slot("Báo giá"):` thay `if t3:` → thân khối giữ nguyên thụt lề; trang chính vẽ như cũ, tab phụ vẽ trong khung phụ; **khung thu gọn thì tab phụ KHÔNG chạy** (không nặng app).
- `streamlit_app.py`: menu trái `on_click=SUBT.nav_click`; 1 dòng `_page_slot = SUBT.setup(...)` sau menu trái; 11 khối trang đổi `if tX:` → `for _ in _page_slot(...)`; `initial_sidebar_state="auto"` (điện thoại tự thu menu). Không đổi hàm nào.
- CSS: dùng biến theme app `--crm-glass-solid`, `--crm-glass2`, `--crm-edge`, `--crm-shadow-lg` + màu nền `UI["bg"]` (không thêm màu mới; không dùng transform/backdrop-filter cho khung có bảng – luật dòng 1016). Khung phụ chừa đúng bề rộng menu trái (248px / clamp 15.3vw). ≤768px: thanh vuốt ngang, tab ≤145px cắt "…", cao 42px, × 28px, `env(safe-area-inset-bottom)`, `dvh`, ẩn `manage-app-button`; trang chính tự thêm padding-bottom khi khung mở; nút ✨ How to use tự đẩy lên.
- Test: `tests-audit/test_sub_tabs_state.py` (9 test: 4 tình huống, tối đa 4, không trùng, promote, F5). `tests-erp/test_sti_reference_visual_100.py`: đổi 1 assert `_go_page` → `SUBT.nav_click` (menu trái cố ý đổi).

## Đã test (server RAM tests-audit/e2e_giao_dien_moi/serve.py, Playwright, 1440px + 390px)
- T1 mở app lần đầu: không lỗi, không thanh tab.
- T2 Báo giá gõ nháp NHAP-123 vào bảng → mở Master data (tab phụ) → thu gọn/mở → mở thêm Quản lý PO → đóng hết: nháp còn nguyên.
- T3 Master data (tab phụ) › Nhà cung cấp › ＋ Thêm "QWERTY77" → ô chọn NCC trong bảng Báo giá có ngay QWERTY77, bảng nháp không reset.
- T4 đóng hết × → `active_sub_tab=None`, khung đóng, không lỗi.
- Quét chéo AppTest 33 cặp (Báo giá/PO/Chi phí × 11 trang) + Playwright bấm 4 nút đầu trong khung phụ ở 30 cặp: **0 exception, 0 trùng key**.
- Thêm: ⤢ Trang chính, menu trái khi trang chính là Dashboard (điều hướng thường), mở 5 tab → giữ 4, F5 giữ thanh tab.

## Lưu ý / việc còn dở
- Widget của tab phụ (ô đang gõ dở trong khung phụ) mất khi thu gọn/đóng tab phụ (Streamlit xoá state widget không vẽ). Trang chính không bị.
- Khung phụ mở = chạy 2 trang mỗi lần bấm (thời gian ≈ tổng 2 trang). Thu gọn = như cũ.
- Chưa test trên Streamlit Cloud staging + điện thoại thật (Brave/Safari). Lên main: chỉ khi anh duyệt riêng; port đúng 2 file + 11 dòng `for _ in _page_slot` (main có thể khác khối trang → kiểm lại từng khối).
- Rollback: revert PR này trên staging.

## 27/11 chiều · BẢN 2: dải tab viên thuốc, 1 trang/lần (thay khung phụ)
Anh Alex đổi yêu cầu: KHÔNG chia đôi / khung phụ; mỗi tab là 1 màn hình độc lập, chỉ chạy trang active; dải tab viên thuốc ở đáy kiểu Brave.
- `erp_sub_tabs.py` viết lại: `open_tabs` (≤5, F5 giữ qua `?tabs=`), `active_tab` = bản sao `main_nav`. Menu trái `nav_click` → mở/chuyển tab + điện thoại tự thu menu (1 iframe cao 0 chỉ xuất hiện ngay sau lần bấm menu; Streamlit không có lệnh Python thu menu). Bấm viên thuốc = chuyển; × chỉ trên tab active, đóng thì lùi về tab trước; còn 1 tab thì ẩn ×. Chuyển trang bên trong app (nút ➡) cũng thành tab.
- Mỗi lần chạy CHỈ vẽ trang `main_nav` (`for _ in _page_slot(...)` = `if trang == _nav:`). Không còn khung phụ, không chạy ngầm.
- Đo AppTest 5 trang × 5 lần (median): bản gốc trước tab 1,70–1,80 s, bản 2: 1,78–1,83 s → bằng nhau trong sai số.
- Test Playwright 1440 + 390px: mở lần đầu 1 tab; Báo giá nháp NHAP-123 → Master → PO → quay lại Báo giá nháp còn; lúc xem Master bảng Báo giá KHÔNG chạy; đóng × về 1 tab; điện thoại menu tự thu, 0 lỗi. pytest 4324 pass.
- Giữ như cũ: widget đang gõ dở (chưa commit vào session_state) ở trang rời đi thì mất – giống đổi trang ở menu trái trước đây; dữ liệu nháp đã lưu (quote_df, nháp bảng) còn nguyên.

## 27/11 13:40 · Sửa điện thoại tràn 100%
Anh Alex: menu trái đóng sẵn (`initial_sidebar_state="collapsed"`, cả máy tính – bấm » mở); ≤768px menu trượt đè (fixed, z 999999) không đẩy nội dung; `.block-container` bỏ padding trái/phải, max-width 100%; dải tab left 0 / 100vw / z 999998 (trước bị thụt 248px do luật :has của máy tính thắng trên điện thoại); viên thuốc 13px, padding 6px 14px; × 22px (máy tính) / 30px (điện thoại); ẩn `manage-app-button`, `.stAppDeployButton`, `footer` mọi cỡ màn. Lưu ý: comment trong dòng set_page_config KHÔNG được có dấu ngoặc ( ) – test_running_icon_visible đọc bằng regex.

## 27/11 tối · Dải tab che nút cuối trang (sửa báo giá đã lưu)
Anh Alex: dải tab che hàng nút ĐƠN BÁN / ĐƠN MUA / Thao tác khác dưới bảng item. Gốc: `erp_v4_style.py` dòng `html body .stApp .block-container{padding:0 1.1vw 10px !important}` thắng luật `padding-bottom:68px` của dải tab → cuộn hết trang vẫn chỉ chừa 10px. Sửa trong `erp_sub_tabs.py`: `html body .stApp.stApp .block-container,...stMainBlockContainer{padding-bottom:calc(76px + env(safe-area-inset-bottom))}` (mạnh hơn). Robot quét 13 tab × 1280x577 + 390x844 + màn sửa báo giá đã lưu: cuộn hết trang, 0 nút/ô nằm dưới dải tab. Nút "Manage app" trên Streamlit Cloud nằm ngoài app (trang của Streamlit), app không ẩn được; chỉ chủ app thấy.

## 28/11 · Dải tab không full ngang khi mở menu trái
Anh Alex: dải tab bắt đầu lệch phải so với mép menu trái (chừa khoảng trống), bên phải bị "Manage app" đè. Gốc: `--apl-left` cố định 248px/clamp(…,420px) nhưng menu trái thật có bề rộng khác (glass theme clamp …320px, khác theo màn). Sửa `erp_sub_tabs.py`: CSS anchor positioning – `stMain{anchor-name:--apl-main}`, dải tab `left/right:anchor(--apl-main …)` → luôn khớp đúng mép vùng nội dung dù menu rộng bao nhiêu (Chrome/Edge/Brave/Safari 26; trình duyệt cũ giữ `--apl-left`). Máy tính thêm `padding-right:176px` để viên thuốc không chạy xuống dưới nút Manage app. Test: 1280/1700/2000/390px đóng+mở menu, ép menu 180px → dải tab khớp mép stMain; robot che nút 0 lỗi; pytest pass.
