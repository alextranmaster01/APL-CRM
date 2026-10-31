import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { parseDate, daysLeft } from "./today";
import type { User } from "./auth";

// Port trang Hóa đơn & Chứng từ: Theo PO (po_doc_missing), Thanh toán (render_payments, receivable_aging), Xuất HĐ gộp (invoice_batch_payload).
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

export const INVOICE_WAIT = "Đợi xuất hóa đơn";
/** Giao gấp trước, bù HĐ sau: source "giao gấp" khoá xuất HĐ; "giao gấp · NK đã về" xuất bình thường. */
export const rushLocked = (p: Row) => s(p.source) === "giao gấp";
const dmy = (d: Date) => `${String(d.getUTCDate()).padStart(2, "0")}/${String(d.getUTCMonth() + 1).padStart(2, "0")}/${d.getUTCFullYear()}`;
/** Port payment_due_date: 'NET 45' -> +45 ngày; 'ngày 30 tháng sau' -> ngày 30 tháng kế. */
export async function dueDate(cus: string, inv: Date, def = 30) {
  const c = (await fetchAll("crm_customers")).find((r) => s(r.short_name).toLowerCase() === cus.toLowerCase());
  const t = s(c?.payment_term).toLowerCase(), n = (t.match(/\d+/g) ?? []).map(Number);
  if (n.length && /next month|tháng sau|thang sau|following month/.test(t)) {
    const y = inv.getUTCFullYear() + (inv.getUTCMonth() === 11 ? 1 : 0), mo = (inv.getUTCMonth() + 1) % 12, last = new Date(Date.UTC(y, mo + 1, 0)).getUTCDate();
    return new Date(Date.UTC(y, mo, Math.min(n[0], last)));
  }
  return new Date(inv.getTime() + (n.length ? n[0] : def) * 864e5);
}
/** Đơn chờ xuất HĐ gom theo khách (port invoice_waiting). */
export async function waiting() {
  const g = new Map<string, Row[]>();
  for (const p of await fetchAll("crm_payments")) if (s(p.payment_status) === INVOICE_WAIT) { const k = s(p.partner) || "(chưa rõ khách)"; g.set(k, [...(g.get(k) ?? []), p]); }
  return [...g.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
}
/** 1 HĐ cho nhiều PO của 1 khách (port invoice_batch_payload): bắt buộc file HĐ -> Drive + crm_documents rồi mới ghi crm_payments. */
export async function issueInvoice(u: User, ids: number[], no: string, day: string, files: { name: string; data: Buffer; type: string }[]) {
  const { saveDocs } = await import("./docs");
  const ps = (await fetchAll("crm_payments")).filter((p) => ids.includes(Number(p.id)));
  if (!ps.length) throw new Error("Chọn ít nhất 1 PO."); if (!s(no)) throw new Error("Nhập số hoá đơn."); if (!day) throw new Error("Chọn ngày hoá đơn.");
  if (!files.length) throw new Error("Đính kèm file hoá đơn.");
  const rush = ps.filter(rushLocked); if (rush.length) throw new Error(`PO giao gấp chưa có NK về – khoá xuất HĐ: ${rush.map((p) => p.po_no).join(", ")}`);
  const cus = s(ps[0].partner); if (ps.some((p) => s(p.partner) !== cus)) throw new Error("1 hoá đơn chỉ cho 1 khách.");
  const d = new Date(day + "T00:00:00Z"), load = { invoice_no: s(no), payment_status: "Đợi thanh toán", invoice_date: dmy(d), eta_payment: dmy(await dueDate(cus, d)), payment_date: "" };
  const amount = ps.reduce((a, p) => a + toFloat(p.amount), 0);
  const r = await saveDocs(u, files, { doc_type: "Hóa đơn GTGT", doc_no: s(no), doc_date: load.invoice_date, customer: cus, po_no: ps.map((p) => s(p.po_no)).join(";"), amount });
  if (MOCK) return { ...r, load };
  const { error } = await writeDb().from("crm_payments").update(load).in("id", ps.map((p) => p.id)); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "Xuất hoá đơn (web)", tbl: "crm_payments", detail: `${no} · ${cus} · ${ps.map((p) => p.po_no).join(", ")}` });
  return { ...r, load };
}
