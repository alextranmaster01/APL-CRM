import "server-only";
import { fetchAll, Row } from "./db";
import { can, customerMatch, myCustomers, normRole } from "./roles";
import type { User } from "./auth";

// Port compute_alerts / po_timeline (rút gọn) của Streamlit – chỉ đọc, không ghi.
export const SUP_PAY = "crm_supplier_payments", SUP_PAY_DONE = "Đã trả";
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

export type Item = { po: string; who: string; status: string; date: string; note: string; level: "bad" | "warn" | "info"; edit?: string };
const ed = (kind: string, r: Row) => (r.id != null ? `/progress?kind=${kind}&id=${r.id}` : undefined);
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

export async function today(u: User) {
  const paySup = can("pay_supplier", u.role);
  const [trk, pays, sup, logs, outs, sp] = await Promise.all(["crm_tracking", "crm_payments", "db_supplier_orders", "crm_quotations_log", "crm_quote_outcomes", paySup ? SUP_PAY : ""]
    .map((t) => (t ? fetchAll(t).catch(() => [] as Row[]) : Promise.resolve([] as Row[]))));
  const mine = normRole(u.role) === "Sales" ? await myCustomers(u.username) : [];
  const G: Record<string, Item[]> = { not_ordered: [], order_soon: [], late_ncc: [], overdue: [], due_soon: [], ready: [], need_invoice: [], pay_overdue: [], pay_soon: [], quote: [], sup_pay: [] };
  const now = Date.now();
  for (const r of trk) {
    if (s(r.order_type) !== "NCC" || s(r.status) !== ORDER_WAIT) continue;
    const t0 = Date.parse(s(r.created_ts || r.created_at).replace(" ", "T").slice(0, 19) + "Z"), h = isNaN(t0) ? 0 : (now - t0) / 36e5;
    const it = { po: s(r.po_no), who: s(r.partner), status: ORDER_WAIT, date: fmtDate(r.eta), edit: ed("tracking", r) };
    if (h >= ORDER_CONFIRM_HOURS) G.not_ordered.push({ ...it, note: `Chưa đặt hàng ${Math.floor(h)} giờ`, level: "bad" });
    else if (h >= ORDER_CONFIRM_HOURS - ORDER_SOON_HOURS) G.order_soon.push({ ...it, note: `Còn ${Math.ceil(ORDER_CONFIRM_HOURS - h)} giờ để xác nhận`, level: "warn" });
  }
  for (const r of trk) {
    const ot = s(r.order_type), st = s(r.status);
    if ((ot === "NCC" && (st === "Arrived" || st === "Delivered")) || (ot === "KH" && st === "Delivered")) continue;
    const n = daysLeft(r.eta); if (n == null) continue;
    const it = { po: s(r.po_no), who: s(r.partner), status: st, date: fmtDate(r.eta), note: badge(r.eta), edit: ed("tracking", r) };
    if (n < 0) G[ot === "NCC" ? "late_ncc" : "overdue"].push({ ...it, level: "bad" });
    else if (n <= WARN_DAYS) G.due_soon.push({ ...it, level: "warn" });
  }
  const kids = ncc_children(trk, ncc_links(sup));
  for (const r of trk) {
    if (s(r.order_type) !== "KH" || s(r.status) === "Delivered") continue;
    const k = kids[U(r.po_no)] ?? [];
    if ((k.length && k.every((x) => ["Arrived", "Delivered"].includes(s(x.status)))) || s(r.status) === "Arrived")
      G.ready.push({ po: s(r.po_no), who: s(r.partner), status: "Hàng đã về kho", date: fmtDate(r.eta), note: "Chụp ảnh & giao hàng", level: "warn", edit: ed("tracking", r) });
  }
  for (const p of pays) {
    if (isPaid(p)) continue;
    const it = { po: s(p.po_no), who: s(p.partner), status: s(p.payment_status), date: fmtDate(p.eta_payment), note: badge(p.eta_payment) || (p.invoice_no ? `HĐ ${p.invoice_no}` : ""), edit: ed("payment", p) };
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
    if (mine.length && !mine.some((c) => customerMatch(c, h.customer))) continue;
    if (s(h.history_id).startsWith("IMP-") || !qb(h.quote_no) || !d || done.has(k)) continue;
    const c = last.get(k); if (!c || d > c.d) last.set(k, { d, who: s(h.customer), no: s(h.quote_no) });
  }
  for (const v of last.values()) {
    const age = -(daysLeft(v.d.toISOString().slice(0, 10)) ?? 0);
    if (age >= 7 && age <= 60) G.quote.push({ po: v.no, who: v.who, status: "Chờ phản hồi", date: v.d.toLocaleDateString("vi-VN"), note: `${age} ngày chưa phản hồi`, level: "info" });
  }
  for (const r of sp) {   // Trả NCC: quá hạn / đến hạn ≤ WARN_DAYS (supplier_pay_due)
    const n = daysLeft(r.due_date); if (s(r.status) === SUP_PAY_DONE || n == null || n > WARN_DAYS) continue;
    G.sup_pay.push({ po: s(r.supplier_po), who: s(r.supplier), status: s(r.stage), date: fmtDate(r.due_date),
      note: `${badge(r.due_date)} · ${(Number(r.amount_vnd_est) || 0).toLocaleString("vi-VN")} VND`, level: n < 0 ? "bad" : "warn" });
  }
  G.sup_pay.sort((a, b) => (a.level === "bad" ? 0 : 1) - (b.level === "bad" ? 0 : 1));
  G.quote.sort((a, b) => parseInt(b.note) - parseInt(a.note));
  const groups: Group[] = ([
    ["not_ordered", `PO NCC chưa đặt hàng (> ${ORDER_CONFIRM_HOURS}h)`, "bad"], ["order_soon", `Sắp hết hạn đặt NCC (≤ ${ORDER_SOON_HOURS}h)`, "warn"],
    ["late_ncc", "NCC giao về trễ", "bad"], ["overdue", "Giao khách quá hạn", "bad"], ["due_soon", `Sắp đến hạn giao (≤ ${WARN_DAYS} ngày)`, "warn"],
    ["ready", "Hàng đã về – cần giao", "warn"], ["need_invoice", "Đã giao – chờ xuất hóa đơn", "info"],
    ["pay_overdue", "Công nợ quá hạn", "bad"], ["pay_soon", `Công nợ sắp đến hạn (≤ ${WARN_DAYS} ngày)`, "warn"], ["quote", "Báo giá chờ phản hồi", "info"], ["sup_pay", `Trả NCC quá hạn / đến hạn ≤ ${WARN_DAYS} ngày`, "warn"],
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
  if (paySup) tiles.splice(1, 0, { t: "Trả NCC", v: n("sup_pay"), sub: `quá hạn / đến hạn ≤ ${WARN_DAYS} ngày`, ico: "bank", g: "sup_pay" });
  return { tiles, groups: groups.filter((g) => g.key !== "sup_pay" || paySup), mine };
}

// ---- Hồ sơ 1 PO khách (rút gọn từ po_timeline: dữ liệu PO, NCC, Tracking, Thanh toán) ----
export type Step = { name: string; text: string; lv: "done" | "doing" | "todo" | "na" };
export async function poList(mine: string[] = []) {
  const [cos, stock] = await Promise.all([fetchAll("db_customer_orders"), fetchAll("crm_purchases")]);
  const m = new Map<string, { po: string; customer: string; date: Date | null; value: number; source: "Khách" | "Kho" }>();
  const identity = (r: Row, noField: string) => U(r.customer) + "\x1f" + U(r[noField]);
  for (const r of cos) {
    const k = identity(r, "po_number"); if (!U(r.customer) || !U(r.po_number)) continue;
    const e = m.get(k) ?? { po: s(r.po_number), customer: s(r.customer), date: parseDate(r.order_date), value: 0, source: "Khách" as const };
    e.value += Number(r.total_price) || 0; m.set(k, e);
  }
  // Legacy warehouse PO may not exist in db_customer_orders. Give it a dossier without inventing an order value.
  for (const r of stock) {
    const k = identity(r, "po_no"); if (!U(r.customer) || !U(r.po_no) || m.has(k)) continue;
    m.set(k, { po: s(r.po_no), customer: s(r.customer), date: parseDate(r.po_date), value: 0, source: "Kho" });
  }
  return [...m.values()].filter((x) => !mine.length || mine.some((c) => customerMatch(c, x.customer))).sort((a, b) => (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0));
}
export async function poProfile(po: string, u: User, mine: string[] = [], customer = "") {
  const P = U(po), paySup = can("pay_supplier", u.role), safe = (t: string) => fetchAll(t).catch(() => [] as Row[]);
  const [list, trk, pays, sup, outs, docs, sp, registry, stockLinks] = await Promise.all([poList(mine), fetchAll("crm_tracking"), fetchAll("crm_payments"), fetchAll("db_supplier_orders"),
    safe("crm_quote_outcomes"), safe("crm_documents"), paySup ? safe(SUP_PAY) : Promise.resolve(null), safe("crm_po_registry"), safe("crm_po_quote_links")]);
  const matching = list.filter((x) => U(x.po) === P && (!customer || U(x.customer) === U(customer)));
  // Ambiguous PO with two customers: never pick the first customer silently.
  if (matching.length !== 1) return null;
  const g = matching[0];
  const relevantSup = sup.filter((x) => U(x.customer_po) === P && U(x.customer) === U(g.customer));
  const kids = ncc_children(trk, ncc_links(relevantSup))[P] ?? [];
  const kh = trk.find((r) => s(r.order_type) !== "NCC" && U(r.po_no) === P && U(r.partner) === U(g.customer));
  const pp = pays.filter((p) => U(p.po_no) === P && U(p.partner) === U(g.customer));
  const cnt = (f: (r: Row) => boolean) => kids.filter(f).length;
  const placed = cnt((k) => !["", ORDER_WAIT, "Waiting"].includes(s(k.status))), arrived = cnt((k) => ["Arrived", "Delivered"].includes(s(k.status)));
  const inv = [...new Set(pp.map((p) => s(p.invoice_no)).filter(Boolean))], paid = pp.filter(isPaid).length;
  const khSt = s(kh?.status);
  const poUid = s(registry.find((r) => U(r.customer_key) === U(g.customer) && U(r.current_po) === P)?.po_uid);
  const fromStock = stockLinks.filter((l) => poUid && s(l.po_uid) === poUid).map((l) => s(l.quote_no));
  const qs = [...new Set([...fromStock, ...outs.filter((o) => s(o.status) === "won" && s(o.po_no).split(",").some((x) => U(x) === P) && customerMatch(g.customer, o.customer)).map((o) => s(o.quote_no))])].filter(Boolean).sort();
  const ds = docs.filter((d) => !["true", "1", "y"].includes(s(d.deleted).toLowerCase()) && U(d.customer) === U(g.customer) && s(d.po_no).split(/[;,]/).some((x) => U(x) === P));
  const nBB = ds.filter((d) => s(d.doc_type) === "Biên bản giao hàng").length, nHD = ds.filter((d) => s(d.doc_type) === "Hóa đơn GTGT").length;
  const steps: Step[] = [
    { name: "Báo giá", text: qs.length ? "Từ BG " + qs.join(", ") : "Không gắn báo giá", lv: qs.length ? "done" : "na" },
    { name: "PO khách", text: g.source === "Kho" ? "PO chỉ có trong kho – cần xác minh PO khách trước khi ghi nhận doanh số" : `${g.date ? g.date.toLocaleDateString("vi-VN") + " · " : ""}${g.value.toLocaleString("vi-VN")} VND`, lv: g.source === "Kho" ? "na" : "done" },
    { name: "Đặt NCC", text: kids.length ? `${placed}/${kids.length} PO NCC đã đặt` : "Chưa có PO NCC", lv: !kids.length ? "todo" : placed === kids.length ? "done" : placed ? "doing" : "todo" },
    { name: "Nhận hàng", text: kids.length ? `${arrived}/${kids.length} đã về kho` : "Chưa có dữ liệu", lv: !kids.length ? "na" : arrived === kids.length ? "done" : arrived ? "doing" : "todo" },
    { name: "Giao khách", text: khSt === "Delivered" ? "Đã giao" : kh ? `${khSt || "Đang theo dõi"} · ETA ${fmtDate(kh.eta)}` : "Chưa có tracking", lv: khSt === "Delivered" ? "done" : kh ? "doing" : "todo" },
    { name: "Biên bản", text: nBB ? `${nBB} biên bản giao hàng` : "Chưa có biên bản", lv: nBB ? "done" : "todo" },
    { name: "Hóa đơn", text: inv.length ? "HĐ " + inv.join(", ") + (nHD ? "" : " · thiếu file") : "Chưa xuất hóa đơn", lv: inv.length ? (nHD ? "done" : "doing") : "todo" },
    { name: "Thanh toán", text: !pp.length ? "Chưa có công nợ" : paid === pp.length ? "Đã thu đủ" : `Đã thu ${paid}/${pp.length} đợt`, lv: !pp.length ? "todo" : paid === pp.length ? "done" : paid ? "doing" : "todo" },
  ];
  if (sp) {   // supplier_pay_status
    const keys = new Set(relevantSup.map((r) => U(r.po_number)).concat(kids.map((k) => U(k.po_no))));
    const rs = sp.filter((r) => keys.has(U(r.supplier_po))), paid = rs.filter((r) => s(r.status) === SUP_PAY_DONE).length;
    const late = rs.filter((r) => s(r.status) !== SUP_PAY_DONE && (daysLeft(r.due_date) ?? 0) < 0).length;
    steps.splice(3, 0, !keys.size ? { name: "Trả NCC", text: "Không có PO NCC", lv: "na" } : !rs.length ? { name: "Trả NCC", text: "Chưa có lịch trả", lv: "todo" }
      : { name: "Trả NCC", text: `Đã trả ${paid}/${rs.length} đợt${late ? ` · ${late} quá hạn` : ""}`, lv: paid === rs.length ? "done" : paid ? "doing" : "todo" });
  }
  const files = await fetchAll("crm_po_files").catch(() => [] as Row[]);
  return { ...g, steps, quotes: qs, documents: ds.map((d) => ({ type: s(d.doc_type), name: s(d.file_name), id: d.id })),
    invoices: inv, payments: pp.map((x) => ({ status: s(x.payment_status), invoice: s(x.invoice_no), due: fmtDate(x.eta_payment) })),
    ncc: kids.map((k) => ({ po: s(k.po_no), who: s(k.partner), status: s(k.status), eta: fmtDate(k.eta), file: s(files.find((f) => U(f.supplier_po) === U(k.po_no))?.file_link) })) };
}
