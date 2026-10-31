import "server-only";
import { fetchAll, findUser, MOCK, Row, writeDb } from "./db";
import { checkPw, type User } from "./auth";
import { normKey as nk, toFloat as f } from "./num";
import { parseDate } from "./today";
import { parsePoDate, khoSalesOrders } from "./khoSales";
import { isPaidRow } from "./track";
import { assignments, salesOf } from "./mdMore";

// Port render_po_register / po_register_groups / po_register_filter / po_ncc_matching / rename_customer_po (Streamlit tab Quản lý PO).
const s = (v: any) => (v == null ? "" : String(v).trim());
const cf = (v: any) => s(v).toLowerCase();
export const regKey = (c: any, n: any) => `${cf(c)}\u0001${cf(n)}`;   // giữ dấu câu: P-1 khác P1
export const NCC_STATE_OPTS = ["Chờ đặt hàng", "Đã đặt hàng", "Đang vận chuyển", "Đã về kho", "Đã giao khách", "Chưa có tracking"];
export const STAGES = ["Open", "Ongoing", "Closed", "Chỉ doanh số / chưa theo dõi"];
export const SOURCES = ["PO đã lưu", "Kho cũ", "Chỉ PO NCC"];
export function nccStateLabel(tr?: Row) {
  if (!tr) return "Chưa có tracking";
  const st = s(tr.status);
  return ({ Ordered: "Đã đặt hàng", Shipping: "Đang vận chuyển", Arrived: "Đã về kho", Delivered: "Đã giao khách" } as Record<string, string>)[st]
    ?? (["", "Chờ đặt hàng", "Waiting"].includes(st) ? "Chờ đặt hàng" : st);
}
export type G = { key: string; customer: string; number: string; source: string; rows: Row[]; suppliers: Row[]; follows: Row[]; payments: Row[]; costs: Row[]; tracking: Row[];
  placing: string; receiving: string; delivery: string; payment: string; stage: string; date: Date | null; sales: string; value: number; deadline: number | null; alerts: string[]; search: string };
const itemKey = (r: Row) => ["item_code", "item_name", "specs"].map((c) => cf(r[c])).join("\u0001");
const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);

function groups(orders: Row[], suppliers: Row[], tracking: Row[], follows: Row[], payments: Row[], costs: Row[], stock: Row[], asg: Row[]): G[] {
  const today = Math.floor((Date.now() + 7 * 36e5) / 864e5), gs = new Map<string, G>();
  const mk = (key: string, customer: any, number: any, source: string) =>
    ({ key, customer: s(customer), number: s(number), source, rows: [], suppliers: [], follows: [], payments: [], costs: [], tracking: [] } as unknown as G);
  for (const [source, rows] of [["PO đã lưu", orders], ["Kho cũ", stock]] as [string, Row[]][])
    for (const r of rows) {
      if (!cf(r.customer) || !cf(r.po_number)) continue;
      const k = regKey(r.customer, r.po_number), g0 = gs.get(k);
      if (source === "Kho cũ" && g0?.source === "PO đã lưu") continue;
      const g = g0 ?? gs.set(k, mk(k, r.customer, r.po_number, source)).get(k)!; g.rows.push(r);
    }
  for (const r of suppliers) {
    if (!cf(r.customer) || !cf(r.customer_po)) continue;
    const k = regKey(r.customer, r.customer_po);
    (gs.get(k) ?? gs.set(k, mk(k, r.customer, r.customer_po, "Chỉ PO NCC")).get(k)!).suppliers.push(r);
  }
  for (const [rows, field, cc, nc] of [[tracking, "tracking", "partner", "po_no"], [follows, "follows", "customer", "po_no"], [payments, "payments", "partner", "po_no"], [costs, "costs", "customer", "quote_no"]] as [Row[], keyof G, string, string][])
    for (const r of rows) { if (field === "tracking" && s(r.order_type) !== "KH") continue; (gs.get(regKey(r[cc], r[nc]))?.[field] as Row[] | undefined)?.push(r); }
  const supTr = new Map(tracking.filter((r) => s(r.order_type) === "NCC").map((r) => [regKey(r.partner, r.po_no), r]));
  const out: G[] = [];
  for (const g of gs.values()) {
    const { rows, suppliers: sr, follows: fr, payments: pr } = g, operational = !!(sr.length || fr.length || g.tracking.length);
    const byNcc = new Map<string, Row[]>();
    for (const r of sr) { const k = regKey(r.supplier, r.po_number); (byNcc.get(k) ?? byNcc.set(k, []).get(k)!).push(r); }
    let confirmed = 0, received = 0; const placed = sum(sr.map((r) => Math.max(0, f(r.qty))));
    for (const [k, lines] of byNcc) {
      const tr = supTr.get(k) ?? {}; confirmed += tr.ordered_at ? 1 : 0;
      for (const r of lines) { const q = Math.max(0, f(r.qty)), rec = s(r.qty_received) === "" && ["Arrived", "Delivered"].includes(tr.status) ? q : f(r.qty_received); received += Math.min(q, Math.max(0, rec)); }
    }
    const tally = (rs: Row[]) => { const m = new Map<string, number>(); for (const r of rs) m.set(itemKey(r), (m.get(itemKey(r)) ?? 0) + Math.max(0, f(r.qty))); return m; };
    const demand = tally(rows), supply = tally(sr), fd = tally(fr);
    const covers = (m: Map<string, number>) => demand.size > 0 && [...demand].every(([k, q]) => (m.get(k) ?? 0) >= q);
    const covered = covers(supply);
    g.placing = byNcc.size ? `Đã xác nhận ${confirmed}/${byNcc.size} PO NCC` : operational ? "Chưa tạo PO NCC" : "Không theo dõi NCC";
    if (byNcc.size && rows.length && !covered) g.placing += " · chưa phủ đủ hàng";
    g.receiving = placed > 0 && received >= placed ? "Đã nhận đủ" : received > 0 ? "Nhận một phần" : sr.length ? "Chưa nhận" : "Chưa có dữ liệu";
    const delivered = fr.filter((r) => s(r.status) === "delivered").length, followCovers = covers(fd), trDelivered = g.tracking.some((r) => r.status === "Delivered");
    let full = !!fr.length && delivered === fr.length && followCovers;
    if (fr.length) { g.delivery = full ? "Đã giao đủ" : delivered ? "Giao một phần" : "Chưa giao"; if (delivered === fr.length && !followCovers) g.delivery = "Cần đối chiếu giao hàng"; }
    else { full = trDelivered; g.delivery = trDelivered ? "Đã giao đủ" : g.tracking.length ? "Chưa giao" : "Chưa có dữ liệu"; }
    const paid = pr.filter(isPaidRow).length;
    g.payment = pr.length && paid === pr.length ? "Đã thu theo phiếu" : paid ? "Thu một phần" : pr.length ? "Chưa thu" : "Chưa có phiếu";
    g.stage = sr.length || delivered || trDelivered || paid ? "Ongoing" : operational ? "Open" : "Chỉ doanh số / chưa theo dõi";
    const ds = (rows.length ? rows : sr).map((r) => parseDate(r.order_date)).filter(Boolean) as Date[];
    g.date = ds.length ? new Date(Math.min(...ds.map((d) => d.getTime()))) : null;
    g.sales = salesOf(asg, g.customer);
    g.value = sum(rows.map((r) => f(r.total_price)));
    if (pr.length && paid === pr.length && g.value > 0 && sum(pr.filter(isPaidRow).map((r) => f(r.amount))) >= g.value - 0.01) {
      g.payment = "Đã thu đủ"; if (full && (!sr.length || (placed > 0 && received >= placed))) g.stage = "Closed";
    }
    const pending = fr.filter((r) => s(r.status) !== "delivered");
    const dl = pending.map((r) => parsePoDate(r.deadline));
    if (!fr.length && !trDelivered) dl.push(...g.tracking.map((r) => { const d = parseDate(r.eta); return d ? Math.round(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5) : null; }));
    const dd = dl.filter((x): x is number => x != null); g.deadline = dd.length ? Math.min(...dd) : null;
    const a: string[] = [], add = (x: string) => { if (!a.includes(x)) a.push(x); };
    if (g.number.toUpperCase().startsWith("TAM-")) add("PO số tạm");
    if (g.source === "Chỉ PO NCC") add("Chưa lưu PO khách");
    if (operational && !sr.length && rows.length) add("Chưa tạo PO NCC");
    if (byNcc.size && rows.length && !covered) add("Đặt NCC chưa đủ hàng");
    if (byNcc.size && confirmed < byNcc.size) add("Chưa xác nhận đặt NCC");
    if (sr.some((r) => !s(r.supplier))) add("Thiếu NCC");
    if (sr.some((r) => f(r.buying_price_vnd) <= 0 && f(r.buying_price_rmb) <= 0)) add("Thiếu giá mua");
    let saved: any[] = [];
    for (const c of g.costs) { try { let cfg = c.config_data ?? {}; if (typeof cfg === "string") cfg = JSON.parse(cfg); if (Array.isArray(cfg?.full_data)) saved = cfg.full_data.length ? cfg.full_data : saved; } catch { /* bỏ qua */ } }
    if (operational && saved.length) {
      if (saved.some((r) => r && typeof r === "object" && !s(r.Supplier))) add("Thiếu NCC");
      if (saved.some((r) => r && typeof r === "object" && ("Buying price(VND)" in r || "Buying price(RMB)" in r) && f(r["Buying price(VND)"]) <= 0 && f(r["Buying price(RMB)"]) <= 0)) add("Thiếu giá mua");
    }
    if (sr.length && !g.costs.length) add("Chưa có bản chi phí");
    if (operational && !full && (pending.some((r) => parsePoDate(r.deadline) == null) || (!fr.length && g.deadline == null))) add("Thiếu hạn giao");
    if (g.deadline != null) { const d = g.deadline - today; if (d < 0) add("Quá hạn giao"); else if (d <= 7) add("Sắp đến hạn giao"); }
    if (full && pr.length && paid < pr.length) add("Đã giao, còn phiếu chưa thu");
    if (full && !pr.length) add("Đã giao, chưa có phiếu thu");
    g.alerts = a;
    g.search = nk([...rows, ...sr, ...g.costs].map((r) => Object.values(r).map(s).join(" ")).join(" ") + " " + g.customer + " " + g.number);
    out.push(g);
  }
  return out.sort((x, y) => (y.date?.getTime() ?? -Infinity) - (x.date?.getTime() ?? -Infinity) || (x.number < y.number ? 1 : x.number > y.number ? -1 : 0));
}

export type F = { kw: string; cust: string; year: string; mon: string; src: string[]; sales: string[]; stages: string[]; alerts: string[]; ncc: string[] };
const okDate = (d: Date | null, year: string, mon: string) => (!year || (!!d && String(d.getFullYear()) === year)) && (!mon || (!!d && String(d.getMonth() + 1).padStart(2, "0") === mon));

/** Toàn bộ dữ liệu cho tab Quản lý PO: danh sách PO khách / PO NCC đã lọc + chi tiết PO đang chọn. */
export async function poRegister(mode: string, fl: F, sel: string) {
  const T = ["db_customer_orders", "db_supplier_orders", "crm_tracking", "crm_po_archive", "crm_customers", "crm_purchases", "crm_po_follow", "crm_payments", "crm_shared_history"];
  const [orders, suppliers, tracking, archives, customers, kho, follows, payments, costs, asg] = await Promise.all([...T.map((t) => fetchAll(t).catch(() => [] as Row[])), assignments()]);
  const all = groups(orders, suppliers, tracking, follows, payments, costs, khoSalesOrders(kho, orders, customers, archives), asg);
  const custList = [...new Set([...orders, ...suppliers, ...kho].map((r) => s(r.customer)).filter(Boolean))].sort();
  const words = fl.kw.split(/\s+/).map(nk).filter(Boolean), src = mode === "PO khách" ? fl.src : [];
  const visible = all.filter((g) => (!words.length || words.every((w) => g.search.includes(w))) && (!fl.cust || cf(fl.cust) === cf(g.customer)) && okDate(g.date, fl.year, fl.mon)
    && (!src.length || src.includes(g.source)) && (!fl.sales.length || fl.sales.includes(g.sales || "Chưa gán sale"))
    && (!fl.stages.length || mode !== "PO khách" || fl.stages.includes(g.stage)) && (!fl.alerts.length || g.alerts.some((a) => fl.alerts.includes(a))));
  const opts = { sales: [...new Set(all.map((g) => g.sales || "Chưa gán sale"))].sort(), alerts: [...new Set(all.flatMap((g) => g.alerts))].sort(), custs: custList };
  const supTr = (sup: any, no: any) => tracking.find((r) => r.order_type === "NCC" && regKey(r.partner, r.po_no) === regKey(sup, no));
  let ncc: Row[] = [];
  if (mode === "PO NCC") {
    const allowed = new Set(visible.map((g) => g.key)), sg = new Map<string, Row[]>();
    for (const r of suppliers) {
      const parent = regKey(r.customer, r.customer_po);
      if (!allowed.has(parent)) {
        if ((cf(r.customer) && cf(r.customer_po)) || fl.sales.length || fl.stages.length || fl.alerts.length) continue;
        if (fl.cust && cf(r.customer) !== cf(fl.cust)) continue;
        if (!okDate(parseDate(r.order_date), fl.year, fl.mon)) continue;
        const hay = nk(Object.values(r).map(s).join(" ")); if (words.some((w) => !hay.includes(w))) continue;
      }
      const k = [parent, s(r.supplier), s(r.po_number)].join("\u0002"); (sg.get(k) ?? sg.set(k, []).get(k)!).push(r);
    }
    for (const [k, rows] of [...sg].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))) {
      const [parent, sup, no] = k.split("\u0002"), tr = supTr(sup, no);
      if (fl.ncc.length && !fl.ncc.includes(nccStateLabel(tr))) continue;
      ncc.push({ "PO NCC": no, "Nhà cung cấp": sup, "PO khách": s(rows[0].customer_po), "Khách hàng": s(rows[0].customer), "Số dòng": rows.length,
        "Giá mua (VND)": sum(rows.map((r) => f(r.total_vnd))), "Giá mua (RMB)": sum(rows.map((r) => f(r.total_rmb))),
        "Đặt hàng": tr?.ordered_at ? "Đã xác nhận" : "Chưa xác nhận", "Trạng thái nhận": nccStateLabel(tr), _sel: `${parent}\u0003${no}` });
    }
  }
  // Chi tiết dòng đang chọn (sel = key PO khách [+ \u0003 số PO NCC])
  const [selKey, selNcc = ""] = sel.split("\u0003"), chosen = sel ? visible.find((g) => g.key === selKey) ?? null : null;
  let detail: any = null;
  if (chosen) {
    let linked = chosen.suppliers; if (selNcc) linked = linked.filter((r) => s(r.po_number) === selNcc);
    const files = (await fetchAll("crm_po_files").catch(() => [] as Row[])).filter((x) => regKey(x.customer, x.customer_po) === chosen.key && s(x.file_link))
      .map((x) => ({ name: s(x.file_name) || s(x.supplier_po), url: s(x.file_link) }));
    const docs = (await fetchAll("crm_documents").catch(() => [] as Row[])).filter((d) => cf(d.customer) === cf(chosen.customer) && !["true", "1", "y", "yes"].includes(cf(d.deleted)) && !["true", "1", "y", "yes"].includes(cf(d.purged))
      && s(d.po_no).split(/[;,]/).some((n) => cf(n) === cf(chosen.number)))
      .map((d) => ({ label: `${s(d.doc_type)} · ${s(d.doc_no)}`, name: s(d.file_name) || "Mở file", url: d.file_id ? `https://drive.google.com/file/d/${d.file_id}/view` : "" }));
    detail = { g: chosen, linked, matching: linked.length ? matching(chosen.number, linked, tracking) : [], files, docs };
  } else if (sel && selNcc && mode === "PO NCC") {
    detail = { raw: suppliers.filter((r) => s(r.po_number) === selNcc && regKey(r.customer, r.customer_po) === selKey) };
  }
  // Panel PO NCC: tracking + file của PO NCC đang chọn
  const nccNo = selNcc || (chosen ? [...new Set(chosen.suppliers.map((r) => s(r.po_number)))].sort()[0] ?? "" : "");
  const nccPick = nccNo ? { po: nccNo, tr: tracking.find((r) => s(r.po_no) === nccNo && r.order_type === "NCC") ?? null,
    file: (await fetchAll("crm_po_files").catch(() => [] as Row[])).find((x) => s(x.supplier_po) === nccNo) ?? null } : null;
  return { all, visible, ncc, opts, detail, nccPick, nccList: [...new Set(suppliers.map((r) => s(r.po_number)).filter(Boolean))].sort() };
}

/** po_ncc_matching: mỗi PO NCC của PO khách -> SL đặt / đã nhận / còn thiếu + dòng Σ. */
function matching(po: string, sup: Row[], trk: Row[]) {
  const P = po.toUpperCase(), stOf = new Map(trk.filter((r) => s(r.order_type) === "NCC").map((r) => [s(r.po_no).toUpperCase(), r]));
  const grp = new Map<string, Row[]>();
  for (const r of sup) if (s(r.customer_po).toUpperCase() === P) { const k = s(r.po_number); (grp.get(k) ?? grp.set(k, []).get(k)!).push(r); }
  for (const [n, t] of stOf) if (n.startsWith(P + "-") && ![...grp.keys()].some((k) => k.toUpperCase() === n)) grp.set(s(t.po_no), []);
  if (!grp.size) return [];
  const out: Row[] = []; let done = 0;
  for (const [no, rows] of grp) {
    const t = stOf.get(no.toUpperCase()) ?? {}, st = s(t.status), arrived = ["Arrived", "Delivered"].includes(st);
    const q = sum(rows.map((r) => f(r.qty))), rec = sum(rows.map((r) => (arrived && s(r.qty_received) === "" ? f(r.qty) : f(r.qty_received)))), short = Math.max(q - rec, 0);
    if (rows.length && short <= 0) done++;
    out.push({ "PO khách": P, "Khách hàng": s(rows[0]?.customer), "PO NCC": no, "Nhà cung cấp": s(rows[0]?.supplier || t.partner), "SL đặt": q, "SL đã nhận": rec, "Còn thiếu": short,
      "Trạng thái": st, "Bill": s(t.awb), "Kết quả": rows.length && short <= 0 ? "✅ Đủ" : rec > 0 ? "🟡 Thiếu" : "⏳ Chưa về" });
  }
  out.push({ "PO khách": P, "PO NCC": `Σ ${grp.size} PO NCC`, "Kết quả": `${done === grp.size ? "✅" : "⚠️"} Đủ ${done}/${grp.size} PO NCC` });
  return out;
}

/** ✏️ Cập nhật số PO khách (RPC crm_rename_customer_po – đồng bộ PO khách, NCC, Tracking, chi phí, chứng từ). */
export async function renamePo(u: User, customer: string, old: string, nw: string, pw: string, ok: boolean) {
  [customer, old, nw] = [customer, old, nw].map(s);
  if (!customer || !old || !nw) throw new Error("Điền đủ khách hàng, số PO cũ và số PO final.");
  const me = await findUser(u.username);
  if (!ok || !pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Cần xác nhận và mật khẩu đúng.");
  if (nw === old) return "Số PO không đổi.";
  if (MOCK) return `MOCK: ${old} -> ${nw}`;
  const { error } = await writeDb().rpc("crm_rename_customer_po", { p_customer: customer, p_old: old, p_new: nw }); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "đổi số PO khách (web)", tbl: "db_customer_orders", detail: `${customer}: ${old} -> ${nw}` });
  return "Đã cập nhật số PO và các liên kết.";
}
