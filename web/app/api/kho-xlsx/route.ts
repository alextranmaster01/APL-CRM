import * as XLSX from "xlsx";
import { getUser } from "@/lib/auth";
import { can, canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";

export const dynamic = "force-dynamic";
// ⬇️ Xuất kho ra Excel: đúng FORM KHO (tiêu đề + thứ tự) + cột phụ -> sửa xong import lại được.
const FORM: [string, string][] = [["no", "No."], ["po_date", "PO date"], ["customer", "Customer"], ["po_no", "PO No"], ["supplier_name", "Supplier"], ["item_name", "Name"], ["specs", "Specs"], ["hev_code", "HEV CODE"], ["qty", "Q'ty"], ["imv_code", "IMV CODE"],
  ["po_unit_price_vnd", "PO Unit Price (VND)"], ["po_total_price_vnd", "PO Total Price (VND)"], ["buying_price_rmb", "Buying Unit Price (RMB)"], ["exchange_rate", "Exchange"], ["nuoc", "New/Used"], ["sku", "SKU(Misa)"], ["image_path", "Image"]];
const EXTRA: [string, string][] = [["item_code", "Item code"], ["buying_price_vnd", "Buying price (VND)"], ["leadtime", "Leadtime"], ["type", "Type"], ["note", "Ghi chú"]];
const xl = (data: any[], name: string, header?: string[]) => { const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(data, header ? { header } : undefined), "Sheet1");
  return new Response(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="${name}"` } }); };
export async function GET(req: Request) {
  const u = getUser(); if (!u || !canPage(u.role, "Kho hàng") || !can("see_cost", u.role)) return new Response("Không có quyền", { status: 403 });
  const rows = (await fetchAll("crm_purchases")).sort((a, b) => (Number(a.row_order) || 0) - (Number(b.row_order) || 0));
  const t = new URL(req.url).searchParams.get("t"), stamp = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).slice(0, 16).replace(/[-:]/g, "").replace(" ", "_");
  if (t === "dup") { const { dupPlan } = await import("@/lib/khoTools"), drop = new Set(dupPlan(rows).drop); return xl(rows.filter((r) => drop.has(r.id)), `SAOLUU_DONG_TRUNG_${stamp}.xlsx`); }
  if (t === "codes") return xl(rows.filter((r) => String(r.item_code ?? "").trim()).map((r) => ({ id: r.id, item_code: r.item_code, item_name: r.item_name, specs: r.specs, hev_code: r.hev_code })), `SAOLUU_MA_NOI_BO_${stamp}.xlsx`);
  const ex = EXTRA.filter(([k]) => rows.some((r) => k in r));
  const data = rows.map((r) => Object.fromEntries([...FORM, ...ex].map(([k, l]) => [l, r[k] ?? ""])));
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(data, { header: [...FORM, ...ex].map((x) => x[1]) }), "Sheet1");
  const d = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).replace(/-/g, "");
  return new Response(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="KHO_HANG_${d}.xlsx"` } });
}
