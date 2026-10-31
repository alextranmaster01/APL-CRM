// Port kho_sales_orders + kho_sales_customers + parse_po_date (Streamlit): doanh số từ Kho cho PO KHÔNG lưu trong app, chống trùng.
import { normKey as nk, toFloat } from "./num";
type Row = Record<string, any>;

const s = (v: any) => (v == null ? "" : String(v).trim());
const f = toFloat;
const ENTITIES = ["APL", "CSG", "OLP", "NEXGA"];
const HEV_RE = /\d{5}-[A-Z0-9]{5}-\d{3}/;
const day = (y: number, m: number, d: number) => { const t = new Date(Date.UTC(y, m - 1, d)); return t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? Math.round(t.getTime() / 864e5) : null; };
const iso = (n: number) => new Date(n * 864e5).toISOString().slice(0, 10);

/** parse_po_date(v) không có ym: '16/9' (năm nay), '1/10/26', '2026-10-02', serial Excel -> số ngày kể từ 1970 */
export function parsePoDate(v: any): number | null {
  if (typeof v === "number") return v > 20000 && v < 80000 ? Math.floor(v) - 25569 : null;   // serial Excel (chỉ kiểu số, giống Streamlit)
  const t = s(v); if (!t) return null;
  let m = t.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$/);
  if (m) return day(+m[1], +m[2], +m[3]);
  m = t.match(/^(\d{1,2})\s*[/.\-]\s*(\d{1,2})(?:\s*[/.\-]\s*(\d{2,4}))?\.?$/);
  if (!m) return null;
  const y = m[3] ? (m[3].length === 2 ? 2000 + +m[3] : +m[3]) : new Date().getFullYear();
  return day(y, +m[2], +m[1]);
}

export function khoSalesCustomers(r: Row, customers: Row[]): [string, [string, number][]] {
  const names = customers.map((c) => s(c.short_name)).filter(Boolean);
  const find = (...keys: string[]) => names.find((n) => keys.includes(nk(n)))
    ?? customers.find((c) => keys.some((k) => k.length > 4 && (nk(c.eng_name) + nk(c.vn_name)).includes(k)))?.short_name ?? null;
  const raw = s(r.customer);
  const m = raw.match(new RegExp(`^\\s*(${ENTITIES.join("|")})\\s*-\\s*(.+)$`, "i"));
  const ent = m ? m[1].toUpperCase() : "APL", rest = m ? m[2].trim() : raw;
  if (HEV_RE.test(s(r.hev_code).toUpperCase()) || HEV_RE.test(s(r.item_code).toUpperCase()))
    return [ent, [[s(r.imv_code) ? (find("imarket", "imv") ?? "IMARKET") : (find("hansol") ?? "HANSOL"), 1]]];
  const first = rest ? nk(rest.split(/[\s\-_>/(]+/)[0]) : "";
  if (first === "imv" || first === "imarket") return [ent, [[find("imarket", "imv") ?? "IMARKET", 1]]];
  if (first === "hsl" || first === "hansol") return [ent, [[find("hansol") ?? "HANSOL", 1]]];
  const drt = first === "drt" || first === "dreamtech";
  const group = customers.filter((c) => s(c.short_name) && ((drt ? ["drt", "dreamtech", first] : [first]).includes(nk(s(c.short_name).split(/[\s\-_>/(]+/)[0]))
    || (drt && (nk(c.eng_name) + nk(c.vn_name)).includes("dreamtech"))));
  const gnames = [...new Set(group.map((c) => s(c.short_name)))];
  const exact = names.find((n) => nk(n) === nk(rest));
  if (exact && !drt) return [ent, [[exact, 1]]];
  if (gnames.length) return [ent, gnames.map((n) => [n, 1 / gnames.length] as [string, number])];
  return [ent, [[rest || raw, 1]]];
}

/** -> dòng dạng db_customer_orders (source KHO): {po_number, customer, order_date (YYYY-MM-DD), total_price, ...} */
export function khoSalesOrders(kho: Row[], custOrders: Row[], customers: Row[], archives: Row[]): Row[] {
  const removed = new Set<string>();
  for (const a of archives) {
    if (a.restored_at) continue;
    let snap = a.snapshot ?? {}; if (typeof snap === "string") try { snap = JSON.parse(snap); } catch { snap = {}; }
    for (const r of snap.crm_purchases ?? []) if (r.id != null) removed.add(String(r.id));
  }
  kho = kho.filter((r) => r.id == null || !removed.has(String(r.id)));
  const pos = new Map<string, Set<string>>(), dayAmt = new Set<string>();
  for (const o of custOrders) {
    const c = nk(o.customer); (pos.get(c) ?? pos.set(c, new Set()).get(c)!).add(nk(o.po_number));
    const d0 = parsePoDate(o.order_date) ?? parseDmy(o.order_date);
    if (d0 != null) dayAmt.add(`${c}|${d0}|${Math.round(f(o.total_price))}`);
  }
  const inApp = (c: string, p: string) => [...(pos.get(c) ?? [])].some((q) => q && (p === q || (Math.min(p.length, q.length) >= 6 && (p.startsWith(q) || q.startsWith(p)))));
  const viaImv = (c: any) => !nk(c) || nk(c).includes("imv");
  const tot = (r: Row) => f(r.po_total_price_vnd) || Math.round(f(r.po_unit_price_vnd) * (f(r.qty) || 1));
  const endIdx = new Map<string, number[]>();
  for (const r of kho) {
    const hv = nk(r.hev_code), dd = parsePoDate(r.po_date);
    if (hv && dd != null && !viaImv(r.customer)) { const k = `${hv}|${+f(r.qty).toFixed(3)}|${Math.round(tot(r))}`; (endIdx.get(k) ?? endIdx.set(k, []).get(k)!).push(dd); }
  }
  const pref = (r: Row) => [!s(r.customer), nk(r.customer).startsWith("imv"), !s(r.po_no)].map(Number).join("");
  const order = kho.map((r, ix) => ({ r, ix })).sort((a, b) => pref(a.r).localeCompare(pref(b.r)) || a.ix - b.ix);
  const out: (Row & { _ix: number })[] = [], seen = new Set<string>(), near = new Map<string, [number, string, string][]>();
  for (const { r, ix } of order) {
    const cust = s(r.customer), po = s(r.po_no), d = parsePoDate(r.po_date), qty = f(r.qty), price = f(r.po_unit_price_vnd), total = tot(r);
    if (d == null || !(total > 0)) continue;
    const q3 = +qty.toFixed(3), T = Math.round(total);
    const k = [nk(po), d, nk(cust), nk(r.hev_code), nk(r.specs), nk(r.item_name), nk(r.imv_code), q3, T].join("|");
    if (seen.has(k)) continue; seen.add(k);
    const hv = nk(r.hev_code);
    if (viaImv(cust) && hv && (endIdx.get(`${hv}|${q3}|${T}`) ?? []).some((d2) => Math.abs(d - d2) <= 60)) continue;
    const nk2 = `${q3}|${T}|${nk(r.item_name).slice(0, 20)}`;
    if ((near.get(nk2) ?? []).some(([d2, c2, p2]) => Math.abs(d - d2) <= 7 && (c2 !== nk(cust) || !p2 || !nk(po)))) continue;
    (near.get(nk2) ?? near.set(nk2, []).get(nk2)!).push([d, nk(cust), nk(po)]);
    const [ent, split] = khoSalesCustomers(r, customers);
    if (!split.every(([n]) => n)) continue;
    const cands = new Set([nk(cust), ...split.map(([n]) => nk(n))]);
    if ([...cands].some((c) => (nk(po) ? inApp(c, nk(po)) : dayAmt.has(`${c}|${d}|${T}`)))) continue;
    let left = total;
    split.forEach(([name, share], i) => {
      const part = i === split.length - 1 ? left : Math.round(total * share); left -= part;
      out.push({ po_number: po, customer: name, order_date: iso(d), item_code: s(r.item_code) || s(r.hev_code), item_name: s(r.item_name), qty: qty * share,
        unit_price: price || (qty ? total / qty : total), total_price: part, source: "KHO", entity: ent, kho_customer: cust, _ix: ix });
    });
  }
  return out.sort((a, b) => a._ix - b._ix).map(({ _ix, ...o }) => o);
}
// order_date của db_customer_orders có thể dạng dd/mm/YYYY (parse_date bên Streamlit)
function parseDmy(v: any) { const m = s(v).match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/); return m ? day(+m[3], +m[2], +m[1]) : null; }
