import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { parseDate, daysLeft, SUP_PAY, SUP_PAY_DONE, WARN_DAYS } from "./today";
import type { User } from "./auth";

const s = (v: any) => (v == null ? "" : String(v).trim());
const vnd = (rs: Row[]) => rs.reduce((t, r) => t + (toFloat(r.amount_vnd_paid) || toFloat(r.amount_vnd_est)), 0);
const dmy = (iso: string) => iso.split("-").reverse().join("/");

export async function supPay() {
  const rows = await fetchAll(SUP_PAY).catch(() => [] as Row[]), now = new Date();
  const todo = rows.filter((r) => s(r.status) !== SUP_PAY_DONE).sort((a, b) => (parseDate(a.due_date)?.getTime() ?? 0) - (parseDate(b.due_date)?.getTime() ?? 0));
  const late = todo.filter((r) => (daysLeft(r.due_date) ?? 1) < 0), near = todo.filter((r) => { const d = daysLeft(r.due_date); return d != null && d >= 0 && d <= WARN_DAYS; });
  const paid = rows.filter((r) => s(r.status) === SUP_PAY_DONE).sort((a, b) => (parseDate(b.paid_date)?.getTime() ?? 0) - (parseDate(a.paid_date)?.getTime() ?? 0));
  const month = paid.filter((r) => { const d = parseDate(r.paid_date); return d && d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear(); });
  return { todo, paid: paid.slice(0, 50), late: [late.length, vnd(late)], near: [near.length, vnd(near)], month: [month.length, vnd(month)] };
}

/** Ghi 1 đợt: đã trả (ngày + VND thực + UNC -> tỷ giá thực) hoặc chỉ đổi hạn. */
export async function savePay(u: User, id: number, d: Row, files: { name: string; data: Buffer; type: string }[] = []) {
  const o = (await fetchAll(SUP_PAY)).find((r) => Number(r.id) === id); if (!o) throw new Error("Không tìm thấy đợt trả.");
  const pay: Row = {};
  if (s(d.due) && dmy(s(d.due)) !== s(o.due_date)) pay.due_date = dmy(s(d.due));
  if (s(d.paid)) {
    const v = toFloat(d.vnd); if (v <= 0) throw new Error("Thiếu VND thực trả.");
    const fc = toFloat(o.amount_fc);
    Object.assign(pay, { status: SUP_PAY_DONE, paid_date: dmy(s(d.paid)), amount_vnd_paid: v, rate_paid: fc ? Math.round((v / fc) * 100) / 100 : 0, ref_no: s(d.unc), paid_by: u.username });
  }
  if (!Object.keys(pay).length) throw new Error("Chưa có gì thay đổi.");
  if (MOCK) return;
  const { error } = await writeDb().from(SUP_PAY).update(pay).eq("id", id); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "ghi trả NCC (web)", tbl: SUP_PAY, detail: `${o.supplier_po} · ${o.stage} · ${pay.status ? "đã trả" : "đổi hạn"}` });
  if (pay.status && files.length) { // UNC -> kho chứng từ, gắn PO khách
    const { saveDocs } = await import("./docs"), cpo = s(o.customer_po);
    const cus = s((await fetchAll("db_customer_orders")).find((c) => s(c.po_number).toUpperCase() === cpo.toUpperCase())?.customer);
    try { await saveDocs(u, files, { doc_type: "Ủy nhiệm chi (trả NCC)", doc_no: s(d.unc), customer: cus, po_no: cpo, amount: pay.amount_vnd_paid, note: `PO NCC: ${s(o.supplier_po)}` }); }
    catch (e: any) { return `⚠️ Đã ghi trả NCC nhưng chưa lưu file UNC (${e?.message}).`; }
  }
}

// Port supplier_pay_plan / supplier_po_totals / supplier_pay_create: tự chia đợt trả theo điều khoản NCC.
const addD = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const fmt = (d: Date) => `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}/${d.getFullYear()}`;
export function payPlan(term: string, od: Date, eta?: any): [string, number, Date][] {
  const t = s(term).toLowerCase();
  let pcts = [...t.matchAll(/(\d+(?:[.,]\d+)?)\s*%/g)].map((m) => parseFloat(m[1].replace(",", ".")));
  const days = [...[...t.matchAll(/(\d+)\s*(?:days?|ngày|ngay)/g)].map((m) => +m[1]), ...[...t.matchAll(/net\s*(\d+)/g)].map((m) => +m[1])];
  const arrive = parseDate(eta) ?? od, sum = pcts.reduce((a, b) => a + b, 0);
  if (!pcts.length || sum > 100.5) pcts = [100]; else if (sum < 99.5) pcts.push(Math.round((100 - sum) * 100) / 100);
  const late = days.length ? addD(arrive, days[0]) : arrive;
  if (pcts.length === 1) return [["Trả 100%", 100, days.length ? late : od]];
  return [[`Cọc ${pcts[0]}%`, pcts[0], od], ...pcts.slice(1).map((p): [string, number, Date] => [`Còn lại ${p}%`, p, late])];
}

export async function createPlans(u: User) {
  const { normKey } = await import("./num"), { ORDER_WAIT } = await import("./today");
  const [cur, orders, trk, sups] = await Promise.all([fetchAll(SUP_PAY), fetchAll("db_supplier_orders"), fetchAll("crm_tracking"), fetchAll("crm_suppliers")]);
  const have = new Set(cur.map((r) => s(r.supplier_po).toUpperCase())), tots = new Map<string, Row>();
  for (const o of orders) { const po = s(o.po_number); if (!po) continue;
    const g = tots.get(po) ?? { supplier: s(o.supplier), customer: s(o.customer), customer_po: s(o.customer_po), od: parseDate(o.order_date), eta: s(o.eta), rmb: 0, vnd: 0 };
    g.rmb += toFloat(o.total_rmb); g.vnd += toFloat(o.total_vnd); tots.set(po, g); }
  const open = new Set(["", "Waiting", ORDER_WAIT, "Ordered", "Shipping"]), terms = new Map(sups.map((r) => [normKey(r.short_name), s(r.payment_term)]));
  const pos = new Set(trk.filter((r) => r.order_type === "NCC" && open.has(s(r.status))).map((r) => s(r.po_no)).filter(Boolean));
  const rows: Row[] = []; let done = 0;
  for (const po of pos) { const t = tots.get(po); if (have.has(po.toUpperCase()) || !t || (t.rmb <= 0 && t.vnd <= 0)) continue;
    for (const [lb, pc, due] of payPlan(terms.get(normKey(t.supplier)) ?? "", t.od ?? new Date(), t.eta))
      rows.push({ supplier_po: po, supplier: t.supplier, customer: t.customer, customer_po: t.customer_po, stage: lb, percent: pc, currency: t.rmb > 0 ? "RMB" : "VND",
        amount_fc: t.rmb > 0 ? Math.round(t.rmb * pc) / 100 : 0, amount_vnd_est: Math.round(t.vnd * pc / 100), due_date: fmt(due), status: "Chờ trả", created_by: u.username });
    done++; }
  if (rows.length && !MOCK) { const { error } = await writeDb().from(SUP_PAY).insert(rows); if (error) throw new Error(error.message);
    await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "tạo lịch trả NCC (web)", tbl: SUP_PAY, detail: `${done} PO` }); }
  return done;
}
