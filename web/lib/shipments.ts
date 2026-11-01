import "server-only";
import { CUSTOMS_PROVIDERS } from "./poLogo";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { canPage } from "./roles";
import type { User } from "./auth";

// Port render_shipments + shipment_save (RPC crm_save_shipment): Kiện hàng & nhận hàng + Invoice(HQ).
export const PHASES: Record<string, string> = { "In transit": "Đang vận chuyển", "Customs pending": "Đợi khai báo hải quan", "Customs clearance": "Đang thông quan" };
export const STATUS: Record<string, string> = { ...PHASES, Partial: "Đã nhận một phần", Received: "Đã nhận đủ" };
export const CARRIERS = ["DHL", "TT/AA", "OZ", "SH", "Barom"], PROVIDERS = CUSTOMS_PROVIDERS.filter((p) => p !== "Other");
const s = (v: any) => (v == null ? "" : String(v).trim());

export async function shipments(sel?: number, pos: string[] = []) {
  const [packages, lines, orders] = await Promise.all(["crm_shipments", "crm_shipment_lines", "db_supplier_orders"].map((t) => fetchAll(t).catch(() => [] as Row[])));
  const byOrder = new Map(orders.filter((o) => o.id != null).map((o) => [o.id, o]));
  const join = (rs: Row[], k: string) => [...new Set(rs.map((r) => s(r[k])).filter(Boolean))].sort().join(", ");
  const list = packages.map((p): Row => { const rel = lines.filter((l) => l.shipment_id === p.id).map((l) => byOrder.get(l.supplier_order_id)).filter(Boolean) as Row[];
    return { ...p, cpo: join(rel, "customer_po"), logo: join(rel, "has_logo"), decl: join(rel, "customs_method"), cust: join(rel, "customer"), npo: join(rel, "po_number"), sup: join(rel, "supplier") }; })
    .sort((a, b) => s(b.dispatched_on).localeCompare(s(a.dispatched_on)));
  const pending = new Map<any, number>(); lines.forEach((l) => pending.set(l.supplier_order_id, (pending.get(l.supplier_order_id) ?? 0) + toFloat(l.qty) - toFloat(l.received_qty)));
  const avail = (o: Row) => Math.max(0, toFloat(o.qty) - toFloat(o.qty_received) - (pending.get(o.id) ?? 0));
  const poOpts = [...new Set(orders.filter((o) => avail(o) > 0).map((o) => s(o.po_number)).filter(Boolean))].sort();
  const candidates = orders.filter((o) => pos.includes(s(o.po_number)) && avail(o) > 0).map((o): Row => ({ ...o, avail: avail(o) }));
  const P = sel != null ? packages.find((p) => p.id === sel) ?? null : null;
  const detail = P ? lines.filter((l) => l.shipment_id === sel).map((l): Row => ({ ...l, o: byOrder.get(l.supplier_order_id) ?? {} })) : [];
  const ds = detail.map((l) => String(l.o.customs_method ?? "").trim()).filter(Boolean);   // chưa chọn đơn vị khai báo -> lấy theo PO khách
  const declDefault = ds.sort((a, b) => ds.filter((x) => x === b).length - ds.filter((x) => x === a).length)[0] ?? "";
  return { list, poOpts, candidates, P, detail, declDefault };
}

export async function saveShipment(u: User, id: number | null, version: number | null, meta: Row, lines: Row[] = [], receipts: Row[] = []) {
  if (!canPage(u.role, "Tracking")) throw new Error("Không có quyền cập nhật kiện hàng.");
  if (MOCK) return;
  const { error } = await writeDb().rpc("crm_save_shipment", { p_id: id, p_version: version, p_meta: meta, p_lines: lines, p_receipts: receipts, p_actor: u.username });
  if (error) throw new Error(error.message);
}
