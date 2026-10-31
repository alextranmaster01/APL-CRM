// 🔗 Matching & 💲 Lưu giá mua mới vào kho – chạy đúng code app cũ qua web/api/quote_match.py (find_in_master, note_buy_options, note_similar,
// find_old_price, quote_buy_comparison). MOCK: bản rút gọn để thử giao diện.
import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { pyPost } from "./py";
import { calcLine, Line, Params } from "./quoteCalc";
import { normKey } from "./num";
import type { User } from "./auth";

export type KRow = { id?: any; item_code?: string; item_name?: string; specs?: string; supplier_name?: string; buying_price_rmb?: number; exchange_rate?: number; buy: number; date: string; leadtime?: string; customer?: string; po_no?: string };
export type MatchRes = { warning: string; match: KRow | null; opts: KRow[]; pn: { pn: string; kind: string; row: KRow; sub: string }[]; sims: { score: number; row: KRow }[]; old: { price: number; ap: number; date: string; quote_no: string } | null };

const toPy = (lines: Line[], p: Params) => lines.map((l) => { const c = calcLine(l, p); return { code: l.code, code2: l.code2 ?? "", name: l.name, specs: l.specs, supplier: l.supplier, leadtime: l.leadtime,
  rmb: c.rmb, rate: c.rmb > 0 ? c.rate : 0, buy: c.buy, manual: c.buy > 0 || c.rmb > 0 }; });

export async function matchQuote(lines: Line[], p: Params, customer: string, quoteNo: string): Promise<MatchRes[]> {
  if (MOCK) {
    const kho = await fetchAll("crm_purchases");
    return toPy(lines, p).map((l) => { const hits = kho.filter((k) => l.code && normKey(k.item_code) === normKey(l.code));
      const row = (k: Row): KRow => ({ ...k, buy: Number(k.buying_price_vnd) || 0, date: String(k.po_date ?? "") });
      if (hits.length) return { warning: hits.length > 1 ? "⚖️ Chờ xác nhận giá mua từ kho" : "", match: row(hits[0]), opts: hits.length > 1 ? hits.map(row) : [], pn: [], sims: [], old: null };
      return { warning: l.manual ? "✍️ Giá mua nhập tay" : "⚠️ Không tìm thấy data", match: null, opts: [], pn: [], sims: [], old: null }; });
  }
  const r = await pyPost("quote_match", { mode: "match", customer, quote_no: quoteNo, lines: toPy(lines, p) });
  return (await r.json()).lines;
}

export type NewBuy = { i: number; why: string; buy: number; rmb: number; rate: number; supplier: string; rec: Row };
export async function newBuyRows(lines: Line[], p: Params, customer: string): Promise<NewBuy[]> {
  if (MOCK) return toPy(lines, p).map((l, i) => ({ i, why: "🆕 Chưa có giá mua trong kho", buy: Math.round(l.buy), rmb: l.rmb, rate: l.rate, supplier: l.supplier,
    rec: { item_code: l.code || l.name, item_name: l.name, specs: l.specs, buying_price_rmb: l.rmb, exchange_rate: l.rate, buying_price_vnd: Math.round(l.buy), leadtime: l.leadtime, customer } })).filter((x) => x.buy > 0);
  const r = await pyPost("quote_match", { mode: "newbuy", customer, rate: p.rate, lines: toPy(lines, p) });
  return (await r.json()).rows;
}

export async function saveNewBuy(u: User, picks: { rec: Row; supplier: string }[], quoteNo: string) {
  if (!picks.length) throw new Error("Chưa tick dòng nào.");
  if (picks.some((x) => !String(x.supplier ?? "").trim())) throw new Error("Điền NCC cho các dòng đã tick (để biết giá này của nhà cung cấp nào).");
  const d = new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Ho_Chi_Minh" });
  const note = `Giá NCC mới ${d} – BG ${quoteNo.trim() || "(chưa số)"} (${u.username})`;
  if (MOCK) return picks.length;
  const rows: Row[] = (await (await pyPost("quote_match", { mode: "newbuy_save", note, picks })).json()).rows;
  if (rows.length) {
    const db = writeDb(), r = await db.from("crm_purchases").insert(rows); if (r.error) throw new Error(r.error.message);
    await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: `Lưu ${rows.length} giá mua mới vào kho (web)`, tbl: "crm_purchases", detail: note });
  }
  return rows.length;
}
