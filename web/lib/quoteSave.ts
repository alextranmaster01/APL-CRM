import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { canPage } from "./roles";
import { fmtDate, parseDate } from "./today";
import { normKey, toFloat } from "./num";
import { Line, Params } from "./quoteCalc";
import { fullData, planSave, qBase, qRev, quoteRecords, FORMULA_COLS, type RecIn } from "./quoteRecs";
import type { User } from "./auth";

// Lưu báo giá = cùng bảng / cột / luật số -R như nút "LƯU LỊCH SỬ" của Streamlit (phần tính ở quoteRecs.ts, có test so khớp Python).
const sb = writeDb;
const s = (v: any) => (v == null ? "" : String(v).trim());
const base = qBase;
export { fullData, planSave };

export type QuoteIn = RecIn;
export async function saveQuote(u: User, q: QuoteIn): Promise<{ no: string; status: "new" | "rev" | "same"; n: number }> {
  if (!canPage(u.role, "Báo giá")) throw new Error("Không có quyền báo giá.");
  const customer = s(q.customer), quoteNo = s(q.quoteNo);
  if (!customer) throw new Error("Chọn khách!");
  if (!quoteNo) throw new Error("Nhập Số Báo Giá trước khi lưu!");
  const custs = (await fetchAll("crm_customers")).filter((r) => s(r.short_name).toUpperCase() === customer.toUpperCase());
  if (custs.length !== 1 || !s(custs[0].cust_code)) throw new Error("Khách thiếu mã nội bộ hoặc tên khách bị trùng. Bổ sung Master Data trước khi lưu.");
  const custCode = s(custs[0].cust_code);
  if (q.stockOrigin) {
    if (s(q.stockOrigin.customer).toUpperCase() !== customer.toUpperCase() || !s(q.stockOrigin.po)) throw new Error("Nguồn PO kho không khớp khách đang báo giá.");
    if (!q.stockOrigin.ids.length || new Set(q.stockOrigin.ids).size !== q.stockOrigin.ids.length) throw new Error("Danh sách ID item kho không hợp lệ.");
  }
  const hid = `${customer}_${Math.floor(Date.now() / 1000)}_${Math.random().toString(16).slice(2, 8)}`;
  const today = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
  const all = quoteRecords({ ...q, customer, quoteNo, custCode }, u.username, hid, today);
  if (!all.length) throw new Error("Chưa có dòng hàng nào.");
  if (all.some((r) => r.qty <= 0)) throw new Error("Có dòng số lượng ≤ 0.");
  if (all.some((r) => r._bad)) throw new Error("Có ô công thức lỗi hoặc thiếu tỷ giá RMB – sửa trước khi lưu.");
  const recs: Row[] = all.map(({ _bad, ...r }) => r);
  const logs = await fetchAll("crm_quotations_log");
  const taken = [...new Set(logs.filter((h) => s(h.quote_no) === quoteNo && s(h.customer) !== customer && !s(h.history_id).startsWith("IMP-")).map((h) => s(h.customer)))];
  if (taken.length) throw new Error(`Số báo giá ${quoteNo} đã dùng cho khách ${taken.join(", ")} – đổi số khác.`);
  const [no, prev] = planSave(quoteNo, customer, recs, logs);
  const linkOrigin = async (savedNo: string, historyId: string) => {
    if (!q.stockOrigin || MOCK) return;
    const { error } = await sb().rpc("crm_link_stock_to_quote", {
      p_customer: customer, p_po: q.stockOrigin.po, p_quote: savedNo, p_history: historyId,
      p_stock_ids: q.stockOrigin.ids, p_actor: u.username,
    });
    if (error) throw new Error(`Báo giá đã lưu nhưng liên kết PO kho chưa hoàn tất: ${error.message}. Mở lại báo giá từ PO và bấm Lưu để thử liên kết lại.`);
  };
  if (!no) {
    if (q.stockOrigin) {
      const historical = logs.filter((x) => s(x.quote_no) === prev && s(x.customer) === customer).sort((a, b) => s(a.history_id).localeCompare(s(b.history_id)));
      const history = s(historical.at(-1)?.history_id);
      if (!history) throw new Error("Không tìm thấy lịch sử để liên kết PO kho.");
      await linkOrigin(prev, history);
    }
    return { no: prev, status: "same", n: 0 };
  }
  recs.forEach((r) => (r.quote_no = no));
  if (!MOCK) {
    const { error } = await sb().from("crm_quotations_log").insert(recs);
    if (error) throw new Error(error.message);
    await linkOrigin(no, hid);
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
  const rows = (await fetchAll("crm_quotations_log")).filter((h) => qBase(h.quote_no) === qBase(no) && (!customer || s(h.customer) === s(customer)) && !s(h.history_id).startsWith("IMP-"));
  if (!rows.length) return null;
  const latest = [...new Set(rows.map((r) => s(r.quote_no)))].sort((a, b) => qRev(b) - qRev(a))[0];
  const candidates = rows.filter((r) => s(r.quote_no) === latest);
  const hid = candidates.map((r) => s(r.history_id)).sort().pop()!, mine = candidates.filter((r) => s(r.history_id) === hid);
  let cfg: any = {}; try { cfg = JSON.parse(s(mine[0].config_data) || "{}"); } catch {}
  const st = (v: any) => (v == null || v === 0 || v === "0" ? "" : String(v));
  const full: Row[] = Array.isArray(cfg.full_data) && cfg.full_data.length ? cfg.full_data : [];
  const lines: Line[] = full.length ? full.map((r) => ({ code: s(r["Item code"]), code2: s(r["Item code 2"]), name: s(r["Item name"]), specs: s(r.Specs), unit: s(r["ĐVT"]), supplier: s(r.Supplier), leadtime: s(r.Leadtime),
      category: s(r["Loại hàng"]), qty: String(r["Q'ty"] ?? 1), rmb: st(r["Buying price(RMB)"]), rate: st(r["Exchange rate"]), buyVnd: toFloat(r["Buying price(RMB)"]) ? "" : st(r["Buying price(VND)"]),
      ap: st(r["AP price(VND)"]), price: st(r["Unit price(VND)"]), tax: s(r["Thuế NK %"]), vatPct: s(r["VAT %"]), end: s(r["End user %"]), buyer: s(r["Buyer %"]), mgmt: s(r["Quản lý %"]), pay: s(r["Payback %"]),
      ...(s(r["Ship/dòng"]) ? { ship: s(r["Ship/dòng"]) } : {}), ...withFormulas(r) }))
    : mine.map((r) => ({ code: s(r.item_code), name: s(r.item_name), specs: s(r.specs), unit: "", supplier: s(r.supplier_name), leadtime: s(r.leadtime), category: s(r.category),
      qty: String(r.qty ?? 1), rmb: st(r.buying_price_rmb), rate: st(r.exchange_rate), buyVnd: toFloat(r.buying_price_rmb) ? "" : st(r.buying_price_vnd), ap: st(r.ap_price_vnd),
      price: st(r.unit_price), tax: s(r.import_tax_pct), vatPct: s(r.vat_pct), end: s(r.end_user_pct), buyer: s(r.buyer_pct), mgmt: s(r.management_fee_pct), pay: s(r.payback_pct) }));
  const p = cfg.params ?? {};
  const params = Object.fromEntries(Object.keys({ end: 0, buy: 0, tax: 0, vat: 0, pay: 0, mgmt: 0, trans: 0, rate: 0, cit: 20, round_step: 0 }).map((k) => [k, toFloat(p[k], k === "cit" ? 20 : 0)])) as Params;
  return { customer: s(mine[0].customer), date: fmtDate(mine[0].date), iso: (() => { const d = parseDate(mine[0].date); return d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` : ""; })(), quoteNo: latest, entity: s(cfg.entity), warranty: s(cfg.warranty), params, lines, service: cfg.quote_type === "service" };
}

/** Công thức ô đã lưu (__formulas, chung với Streamlit) -> đưa lại vào ô để mở báo giá cũ vẫn còn liên kết như Excel. */
const withFormulas = (r: Row) => { const f = r.__formulas && typeof r.__formulas === "object" ? r.__formulas : {};
  return Object.fromEntries(FORMULA_COLS.filter(([, c]) => s(f[c]).startsWith("=") && !(c === "Unit price(VND)" && s(f[c]).replace(/\s+/g, "").toUpperCase() === "=AP" && !r.__explicit_unit_formula)).map(([k, c]) => [k, s(f[c])])) as Partial<Line>; };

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

/** PO khách (user 01/11): item của báo giá KHÔNG có trong PO -> TRƯỢT tự động ("Không có trong PO …"). Chỉ item chưa có kết quả;
 *  PO đợt sau có item đó -> recordOutcome ghi lại TRÚNG. Giống record_quote_wins (Streamlit). */
export async function autoLost(u: User, no: string, customer: string, poNo: string, poLines: { code: string; name: string; specs: string }[]) {
  const q = await loadQuote(no, customer); if (!q || MOCK) return 0;
  const have = await outcomesFor(no, customer), hit = new Set<string>();
  for (const l of poLines) [itemKey(l.code, l.name, l.specs), normKey(l.code), normKey(l.name)].forEach((k) => k && hit.add(k));
  const now = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).slice(0, 16);
  const recs = q.lines.map((l) => ({ l, k: itemKey(l.code, l.name, l.specs) }))
    .filter(({ l, k }) => !have[k] && !hit.has(k) && !hit.has(normKey(l.code)) && !(normKey(l.name) && hit.has(normKey(l.name))))
    .map(({ l, k }) => ({ quote_no: base(no), quote_rev: no, customer, item_key: k, item_code: l.code, item_name: l.name, status: "lost", reason: "Khác",
      note: `Không có trong PO ${poNo} (tự động)`, po_no: "", qty: 0, updated_by: u.username, updated_at: now }));
  if (recs.length) { const { error } = await sb().from("crm_quote_outcomes").insert(recs); if (error) throw new Error(error.message); }
  return recs.length;
}

