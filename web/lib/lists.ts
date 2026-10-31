import "server-only";
import { fetchAll, Row } from "./db";
import { badge, daysLeft, fmtDate, parseDate, ORDER_WAIT } from "./today";
import { can, customerMatch } from "./roles";

const s = (v: any) => (v == null ? "" : String(v).trim());
const VI: Record<string, string> = { Ordered: "Đã đặt hàng", Shipping: "Đang vận chuyển", Arrived: "Hàng đã về kho", Delivered: "Đã giao", Waiting: "Chờ hàng về" };
export const trackVi = (st: string, ot: string) => (ot === "NCC" && ["", "Waiting", ORDER_WAIT].includes(st) ? ORDER_WAIT : VI[st] ?? st);

/** Tracking (track_status_vi + deadline_badge), lọc từ khóa / loại / trạng thái; Sales chỉ khách mình (PO KH). */
export async function tracking(f: { q?: string; t?: string; st?: string; open?: boolean }, mine: string[]) {
  const q = s(f.q).toLowerCase();
  const rows = (await fetchAll("crm_tracking")).map((r) => {
    const ot = s(r.order_type) || "KH", st = trackVi(s(r.status), ot);
    const done = (ot === "NCC" && ["Arrived", "Delivered"].includes(s(r.status))) || (ot !== "NCC" && s(r.status) === "Delivered");
    return { po: s(r.po_no), ot, who: s(r.partner), st, eta: fmtDate(r.eta), n: done ? null : daysLeft(r.eta), due: done ? "" : badge(r.eta), upd: s(r.last_update), done };
  }).filter((r) => (!f.t || r.ot === f.t) && (!f.st || r.st === f.st) && (!f.open || !r.done)
    && (!mine.length || r.ot === "NCC" || mine.some((c) => customerMatch(c, r.who)))
    && (!q || `${r.po} ${r.who} ${r.st}`.toLowerCase().includes(q)));
  rows.sort((a, b) => (a.n ?? 1e9) - (b.n ?? 1e9));
  const statuses = [...new Set(rows.map((r) => r.st))].sort();
  return { rows, statuses };
}

/** Lịch sử báo giá gộp theo (ngày, khách, số BG) – giống bảng tổng của tab Lịch sử báo giá. */
export async function quotes(f: { q?: string; old?: string; m?: string; r?: string }, role: string, mine: string[]) {
  const [logs, outs] = await Promise.all([fetchAll("crm_quotations_log"), fetchAll("crm_quote_outcomes").catch(() => [] as Row[])]);
  const base = (q: any) => s(q).replace(/-R\d+$/i, ""), key = (c: any, q: any) => s(c).toLowerCase() + "|" + base(q);
  const res = new Map<string, string>();
  for (const o of outs) { const k = key(o.customer, o.quote_no), v = s(o.status); if (v === "won" || !res.has(k)) res.set(k, v); }
  const price = can("see_price", role), profit = price && can("see_cost", role), q = s(f.q).toLowerCase();
  const g = new Map<string, { date: Date | null; d: string; customer: string; no: string; n: number; total: number; profit: number; by: string; txt: string }>();
  for (const h of logs) {
    if (mine.length && !mine.some((c) => customerMatch(c, h.customer))) continue;
    const k = `${s(h.date)}|${s(h.customer)}|${s(h.quote_no)}`;
    const e = g.get(k) ?? { date: parseDate(h.date), d: fmtDate(h.date), customer: s(h.customer), no: s(h.quote_no), n: 0, total: 0, profit: 0, by: s(h.created_by), txt: "" };
    e.txt += ` ${s(h.item_code)} ${s(h.item_name)} ${s(h.specs)}`; e.n++; e.total += Number(h.total_price_vnd) || 0; e.profit += Number(h.profit_vnd) || 0; g.set(k, e);
  }
  const year = Number(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh", year: "numeric" }));
  const OUT: Record<string, string> = { won: "Trúng", lost: "Trượt" };
  const rows = [...g.values()].map((e) => ({ ...e, result: OUT[res.get(key(e.customer, e.no)) ?? ""] ?? (res.get(key(e.customer, e.no)) || "Chờ phản hồi") }))
    .filter((r) => !q || `${r.no} ${r.customer} ${r.by} ${r.txt}`.toLowerCase().includes(q))   // tìm cả mã hàng / tên / specs
    .filter((r) => (!f.m || (r.date && r.date.getMonth() + 1 === Number(f.m))) && (!f.r || r.result === f.r))
    .filter((r) => f.old || !r.date || r.date.getFullYear() >= year)   // mặc định chỉ năm nay; tick "Hiện các năm trước" để xem hết
    .sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
  return { rows, price, profit };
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
  return { rows, hit: hit.length, total: all.length, pairs, cost: can("see_cost", role), price: can("see_price", role) };
}
