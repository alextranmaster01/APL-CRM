# HANDOFF 01/11/2026 – Sửa lỗi Báo giá trên điện thoại (web Vercel)
**Lỗi:** trên điện thoại (<1024px) Sidebar bị ẩn (`hidden lg:flex`), không có menu; ô "Thao tác nhanh" ở Dashboard (Báo giá mới…) trỏ `STREAMLIT_URL || "#"` → bấm vào nhảy về màn hình chính.
**Sửa:** components/Sidebar.tsx thêm nút ☰ (lg:hidden) mở menu trượt, tự đóng khi chuyển trang; app/(app)/layout.tsx header chừa chỗ nút ☰ + flex-wrap; app/(app)/page.tsx 6 ô thao tác nhanh → link nội bộ (/quotes/new, /pom, /tracking, /invoices, /kho, /report).
**Kiểm conflict:** không đổi NAV/quyền; desktop giữ nguyên sidebar. Không thêm API.
**Test:** next build OK; Playwright iPhone 13, MOCK=1 demo/demo1234: ☰ → Báo giá → /quotes OK; ô "Báo giá mới" → /quotes/new OK.
