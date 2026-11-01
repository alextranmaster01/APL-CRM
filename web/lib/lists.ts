import "server-only";
import { archivedQuoteKeys, isQuoteArchived } from "./quoteArchive";
import { fetchAll, Row } from "./db";
import { badge, daysLeft, fmtDate, parseDate } from "./today";
import { can, customerMatch } from "./roles";
import { normKey } from "./num";
import { quoteResult, resultCat } from "./quoteResult";
import { nccKids, nccState, poState } from "./poState";

const s = (v: any) => (v == null ? "" : String(v).trim());
/** Nhãn ô chọn trạng thái: NCC theo Tracking; KH chỉ chốt Đã giao, còn lại tự tính theo PO NCC con (lib/poState). */
export const trackVi = (st: string, ot: string) => (ot === "NCC" ? nccState(st) : st === "Delivered" ? "Đã giao" : "Chưa giao (tự theo PO NCC)");

/** Tracking (track_status_vi + deadline_badge), lọc từ khóa / loại / trạng thái; Sales chỉ khách mình (PO KH). */
export async function tracking(f: { q?: string; t?: string; st?: string; open?: boolean }, mine: string[]) {
  const q = s(f.q).toLowerCase();
  const [trk, supp] = await Promise.all([fetchAll("crm_tracking"), fetchAll("db_supplier_orders").catch(() => [] as Row[])]), kids = nccKids(trk, supp);
  const rows = trk.map((r) => {
    const ot = s(r.order_type) || "KH", st = poState({ ...r, order_type: ot }, kids);
    const done = (ot === "NCC" && ["Arrived", "Delivered"].includes(s(r.status))) || (ot !== "NCC" && s(r.status) === "Delivered");
    return { po: s(r.po_no), ot, who: s(r.partner), st, eta: fmtDate(r.eta), n: done ? null : daysLeft(r.eta), due: done ? "" : badge(r.eta), upd: s(r.last_update), done };
  }).filter((r) => (!f.t || r.ot === f.t) && (!f.st || r.st === f.st) && (!f.open || !r.done)
    && (!mine.length || r.ot === "NCC" || mine.some((c) => customerMatch(c, r.who)))
    && (!q || `${r.po} ${r.who} ${r.st}`.toLowerCase().includes(q)));
  rows.sort((a, b) => (a.n ?? 1e9) - (b.n ?? 1e9));
  const statuses = [...new Set(rows.map((r) => r.st))].sort();
  return { rows, statuses };
}

/** Lịch sử báo giá = bảng tổng tab Lịch sử báo giá Streamlit: bỏ giá cũ nhập (IMP-), lọc Khách/Năm/Tháng, tìm trong báo giá
 *  (quote_history_search: không dấu, nhiều từ cùng lúc, cả nội dung chi tiết config_data + HEV/IMV code Kho), gộp (ngày, khách, số BG). */
export const QH_ALL = "all";
const qfold = (v: any) => s(v).toLowerCase().replace(/đ/g, "d").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const qvals = (v: any, out: string[]) => {
  if (typeof v === "string" && /^[\[{]/.test(v.trim())) { try { v = JSON.parse(v); } catch {} }
  if (v && typeof v === "object") Object.values(v).forEach((x) => qvals(x, out)); else out.push(qfold(v));
};
export async function quotes(f: { q?: string; old?: string; m?: string; r?: string; c?: string; y?: string }, role: string, mine: string[]) {
  const [all, outs, archived] = await Promise.all([fetchAll("crm_quotations_log"), fetchAll("crm_quote_outcomes").catch(() => [] as Row[]), archivedQuoteKeys()]);
  const logs = all.filter((h) => !s(h.history_id).startsWith("IMP-") && !isQuoteArchived(archived, h.customer, h.quote_no) && (!mine.length || mine.some((c) => customerMatch(c, h.customer))));
  const base = (q: any) => s(q).replace(/-R\d+$/i, ""), key = (c: any, q: any) => s(c).toLowerCase() + "|" + base(q);
  const res = new Map<string, string>();   // khách|BG gốc|item_key -> won/lost
  for (const o of outs) res.set(key(o.customer, o.quote_no) + "|" + s(o.item_key), s(o.status));
  const ik = (h: Row) => normKey(h.item_code) || normKey(h.item_name) + "|" + normKey(h.specs);   // = quote_item_key
  const price = can("see_price", role), profit = price && can("see_cost", role);
  const now = new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh", year: "numeric" });
  const yr = (h: Row) => { const d = parseDate(h.date); return d ? String(d.getFullYear()) : s(h.date).slice(0, 4); };
  const customers = [...new Set(logs.map((h) => s(h.customer)).filter(Boolean))].sort((a, b) => a.toLowerCase().localeCompare(b.toLowerCase()));
  const years = [...new Set(logs.map(yr).filter((y) => /^\d{4}$/.test(y)))].sort().reverse();
  const year = f.old ? QH_ALL : s(f.y) || now;   // mặc định năm nay; "(Tất cả năm)" = xem cả năm trước
  const terms = qfold(f.q).split(/\s+/).filter(Boolean);
  let kho = new Map<string, string>();
  if (terms.length) for (const r of await fetchAll("crm_purchases").catch(() => [] as Row[])) {
    const k = s(r.item_code).toLowerCase(); if (k) kho.set(k, (kho.get(k) ?? "") + " " + qfold(["hev_code", "imv_code", "item_name", "specs"].map((c) => s(r[c])).join(" ")));
  }
  // Keep historical rows in DB, but present exactly the newest revision to users.
  const newest = new Map<string, number>();
  for (const h of logs) { const k = key(h.customer, h.quote_no), rev = +(s(h.quote_no).match(/-R(\d+)$/i)?.[1] ?? 0);
    newest.set(k, Math.max(newest.get(k) ?? -1, rev)); }
  const g = new Map<string, { date: Date | null; d: string; customer: string; no: string; n: number; total: number; profit: number; by: string; txt: string[]; keys: string[] }>();
  for (const h of logs) {
    if ((+(s(h.quote_no).match(/-R(\d+)$/i)?.[1] ?? 0)) !== newest.get(key(h.customer, h.quote_no))) continue;
    if (f.c && s(h.customer) !== f.c) continue;
    if (year !== QH_ALL && yr(h) !== year) continue;
    if (f.m && (parseDate(h.date)?.getMonth() ?? -1) + 1 !== Number(f.m)) continue;
    const k = `${s(h.date)}|${s(h.customer)}|${s(h.quote_no)}`;
    const e = g.get(k) ?? { date: parseDate(h.date), d: fmtDate(h.date), customer: s(h.customer), no: s(h.quote_no), n: 0, total: 0, profit: 0, by: s(h.created_by), txt: [], keys: [] };
    if (terms.length) { qvals(h, e.txt); e.txt.push(kho.get(s(h.item_code).toLowerCase()) ?? ""); }
    e.keys.push(ik(h)); e.n++; e.total += Number(h.total_price_vnd) || 0; e.profit += Number(h.profit_vnd) || 0; g.set(k, e);
  }
  const rows = [...g.values()].filter((e) => { if (!terms.length) return true; const t = e.txt.join("\n"); return terms.every((w) => t.includes(w)); })
    .map(({ txt, keys, ...e }) => { const label = quoteResult(keys, (k) => res.get(key(e.customer, e.no) + "|" + k) ?? "");
      return { ...e, label, result: resultCat(label) }; })
    .filter((r) => !f.r || r.result === f.r)
    .sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
  return { rows, price, profit, customers, years: years.includes(now) ? years : [now, ...years], year };
}

/** Kho hàng: tra mã / tên / specs / HEV / NCC; ẩn giá mua (see_cost) và giá bán (see_price) theo quyền. */
export async function kho(f: { q?: string }, role: string) {
  const words = s(f.q).toLowerCase().split(/\s+/).filter(Boolean);
  const all = await fetchAll("crm_purchases");
  const rows = all.filter((r) => { const t = ["item_code", "item_name", "specs", "hev_code", "imv_code", "supplier_name", "customer", "sku", "po_no"].map((c) => s(r[c])).join(" ").toLowerCase(); return words.every((w) => t.includes(w)); })
    .map((r) => ({ id: Number(r.id) || 0, raw: r, code: s(r.item_code) || s(r.sku), name: s(r.item_name), specs: s(r.specs), hev: s(r.hev_code), sup: s(r.supplier_name), cust: s(r.customer), po: s(r.po_no),
      date: parseDate(r.po_date), d: fmtDate(r.po_date), qty: Number(r.qty) || 0, rmb: Number(r.buying_price_rmb) || 0, vnd: Number(r.buying_price_vnd) || 0, sell: Number(r.po_unit_price_vnd) || 0,
      img: /^https?:\/\//.test(s(r.image_path)) ? s(r.image_path) : "" }))
    .sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
  return { rows, total: all.length, cost: can("see_cost", role), price: can("see_price", role) };
}

export const KHO_COLS: [string, string][] = [["po_date", "PO date"], ["customer", "Customer"], ["po_no", "PO No"], ["supplier_name", "Supplier"], ["item_name", "Name"], ["specs", "Specs"], ["hev_code", "HEV CODE"], ["qty", "Q'ty"], ["imv_code", "IMV CODE"],
  ["po_unit_price_vnd", "PO Unit Price (VND)"], ["po_total_price_vnd", "PO Total Price (VND)"], ["buying_price_rmb", "Buying Unit Price (RMB)"], ["exchange_rate", "Exchange"], ["nuoc", "New/Used"], ["sku", "SKU(Misa)"], ["item_code", "Code (nội bộ)"], ["image_path", "Image"],
  ["total_buying_price_rmb", "Total Buying (RMB)"], ["buying_price_vnd", "Buying Unit Price (VND)"], ["total_buying_price_vnd", "Total Buying (VND)"], ["leadtime", "Leadtime"], ["note", "Ghi chú"]];
export const KHO_FIT = ["po_date", "customer", "po_no", "supplier_name", "item_name", "specs", "qty", "po_unit_price_vnd", "buying_price_rmb", "image_path"];
export const KHO_PRICE = ["po_unit_price_vnd", "po_total_price_vnd"], KHO_COST = ["buying_price_rmb", "exchange_rate", "total_buying_price_rmb", "buying_price_vnd", "total_buying_price_vnd"];
const fold = (v: any) => s(v).normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();
const num = (v: any) => Number(String(v ?? "").replace(/,/g, "")) || 0;
const nk = (v: any) => fold(v).replace(/[^a-z0-9]/g, "");
const isUrl = (v: any) => /^https?:\/\//i.test(s(v));
/** Tính lại thành tiền như Streamlit: mua VND = RMB × tỷ giá nếu trống; tổng = giá × SL. */
const calc = (r: Row): Row => { const q = num(r.qty), rmb = num(r.buying_price_rmb), rate = num(r.exchange_rate), vnd = num(r.buying_price_vnd) || (rmb && rate ? Math.round(rmb * rate) : 0), sell = num(r.po_unit_price_vnd);
  return { ...r, buying_price_vnd: vnd, total_buying_price_rmb: rmb * q || num(r.total_buying_price_rmb), total_buying_price_vnd: vnd * q || num(r.total_buying_price_vnd), po_total_price_vnd: sell * q || num(r.po_total_price_vnd) }; };
const kPrice = (r: Row) => { const p = num(r.po_unit_price_vnd); if (p > 0) return Math.round(p); const rmb = num(r.buying_price_rmb), rate = num(r.exchange_rate); return Math.round(rmb > 0 && rate > 0 ? rmb * rate : num(r.buying_price_vnd)); };
/** kho_compact: cùng item + khách -> giữ giá cao nhất / thấp thứ 2 / thấp nhất, cùng giá gộp SL. */
export function khoCompact(rows: Row[]) {
  const when = (r: Row) => parseDate(r.po_date)?.getTime() ?? parseDate(r.created_at)?.getTime() ?? 0;
  const g = new Map<string, [number, Row][]>(); rows.forEach((r, i) => { const k = [r.item_code, r.item_name, r.specs, r.customer].map(nk).join("|"); g.set(k, [...(g.get(k) ?? []), [i, r]]); });
  const out: [number, Row][] = [];
  for (const items of g.values()) {
    const bp = new Map<number, [number, Row][]>(); for (const x of items) { const p = kPrice(x[1]); bp.set(p, [...(bp.get(p) ?? []), x]); }
    const prices = [...bp.keys()].sort((a, b) => a - b), keep = prices.length <= 3 ? prices : [...new Set([prices[0], prices[1], prices[prices.length - 1]])].sort((a, b) => a - b);
    for (const p of keep) {
      const same = bp.get(p)!, rep: Row = { ...same.reduce((a, b) => (when(b[1]) > when(a[1]) ? b : a))[1] };
      if (same.length > 1) { rep.qty = same.reduce((t, [, r]) => t + num(r.qty), 0); if (num(rep.po_unit_price_vnd) > 0) rep.po_total_price_vnd = Math.round(num(rep.po_unit_price_vnd) * rep.qty); }
      if (!isUrl(rep.image_path)) rep.image_path = items.find(([, r]) => isUrl(r.image_path))?.[1].image_path ?? rep.image_path;
      rep._n = same.length; rep._hidden = prices.length - keep.length; out.push([Math.min(...same.map((x) => x[0])), rep]);
    }
  }
  return out.sort((a, b) => a[0] - b[0]).map((x) => x[1]);
}
export async function khoTable(f: { q?: string; all?: string }, role: string) {
  const words = fold(f.q).split(/\s+/).filter(Boolean);
  const all = await fetchAll("crm_purchases");
  const sorted = [...all].sort((a, b) => num(a.row_order) - num(b.row_order) || num(a.id) - num(b.id));
  const hit = sorted.filter((r) => { const t = fold(KHO_COLS.map(([c]) => r[c]).join(" ")); return words.every((w) => t.includes(w)); }).map(calc);
  const rows = f.all ? hit : khoCompact(hit);
  const pairs = [...new Set(all.filter((r) => s(r.customer) && s(r.po_no)).map((r) => `${s(r.customer)}\t${s(r.po_no)}`))].sort();
  // Index tìm PO theo tên/mã/specs của mọi item, kể cả item bị gộp ở chế độ xem gọn.
  // Chỉ đưa từ khóa mô tả; không đưa giá mua hay dữ liệu nhạy cảm vào client.
  const pairSearch: Record<string, string> = {};
  const pairSamples: Record<string, string> = {};
  for (const r of all) {
    const customer = s(r.customer), po = s(r.po_no);
    if (!customer || !po) continue;
    const key = `${customer}\t${po}`;
    const info = [s(r.item_code), s(r.item_name), s(r.specs)].filter(Boolean).join(" ");
    pairSearch[key] = `${pairSearch[key] || ""} ${info}`.trim();
    if (!pairSamples[key] && info) pairSamples[key] = info.slice(0, 110);
  }
  return { rows, hit: hit.length, total: all.length, pairs, pairSearch, pairSamples, cost: can("see_cost", role), price: can("see_price", role) };
}

/** Lịch sử PO = đơn hàng cũ anh Alex đã upload (crm_quotations_log, history_id IMP-…). Dữ liệu giữ nguyên chỗ cũ
 *  (vẫn dùng cho "giá đã báo" khi làm báo giá); chỉ hiển thị ở đây thay vì Lịch sử báo giá. Lọc Khách / Năm / Tháng / Tìm. */
export async function poHistory(f: { q?: string; c?: string; y?: string; m?: string }, role: string, mine: string[]) {
  const all = (await fetchAll("crm_quotations_log")).filter((h) => s(h.history_id).startsWith("IMP-") && (!mine.length || mine.some((c) => customerMatch(c, h.customer))));
  const yr = (h: Row) => { const d = parseDate(h.date); return d ? String(d.getFullYear()) : s(h.date).slice(0, 4); };
  const customers = [...new Set(all.map((h) => s(h.customer)).filter(Boolean))].sort((a, b) => a.toLowerCase().localeCompare(b.toLowerCase()));
  const years = [...new Set(all.map(yr).filter((y) => /^\d{4}$/.test(y)))].sort().reverse();
  const year = s(f.y) || years[0] || QH_ALL, terms = qfold(f.q).split(/\s+/).filter(Boolean);
  const rows = all.filter((h) => (!f.c || s(h.customer) === f.c) && (year === QH_ALL || yr(h) === year)
      && (!f.m || (parseDate(h.date)?.getMonth() ?? -1) + 1 === Number(f.m))
      && (!terms.length || ((t) => terms.every((w) => t.includes(w)))(qfold(["quote_no", "customer", "item_code", "item_name", "specs"].map((c) => s(h[c])).join(" ")))))
    .map((h) => ({ date: parseDate(h.date), d: fmtDate(h.date), customer: s(h.customer), no: s(h.quote_no), code: s(h.item_code), name: s(h.item_name), specs: s(h.specs),
      qty: Number(h.qty) || 0, unit: Number(h.unit_price) || 0, total: Number(h.total_price_vnd) || (Number(h.unit_price) || 0) * (Number(h.qty) || 0) }))
    .sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
  return { rows, customers, years, year, price: can("see_price", role) };
}
