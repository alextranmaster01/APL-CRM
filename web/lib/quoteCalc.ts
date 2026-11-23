// Port quote_calculate (Streamlit) – chạy được cả trình duyệt lẫn máy chủ. Lãi = Total − (Buy + GAP + End user%×AP + Buyer%×Total
// + Thuế NK%×Buy + VAT%×Buy + Vận chuyển + Quản lý%×Total) + Payback%×GAP. Ô % trống trên dòng -> lấy ô chung.
import { toFloat } from "./num";

export type Params = { end: number; buy: number; tax: number; vat: number; pay: number; mgmt: number; trans: number; rate: number; cit: number; cit_on_sales?: boolean; round_step: number };
export const DEFAULT_PARAMS = { end: 0, buy: 0, tax: 0, vat: 0, pay: 0, mgmt: 0, trans: 0, rate: 0, cit: 20, round_step: 0 } satisfies Params;
export type Line = { code: string; code2?: string; note?: string; name: string; specs: string; unit: string; supplier: string; leadtime: string; category: string;
  qty: string; rmb: string; rate: string; buyVnd: string; ap: string; price: string; tax: string; vatPct: string; end: string; buyer: string; mgmt: string; pay: string; ship?: string;
  logo?: string; customs?: string };   // logo / customs: PO khách – Có logo? + phương án khai báo HQ (poLogo.ts)   // ship: tiền vận chuyển riêng dòng (Quản lý PO), trống = ô chung
export const emptyLine = (): Line => ({ code: "", name: "", specs: "", unit: "", supplier: "", leadtime: "2-4WKS", category: "", qty: "1", rmb: "", rate: "", buyVnd: "", ap: "", price: "", tax: "", vatPct: "", end: "", buyer: "", mgmt: "", pay: "" });

export type Calc = { qty: number; rmb: number; rate: number; buy: number; ap: number; unit: number; btotal: number; aptotal: number; total: number; gap: number;
  endV: number; buyerV: number; taxV: number; vatV: number; mgmtV: number; ship: number; payV: number; citV: number; profit: number; pct: number;
  rates: { end: number; buy: number; tax: number; vat: number; mgmt: number; pay: number }; warn: string[]; bad: boolean };

const lp = (v: string, d: number) => (String(v ?? "").trim() === "" ? d : toFloat(v));
/** round() của Python (làm tròn số chẵn khi đúng .5) – để số khớp Streamlit. */
export const pyRound = (v: number) => { const r = Math.round(v); return Math.abs(v % 1) === 0.5 && r % 2 ? r - 1 : r; };
/** f"{x:.2f}%" của Python (đúng .xx5 tuyệt đối -> làm tròn số chẵn như Python, JS toFixed làm tròn lên). */
export const pctStr = (x: number) => { const e = x.toFixed(20), i = e.indexOf("."), tie = i > 0 && e[i + 3] === "5" && /^0*$/.test(e.slice(i + 4));
  if (!tie) return x.toFixed(2) + "%"; const lo = e.slice(0, i + 3); return (+lo.slice(-1) % 2 ? x.toFixed(2) : lo) + "%"; };
export const roundPrice = (v: number, step: number) => (step > 0 && v > 0 ? Math.ceil(v / step - 1e-9) * step : v);
export const AP_OVER_TAG = "🔴 AP > GIÁ BÁN", AP_MISS_TAG = "⚠ Chưa nhập AP, chưa tính được GAP";   // đúng chữ Streamlit (Streamlit lọc cảnh báo cũ theo chữ này)
const FCOL: Record<string, string> = { qty: "Q'ty", rmb: "Buying price(RMB)", rate: "Exchange rate", buyVnd: "Buying price(VND)", ap: "AP price(VND)", price: "Unit price(VND)" };
const salesCitRate = (p: Params) => p.cit_on_sales ? Math.max(0, p.cit) / 100 : 0;
export function calcLine(l0: Line, p: Params): Calc {
  const [l, bad] = resolveFx(l0, p);
  const qty = String(l.qty ?? "").trim() === "" ? 1 : toFloat(l.qty), rmb = toFloat(l.rmb);
  let rate = toFloat(l.rate); if (p.rate > 0 && rate <= 0) rate = p.rate;
  let buy = toFloat(l.buyVnd), noRate = false; const warn: string[] = [];
  if (isFormula(l0.buyVnd)) { /* công thức giá mua thắng RMB×tỷ giá như quote_calculate */ } else if (rmb > 0 && rate > 0) buy = rmb * rate; else if (rmb > 0) { buy = 0; noRate = true; warn.push("⚠️ Thiếu tỷ giá RMB"); }
  for (const k of bad) warn.push("⚠️ Công thức không hợp lệ: " + FCOL[k]);
  const ap = toFloat(l.ap); let unit = toFloat(l.price);
  if (isFormula(l0.price)) unit = roundPrice(unit, p.round_step);   // quote_calculate: chỉ làm tròn giá bán tính bằng công thức
  const r = { end: lp(l.end, p.end), buy: lp(l.buyer, p.buy), tax: lp(l.tax, p.tax), vat: lp(l.vatPct, p.vat), mgmt: lp(l.mgmt, p.mgmt), pay: lp(l.pay, p.pay) };
  const btotal = buy * qty, aptotal = ap * qty, total = unit * qty, gap = total - aptotal;
  const endV = aptotal * r.end / 100, buyerV = total * r.buy / 100, taxV = btotal * r.tax / 100, vatV = btotal * r.vat / 100, mgmtV = total * r.mgmt / 100, ship = String(l.ship ?? "").trim() !== "" ? toFloat(l.ship) : p.trans, payV = gap * r.pay / 100;
  const citV = total * salesCitRate(p);
  const profit = total - (btotal + gap + endV + buyerV + taxV + vatV + ship + mgmtV + citV) + payV;
  if (qty <= 0) warn.push("⚠️ Số lượng phải lớn hơn 0");
  else if (total <= 0) warn.push("⚠️ Chưa có giá bán");
  else if (gap < 0) warn.push(AP_OVER_TAG);
  else if (profit < 0) warn.push("🔴 LỖ");
  else if (profit / total < 0.1) warn.push("⚠️ (<10%)");
  if (unit > 0 && ap === 0 && !isFormula(l0.ap)) warn.push(AP_MISS_TAG);
  return { qty, rmb, rate, buy, ap, unit, btotal, aptotal, total, gap, endV, buyerV, taxV, vatV, mgmtV, ship, payV, citV, profit, pct: total ? (profit / total) * 100 : 0, rates: r, warn, bad: bad.length > 0 || noRate };   // bad = __formula_error (khóa Lưu như Streamlit)
}

/** "🎯 Tính giá theo % LN" của Streamlit: dòng đã có giá bán -> giữ giá, tính AP; chưa có -> AP = Unit tính từ giá vốn. null = không đạt. */
export function applyTarget(l0: Line, p: Params, target: number): { ap: number; price?: number } | null {
  const l = resolveLine(l0, p), t = target / 100, pc = (v: string, d: number) => lp(v, d) / 100;
  const pe = pc(l.end, p.end), pb = pc(l.buyer, p.buy), pm = pc(l.mgmt, p.mgmt), pp = pc(l.pay, p.pay), trans = String(l.ship ?? "").trim() === "" ? p.trans : toFloat(l.ship);
  const cit = salesCitRate(p);
  const qty = toFloat(l.qty) || 1, rmb = toFloat(l.rmb); let rate = toFloat(l.rate); if (p.rate > 0 && rmb > 0) rate = p.rate;
  const buyUnit = rmb > 0 && rate > 0 ? pyRound(rmb * rate) : toFloat(l.buyVnd), buyTot = buyUnit * qty;
  const tax = buyTot * pc(l.tax, p.tax), vCost = buyTot * pc(l.vatPct, p.vat), unitNow = toFloat(l.price);
  if (unitNow > 0) {
    const uTot = unitNow * qty, den = 1 - pe - pp;
    const apTot = den > 0 ? (t * uTot + buyTot + tax + trans + vCost + uTot * (pb + pm + cit) - pp * uTot) / den : 0;
    return apTot > 0 && apTot <= uTot ? { ap: pyRound(apTot / qty) } : null;
  }
  const den = 1 - pe - pb - pm - t - cit;
  if (!(den > 0 && buyTot > 0)) return null;
  const u = roundPrice(pyRound((buyTot + tax + trans + vCost) / den / qty), p.round_step);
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

// Port eval_cell_formula: "=BUY*1.2", "=RMB*RATE", "= unit price + 50.000" -> số; lỗi/thiếu biến -> null.
const CF: Record<string, string> = { "BUYING PRICE RMB": "RMB", "BUYING PRICE VND": "BUY", "BUYING PRICE": "BUY", "AP PRICE": "AP", "UNIT PRICE": "UNIT",
  "EXCHANGE RATE": "RATE", EXCHANGE: "RATE", "TY GIA": "RATE", PRICE: "UNIT", "GIA BAN": "UNIT", "GIA MUA": "BUY", "Q'TY": "QTY", QUANTITY: "QTY",
  "SO LUONG": "QTY", SL: "QTY", VND: "BUY", TAX: "TAX", VAT: "VAT", BUY: "BUY", RMB: "RMB", RATE: "RATE", AP: "AP", UNIT: "UNIT", QTY: "QTY",
  "END USER": "END", END: "END", BUYER: "BUYER", "QUAN LY": "MGMT", MGMT: "MGMT", PAYBACK: "PAY", PAY: "PAY", SHIP: "SHIP" };
const CF_NAMES = Object.keys(CF).sort((a, b) => b.length - a.length);
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\']/g, "\\$&");
export const isFormula = (v: unknown) => typeof v === "string" && v.trim().startsWith("=");
function arith(s: string): number | null {
  let i = 0;
  const num = (): number => { const m = /^\d*\.?\d+(e[+-]?\d+)?|^\d+\./i.exec(s.slice(i)); if (!m) throw 0; i += m[0].length; return parseFloat(m[0]); };
  const fac = (): number => { if (s[i] === "+") { i++; return fac(); } if (s[i] === "-") { i++; return -fac(); }
    if (s[i] === "(") { i++; const v = add(); if (s[i++] !== ")") throw 0; return v; } return num(); };
  const mul = (): number => { let v = fac(); while (s[i] === "*" || s[i] === "/") { const o = s[i++]; if (s[i] === "*" || s[i] === "/") throw 0; const r = fac(); v = o === "*" ? v * r : (r === 0 ? NaN : v / r); } return v; };
  const add = (): number => { let v = mul(); while (s[i] === "+" || s[i] === "-") { const o = s[i++]; const r = mul(); v = o === "+" ? v + r : v - r; } return v; };
  try { const v = add(); if (i !== s.length) return null; return Number.isNaN(v) ? 0 : v; } catch { return null; }
}
export function evalFormula(text: string, vars: Record<string, number>): number | null {
  if (!isFormula(text) || text.length > 220) return null;
  let s = " " + text.trim().slice(1).replace(/đ/g, "d").replace(/Đ/g, "D").normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase() + " ";
  s = s.replace(/(?<![\d.])(\d{1,3}(?:\.\d{3}){2,}|\d{2,3}\.\d{3})(?![\d.])/g, (m) => m.replace(/\./g, ""));
  for (const n of CF_NAMES) {
    const re = new RegExp(`(?<![A-Z0-9_])${esc(n)}(?![A-Z0-9_])`, "g");
    if (re.test(s)) { const k = CF[n]; if (!(k in vars)) return null; s = s.replace(re, `(${vars[k]})`); }
  }
  s = s.replace(/,/g, ".").replace(/%/g, "/100").replace(/×/g, "*").replace(/X/g, "*").replace(/:/g, "/");
  if (/[A-Z]/.test(s.replace(/e[+-]?\d/gi, ""))) return null;
  s = s.replace(/[^0-9.+\-*/() e]/g, "").replace(/ /g, "");
  return s ? arith(s) : null;
}
const FX: [keyof Line, string][] = [["qty", "QTY"], ["rmb", "RMB"], ["rate", "RATE"], ["buyVnd", "BUY"], ["ap", "AP"], ["price", "UNIT"]];
/** Thay ô công thức bằng số theo thứ tự phụ thuộc (lặp tối đa 6 vòng; vòng lặp/không tính được -> 0). */
export function resolveLine(l: Line, p: Params): Line { return resolveFx(l, p)[0]; }
function resolveFx(l: Line, p: Params): [Line, (keyof Line)[]] {
  if (!FX.some(([k]) => isFormula(l[k]))) return [l, []];
  const out = { ...l }, vars: Record<string, number> = { TAX: lp(l.tax, p.tax), VAT: lp(l.vatPct, p.vat), END: lp(l.end, p.end), BUYER: lp(l.buyer, p.buy), MGMT: lp(l.mgmt, p.mgmt), PAY: lp(l.pay, p.pay), SHIP: p.trans };
  const todo = new Set(FX.filter(([k]) => isFormula(l[k])).map(([k]) => k));
  for (const [k, v] of FX) if (!todo.has(k)) vars[v] = k === "rate" && p.rate > 0 && toFloat(l.rate) <= 0 ? p.rate : k === "qty" && !String(l.qty).trim() ? 1 : toFloat(l[k]);
  if (!todo.has("buyVnd") && vars.RMB > 0 && vars.RATE > 0) vars.BUY = vars.RMB * vars.RATE;
  for (let n = 0; n < 6 && todo.size; n++) for (const [k, v] of FX) if (todo.has(k)) { const r = evalFormula(l[k] ?? "", vars); if (r !== null) { vars[v] = r; out[k] = String(r); todo.delete(k); } }
  for (const k of todo) out[k] = "0";
  return [out, [...todo]];
}
/** Ô công thức không tính được (sai cú pháp / vòng) – Streamlit báo lỗi và khóa nút Lưu. */
export const badFormulas = (l: Line, p: Params) => resolveFx(l, p)[1];

/** Tính 1 công thức (vd "=BUY*1.1") trên giá trị hiện tại của dòng – dùng cho nút Apply AP / Apply Unit. */
export function evalOnLine(l: Line, p: Params, f: string): number | null {
  const r = resolveLine(l, p), vars: Record<string, number> = { TAX: lp(l.tax, p.tax), VAT: lp(l.vatPct, p.vat), END: lp(l.end, p.end), BUYER: lp(l.buyer, p.buy), MGMT: lp(l.mgmt, p.mgmt), PAY: lp(l.pay, p.pay), SHIP: p.trans };
  for (const [k, v] of FX) vars[v] = k === "rate" && p.rate > 0 && toFloat(r.rate) <= 0 ? p.rate : k === "qty" && !String(r.qty).trim() ? 1 : toFloat(r[k]);
  if (!(toFloat(r.buyVnd) > 0) && vars.RMB > 0 && vars.RATE > 0) vars.BUY = vars.RMB * vars.RATE;
  return evalFormula(f.trim().startsWith("=") ? f.trim() : "=" + f.trim(), vars);
}

/** Thông tin pháp nhân in trên báo giá (lấy từ form QUOTE-<PN> trong tests-shared/fixtures/forms). */
export const ENTITY_INFO: Record<string, { name: string; addr: string; contact: string }> = {
  APL: { name: "APOLLO HITECH VIETNAM CO., LTD", addr: "No. 2, Residential Group No. 6, Le Quang Dao St., Phu Do Ward, Nam Tu Liem Dist., Hanoi, Vietnam", contact: "Tel: (+84) 584 741 548 · Email: sale@apollo-techno.vn" },
  CSG: { name: "CREATIVE SOLUTION GLOBAL CO.,LTD", addr: "No.19, 13 Cluster, Hoang Mai Street, Tuong Mai Ward, Hanoi City, Vietnam", contact: "Phone: (084) 971 783 791 · E-mail: csi.gm001@gmail.com" },
  OLP: { name: "CÔNG TY TNHH PHÁT TRIỂN KỸ THUẬT OLYMPUS", addr: "Số 6 Đường Phú Mỹ, Phường Từ Liêm, Thành phố Hà Nội, Việt Nam", contact: "Hotline: 0365400090 · Email: olympus.otc@gmail.com" },
};
