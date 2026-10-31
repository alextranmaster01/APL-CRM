import * as XLSX from "xlsx";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";

export const dynamic = "force-dynamic";
const x = (rows: any[], name: string) => { const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(rows), "Sheet1");
  return new Response(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="${name}"` } }); };
export async function GET(req: Request) {
  const u = getUser(); if (!u || !canPage(u.role, "Master data")) return new Response("Không có quyền", { status: 403 });
  const kind = new URL(req.url).searchParams.get("kind") === "NCC" ? "NCC" : "KH", [t, c] = kind === "KH" ? ["crm_customers", "cust_code"] : ["crm_suppliers", "supp_code"];
  return x((await fetchAll(t)).map((r) => ({ "Mục CRM": r.short_name, "Tên công ty": r.eng_name || r.vn_name, "Mã kín": r[c] ?? "" })), `MA_KIN_${kind}.xlsx`);
}
