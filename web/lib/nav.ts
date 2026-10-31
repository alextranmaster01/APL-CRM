// Thứ tự + nhóm giống NAV_ORDER / NAV_GROUPS của Streamlit. href = trang đã chuyển sang React; còn lại mở app cũ.
export const NAV: { g: string; items: [string, string, string?][] }[] = [
  { g: "Tổng quan", items: [["Việc hôm nay", "sun", "/today"], ["Dashboard", "chart", "/"], ["Báo cáo quản trị", "chart_up", "/report"]] },
  { g: "Bán hàng", items: [["Báo giá", "memo", "/quotes"], ["Quản lý PO", "cart", "/pom"], ["Hồ sơ PO", "memo", "/po"], ["Dự án", "target", "/projects"]] },
  { g: "Hàng về & giao", items: [["Tracking", "truck", "/tracking"], ["QC hàng về", "memo", "/qc"], ["Giao hàng", "truck", "/delivery"], ["Invoice(HQ)", "passport", "/shipments"], ["Tờ khai HQ", "passport", "/customs"], ["Giao nhận & sửa chữa", "wrench", "/repair"]] },
  { g: "Tài chính", items: [["Hóa đơn & Chứng từ", "card", "/invoices"], ["Trả NCC", "card", "/suppay"]] },
  { g: "Dữ liệu", items: [["Kho hàng", "package", "/kho"], ["Master data", "dividers", "/master"]] },
  { g: "Quản trị", items: [["Issue", "bug", "/issues"], ["Người dùng", "people", "/users"]] },
];

export const NAV_NAMES = NAV.flatMap((x) => x.items.map(([n]) => n));

