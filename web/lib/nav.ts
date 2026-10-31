// Giống NAV_ORDER / NAV_GROUPS / NAV_ICONS của Streamlit: 12 trang. Trang gộp (Báo cáo quản trị, Invoice(HQ), QC, Kiện hàng, Trả NCC…) = tab con như Streamlit.
// [tên, icon, href, các đường dẫn con thuộc trang này]
export const NAV: { g: string; items: [string, string, string, string[]?][] }[] = [
  { g: "Tổng quan", items: [["Việc hôm nay", "sun", "/today", ["/po", "/progress"]], ["Dashboard", "chart", "/", ["/report"]]] },
  { g: "Bán hàng", items: [["Báo giá", "memo", "/quotes"], ["Quản lý PO", "cart", "/pom"], ["Dự án", "target", "/projects"]] },
  { g: "Hàng về & giao", items: [["Tracking", "truck", "/tracking", ["/delivery", "/qc", "/shipments"]], ["Giao nhận & sửa chữa", "wrench", "/repair", ["/customs"]]] },
  { g: "Tài chính", items: [["Hóa đơn & Chứng từ", "card", "/invoices", ["/suppay"]]] },
  { g: "Dữ liệu", items: [["Kho hàng", "package", "/kho"], ["Master data", "dividers", "/master"]] },
  { g: "Quản trị", items: [["Issue", "bug", "/issues"], ["Người dùng", "people", "/users"]] },
];
export const NAV_NAMES = NAV.flatMap((x) => x.items.map(([n]) => n));

// Tab con giống st.tabs của Streamlit. [nhãn, href, quyền trang/perm cần có]
export const SUBTABS: Record<string, [string, string, string][]> = {
  "Việc hôm nay": [["☀️ Việc hôm nay", "/today", "Việc hôm nay"], ["🗂 Hồ sơ PO", "/po", "Việc hôm nay"]],
  Dashboard: [["📊 Dashboard", "/", "Dashboard"], ["📈 Báo cáo quản trị", "/report", "Báo cáo quản trị"]],
  Tracking: [["⏱️ Đếm ngược giao hàng", "/delivery", "Tracking"], ["📦 Theo dõi (Active)", "/tracking", "Tracking"], ["🚛 Kiện hàng", "/shipments", "Tracking"],
    ["📜 Lịch sử", "/tracking?h=1", "Tracking"], ["🔍 QC", "/qc", "Tracking"]],
  "Hóa đơn & Chứng từ": [["📋 Theo PO", "/invoices", "Hóa đơn & Chứng từ"], ["💸 Thanh toán & xuất HĐ", "/invoices?t=pay", "Hóa đơn & Chứng từ"], ["📁 Chứng từ", "/invoices?t=docs", "Hóa đơn & Chứng từ"],
    ["🚚 Tạo biên bản giao", "/invoices/bbgh", "Hóa đơn & Chứng từ"], ["🏦 Trả NCC", "/suppay", "pay_supplier"]],
  "Giao nhận & sửa chữa": [["🔧 Giao nhận & sửa chữa", "/repair", "Giao nhận & sửa chữa"], ["🛃 Invoice & tờ khai HQ", "/customs", "Invoice(HQ)"]],
};
