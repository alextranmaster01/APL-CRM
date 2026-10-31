// Port link_cust_info (Streamlit): chọn khách -> dòng báo giá tự điền MÃ NỘI BỘ của khách (bí danh đã học / HEV / IMV CODE) và NCC
// từ Kho của chính khách đó; chỉ điền ô đang TRỐNG, không đổi giá.
import "server-only";
import { fetchAll } from "./db";
import { normKey as nk, toFloat } from "./num";
import { customerMatch } from "./roles";
import { khoSalesCustomers, parsePoDate } from "./khoSales";
import type { Line } from "./quoteCalc";
type Row = Record<string, any>;
const s = (v: any) => (v == null ? "" : String(v).trim());
const rowDate = (r: Row) => (s(r.note).startsWith("Giá NCC mới") ? parsePoDate(s(r.created_at).slice(0, 10)) ?? parsePoDate(r.po_date) : parsePoDate(r.po_date) ?? parsePoDate(s(r.created_at).slice(0, 10))) ?? -1e9;
const buyVnd = (r: Row) => (toFloat(r.buying_price_rmb) && toFloat(r.exchange_rate) ? toFloat(r.buying_price_rmb) * toFloat(r.exchange_rate) : toFloat(r.buying_price_vnd));
const newer = (a: Row, b: Row) => rowDate(b) - rowDate(a) || s(b.created_at).localeCompare(s(a.created_at)) || toFloat(b.id) - toFloat(a.id);
const latest = (c: Row[]) => { const p = c.filter((r) => buyVnd(r) > 0); return [...(p.length ? p : c)].sort(newer)[0]; };

export function linkCustInfo(lines: Line[], customer: string, kho: Row[], aliases: Row[] = [], customers: Row[] = []): { lines: Line[]; n: number } {
  if (!s(customer) || !lines.length) return { lines, n: 0 };
  const cn = nk(customer), [first, other] = /^(imv|imarket)/.test(cn) ? ["imv_code", "hev_code"] : ["hev_code", "imv_code"];
  const bySku = new Map<string, Row[]>(), byCode = new Map<string, Row[]>(), add = (m: Map<string, Row[]>, k: string, r: Row) => m.set(k, [...(m.get(k) ?? []), r]);
  for (const r of kho) { if (s(r.sku)) add(bySku, s(r.sku).toUpperCase(), r); for (const f of ["item_code", "hev_code", "imv_code"]) { const k = nk(r[f]); if (k) add(byCode, k, r); } }
  const al = new Map<string, string>();
  for (const a of aliases) if (s(a.alias_code) && s(a.sku) && nk(a.partner) === cn && !al.has(s(a.sku).toUpperCase())) al.set(s(a.sku).toUpperCase(), s(a.alias_code));
  const cache = new Map<Row, boolean>(), mine = (r: Row) => { if (!cache.has(r)) cache.set(r, customerMatch(customer, r.customer) || (customers.length > 0 && khoSalesCustomers(r, customers)[1].some(([n]) => nk(n) === cn))); return cache.get(r)!; };
  let n = 0;
  const out = lines.map((l0) => {
    const l = { ...l0 }, codes = [s(l.code), s(l.code2)];
    const cands: Row[] = [];
    for (const c of codes) for (const r of nk(c) ? byCode.get(nk(c)) ?? [] : []) if (!cands.includes(r)) cands.push(r);
    if (!cands.length) return l;
    let done = false;
    const skus = new Set(cands.map((r) => s(r.sku).toUpperCase()).filter(Boolean)), sku = skus.size === 1 ? [...skus][0] : "";
    if (!s(l.supplier)) { const sup = cands.filter((r) => s(r.supplier_name)); if (sup.length) { const m = sup.filter(mine); l.supplier = s(latest(m.length ? m : sup).supplier_name); done = true; } }
    if (!s(l.code2)) {
      const have = new Set(codes.filter(Boolean).map(nk));
      const opts = [al.get(sku) ?? "", ...cands.filter(mine).sort((a, b) => rowDate(b) - rowDate(a)).flatMap((r) => [s(r[first]), s(r[other])])];
      const code = opts.find((c) => c && !have.has(nk(c)) && c.length <= 40 && !/\s/.test(c));   // ô HEV CODE có khi chứa tên hàng
      if (code) { if (!s(l.code)) l.code = code; else l.code2 = code; done = true; }
    }
    if (done) n++;
    return l;
  });
  return { lines: out, n };
}

export async function linkCust(lines: Line[], customer: string) {
  const [kho, aliases, customers] = await Promise.all([fetchAll("crm_purchases").catch(() => []), fetchAll("crm_item_aliases").catch(() => []), fetchAll("crm_customers").catch(() => [])]);
  return linkCustInfo(lines, customer, kho, aliases, customers);
}
