import * as XLSX from "xlsx";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll, writeDb } from "@/lib/db";

export const dynamic = "force-dynamic";
export const maxDuration = 60;
const T = ["crm_customers", "crm_suppliers", "crm_items", "crm_item_aliases", "crm_purchases", "crm_quotations_log", "db_customer_orders", "db_supplier_orders", "crm_shared_history", "crm_tracking", "crm_payments", "crm_code_registry", "crm_sales_targets",
  "crm_projects", "crm_project_tasks", "crm_project_costs", "crm_issues", "crm_sales_assignments", "crm_misa_stock", "crm_templates", "crm_users", "crm_audit", "crm_project_items", "crm_project_logs", "crm_po_follow", "crm_quote_outcomes",
  "crm_notify_recipients", "crm_import_data", "crm_repair_jobs", "crm_po_files", "crm_po_archive", "crm_progress_events", "crm_shipments", "crm_shipment_lines", "crm_customs_decl", "crm_customs_lines", "crm_documents"];
const cell = (v: any) => (v != null && typeof v === "object" ? JSON.stringify(v) : v);
export async function GET() {
  const u = getUser(); if (!u || !canPage(u.role, "Người dùng")) return new Response("Không có quyền", { status: 403 });
  const wb = XLSX.utils.book_new(); let n = 0;
  for (const t of T) {
    let rows: any[]; try { rows = await fetchAll(t); } catch { continue; }
    rows = rows.map(({ pw_hash, ...r }) => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, cell(v)])));
    XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(rows), t.slice(0, 31)); n += rows.length;
  }
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "sao lưu dữ liệu (web)", tbl: "", detail: `${n} dòng` });
  const d = new Date(Date.now() + 7 * 36e5).toISOString().replace(/\D/g, "").slice(0, 12);
  return new Response(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="CRM_BACKUP_${d.slice(0, 8)}_${d.slice(8)}.xlsx"` } });
}
