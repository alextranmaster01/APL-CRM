// Phần THUẦN (không đọc/ghi DB) của Lưu báo giá – port đúng nút "LƯU LỊCH SỬ" Streamlit: dòng ghi crm_quotations_log,
// config_data.full_data, quote_content_sig + plan_quote_save (số -R). Tách riêng để test so khớp với Python (tests/parity).
import { normKey, toFloat } from "./num";
import { calcLine, isFormula, pctStr, type Line, type Params } from "./quoteCalc";

type Row = Record<string, any>;
const s = (v: any) => (v == null ? "" : String(v).trim());
export const qBase = (q: any) => s(q).replace(/-R\d+$/i, ""), qRev = (q: any) => +(s(q).match(/-R(\d+)$/i)?.[1] ?? 0);
const r8 = (v: any) => Math.round(toFloat(v) * 1e8) / 1e8;
export const NONDEDUCT_DEFAULT = ["GAP", "End user", "Buyer"];
const PKEYS = ["end", "buy", "tax", "vat", "pay", "mgmt", "trans", "rate", "cit", "round_step"] as const;
/** Ô công thức của dòng web -> tên cột Streamlit (__formulas). */
export const FORMULA_COLS: [keyof Line, string][] = [["qty", "Q'ty"], ["rmb", "Buying price(RMB)"], ["rate", "Exchange rate"], ["buyVnd", "Buying price(VND)"], ["ap", "AP price(VND)"], ["price", "Unit price(VND)"]];
export const lineFormulas = (l: Line) => Object.fromEntries(FORMULA_COLS.filter(([k]) => isFormula(l[k])).map(([k, c]) => [c, s(l[k])]));

/** quote_row_active: dòng có chữ (mã/tên/specs/NCC) hoặc có số / công thức giá (trừ SL). */
export const rowActive = (l: Line) => !!(s(l.code) || s(l.name) || s(l.specs) || s(l.supplier)) || FORMULA_COLS.some(([k]) => k !== "qty" && (isFormula(l[k]) || toFloat(l[k]) !== 0));

/** quote_content_sig: hàng, SL, giá bán, AP, giá vốn + chữ ký cấu hình (params, nondeduct, công thức) + % từng dòng. */
export function quoteSig(recs: Row[]) {
  const cache = new Map<string, [Row, string]>();
  const costs = (r: Row) => {
    const raw = s(r.config_data);
    if (!cache.has(raw)) {
      let cfg: any = {}; try { cfg = JSON.parse(raw || "{}") ?? {}; } catch {}
      const p = cfg.params ?? {};
      const forms = (Array.isArray(cfg.full_data) ? cfg.full_data : []).map((x: Row) => [normKey(x["Item code"]), x.__formulas ?? {}]);
      cache.set(raw, [p, JSON.stringify({ params: Object.fromEntries(PKEYS.map((k) => [k, toFloat(p[k], k === "cit" ? 20 : 0)])),
        cit_on_sales: !!p.cit_on_sales, nondeduct: [...(cfg.nondeduct ?? NONDEDUCT_DEFAULT)].sort(), entity: cfg.entity, warranty: cfg.warranty, quote_type: cfg.quote_type, full_data: cfg.full_data, formulas: forms })]);
    }
    const [p, sg] = cache.get(raw)!;
    const rates = [["end_user_pct", "end"], ["buyer_pct", "buy"], ["import_tax_pct", "tax"], ["vat_in_pct", "vat"], ["management_fee_pct", "mgmt"], ["payback_pct", "pay"]]
      .map(([f, k]) => toFloat(r[f], toFloat(p[k])));
    return [sg, ...rates, toFloat(r.transportation, toFloat(p.trans))].join(",");
  };
  return recs.map((r) => [normKey(r.item_code), normKey(r.item_name), normKey(r.specs), r8(r.qty), r8(r.unit_price), r8(r.ap_price_vnd), r8(r.buying_price_vnd), s(r.supplier_name), s(r.leadtime), s(r.category), costs(r)].join("|")).sort().join("\n");
}

/** plan_quote_save -> [số sẽ lưu | null nếu giống hệt bản mới nhất, "new" | số bản trước]. */
export function planSave(quoteNo: string, customer: string, recs: Row[], logs: Row[]): [string | null, string] {
  const q = s(quoteNo), b = qBase(q);
  const mine = logs.filter((h) => s(h.customer) === s(customer) && qBase(h.quote_no) === b && !s(h.history_id).startsWith("IMP-"));
  if (!mine.length) return [q, "new"];
  const latest = [...new Set(mine.map((h) => s(h.quote_no)))].sort((x, y) => qRev(x) - qRev(y)).pop()!;
  if (quoteSig(mine.filter((h) => s(h.quote_no) === latest)) === quoteSig(recs)) return [null, latest];
  return [`${b}-R${qRev(latest) + 1}`, latest];
}

/** full_data: tên cột như bảng Streamlit (mở lại được ở app cũ, giữ công thức ô trong __formulas). */
export const fullData = (lines: Line[], p: Params, custCode = "") => lines.map((l, i) => { const c = calcLine(l, p); return { No: i + 1, "Mã khách hàng": custCode, SKU: "",
    "Item code": l.code, "Item code 2": l.code2 ?? "", "Item name": l.name, Specs: l.specs, "ĐVT": l.unit, Supplier: l.supplier,
    Leadtime: l.leadtime, "Loại hàng": l.category, "Q'ty": c.qty, "Buying price(RMB)": c.rmb, "Exchange rate": c.rate, "Buying price(VND)": c.buy, "AP price(VND)": c.ap,
    "Unit price(VND)": c.unit, "Thuế NK %": c.rates.tax, "VAT %": c.rates.vat, "End user %": l.end, "Buyer %": l.buyer, "Quản lý %": l.mgmt, "Payback %": l.pay,
    "Total buying price(rmb)": c.rmb * c.qty, "Total buying price(VND)": c.btotal, "AP total price(VND)": c.aptotal, "Total price(VND)": c.total, GAP: c.gap,
    "End user(%)": c.endV, "Buyer(%)": c.buyerV, "Import tax(%)": c.taxV, VAT: c.vatV, "Management fee(%)": c.mgmtV, Transportation: c.ship, "Payback(%)": c.payV,
    ...(p.cit_on_sales ? { "TNDN(VND)": c.citV } : {}), "Profit(VND)": c.profit, "Profit(%)": pctStr(c.pct), "Cảnh báo": [l.note, ...c.warn].filter(Boolean).join(" | "), __formulas: lineFormulas(l), __explicit_unit_formula: isFormula(l.price) }; });

export type RecIn = { customer: string; quoteNo: string; entity: string; warranty: string; params: Params; lines: Line[]; service: boolean; custCode?: string };
/** Các dòng ghi vào crm_quotations_log – cùng cột / cách tính như Streamlit. */
export function quoteRecords(q: RecIn, user: string, hid: string, today: string) {
  const lines = q.lines.filter(rowActive);
  const params = { ...q.params, cit_on_sales: !!q.service && !!q.params.cit_on_sales };
  const config = JSON.stringify({ params, quote_type: q.service ? "service" : "new", vat_mode: "buy", entity: q.entity, warranty: q.warranty,
    code_labels: [], nondeduct: NONDEDUCT_DEFAULT, input_source: "web", full_data: fullData(lines, params, q.custCode ?? "") });
  return lines.map((l) => { const c = calcLine(l, params); return {
    history_id: hid, date: today, quote_no: q.quoteNo, customer: s(q.customer), item_code: l.code ?? "", item_name: l.name ?? "", specs: l.specs ?? "", qty: c.qty, unit_price: c.unit,
    total_price_vnd: c.total, profit_vnd: c.profit, buying_price_rmb: c.rmb, total_buying_price_rmb: c.rmb * c.qty, exchange_rate: c.rate, buying_price_vnd: c.buy,
    total_buying_price_vnd: c.btotal, ap_price_vnd: c.ap, ap_total_price_vnd: c.aptotal, gap: c.gap, end_user_pct: c.rates.end, buyer_pct: c.rates.buy,
    import_tax_pct: c.rates.tax, vat_pct: c.rates.vat, vat_money: c.vatV, transportation: c.ship, management_fee_pct: c.rates.mgmt, payback_pct: c.rates.pay,
    profit_pct_display: pctStr(c.pct), total_cogs_vnd: c.total - c.profit, supplier_name: l.supplier ?? "", leadtime: l.leadtime ?? "", sku: "", cust_item_code: s(l.code2),
    vat_in_pct: c.rates.vat, category: s(l.category), created_by: user, config_data: config, _bad: c.bad }; });
}
