import "server-only";
import { fetchAll, Row } from "./db";

// Port compute_alerts / po_timeline (rút gọn) của Streamlit – chỉ đọc, không ghi.
export const WARN_DAYS = 7, ORDER_CONFIRM_HOURS = 24, ORDER_SOON_HOURS = 4, ORDER_WAIT = "Chờ đặt hàng";
const s = (v: any) => (v == null ? "" : String(v).trim());
const U = (v: any) => s(v).toUpperCase();

export function parseDate(v: any): Date | null {
  const t = s(v).slice(0, 10); let m;
  if ((m = t.match(/^(\d{1,2})[\/-](\d{1,2})[\/-](\d{4})$/))) return new Date(+m[3], +m[2] - 1, +m[1]);
  if ((m = t.match(/^(\d{4})[\/-](\d{1,2})[\/-](\d{1,2})$/))) return new Date(+m[1], +m[2] - 1, +m[3]);
  return null;
}
const vnToday = () => { const n = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh" })); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); };
export const daysLeft = (v: any) => { const d = parseDate(v); return d ? Math.round((d.getTime() - vnToday().getTime()) / 864e5) : null; };
export const badge = (v: any) => { const n = daysLeft(v); return n == null ? "" : n < 0 ? `Trễ ${-n} ngày` : n === 0 ? "Hôm nay" : `Còn ${n} ngày`; };
export const fmtDate = (v: any) => { const d = parseDate(v); return d ? d.toLocaleDateString("vi-VN") : s(v); };

export type Item = { po: string; who: string; status: string; date: string; note: string; level: "bad" | "warn" | "info" };
export type Group = { key: string; title: string; level: Item["level"]; items: Item[] };

const ncc_links = (sup: Row[]) => Object.fromEntries(sup.filter((r) => s(r.po_number)).map((r) => [U(r.po_number), U(r.customer_po)]));
function ncc_children(trk: Row[], links: Record<string, string>) {
  const out: Record<string, Row[]> = {};
  for (const k of trk) {
    if (s(k.order_type) !== "NCC") continue;
    const n = U(k.po_no), parents = new Set<string>();
    [...n].forEach((ch, i) => ch === "-" && parents.add(n.slice(0, i)));
    if (links[n]) parents.add(links[n]);
    parents.forEach((p) => (out[p] ??= []).push(k));
  }
  return out;
}
const isPaid = (p: Row) => s(p.payment_status) === "Đã nhận thanh toán" && parseDate(p.payment_date) != null;

export async function today() {
  const [trk, pays, sup, logs, outs] = await Promise.all(["crm_tracking", "crm_payments", "db_supplier_orders", "crm_quotations_log", "crm_quote_outcomes"]
    .map((t) => fetchAll(t).catch(() => [] as Row[])));
  const G: Record<string, Item[]> = { not_ordered: [], order_soon: [], late_ncc: [], overdue: [], due_soon: [], ready: [], need_invoice: [], pay_overdue: [], pay_soon: [], quote: [] };
  const now = Date.now();
  for (const r of trk) {
    if (s(r.order_type) !== "NCC" || s(r.status) !== ORDER_WAIT) continue;
    const t0 = Date.parse(s(r.created_ts || r.created_at).replace(" ", "T").slice(0, 19) + "Z"), h = isNaN(t0) ? 0 : (now - t0) / 36e5;
    const it = { po: s(r.po_no), who: s(r.partner), status: ORDER_WAIT, date: fmtDate(r.eta) };
    if (h >= ORDER_CONFIRM_HOURS) G.not_ordered.push({ ...it, note: `Chưa đặt hàng ${Math.floor(h)} giờ`, level: "bad" });
    else if (h >= ORDER_CONFIRM_HOURS - ORDER_SOON_HOURS) G.order_soon.push({ ...it, note: `Còn ${Math.ceil(ORDER_CONFIRM_HOURS - h)} giờ để xác nhận`, level: "warn" });
  }
  for (const r of trk) {
    const ot = s(r.order_type), st = s(r.status);
    if ((ot === "NCC" && (st === "Arrived" || st === "Delivered")) || (ot === "KH" && st === "Delivered")) continue;
    const n = daysLeft(r.eta); if (n == null) continue;
    const it = { po: s(r.po_no), who: s(r.partner), status: st, date: fmtDate(r.eta), note: badge(r.eta) };
    if (n < 0) G[ot === "NCC" ? "late_ncc" : "overdue"].push({ ...it, level: "bad" });
    else if (n <= WARN_DAYS) G.due_soon.push({ ...it, level: "warn" });
  }
  const kids = ncc_children(trk, ncc_links(sup));
  for (const r of trk) {
    if (s(r.order_type) !== "KH" || s(r.status) === "Delivered") continue;
    const k = kids[U(r.po_no)] ?? [];
    if ((k.length && k.every((x) => ["Arrived", "Delivered"].includes(s(x.status)))) || s(r.status) === "Arrived")
      G.ready.push({ po: s(r.po_no), who: s(r.partner), status: "Hàng đã về kho", date: fmtDate(r.eta), note: "Chụp ảnh & giao hàng", level: "warn" });
  }
  for (const p of pays) {
    if (isPaid(p)) continue;
    const it = { po: s(p.po_no), who: s(p.partner), status: s(p.payment_status), date: fmtDate(p.eta_payment), note: badge(p.eta_payment) || (p.invoice_no ? `HĐ ${p.invoice_no}` : "") };
    if (s(p.payment_status) === "Đợi xuất hóa đơn") G.need_invoice.push({ ...it, level: "info" });
    const n = daysLeft(p.eta_payment);
    if (n != null && n < 0) G.pay_overdue.push({ ...it, level: "bad" });
    else if (n != null && n <= WARN_DAYS) G.pay_soon.push({ ...it, level: "warn" });
  }
  // Báo giá chờ phản hồi 7–60 ngày, chưa có kết quả (giống quote_followups)
  const qb = (q: any) => s(q).replace(/-R\d+$/i, ""), key = (c: any, q: any) => s(c).toLowerCase() + "|" + qb(q);
  const done = new Set(outs.map((o) => key(o.customer, o.quote_no))), last = new Map<string, { d: Date; who: string; no: string }>();
  for (const h of logs) {
    const k = key(h.customer, h.quote_no), d = parseDate(h.date);
    if (s(h.history_id).startsWith("IMP-") || !qb(h.quote_no) || !d || done.has(k)) continue;
    const c = last.get(k); if (!c || d > c.d) last.set(k, { d, who: s(h.customer), no: s(h.quote_no) });
  }
  for (const v of last.values()) {
    const age = -(daysLeft(v.d.toISOString().slice(0, 10)) ?? 0);
    if (age >= 7 && age <= 60) G.quote.push({ po: v.no, who: v.who, status: "Chờ phản hồi", date: v.d.toLocaleDateString("vi-VN"), note: `${age} ngày chưa phản hồi`, level: "info" });
  }
  G.quote.sort((a, b) => parseInt(b.note) - parseInt(a.note));
  const groups: Group[] = ([
    ["not_ordered", `PO NCC chưa đặt hàng (> ${ORDER_CONFIRM_HOURS}h)`, "bad"], ["order_soon", `Sắp hết hạn đặt NCC (≤ ${ORDER_SOON_HOURS}h)`, "warn"],
    ["late_ncc", "NCC giao về trễ", "bad"], ["overdue", "Giao khách quá hạn", "bad"], ["due_soon", `Sắp đến hạn giao (≤ ${WARN_DAYS} ngày)`, "warn"],
    ["ready", "Hàng đã về – cần giao", "warn"], ["need_invoice", "Đã giao – chờ xuất hóa đơn", "info"],
    ["pay_overdue", "Công nợ quá hạn", "bad"], ["pay_soon", `Công nợ sắp đến hạn (≤ ${WARN_DAYS} ngày)`, "warn"], ["quote", "Báo giá chờ phản hồi", "info"],
  ] as [string, string, Item["level"]][]).map(([key, title, level]) => ({ key, title, level, items: G[key] }));
  const n = (...k: string[]) => k.reduce((a, x) => a + G[x].length, 0);
  const tiles = [
    { t: "Đặt hàng NCC", v: n("not_ordered", "order_soon"), sub: "chưa xác nhận đặt", ico: "cart", g: "not_ordered" },
    { t: "Giao khách", v: n("overdue", "ready"), sub: "quá hạn / hàng đã về", ico: "truck", g: "overdue" },
    { t: "Sắp đến hạn", v: n("due_soon", "late_ncc"), sub: "giao ≤ hạn / NCC trễ", ico: "calendar", g: "due_soon" },
    { t: "Hóa đơn", v: n("need_invoice"), sub: "chờ xuất HĐ", ico: "receipt", g: "need_invoice" },
    { t: "Công nợ", v: n("pay_overdue", "pay_soon"), sub: "quá hạn / sắp hạn", ico: "banknote", g: "pay_overdue" },
    { t: "Báo giá", v: n("quote"), sub: "chờ phản hồi ≥ 7 ngày", ico: "envelope", g: "quote" },
  ];
  return { tiles, groups };
}

// ---- Hồ sơ 1 PO khách (rút gọn từ po_timeline: dữ liệu PO, NCC, Tracking, Thanh toán) ----
export type Step = { name: string; text: string; lv: "done" | "doing" | "todo" | "na" };
export async function poList() {
  const cos = await fetchAll("db_customer_orders");
  const m = new Map<string, { po: string; customer: string; date: Date | null; value: number }>();
  for (const r of cos) {
    const k = U(r.po_number); if (!k) continue;
    const e = m.get(k) ?? { po: s(r.po_number), customer: s(r.customer), date: parseDate(r.order_date), value: 0 };
    e.value += Number(r.total_price) || 0; m.set(k, e);
  }
  return [...m.values()].sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
}
export async function poProfile(po: string) {
  const P = U(po);
  const [list, trk, pays, sup] = await Promise.all([poList(), fetchAll("crm_tracking"), fetchAll("crm_payments"), fetchAll("db_supplier_orders")]);
  const g = list.find((x) => U(x.po) === P); if (!g) return null;
  const kids = ncc_children(trk, ncc_links(sup))[P] ?? [];
  const kh = trk.find((r) => s(r.order_type) !== "NCC" && U(r.po_no) === P);
  const pp = pays.filter((p) => U(p.po_no) === P);
  const cnt = (f: (r: Row) => boolean) => kids.filter(f).length;
  const placed = cnt((k) => !["", ORDER_WAIT, "Waiting"].includes(s(k.status))), arrived = cnt((k) => ["Arrived", "Delivered"].includes(s(k.status)));
  const inv = [...new Set(pp.map((p) => s(p.invoice_no)).filter(Boolean))], paid = pp.filter(isPaid).length;
  const khSt = s(kh?.status);
  const steps: Step[] = [
    { name: "PO khách", text: `${g.date ? g.date.toLocaleDateString("vi-VN") + " · " : ""}${g.value.toLocaleString("vi-VN")} VND`, lv: "done" },
    { name: "Đặt NCC", text: kids.length ? `${placed}/${kids.length} PO NCC đã đặt` : "Chưa có PO NCC", lv: !kids.length ? "todo" : placed === kids.length ? "done" : placed ? "doing" : "todo" },
    { name: "Nhận hàng", text: kids.length ? `${arrived}/${kids.length} đã về kho` : "Chưa có dữ liệu", lv: !kids.length ? "na" : arrived === kids.length ? "done" : arrived ? "doing" : "todo" },
    { name: "Giao khách", text: khSt === "Delivered" ? "Đã giao" : kh ? `${khSt || "Đang theo dõi"} · ETA ${fmtDate(kh.eta)}` : "Chưa có tracking", lv: khSt === "Delivered" ? "done" : kh ? "doing" : "todo" },
    { name: "Hóa đơn", text: inv.length ? "HĐ " + inv.join(", ") : "Chưa xuất hóa đơn", lv: inv.length ? "done" : "todo" },
    { name: "Thanh toán", text: !pp.length ? "Chưa có công nợ" : paid === pp.length ? "Đã thu đủ" : `Đã thu ${paid}/${pp.length} đợt`, lv: !pp.length ? "todo" : paid === pp.length ? "done" : paid ? "doing" : "todo" },
  ];
  return { ...g, steps, ncc: kids.map((k) => ({ po: s(k.po_no), who: s(k.partner), status: s(k.status), eta: fmtDate(k.eta) })) };
}
