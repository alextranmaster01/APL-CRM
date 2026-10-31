import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { normKey, toFloat } from "./num";
import type { User } from "./auth";

// Port Dashboard Streamlit: mục tiêu doanh số (month_targets / target_progress), tỷ lệ trúng (win_rate_table, winrate_unique_logs).
const s = (v: any) => (v == null ? "" : String(v).trim());
export const qBase = (q: any) => s(q).replace(/-R\d+$/i, "");
const qRev = (q: any) => { const m = s(q).match(/-R(\d+)$/i); return m ? +m[1] : 0; };
const itemKey = (c: any, n: any = "", sp: any = "") => normKey(c) || `${normKey(n)}|${normKey(sp)}`;
const yes = (v: any) => ["true", "1", "y", "yes", "x"].includes(s(v).toLowerCase());
const cfg = (r: Row) => { let c = r.config_data ?? {}; for (let i = 0; i < 2 && typeof c === "string"; i++) { try { c = JSON.parse(c); } catch { return {}; } } return c && typeof c === "object" ? c : {}; };

export async function loadTargets(year: number): Promise<Record<number, number> | null> {
  if (MOCK) return {};
  const { data, error } = await writeDb().from("crm_sales_targets").select("*").eq("year", year);
  if (error) return null;
  return Object.fromEntries((data ?? []).filter((r) => s(r.month) !== "").map((r) => [Math.round(toFloat(r.month)), toFloat(r.target_vnd)]));
}
export function monthTargets(t: Record<number, number>) {
  const annual = toFloat(t[0]), fixed: Record<number, number> = {};
  for (let m = 1; m <= 12; m++) if (m in t) fixed[m] = toFloat(t[m]);
  const free = Array.from({ length: 12 }, (_, i) => i + 1).filter((m) => !(m in fixed));
  const rest = free.length ? Math.max(annual - Object.values(fixed).reduce((a, b) => a + b, 0), 0) / free.length : 0;
  return Object.fromEntries(Array.from({ length: 12 }, (_, i) => [i + 1, fixed[i + 1] ?? rest])) as Record<number, number>;
}
export function targetProgress(t: Record<number, number>, sales: [Date | null, number][], year: number, today: Date) {
  const mt = monthTargets(t), annual = toFloat(t[0]) || Object.values(mt).reduce((a, b) => a + b, 0);
  const by: Record<number, number> = Object.fromEntries(Array.from({ length: 12 }, (_, i) => [i + 1, 0]));
  for (const [d, a] of sales) if (d && d.getFullYear() === year) by[d.getMonth() + 1] += a;
  const ty = today.getFullYear(), cur = year === ty ? today.getMonth() + 1 : year < ty ? 12 : 1;
  const frac = year === ty ? today.getDate() / new Date(year, cur, 0).getDate() : year < ty ? 1 : 0;
  let ytd = 0, pace = mt[cur] * frac; for (let m = 1; m <= cur; m++) ytd += by[m]; for (let m = 1; m < cur; m++) pace += mt[m];
  const left = year >= ty ? 12 - cur + 1 : 0, remY = Math.max(annual - ytd, 0), pct = (a: number, b: number) => (b > 0 ? (a / b) * 100 : 0);
  return { month: cur, annual, ytd, pctYear: pct(ytd, annual), remY, mT: mt[cur], mA: by[cur], pctMonth: pct(by[cur], mt[cur]), remM: Math.max(mt[cur] - by[cur], 0),
    mPace: mt[cur] * frac, pace, diff: ytd - pace, left, need: left ? remY / left : 0, rows: Array.from({ length: 12 }, (_, i) => ({ m: i + 1, t: mt[i + 1], a: by[i + 1], p: pct(by[i + 1], mt[i + 1]) })) };
}
export async function saveTargets(u: User, year: number, annual: number, fixed: Record<number, number>) {
  if (annual <= 0 && !Object.keys(fixed).length) throw new Error("Chưa nhập mục tiêu.");
  const plan = monthTargets({ 0: annual, ...fixed }), tot = annual || Object.values(plan).reduce((a, b) => a + b, 0);
  if (MOCK) return tot;
  const db = writeDb(), now = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
  await db.from("crm_sales_targets").delete().eq("year", year);
  const { error } = await db.from("crm_sales_targets").insert([{ year, month: 0, target_vnd: tot, updated_at: now }, ...Object.entries(fixed).map(([m, v]) => ({ year, month: +m, target_vnd: v, updated_at: now }))]);
  if (error) throw new Error(error.message);
  await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "đặt mục tiêu doanh số (web)", tbl: "crm_sales_targets", detail: `${year}: ${tot}` });
  return tot;
}

export async function winRate(by: "customer" | "category" | "created_by") {
  const [logs, outs] = await Promise.all([fetchAll("crm_quotations_log"), fetchAll("crm_quote_outcomes").catch(() => [] as Row[])]);
  const oi = new Map(outs.map((r) => [`${s(r.customer).toLowerCase()}|${qBase(r.quote_no)}|${s(r.item_key)}`, r]));
  const uniq: Row[] = [], dups: Row[] = [], excl: Row[] = [], seen = new Map<string, Row>();
  for (const r of logs) {
    if (yes(r.winrate_excluded) || (cfg(r) as any)._winrate_excluded) { excl.push(r); continue; }
    const c = s(r.customer).toLowerCase(), q = s(r.quote_no), it = itemKey(r.item_code, r.item_name, r.specs), o = oi.get(`${c}|${qBase(q)}|${it}`) ?? {};
    const sig = [c, q, it, normKey(r.specs), toFloat(r.qty), toFloat(r.unit_price), toFloat(r.total_price_vnd), s(o.po_no)].join("¦");
    if (q && seen.has(sig)) dups.push({ ...r, _kept: seen.get(sig)!.winrate_row_id ?? seen.get(sig)!.id, _po: o.po_no }); else { seen.set(sig, r); uniq.push(r); }
  }
  const q = uniq.filter((h) => !s(h.history_id).startsWith("IMP-") && s(h.quote_no)), latest = new Map<string, number>();
  for (const h of q) { const k = `${s(h.customer).toLowerCase()}|${qBase(h.quote_no)}`; latest.set(k, Math.max(latest.get(k) ?? 0, qRev(h.quote_no))); }
  const agg = new Map<string, Row>();
  for (const h of q) {
    const k = `${s(h.customer).toLowerCase()}|${qBase(h.quote_no)}`; if (qRev(h.quote_no) !== latest.get(k)) continue;
    const o = oi.get(`${k}|${itemKey(h.item_code, h.item_name, h.specs)}`), g = s(h[by]) || "(không rõ)";
    const a: Row = agg.get(g) ?? { g, bao: 0, win: 0, lost: 0, wait: 0, val: 0 }; a.bao++;
    const st = s(o?.status); if (st === "won") { a.win++; a.val += toFloat(h.total_price_vnd); } else if (st === "lost") a.lost++; else a.wait++; agg.set(g, a);
  }
  const rows = [...agg.values()].map((a): Row => ({ ...a, rate: a.win + a.lost ? Math.round((a.win / (a.win + a.lost)) * 1000) / 10 : null })).sort((a, b) => b.bao - a.bao);
  const lost = new Map<string, number>(); for (const o of outs) if (s(o.status) === "lost") { const k = s(o.reason) || "(không ghi)"; lost.set(k, (lost.get(k) ?? 0) + 1); }
  return { rows, dups, excl, lost: [...lost.entries()].sort((a, b) => b[1] - a[1]) };
}
export async function setExcluded(u: User, ids: number[], excluded: boolean) {
  if (!ids.length) throw new Error("Chưa chọn lượt.");
  if (MOCK) return;
  const { error } = await writeDb().rpc("crm_set_winrate_excluded", { p_ids: ids, p_excluded: excluded, p_actor: u.username }); if (error) throw new Error(error.message);
}
