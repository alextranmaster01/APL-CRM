import "server-only";
import { fetchAll, Row } from "./db";
import { toFloat } from "./num";
import { parseDate, daysLeft } from "./today";

// Đếm ngược giao hàng (crm_po_follow chưa giao) + cảnh báo QC (port qc_block). Chốt giao cần ảnh/biên bản -> 1 điểm chốt ở app cũ.
const s = (v: any) => (v == null ? "" : String(v).trim()), K = (v: any) => s(v).toUpperCase();
export async function delivery(q = "") {
  const [fol, orders] = await Promise.all([fetchAll("crm_po_follow").catch(() => [] as Row[]), fetchAll("db_supplier_orders")]);
  const qc = (po: string) => orders.filter((o) => K(o.customer_po) === K(po) && toFloat(o.qty_received) > 0).flatMap((o) => {
    const n = s(o.item_code) || s(o.item_name);
    return s(o.qc_status) === "Lỗi" ? [`${n}: QC LỖI (${toFloat(o.qc_fail_qty)}) – ${s(o.qc_note)}`] : s(o.qc_status) !== "Đạt" ? [`${n}: chưa QC`] : [];
  });
  const groups = new Map<string, Row>();
  for (const r of fol) {
    if (s(r.status) === "delivered") continue;
    if (q && !`${r.po_no} ${r.customer} ${r.item_code} ${r.item_name}`.toLowerCase().includes(q.toLowerCase())) continue;
    const k = `${s(r.customer)}\u0000${s(r.po_no)}`, g = groups.get(k) ?? { po: s(r.po_no), cus: s(r.customer), lines: [] as Row[], deadline: null as Date | null };
    g.lines.push(r); const d = parseDate(r.deadline); if (d && (!g.deadline || d < g.deadline)) g.deadline = d; groups.set(k, g);
  }
  return [...groups.values()].map((g): Row => ({ ...g, days: g.deadline ? daysLeft(g.deadline.toISOString().slice(0, 10)) : null, qc: qc(g.po) }))
    .sort((a, b) => (a.days ?? 1e9) - (b.days ?? 1e9));
}
