// Giống ROLE_PAGES / PERMS / norm_role / customer_match / my_customers của Streamlit.
import { fetchAll } from "./db";
import { parseDate } from "./today";

import { normKey } from "./num";
export { normKey };
const ROLES = ["Giám đốc", "Sales", "Kế toán", "Admin"];
export const normRole = (r: string) => ROLES.find((x) => normKey(x) === normKey(r)) ?? r;
const ROLE_PAGES: Record<string, string[] | "all"> = {
  "Giám đốc": "all",
  Sales: ["Việc hôm nay", "Dashboard", "Kho hàng", "Báo giá", "Quản lý PO", "Giao nhận & sửa chữa", "Tracking", "Invoice(HQ)", "Hóa đơn & Chứng từ", "Dự án", "Issue", "Master data"],
  "Kế toán": ["Việc hôm nay", "Dashboard", "Giao nhận & sửa chữa", "Tracking", "Invoice(HQ)", "Hóa đơn & Chứng từ", "Issue", "Master data"],
  Admin: ["Kho hàng", "Giao nhận & sửa chữa", "Issue", "Master data", "Người dùng"],
};
// Trang React -> trang Streamlit tương ứng để xét quyền
const ALIAS: Record<string, string> = { "Hồ sơ PO": "Việc hôm nay", "Giao hàng": "Tracking", "QC hàng về": "Tracking", "Tờ khai HQ": "Invoice(HQ)" };   // Streamlit: Hồ sơ PO nằm trong Việc hôm nay
export function canPage(role: string, page: string) {
  const p = ROLE_PAGES[normRole(role)];
  return p === "all" || !!p?.includes(ALIAS[page] ?? page);
}
const PERMS: Record<string, string[]> = { see_cost: ["Giám đốc", "Sales", "Admin"], see_price: ["Giám đốc", "Sales", "Kế toán"], pay_supplier: ["Giám đốc", "Kế toán"], danger: ["Giám đốc", "Admin"], manage_users: ["Giám đốc", "Admin"] };
export const pagesOf = (r: string) => { const p = ROLE_PAGES[r]; return p === "all" ? "Tất cả" : (p ?? []).join(", "); };
export const can = (perm: string, role: string) => !!PERMS[perm]?.includes(normRole(role));

export function customerMatch(short: any, text: any) {
  const a = normKey(short), b = normKey(text);
  return !!a && (a === b || (a.length >= 3 && b.includes(a)));
}
/** Khách Sales đang phụ trách hôm nay (crm_sales_assignments); lỗi / chưa có bảng -> []. */
export async function myCustomers(username: string): Promise<string[]> {
  const rows = await fetchAll("crm_sales_assignments").catch(() => []), t = new Date(); t.setHours(0, 0, 0, 0);
  return [...new Set(rows.filter((a) => {
    const f = parseDate(a.from_date), to = parseDate(a.to_date);
    return String(a.sales_user ?? "").trim() === username && f && f <= t && (!to || t <= to);
  }).map((a) => String(a.customer ?? "").trim()).filter(Boolean))].sort();
}
