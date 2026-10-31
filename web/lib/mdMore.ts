import "server-only";
import * as XLSX from "xlsx";
import { fetchAll, MOCK, writeDb } from "./db";
import { pyPost } from "./py";
import { normKey } from "./num";
import type { User } from "./auth";

// Cấp mã kín từ Excel (plan_partner_codes của app cũ), Gán Sales (RPC crm_assign_sales_batch), Telegram gửi thử.
const s = (v: any) => (v == null ? "" : String(v).trim());
const audit = (u: User, action: string, tbl: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl, detail: detail.slice(0, 500) });

export async function applyCodes(u: User, file: File, kind: "KH" | "NCC", ow: boolean, cr: boolean) {
  if (!file?.size) throw new Error("Chưa chọn file."); if (MOCK) return "MOCK: cấp mã.";
  const [table, col] = kind === "KH" ? ["crm_customers", "cust_code"] : ["crm_suppliers", "supp_code"];
  const rows = (await fetchAll(table)).map((r) => ({ id: r.id, short_name: r.short_name, eng_name: r.eng_name, vn_name: r.vn_name, [col]: r[col] }));
  const reg = (await fetchAll("crm_code_registry")).filter((r) => s(r.kind) === kind);
  const owners: Record<string, string> = Object.fromEntries(reg.map((r) => [s(r.code).toUpperCase(), s(r.owner)]));
  for (const r of rows) if (s(r[col])) owners[s(r[col]).toUpperCase()] = s(r.short_name);
  const taken = [...new Set([...reg.map((r) => s(r.code).toUpperCase()), ...rows.map((r) => s(r[col]).toUpperCase())])].filter(Boolean);
  const { plan, errors, notes } = await (await pyPost("md", { op: "codes", file: Buffer.from(await file.arrayBuffer()).toString("base64"), rows, kind, taken, owners, ow, cr })).json();
  if (errors.length) throw new Error("File có lỗi (chưa ghi gì): " + errors.slice(0, 10).join(" · "));
  const todo = plan.filter((p: any) => p.action === "cấp mã" || /^(đổi|tạo)/.test(p.action));
  const have = new Set(taken), newReg = todo.filter((p: any) => !reg.some((r) => s(r.code).toUpperCase() === p.new)).map((p: any) => ({ code: p.new, kind, owner: p.short_name }));
  if (newReg.length) { const { error } = await writeDb().from("crm_code_registry").insert(newReg); if (error) throw new Error(error.message); }
  const creates = todo.filter((p: any) => p.id == null).map((p: any) => ({ short_name: p.short_name, eng_name: p.company, vn_name: p.company, [col]: p.new }));
  if (creates.length) { const { error } = await writeDb().from(table).insert(creates); if (error) throw new Error(error.message); }
  for (const p of todo) if (p.id != null) { const { error } = await writeDb().from(table).update({ [col]: p.new }).eq("id", p.id); if (error) throw new Error(error.message); }
  void have;
  const msg = `Đã áp dụng mã kín cho ${todo.length} mục (tạo mới ${creates.length}).` + (notes.length ? " " + notes.join(" ") : "");
  await audit(u, "Cấp mã kín từ Excel (web)", table, msg); return msg;
}

export async function salesNames() {
  return Object.fromEntries((await fetchAll("crm_users")).filter((u) => ["Sales", "Giám đốc"].includes(s(u.role)) && s(u.active || "Y").toUpperCase() !== "N").map((u) => [s(u.username), s(u.full_name) || s(u.username)]));
}
export const assignments = () => fetchAll("crm_sales_assignments").catch(() => []);
export function salesOf(as: any[], cust: string, d = new Date().toISOString().slice(0, 10)) {
  const p = as.filter((a) => normKey(a.customer) === normKey(cust) && s(a.from_date) && s(a.from_date).slice(0, 10) <= d && (!s(a.to_date) || s(a.to_date).slice(0, 10) >= d));
  return p.sort((a, b) => s(a.from_date).localeCompare(s(b.from_date))).pop()?.sales_user ?? "";
}
async function saveAssign(u: User, rows: { customer: string; sales_user: string; effective_date: string }[]) {
  const { data, error } = await writeDb().rpc("crm_assign_sales_batch", { p_rows: rows, p_actor: u.username }); if (error) throw new Error(error.message); return data;
}
export async function assignSales(u: User, custs: string[], who: string, eff: string) {
  if (!custs.length) throw new Error("Chọn khách hàng."); if (!who) throw new Error("Chọn Sales."); if (MOCK) return "MOCK.";
  const n = await saveAssign(u, custs.map((customer) => ({ customer, sales_user: who, effective_date: eff })));
  await audit(u, "gán sales (web)", "crm_sales_assignments", `${who}: ${custs.join(", ")} từ ${eff}`); return `Đã xử lý ${custs.length} khách, ${n ?? 0} thay đổi.`;
}
export async function importAssign(u: User, file: File, defDate: string) {
  if (!file?.size) throw new Error("Chưa chọn file.");
  const wb = XLSX.read(Buffer.from(await file.arrayBuffer()), { type: "buffer", raw: false }); const data = XLSX.utils.sheet_to_json<Record<string, any>>(wb.Sheets[wb.SheetNames[0]], { defval: "", raw: false });
  const cols = Object.keys(data[0] ?? {}), col = (al: string[]) => cols.find((c) => al.some((a) => normKey(a) === normKey(c)));
  const cc = col(["Customer", "Khách hàng", "Khách", "Mã khách hàng", "cust_code", "short_name"]), sc = col(["Sales", "Sales phụ trách", "sales_user", "username", "Người phụ trách"]), dc = col(["Effective date", "Áp dụng từ ngày", "from_date", "Ngày áp dụng"]);
  if (!cc || !sc) throw new Error("File cần cột Customer (Khách hàng) và Sales (username hoặc tên Sales).");
  const names = await salesNames(), cm = new Map<string, Set<string>>(), sm = new Map<string, Set<string>>();
  const add = (m: Map<string, Set<string>>, k: string, v: string) => { if (normKey(k)) m.set(normKey(k), new Set([...(m.get(normKey(k)) ?? []), v])); };
  for (const c of await fetchAll("crm_customers")) { add(cm, c.short_name, s(c.short_name)); add(cm, c.cust_code, s(c.short_name)); }
  for (const [un, fn] of Object.entries(names)) { add(sm, un, un); add(sm, fn, un); }
  const rows: any[] = [], errs: string[] = [], seen = new Map<string, string>();
  data.forEach((r, i) => { const rc = s(r[cc]), rs = s(r[sc]); if (!rs) return; const line = i + 2;
    const ch = [...(cm.get(normKey(rc)) ?? [])], us = rs in names ? [rs] : [...(sm.get(normKey(rs)) ?? [])];
    const raw = dc ? s(r[dc]) : "", m = raw.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/), eff = raw ? (m ? `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}` : /^\d{4}-\d{2}-\d{2}/.test(raw) ? raw.slice(0, 10) : "") : defDate;
    if (ch.length !== 1) return errs.push(`Dòng ${line}: khách không có hoặc không duy nhất: ${rc}`); if (us.length !== 1) return errs.push(`Dòng ${line}: Sales không có hoặc không duy nhất: ${rs}`); if (!eff) return errs.push(`Dòng ${line}: ngày không hợp lệ: ${raw}`);
    const rec = { customer: ch[0], sales_user: us[0], effective_date: eff }, k = JSON.stringify(rec);
    if (seen.has(ch[0])) { if (seen.get(ch[0]) !== k) errs.push(`Dòng ${line}: khách ${ch[0]} bị gán nhiều Sales/ngày khác nhau.`); return; } seen.set(ch[0], k); rows.push(rec); });
  if (errs.length) throw new Error("Chưa lưu (file có lỗi): " + errs.slice(0, 10).join(" · "));
  if (!rows.length) throw new Error("File không có dòng gán Sales."); if (MOCK) return `MOCK: ${rows.length} khách.`;
  const n = await saveAssign(u, rows); await audit(u, "import gán sales (web)", "crm_sales_assignments", `${rows.length} khách; ${n ?? 0} thay đổi`);
  return `Đã xử lý ${rows.length} khách, ${n ?? 0} thay đổi; giữ nguyên lịch sử.`;
}

export const tgReady = () => !!(process.env.TELEGRAM_BOT_TOKEN && process.env.TELEGRAM_CHAT_ID);
export async function tgTest(u: User) {
  if (!tgReady()) throw new Error("Chưa cài TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID trên Vercel."); if (MOCK) return "MOCK.";
  const t = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 16).replace("T", " ");
  const r = await fetch(`https://api.telegram.org/bot${process.env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: process.env.TELEGRAM_CHAT_ID, text: `✅ CRM kết nối Telegram OK · ${t} · gửi bởi ${u.full_name}` }) });
  if (!r.ok) throw new Error(`Gửi KHÔNG được: ${(await r.text()).slice(0, 200)}`); return "Đã gửi – xem nhóm Telegram.";
}

// Gợi ý gắn SKU cho giá mua Kho chưa có mã (Python difflib như app cũ) + gắn mã đã xác nhận.
export async function skuSugg() {
  if (MOCK) return [];
  const items = (await fetchAll("crm_items")).map((i) => ({ sku: i.sku, item_name: i.item_name, specs: i.specs }));
  const buys = (await fetchAll("crm_purchases")).filter((b) => !s(b.sku)).map((b) => ({ id: b.id, item_code: b.item_code, item_name: b.item_name, specs: b.specs }));
  if (!items.length || !buys.length) return [];
  return (await (await pyPost("md", { op: "sugg", items, buys })).json()).rows as { id: number; ok: boolean; buy: string; specs: string; sku: string; name: string; score: number }[];
}
export async function linkSku(u: User, picks: { id: number; sku: string }[]) {
  const valid = new Set((await fetchAll("crm_items")).map((i) => s(i.sku).toUpperCase())), ok = picks.filter((p) => valid.has(p.sku.trim().toUpperCase()));
  if (!ok.length) throw new Error("Chưa có dòng xác nhận với mã hợp lệ."); if (MOCK) return "MOCK.";
  for (const p of ok) { const { error } = await writeDb().from("crm_purchases").update({ sku: p.sku.trim().toUpperCase() }).eq("id", p.id); if (error) throw new Error(error.message); }
  await audit(u, "Gắn mã chuẩn cho giá mua (web)", "crm_purchases", `${ok.length} dòng`); return `Đã gắn mã chuẩn cho ${ok.length} dòng giá mua.`;
}
// Bản tổng hợp sáng (tg_digest của app cũ) – xem trước / gửi Telegram ngay.
export async function tgDigestText() {
  if (MOCK) return "☀️ TỔNG HỢP CRM (MOCK)";
  const [tracking, follow, payments, tasks, projects, issues] = await Promise.all(["crm_tracking", "crm_po_follow", "crm_payments", "crm_project_tasks", "crm_projects", "crm_issues"].map((t) => fetchAll(t).catch(() => [])));
  return (await (await pyPost("md", { op: "digest", data: { tracking, follow, payments, tasks, projects, issues }, today: new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10) })).json()).text as string;
}
export async function tgDigestSend(u: User) {
  if (!tgReady()) throw new Error("Chưa cài TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID trên Vercel."); const text = await tgDigestText(); if (MOCK) return "MOCK.";
  const r = await fetch(`https://api.telegram.org/bot${process.env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: process.env.TELEGRAM_CHAT_ID, text, parse_mode: "HTML", disable_web_page_preview: true }) });
  if (!r.ok) throw new Error(`Gửi KHÔNG được: ${(await r.text()).slice(0, 200)}`);
  await audit(u, "Gửi tổng hợp Telegram (web)", "", text.slice(0, 200)); return "Đã gửi bản tổng hợp – xem nhóm Telegram.";
}
