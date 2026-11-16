# QUY TẮC BỐ CỤC NÚT – APL CRM (cố định, anh Alex 15/11/2026)

Dựa trên "command bar" của Microsoft Fluent + "top app bar" Material 3 + Apple HIG: **1 thanh hành động mỗi tab, thứ tự cố định, 1 nút chính, việc ít dùng gom vào ⋯**. Mọi thread làm giao diện cứ theo file này, không tự nghĩ bố cục mới.

## 1. Khung mỗi tab (từ trên xuống)
1. **Thanh đầu app** (cố định, không tab nào thêm nút vào): logo · ↻ · 🔍 · 🔔 · 👤.
   Riêng nút nổi **✨ How to use** (hỏi cách dùng, `erp_help_ai.render`) nằm góc dưới phải mọi trang: mờ khi không dùng, rê chuột/bấm mới rõ. Không thêm nút nổi nào khác.
2. **Tiêu đề tab** + ⓘ (chữ giải thích cố định nằm trong ⓘ). Tiêu đề đứng 1 mình 1 hàng.
3. **Thanh hành động** (1 hàng, ngay dưới tiêu đề) – dựng bằng `page_head()` hoặc `action_bar()`:

```
| TRÁI: chọn cái gì                              |               PHẢI: làm gì |
| [tab con/chế độ] [ô có thì mở, chưa có thì tạo] [Khách][Năm][Tháng] ··· [nút phụ][⋯][Nút chính][⬇ Xuất Excel] |
```
4. Chữ chỉ việc ("Bước tiếp: …") 1 dòng, rồi tới nội dung (KPI → bảng → mục xổ xuống).

## 2. Luật thanh hành động
| # | Luật |
|---|------|
| 1 | Trái = chọn/lọc, phải = hành động. Không trộn. |
| 2 | Thứ tự phải cố định: nút phụ → `⋯` → nút chính → `⬇ Xuất Excel` (Excel luôn ở cuối nếu có). |
| 3 | Tối đa **1 nút chính** (xanh, `type="primary"`) mỗi màn. |
| 4 | Tối đa **3 nút phụ** để ngoài; thứ 4 trở đi + việc ít dùng (sao lưu, đồng bộ, import) vào `⋯`. |
| 5 | Nút **xoá / làm mất dữ liệu** không bao giờ để ngoài: vào `⋯` hoặc luồng tick → Xoá → mật khẩu. |
| 6 | Nhãn = icon + động từ ≤ 3 chữ ("＋ Khách mới", "🗂 Lịch sử"). Không câu dài trên nút; giải thích để `help=`. |
| 7 | Hẹp màn hình: thanh tự xuống hàng nhưng giữ đúng thứ tự, nhóm phải luôn căn phải. |
| 8 | Lưới 8px: khoảng cách 8px, nút cao 36px, bo 10px (CSS chung `.st-key-crm_bar_*`). |
| 9 | Không hiệu ứng nhảy (translate/scale) ở nút thanh đầu & thanh hành động: chỉ đổi màu viền → bấm lần đầu là ăn. |
| 10 | Tìm kiếm: chỉ ô 🔍 chung thanh đầu; không thêm ô tìm riêng (dùng `search_box`). Làm mới: chỉ ↻ thanh đầu. |

## 3. Code dùng chung (streamlit_app.py)
- `page_head(eyebrow, title, sub="", help="")` → vẽ tiêu đề + thanh hành động, trả về **nhóm PHẢI** (nút). Dùng: `with page_head(...): st.button(...)`.
- `action_bar(key)` → trả `(trái, phải)` khi cần cả nhóm trái (tab con, ô có thì mở, lọc).
- `more_menu(box)` → popover `⋯` trong nhóm phải cho việc ít dùng / nguy hiểm.
- Ô có thì mở/chưa có thì tạo: `open_or_new`; tab con: `subtabs`; lọc: `search_box` + selectbox `width=` cố định.
- Đừng dùng `st.columns([..])` để đặt tiêu đề cạnh nút nữa (lệch hàng khi màn hẹp).

## 4. Kiểm tra trước khi merge
- `tests-audit/e2e_bo_cuc/e2e_thanh_hanh_dong.js`: mọi tab đúng 1 thanh, nút phải căn phải, ≤1 nút chính, ↻ 🔍 🔔 bấm ngay (kể cả khi đã cuộn trang).

## 5. Lưới ô nhập (anh Alex 16/11: "cái dài cái ngắn, nhìn loạn mắt")
- Mọi form nhập dựng bằng `grid_row(*spans, n=4)` (erp_grid.py): cả form chung 1 lưới n cột đều, mỗi ô chiếm 1 hoặc vài cột → mép trái/phải các hàng luôn thẳng nhau.
- Mặc định lưới 4 cột; form ít ô dùng `n=3`. Không trộn `st.columns(3)` rồi `st.columns(4)` / `[1,2,2]` trong cùng 1 form.
- Ô dài (ghi chú, nội dung) = span 2; text_area / file_uploader để nguyên 1 hàng riêng. Hàng có checkbox: `valign="bottom"`.
- Robot: `tests-audit/e2e_luoi_o_nhap/e2e_luoi.py` đo mép cột từng hàng (lệch ≤1px).
