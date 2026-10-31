import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { canPage } from "./roles";
import { fmtDate, parseDate } from "./today";
import { normKey, toFloat } from "./num";
import { calcLine, Line, Params } from "./quoteCalc";
import type { User } from "./auth";

// Lưu báo giá = cùng bảng / cột / luật số -R như nút "LƯU LỊCH SỬ" của Streamlit (plan_quote_save, quote_content_sig).
const sb = writeDb;
const s = (v: any) => (v == null ? "" : String(v).trim());
const base = (q: any) => s(q).replace(/-R\d+$/i, ""), rev = (q: any) => +(s(q).match(/-R(\d+)$/i)?.[1] ?? 0);
const r8 = (v: any) => Math.round(toFloat(v) * 1e8) / 1e8;

function sig(recs: Row[]) {
  const cost = (r: Row) => { let p: any = {}; try { p = JSON.parse(s(r.config_data) || "{}").params ?? {}; } catch {}
    return [["end_user_pct", "end"], ["buyer_pct", "buy"], ["import_tax_pct", "tax"], ["vat_in_pct", "vat"], ["management_fee_pct", "mgmt"], ["payback_pct", "pay"]]
      .map(([f, k]) => (s(r[f]) === "" ? toFloat(p[k]) : toFloat(r[f]))).concat(s(r.transportation) === "" ? toFloat(p.trans) : toFloat(r.transportation)).join(","); };
  return recs.map((r) => [normKey(r.item_code), normKey(r.item_name), normKey(r.specs), r8(r.qty), r8(r.unit_price), r8(r.ap_price_vnd), r8(r.buying_price_vnd), cost(r)].join("|")).sort().join("\n");
}
export function planSave(quoteNo: string, customer: string, recs: Row[], logs: Row[]): [string | null, string] {
  const q = quoteNo.trim(), b = base(q);
  const mine = logs.filter((h) => s(h.customer) === customer && base(h.quote_no) === b && !s(h.history_id).startsWith("IMP-"));
  if (!mine.length) return [q, "new"];
  const latest = [...new Set(mine.map((h) => s(h.quote_no)))].sort((x, y) => rev(x) - rev(y)).pop()!;
  if (sig(mine.filter((h) => s(h.quote_no) === latest)) === sig(recs)) return [null, latest];
  return [`${b}-R${rev(latest) + 1}`, latest];
}

export type QuoteIn = { customer: string; quoteNo: string; entity: string; warranty: string; params: Params; lines: Line[]; service: boolean };
export const fullData = (lines: Line[], p: Params) => lines.map((l, i) => { const c = calcLine(l, p); return { No: i + 1, "Item code": l.code, "Item code 2": l.code2 ?? "", "Item name": l.name, Specs: l.specs, "ĐVT": l.unit, Supplier: l.supplier,
    Leadtime: l.leadtime, "Loại hàng": l.category, "Q'ty": c.qty, "Buying price(RMB)": c.rmb, "Exchange rate": c.rate, "Buying price(VND)": c.buy, "AP price(VND)": c.ap,
    "Unit price(VND)": c.unit, "Thuế NK %": c.rates.tax, "VAT %": c.rates.vat, "End user %": l.end, "Buyer %": l.buyer, "Quản lý %": l.mgmt, "Payback %": l.pay,
    "Total buying price(rmb)": c.rmb * c.qty, "Total buying price(VND)": c.btotal, "AP total price(VND)": c.aptotal, "Total price(VND)": c.total, GAP: c.gap,
    "End user(%)": c.endV, "Buyer(%)": c.buyerV, "Import tax(%)": c.taxV, VAT: c.vatV, "Management fee(%)": c.mgmtV, Transportation: c.ship, "Payback(%)": c.payV,
    "Profit(VND)": c.profit, "Profit(%)": `${c.pct.toFixed(2)}%`, "Cảnh báo": c.warn.join(" | "), __formulas: {} }; });

export async function saveQuote(u: User, q: QuoteIn): Promise<{ no: string; status: "new" | "rev" | "same"; n: number }> {
  if (!canPage(u.role, "Báo giá")) throw new Error("Không có quyền báo giá.");
  const customer = s(q.customer), quoteNo = s(q.quoteNo);
  if (!customer) throw new Error("Chọn khách!");
  if (!quoteNo) throw new Error("Nhập Số Báo Giá trước khi lưu!");
  const lines = q.lines.filter((l) => s(l.code) || s(l.name) || s(l.specs));
  if (!lines.length) throw new Error("Chưa có dòng hàng nào.");
  const calc = lines.map((l) => calcLine(l, q.params));
  if (calc.some((c) => c.qty <= 0)) throw new Error("Có dòng số lượng ≤ 0.");
  const logs = await fetchAll("crm_quotations_log");
  const taken = [...new Set(logs.filter((h) => s(h.quote_no) === quoteNo && s(h.customer) !== customer && !s(h.history_id).startsWith("IMP-")).map((h) => s(h.customer)))];
  if (taken.length) throw new Error(`Số báo giá ${quoteNo} đã dùng cho khách ${taken.join(", ")} – đổi số khác.`);
  // full_data giữ tên cột như bảng Streamlit để mở lại được ở app cũ
  const full = fullData(lines, q.params);
  const config = JSON.stringify({ params: q.params, quote_type: q.service ? "service" : "new", vat_mode: "buy", entity: q.entity, warranty: q.warranty,
    code_labels: [], nondeduct: ["GAP", "End user", "Buyer"], input_source: "web", full_data: full });
  const hid = `${customer}_${Math.floor(Date.now() / 1000)}_${Math.random().toString(16).slice(2, 8)}`;
  const today = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
  const recs = lines.map((l, i) => { const c = calc[i]; return {
    history_id: hid, date: today, quote_no: quoteNo, customer, item_code: l.code, item_name: l.name, specs: l.specs, qty: c.qty, unit_price: c.unit,
    total_price_vnd: c.total, profit_vnd: c.profit, buying_price_rmb: c.rmb, total_buying_price_rmb: c.rmb * c.qty, exchange_rate: c.rate, buying_price_vnd: c.buy,
    total_buying_price_vnd: c.btotal, ap_price_vnd: c.ap, ap_total_price_vnd: c.aptotal, gap: c.gap, end_user_pct: c.rates.end, buyer_pct: c.rates.buy,
    import_tax_pct: c.rates.tax, vat_pct: c.rates.vat, vat_money: c.vatV, transportation: c.ship, management_fee_pct: c.rates.mgmt, payback_pct: c.rates.pay,
    profit_pct_display: `${c.pct.toFixed(2)}%`, total_cogs_vnd: c.total - c.profit, supplier_name: l.supplier, leadtime: l.leadtime, sku: "", cust_item_code: "",
    vat_in_pct: c.rates.vat, category: l.category, created_by: u.username, config_data: config }; });
  const [no, prev] = planSave(quoteNo, customer, recs, logs);
  if (!no) return { no: prev, status: "same", n: 0 };
  recs.forEach((r) => (r.quote_no = no));
  if (!MOCK) {
    const { error } = await sb().from("crm_quotations_log").insert(recs);
    if (error) throw new Error(error.message);
    const ts = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
    await sb().from("crm_audit").insert({ ts, username: u.username, role: u.role, action: `Lưu báo giá ${no} (web)`, tbl: "crm_quotations_log", detail: `${customer} · ${recs.length} dòng` });
  }
  return { no, status: prev === "new" ? "new" : "rev", n: recs.length };
}

/** Số tự động BGyymmdd-NN chưa dùng (suggest_quote_no khi không chọn pháp nhân). */
export async function suggestNo() {
  const p = "BG" + new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).slice(2).replace(/-/g, "") + "-";
  const used = (await Promise.all(["crm_quotations_log", "crm_quote_drafts"].map((t) => fetchAll(t).catch(() => [])))).flat().map((r) => s(r.quote_no));
  const n = used.filter((q) => q.startsWith(p) && /^\d+$/.test(q.slice(p.length))).map((q) => +q.slice(p.length));
  return `${p}${String((n.length ? Math.max(...n) : 0) + 1).padStart(2, "0")}`;
}

/** Mở lại 1 báo giá đã lưu (bản đúng số đó) -> dữ liệu cho form. Ưu tiên config_data.full_data (giữ % từng dòng), thiếu thì dựng từ cột log. */
export async function loadQuote(no: string, customer: string) {
  const rows = (await fetchAll("crm_quotations_log")).filter((h) => s(h.quote_no) === s(no) && (!customer || s(h.customer) === s(customer)));
  if (!rows.length) return null;
  const hid = rows.map((r) => s(r.history_id)).sort().pop()!, mine = rows.filter((r) => s(r.history_id) === hid);
  let cfg: any = {}; try { cfg = JSON.parse(s(mine[0].config_data) || "{}"); } catch {}
  const st = (v: any) => (v == null || v === 0 || v === "0" ? "" : String(v));
  const full: Row[] = Array.isArray(cfg.full_data) && cfg.full_data.length ? cfg.full_data : [];
  const lines: Line[] = full.length ? full.map((r) => ({ code: s(r["Item code"]), code2: s(r["Item code 2"]), name: s(r["Item name"]), specs: s(r.Specs), unit: s(r["ĐVT"]), supplier: s(r.Supplier), leadtime: s(r.Leadtime),
      category: s(r["Loại hàng"]), qty: String(r["Q'ty"] ?? 1), rmb: st(r["Buying price(RMB)"]), rate: st(r["Exchange rate"]), buyVnd: toFloat(r["Buying price(RMB)"]) ? "" : st(r["Buying price(VND)"]),
      ap: st(r["AP price(VND)"]), price: st(r["Unit price(VND)"]), tax: s(r["Thuế NK %"]), vatPct: s(r["VAT %"]), end: s(r["End user %"]), buyer: s(r["Buyer %"]), mgmt: s(r["Quản lý %"]), pay: s(r["Payback %"]) }))
    : mine.map((r) => ({ code: s(r.item_code), name: s(r.item_name), specs: s(r.specs), unit: "", supplier: s(r.supplier_name), leadtime: s(r.leadtime), category: s(r.category),
      qty: String(r.qty ?? 1), rmb: st(r.buying_price_rmb), rate: st(r.exchange_rate), buyVnd: toFloat(r.buying_price_rmb) ? "" : st(r.buying_price_vnd), ap: st(r.ap_price_vnd),
      price: st(r.unit_price), tax: s(r.import_tax_pct), vatPct: s(r.vat_pct), end: s(r.end_user_pct), buyer: s(r.buyer_pct), mgmt: s(r.management_fee_pct), pay: s(r.payback_pct) }));
  const p = cfg.params ?? {};
  const params = Object.fromEntries(Object.keys({ end: 0, buy: 0, tax: 0, vat: 0, pay: 0, mgmt: 0, trans: 0, rate: 0, cit: 20, round_step: 0 }).map((k) => [k, toFloat(p[k], k === "cit" ? 20 : 0)])) as Params;
  return { customer: s(mine[0].customer), date: fmtDate(mine[0].date), iso: (() => { const d = parseDate(mine[0].date); return d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` : ""; })(), quoteNo: s(no), entity: s(cfg.entity), warranty: s(cfg.warranty), params, lines, service: cfg.quote_type === "service" };
}

export const LOST_REASONS = ["Giá cao", "Giao hàng chậm", "Khách hủy / đổi nhu cầu", "Đối thủ khác", "Hàng không đạt / không đúng", "Khác"];
const itemKey = (code: any, name: any, specs: any) => normKey(code) || normKey(name) + "|" + normKey(specs);

/** Kết quả từng item của 1 báo giá (crm_quote_outcomes, khóa = khách + số BG gốc + item_key). */
export async function outcomesFor(no: string, customer: string) {
  const rows = await fetchAll("crm_quote_outcomes").catch(() => [] as Row[]);
  return Object.fromEntries(rows.filter((o) => s(o.customer).toLowerCase() === customer.toLowerCase() && base(o.quote_no) === base(no)).map((o) => [s(o.item_key), o]));
}
export { itemKey };

/** Ghi TRÚNG (record_quote_wins: cộng dồn số PO + SL khi khách ra PO nhiều đợt) hoặc TRƯỢT (lý do) cho các item đã chọn. */
export async function recordOutcome(u: User, no: string, customer: string, items: { code: string; name: string; specs: string; qty: number }[], won: boolean, poNo: string, reason: string, note: string) {
  if (!canPage(u.role, "Báo giá")) throw new Error("Không có quyền.");
  if (!items.length) throw new Error("Chọn item.");
  if (won && !poNo.trim()) throw new Error("Nhập số PO khách.");
  if (!won && !LOST_REASONS.includes(reason)) throw new Error("Chọn lý do trượt.");
  const have = await outcomesFor(no, customer), now = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).slice(0, 16);
  for (const it of items) {
    const key = itemKey(it.code, it.name, it.specs), old = have[key];
    const rec: Row = { quote_no: base(no), quote_rev: no, customer, item_key: key, item_code: it.code, item_name: it.name, status: won ? "won" : "lost",
      reason: won ? "" : reason, updated_by: u.username, updated_at: now };
    if (won) {
      const po = poNo.trim(), pos = s(old?.po_no).split(/\s*,\s*/).filter(Boolean), wasWon = s(old?.status) === "won", same = pos.includes(po);
      rec.po_no = old ? (wasWon ? (same ? pos : [...pos, po]).join(", ") : po) : po;
      rec.qty = old && wasWon && !same ? toFloat(old.qty) + it.qty : it.qty;
    } else Object.assign(rec, { note: note.trim(), po_no: "", qty: 0 });
    if (MOCK) continue;
    const q = old ? sb().from("crm_quote_outcomes").update(rec).eq("id", old.id) : sb().from("crm_quote_outcomes").insert(rec);
    const { error } = await q; if (error) throw new Error(error.message);
  }
  if (!MOCK) await sb().from("crm_audit").insert({ ts: now + ":00", username: u.username, role: u.role, action: `Ghi ${won ? "TRÚNG" : "TRƯỢT"} ${items.length} item BG ${no} (web)`, tbl: "crm_quote_outcomes", detail: won ? `PO ${poNo}` : reason });
  return items.length;
}
