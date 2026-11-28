# HANDOFF 28/11/2026 · Báo giá: "Sửa thông tin & Công thức" + ô chi phí không chạy lại app

## Mục tiêu (anh Alex 28/11)
Bấm "✏️ Sửa thông tin & Công thức" hoặc gõ End user %, Buyer %, 8 ô chi phí… app không được chạy lại cả trang như khi mở/lưu lịch sử.

## Nguyên nhân
Không phải hồi quy từ #459–#472: đo robot trình duyệt bản 27/11 (843bacc) và bản 28/11 đều chạy lại ~0,8 s/lần (DB RAM; trên Cloud lâu hơn).
Từ khi lên giao diện mới (#433) nút là `st.button` (lật `_q_editor_settings_open`) và các ô là `text_input` thường → mỗi lần bấm/gõ xong = chạy lại cả trang.

## Đã làm (`streamlit_tab_quote.py`, `streamlit_app.py` CSS)
- Nút bật/tắt chạy hoàn toàn trên trình duyệt: JS (components.html, gắn 1 lần ở window.parent) bắt click ở pha capture, `stopImmediatePropagation` → Streamlit không nhận click; trạng thái = lớp `html.apl-q-open`; CSS `html:not(.apl-q-open) .st-key-q_editor_full_settings{display:none}`. Bấm ra ngoài / Esc vẫn đóng như cũ. Nút Python chỉ dự phòng khi JS chưa nạp (`_q_settings_flip`). Bỏ `_q_editor_settings_open`.
- Ô chi phí (8 ô + Lãi khai HQ, VAT khấu trừ, TNDN, Làm tròn, Loại hàng, Chi không hoá đơn) trong `st.form("q_cost_form")`; công thức (AP, Giá bán, % lãi mục tiêu) trong `st.form("q_formula_form", enter_to_submit=False)`. Các nút Apply chi phí / Áp mọi dòng / Apply AP / Apply Unit / Theo % lãi → `form_submit_button` (giữ key, logic không đổi). Ẩn chữ "Press Enter to submit form". CSS `.stButton` của `.st-key-q_cfg_box` thêm `.stFormSubmitButton`.
- Không đổi: nút gạt VAT/Image/Remark/Nego…, chọn khách/pháp nhân (vẫn chạy lại vì phải đổi bảng ngay). PO tab ô % cả PO (`po_cost_pct_bar`) giữ áp ngay từng ô (#246).

## Kiểm conflict / điểm nối
- Giá trị chi phí vốn chỉ áp khi bấm Apply (profile `_quote_cost_profile_*`) → form không đổi kết quả tính.
- Lưu ý: số đã gõ mà CHƯA bấm Apply / Enter sẽ mất nếu bấm nút khác làm chạy lại trang (vd gạt Remark). Enter trong ô chi phí = ghi số (chưa áp), như trước.

## Test
- Robot `tests-audit/e2e_cau_hinh_bg_20261128/robot.js`: bật/tắt 6 lần + gõ 4 ô = 0 lần chạy lại (bản cũ: 9 lần ~0,8–1 s); Apply chi phí ra Thuế NK 7%, Apply Unit ra Tổng 1,000,000; điện thoại iPhone 13 bấm mở không chạy lại, đủ 8 ô.
- `tests/test_cau_hinh_bg_khong_chay_lai_20261128.py`; pytest tests-erp tests tests-audit.
- Rollback: revert PR (backup/main-truoc-cau-hinh-bg-20261128, backup/staging-truoc-cau-hinh-bg-20261128).
