import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { parseDate, daysLeft } from "./today";
import type { User } from "./auth";

// Port trang Hóa đơn & Chứng từ: tab "Theo PO" (po_doc_missing) + "Thanh toán" (render_payments, receivable_aging). Xuất HĐ cần file -> app cũ.
const s = (v: any) => (v == null ? "" : String(v).trim());
const yes = (v: any) => ["true", "1", "y", "yes", "x"].includes(s(v).toLowerCase());
export const PAID = "Đã nhận thanh toán";
const isPaid = (r: Row) => s(r.payment_status) === PAID && !!parseDate(r.payment_date);
const BUCKETS: [string, number | null, number | null][] = [["Chưa đến hạn", null, -1], ["Quá 1–30 ngày", 1, 30], ["Quá 31–60 ngày", 31, 60], ["Quá 61–90 ngày", 61, 90], ["Quá > 90 ngày", 91, null]];
export const BUCKET_NAMES = BUCKETS.map((b) => b[0]);

export async function invoices() {
  const [pays, docs] = await Promise.all([fetchAll("crm_payments"), fetchAll("crm_documents").catch(() => [] as Row[])]);
  const byPo = new Map<string, Row[]>();
  for (const d of docs) { if (yes(d.deleted) || yes(d.purged)) continue; for (const k of s(d.po_no).split(/[;,]/).map((x) => x.trim().toUpperCase()).filter(Boolean)) byPo.set(k, [...(byPo.get(k) ?? []), d]); }
  const check = pays.map((p) => { const ds = byPo.get(s(p.po_no).toUpperCase()) ?? [], inv = s(p.invoice_no);
    const bb = ds.filter((d) => d.doc_type === "Biên bản giao hàng").length, hd = ds.filter((d) => d.doc_type === "Hóa đơn GTGT" && (!inv || s(d.doc_no) === inv)).length;
    const miss = [...(bb ? [] : ["biên bản giao hàng"]), ...(inv && !hd ? ["file hoá đơn"] : [])];
    return { po: s(p.po_no), cus: s(p.partner), delivered: s(p.delivered_date), status: s(p.payment_status), inv, bb, hd, other: ds.length - bb - hd, miss: miss.join(", ") }; })
    .sort((a, b) => Number(!a.miss) - Number(!b.miss));
  // tuổi nợ: đã xuất HĐ, chưa thu, có hạn
  const aging = new Map<string, Row>();
  for (const p of pays) {
    if (isPaid(p) || !s(p.invoice_no) || !parseDate(p.eta_payment)) continue;
    const late = -(daysLeft(p.eta_payment) ?? 0), b = BUCKETS.find(([, lo, hi]) => (lo == null && late <= 0) || (lo != null && late >= lo && (hi == null || late <= hi)))![0];
    const r = aging.get(s(p.partner)) ?? { cus: s(p.partner), ...Object.fromEntries(BUCKET_NAMES.map((n) => [n, 0])), total: 0, n: 0, worst: 0 };
    const amt = toFloat(p.amount); r[b] += amt; r.total += amt; r.n += 1; r.worst = Math.max(r.worst, late); aging.set(r.cus, r);
  }
  const active = pays.filter((p) => !isPaid(p)).sort((a, b) => (parseDate(a.eta_payment)?.getTime() ?? 9e15) - (parseDate(b.eta_payment)?.getTime() ?? 9e15));
  return { check, aging: [...aging.values()].sort((a, b) => b.worst - a.worst || b.total - a.total), active };
}

/** Ghi đã nhận thanh toán (PO đã có số HĐ). */
export async function markPaid(u: User, id: number, day: string) {
  const p = (await fetchAll("crm_payments")).find((r) => Number(r.id) === id); if (!p) throw new Error("Không tìm thấy phiếu.");
  if (!s(p.invoice_no)) throw new Error("PO chưa có số hoá đơn – xuất HĐ trước (app cũ, cần file HĐ).");
  if (!day) throw new Error("Chọn ngày nhận tiền.");
  if (MOCK) return;
  const { error } = await writeDb().from("crm_payments").update({ payment_status: PAID, payment_date: day.split("-").reverse().join("/") }).eq("id", id); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "Ghi nhận thanh toán (web)", tbl: "crm_payments", detail: `${p.po_no} · ${p.partner} · ${p.amount}` });
}
