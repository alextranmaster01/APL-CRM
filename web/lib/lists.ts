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
