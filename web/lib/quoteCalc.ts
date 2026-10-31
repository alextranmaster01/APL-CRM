// Port quote_calculate (Streamlit) – chạy được cả trình duyệt lẫn máy chủ. Lãi = Total − (Buy + GAP + End user%×AP + Buyer%×Total
// + Thuế NK%×Buy + VAT%×Buy + Vận chuyển + Quản lý%×Total) + Payback%×GAP. Ô % trống trên dòng -> lấy ô chung.
import { toFloat } from "./num";

export type Params = { end: number; buy: number; tax: number; vat: number; pay: number; mgmt: number; trans: number; rate: number; cit: number; round_step: number };
export const DEFAULT_PARAMS: Params = { end: 0, buy: 0, tax: 0, vat: 0, pay: 0, mgmt: 0, trans: 0, rate: 0, cit: 20, round_step: 0 };
export type Line = { code: string; name: string; specs: string; unit: string; supplier: string; leadtime: string; category: string;
  qty: string; rmb: string; rate: string; buyVnd: string; ap: string; price: string; tax: string; vatPct: string; end: string; buyer: string; mgmt: string; pay: string };
export const emptyLine = (): Line => ({ code: "", name: "", specs: "", unit: "", supplier: "", leadtime: "2-4WKS", category: "", qty: "1", rmb: "", rate: "", buyVnd: "", ap: "", price: "", tax: "", vatPct: "", end: "", buyer: "", mgmt: "", pay: "" });

export type Calc = { qty: number; rmb: number; rate: number; buy: number; ap: number; unit: number; btotal: number; aptotal: number; total: number; gap: number;
  endV: number; buyerV: number; taxV: number; vatV: number; mgmtV: number; ship: number; payV: number; profit: number; pct: number;
  rates: { end: number; buy: number; tax: number; vat: number; mgmt: number; pay: number }; warn: string[] };

const lp = (v: string, d: number) => (String(v ?? "").trim() === "" ? d : toFloat(v));
export function calcLine(l: Line, p: Params): Calc {
  const qty = String(l.qty ?? "").trim() === "" ? 1 : toFloat(l.qty), rmb = toFloat(l.rmb);
  let rate = toFloat(l.rate); if (p.rate > 0 && rate <= 0) rate = p.rate;
  let buy = toFloat(l.buyVnd); const warn: string[] = [];
  if (rmb > 0 && rate > 0) buy = rmb * rate; else if (rmb > 0) { buy = 0; warn.push("⚠️ Thiếu tỷ giá RMB"); }
  const ap = toFloat(l.ap); let unit = toFloat(l.price);
  if (p.round_step > 0 && unit > 0) unit = Math.ceil(unit / p.round_step - 1e-9) * p.round_step;
  const r = { end: lp(l.end, p.end), buy: lp(l.buyer, p.buy), tax: lp(l.tax, p.tax), vat: lp(l.vatPct, p.vat), mgmt: lp(l.mgmt, p.mgmt), pay: lp(l.pay, p.pay) };
  const btotal = buy * qty, aptotal = ap * qty, total = unit * qty, gap = total - aptotal;
  const endV = aptotal * r.end / 100, buyerV = total * r.buy / 100, taxV = btotal * r.tax / 100, vatV = btotal * r.vat / 100, mgmtV = total * r.mgmt / 100, ship = p.trans, payV = gap * r.pay / 100;
  const profit = total - (btotal + gap + endV + buyerV + taxV + vatV + ship + mgmtV) + payV;
  if (qty <= 0) warn.push("⚠️ Số lượng phải lớn hơn 0");
  else if (total <= 0) warn.push("⚠️ Chưa có giá bán");
  else if (gap < 0) warn.push("⚠️ AP > giá bán");
  else if (profit < 0) warn.push("🔴 LỖ");
  else if (profit / total < 0.1) warn.push("⚠️ (<10%)");
  if (unit > 0 && ap === 0) warn.push("⚠️ Chưa có AP");
  return { qty, rmb, rate, buy, ap, unit, btotal, aptotal, total, gap, endV, buyerV, taxV, vatV, mgmtV, ship, payV, profit, pct: total ? (profit / total) * 100 : 0, rates: r, warn };
}

/** "🎯 Tính giá theo % LN" của Streamlit: dòng đã có giá bán -> giữ giá, tính AP; chưa có -> AP = Unit tính từ giá vốn. null = không đạt. */
export function applyTarget(l: Line, p: Params, target: number): { ap: number; price?: number } | null {
  const t = target / 100, pc = (v: string, d: number) => lp(v, d) / 100;
  const pe = pc(l.end, p.end), pb = pc(l.buyer, p.buy), pm = pc(l.mgmt, p.mgmt), pp = pc(l.pay, p.pay), trans = p.trans;
  const qty = toFloat(l.qty) || 1, rmb = toFloat(l.rmb); let rate = toFloat(l.rate); if (p.rate > 0 && rmb > 0) rate = p.rate;
  const buyUnit = rmb > 0 && rate > 0 ? Math.round(rmb * rate) : toFloat(l.buyVnd), buyTot = buyUnit * qty;
  const tax = buyTot * pc(l.tax, p.tax), vCost = buyTot * pc(l.vatPct, p.vat), unitNow = toFloat(l.price);
  if (unitNow > 0) {
    const uTot = unitNow * qty, den = 1 - pe - pp;
    const apTot = den > 0 ? (t * uTot + buyTot + tax + trans + vCost + uTot * (pb + pm) - pp * uTot) / den : 0;
    return apTot > 0 && apTot <= uTot ? { ap: Math.round(apTot / qty) } : null;
  }
  const den = 1 - pe - pb - pm - t;
  if (!(den > 0 && buyTot > 0)) return null;
  let u = Math.round((buyTot + tax + trans + vCost) / den / qty);
  if (p.round_step > 0) u = Math.ceil(u / p.round_step - 1e-9) * p.round_step;
  return { ap: u, price: u };
}

export const ENTITIES = ["APL", "CSG", "OLP", "NEXGA"];
export function entityQuoteNo(entity: string, typed: string, today = new Date()) {
  const t = typed.replace(/\s+/g, " ").trim().replace(/^[ -]+|[ -]+$/g, "");
  if (!entity || !t) return t;
  if (t.toUpperCase().startsWith(entity.toUpperCase() + "-")) return t;
  const m = t.match(new RegExp(`^(?:${ENTITIES.join("|")})-(.+-\\d{8}(?:-R\\d+)?)$`, "i"));
  if (m) return `${entity}-${m[1]}`;
  const ymd = today.toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).replace(/-/g, "");
  return `${entity}-${t}-${ymd}`;
}
