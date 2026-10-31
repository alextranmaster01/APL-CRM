import "server-only";
import { fetchAll, Row } from "./db";
import { customerMatch } from "./roles";
import { normKey, toFloat } from "./num";
import { parseDate, SUP_PAY, SUP_PAY_DONE } from "./today";

// Port report_data + po_profit_actual + cash_weeks + period_range (Báo cáo quản trị).
const s = (v: any) => (v == null ? "" : String(v).trim());
const PAID = "Đã nhận thanh toán", isPaid = (r: Row) => s(r.payment_status) === PAID && !!parseDate(r.payment_date);
export const PERIODS = ["Tuần", "Tháng", "Quý", "Năm"];
const D = (y: number, m: number, d: number) => new Date(y, m, d);
export function periodRange(kind: string, ref: Date): [Date, Date] {
  if (kind === "Tuần") { const a = D(ref.getFullYear(), ref.getMonth(), ref.getDate() - ((ref.getDay() + 6) % 7)); return [a, D(a.getFullYear(), a.getMonth(), a.getDate() + 6)]; }
  if (kind === "Năm") return [D(ref.getFullYear(), 0, 1), D(ref.getFullYear(), 11, 31)];
  const m0 = kind === "Quý" ? Math.floor(ref.getMonth() / 3) * 3 : ref.getMonth(), n = kind === "Quý" ? 3 : 1;
  return [D(ref.getFullYear(), m0, 1), D(ref.getFullYear(), m0 + n, 0)];
}

function profit(po: string, cus: string, hist: Row[], so: Row[], sp: Row[], dc: Row[], epe: boolean) {
  const key = po.toUpperCase(), hr = hist.filter((h) => s(h.quote_no).toUpperCase() === key && customerMatch(cus, h.customer));
  const exp = hr.reduce((a, h) => a + toFloat(h.profit_vnd), 0);
  const full: Row[] = []; for (const h of hr) { try { full.push(...(JSON.parse(s(h.config_data) || "{}").full_data ?? [])); } catch {} }
  const sum = (c: string) => full.reduce((a, r) => a + toFloat(r[c]), 0);
  const est: Record<string, number> = { buy: sum("Total buying price(VND)"), tax: sum("Import tax(%)"), ship: sum("Transportation"), vat: sum("VAT") }, act = { ...est }, src: string[] = [];
  const sups = new Map<string, number>(); so.filter((o) => s(o.customer_po).toUpperCase() === key).forEach((o) => sups.set(s(o.po_number).toUpperCase(), 0));
  so.forEach((o) => { const k = s(o.po_number).toUpperCase(); if (sups.has(k)) sups.set(k, sups.get(k)! + toFloat(o.total_vnd)); });
  const pays = sp.filter((p) => sups.has(s(p.supplier_po).toUpperCase()));
  if (pays.length) { act.buy = pays.reduce((a, p) => a + toFloat(s(p.status) === SUP_PAY_DONE ? p.amount_vnd_paid : p.amount_vnd_est), 0);
    src.push("trả NCC" + (pays.every((p) => s(p.status) === SUP_PAY_DONE) ? "" : " (1 phần)")); }
  let tax = 0, ship = 0, vat = 0, hit = false;
  for (const d of dc) {
    if (d.kind !== "IMP") continue;
    const linked = s(d.supplier_pos).split(",").map((x) => x.trim().toUpperCase()).filter(Boolean), mine = linked.filter((x) => sups.has(x));
    if (!mine.length) continue;
    const share = linked.length > 1 ? mine.reduce((a, x) => a + sups.get(x)!, 0) / (linked.reduce((a, x) => a + (sups.get(x) ?? 0), 0) || 1) : 1;
    tax += toFloat(d.import_tax) * share; ship += toFloat(d.freight_vnd) * share; vat += toFloat(d.vat) * share; hit = true;
  }
  if (hit) { Object.assign(act, { tax, ship, vat: epe ? vat : est.vat }); src.push("tờ khai"); }
  return { exp, real: exp + Object.keys(est).reduce((a, k) => a + est[k] - act[k], 0), src: src.join(", ") || "chưa có dữ liệu thực" };
}

export async function report(a: Date, b: Date) {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const inr = (v: any) => { const d = parseDate(v); return !!d && d >= a && d <= b; };
  const [ql0, ord0, sp, dc, pays, hist, so, custs] = await Promise.all(["crm_quotations_log", "db_customer_orders", SUP_PAY, "crm_customs_decl", "crm_payments", "crm_shared_history", "db_supplier_orders", "crm_customers"]
    .map((t) => fetchAll(t).catch(() => [] as Row[])));
  const ql = ql0.filter((q) => inr(q.date)), orders = ord0.filter((o) => inr(o.order_date)), pos = new Map<string, Row[]>();
  orders.forEach((o) => { const k = `${s(o.customer)}\u0000${s(o.po_number)}`; pos.set(k, [...(pos.get(k) ?? []), o]); });
  const epe = (c: string) => ["Y", "YES", "TRUE", "1", "X", "CÓ", "CO"].includes(s(custs.find((x) => s(x.short_name) === c)?.is_epe).toUpperCase());
  const imp = dc.filter((d) => d.kind === "IMP" && inr(d.reg_date)), due = pays.filter((p) => !isPaid(p) && s(p.invoice_no) && parseDate(p.eta_payment));
  const rows = [...pos.entries()].sort((x, y) => x[0].split("\u0000")[1].localeCompare(y[0].split("\u0000")[1])).map(([k, rs]) => {
    const [cus, po] = k.split("\u0000"), p = profit(po, cus, hist, so, sp, dc, epe(cus));
    return { po, cus, rev: rs.reduce((a, r) => a + toFloat(r.total_price), 0), exp: p.exp, real: p.real, src: p.src };
  });
  const sum = (xs: Row[], c: string) => xs.reduce((t, r) => t + toFloat(r[c]), 0), dd = (p: Row) => Math.round((parseDate(p.eta_payment)!.getTime() - today.getTime()) / 864e5);
  // dòng tiền 8 tuần
  const w0 = D(today.getFullYear(), today.getMonth(), today.getDate() - ((today.getDay() + 6) % 7));
  const cin = due.map((p) => [parseDate(p.eta_payment)!, toFloat(p.amount)] as const), cout = sp.filter((p) => s(p.status) !== SUP_PAY_DONE && parseDate(p.due_date)).map((p) => [parseDate(p.due_date)!, toFloat(p.amount_vnd_est)] as const);
  const weeks = Array.from({ length: 8 }, (_, i) => { const wa = D(w0.getFullYear(), w0.getMonth(), w0.getDate() + 7 * i), wb = D(wa.getFullYear(), wa.getMonth(), wa.getDate() + 6);
    const f = (xs: readonly (readonly [Date, number])[]) => xs.reduce((t, [d, v]) => t + ((i === 0 ? d <= wb : d >= wa && d <= wb) ? v : 0), 0), vi = f(cin), vo = f(cout);
    return { wa, wb, vi, vo }; });
  return {
    nQuote: new Set(ql.map((q) => s(q.quote_no)).filter(Boolean)).size, nQuoteCust: new Set(ql.map((q) => normKey(q.customer)).filter(Boolean)).size, quoteValue: sum(ql, "total_price_vnd"),
    nPo: pos.size, nPoCust: new Set([...pos.keys()].map((k) => k.split("\u0000")[0])).size, revenue: sum(orders, "total_price"),
    paidSup: sum(sp.filter((p) => s(p.status) === SUP_PAY_DONE && inr(p.paid_date)), "amount_vnd_paid"), importTax: sum(imp, "import_tax"), vatIn: sum(imp, "vat"), freight: sum(imp, "freight_vnd"),
    received: sum(pays.filter((p) => isPaid(p) && inr(p.payment_date)), "amount"), overdue: sum(due.filter((p) => dd(p) < 0), "amount"), due30: sum(due.filter((p) => dd(p) >= 0 && dd(p) <= 30), "amount"),
    profitExp: rows.reduce((t, r) => t + r.exp, 0), profitReal: rows.reduce((t, r) => t + r.real, 0), rows, weeks,
  };
}
