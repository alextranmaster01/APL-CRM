import * as XLSX from "xlsx";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";

export const dynamic = "force-dynamic";
// Xuất mã hàng tạo trong CRM chưa có trong MISA (giống nút "Xuất mã mới cho kế toán" của app cũ).
export async function GET() {
  const u = getUser(); if (!u || !canPage(u.role, "Master data")) return new Response("Không có quyền", { status: 403 });
  const rows = (await fetchAll("crm_items")).filter((i) => String(i.source ?? "") === "CRM" && String(i.misa_synced ?? "") !== "Y")
    .map((i) => ({ "Mã hàng": i.sku, "Tên hàng": i.item_name, "Quy cách": i.specs, "ĐVT": i.unit, "Tính chất": i.item_type, "Thuế suất GTGT (%)": i.vat_pct }));
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(rows), "Sheet1");
  return new Response(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": 'attachment; filename="MA_HANG_MOI_CHO_MISA.xlsx"' } });
}
