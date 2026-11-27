import "server-only";
import { storeSupplierPo } from "./poFile";
import { createHash, randomInt, randomUUID } from "crypto";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { normKey, toFloat } from "./num";
import { calcLine, Line, Params } from "./quoteCalc";
import { autoLost, fullData, recordOutcome } from "./quoteSave";
import { ORDER_WAIT } from "./today";
import type { User } from "./auth";
import { missingLogoDecl } from "./poLogo";

// Port "✅ XÁC NHẬN PO" (save_customer_po + create_supplier_pos + save_cost) – bỏ phần file Drive (làm ở app cũ khi cần).
const s = (v: any) => (v == null ? "" : String(v).trim());
const PN_ALPHA = "23456789ABCDEFGHJKLMNPQRSTUVWXY";
const PN_SEQ_RE = /^([A-Z][A-Z0-9]{1,7})-([A-Z2-9]{5})-(\d{1,2})-(\d{1,2})$/;
const vnNow = () => new Date(Date.now() + 7 * 36e5);
const ddmmyyyy = (d: Date) => `${String(d.getUTCDate()).padStart(2, "0")}/${String(d.getUTCMonth() + 1).padStart(2, "0")}/${d.getUTCFullYear()}`;
export function leadtimeDays(v: any) {
  const t = s(v).toLowerCase();
  if (!t || ["ex-stock", "exstock", "sẵn", "san hang", "in stock", "có sẵn"].some((w) => t.includes(w))) return 0;
  const nums = (t.match(/\d+(?:[.,]\d+)?/g) ?? []).map((x) => parseFloat(x.replace(",", ".")));
  if (!nums.length) return 0;
  let n = Math.max(...nums);
  if (/week|wk|tuần|tuan/.test(t)) n *= 7; else if (/month|tháng|thang/.test(t)) n *= 30;
  return Math.round(n);
}
const addDays = (d: Date, n: number) => new Date(d.getTime() + n * 864e5);
const eta = (lt: any) => ddmmyyyy(addDays(vnNow(), leadtimeDays(lt)));
const maxEta = (lts: any[]) => ddmmyyyy(addDays(vnNow(), Math.max(0, ...lts.map(leadtimeDays))));
const followKey = (r: Row, n: number) => createHash("sha1").update([normKey(r.po_no), normKey(r.customer), s(r.po_date), normKey(r.item_code), normKey(r.item_name), String(n)].join("|")).digest("hex").slice(0, 20);

export type PoLine = Line;
export type PoIn = { poNo: string; customer: string; quoteNo: string; params: Params; lines: PoLine[]; salesOnly?: boolean; nccOnly?: boolean; poDate?: string; overwrite?: boolean; srcQuotes?: string[] };

async function upsertTracking(po: string, partner: string, type: "KH" | "NCC", status: string, e: string) {
  const ex = (await fetchAll("crm_tracking")).find((r) => s(r.po_no).toUpperCase() === po.toUpperCase());
  if (ex) await writeDb().from("crm_tracking").update({ eta: e, partner }).eq("po_no", ex.po_no);
  else await writeDb().from("crm_tracking").insert({ po_no: po, partner, status, order_type: type, last_update: ddmmyyyy(vnNow()), eta: e, created_ts: new Date().toISOString().slice(0, 19) });
}

export async function withPoSaveLock<T>(u: User, save: () => Promise<T>): Promise<T> {
  if (MOCK) return save();
  const table = () => writeDb().from("crm_save_locks"), owner = randomUUID();
  const now = new Date();
  const expired = await table().delete().eq("lock_key", "po").lt("expires_at", now.toISOString());
  if (expired.error && ["42P01", "PGRST205"].includes(expired.error.code)) return save();
  if (expired.error) throw new Error(expired.error.message);
  const { error } = await table().insert({ lock_key: "po", owner, holder: u.username, expires_at: new Date(now.getTime() + 90_000).toISOString() });
  if (error) throw new Error(error.code === "23505" ? "Đang có người lưu PO. Vui lòng thử lại sau vài giây." : error.message);
  try { return await save(); }
  finally { await table().delete().eq("lock_key", "po").eq("owner", owner).then(() => undefined, () => undefined); }
}

export async function confirmPo(u: User, q: PoIn) {
  return withPoSaveLock(u, () => confirmPoUnlocked(u, q));
}

async function confirmPoUnlocked(u: User, q: PoIn) {
  const po = s(q.poNo), cust = s(q.customer), lines = q.lines.filter((l) => l.code || l.name);
  if (!po) throw new Error("Thiếu số PO khách hàng.");
  if (!cust) throw new Error("Chưa chọn khách hàng.");
  if (!lines.length) throw new Error("PO chưa có dòng hàng.");
  const invalidReplacement = lines.findIndex((l) => s(l.replacement).startsWith("="));
  if (!q.salesOnly && invalidReplacement >= 0) throw new Error(`Tên quy đổi tại dòng ${invalidReplacement + 1} phải là mã hàng.`);
  const miss = lines.map((l, i) => (s(l.supplier) ? 0 : i + 1)).filter(Boolean);
  if (miss.length && !q.salesOnly) throw new Error(`Thiếu nhà cung cấp tại dòng ${miss.join(", ")}.`);
  const mLd = missingLogoDecl(lines);   // Chỉ lưu doanh số (PO cũ) không bắt
  if (mLd.length && !q.salesOnly) throw new Error(`Dòng ${mLd.join(", ")} chưa ghi Logo / Khai báo. Chọn ở cột Logo, Khai báo hoặc ô 'áp cho cả PO'.`);
  const calc = lines.map((l) => calcLine(l, q.params)), today = ddmmyyyy(vnNow()), iso = vnNow().toISOString().slice(0, 10);
  // Ngày PO (Quản lý PO › Nhập PO mới): doanh số tính theo ngày trên PO khách
  const pd = /^\d{4}-\d{2}-\d{2}$/.test(s(q.poDate)) ? s(q.poDate) : iso, poDay = `${pd.slice(8, 10)}/${pd.slice(5, 7)}/${pd.slice(0, 4)}`;
  const same = (r: Row, f: string) => s(r[f]).toUpperCase() === po.toUpperCase() && s(r.customer).toLowerCase() === cust.toLowerCase();
  const asg = (await fetchAll("crm_sales_assignments").catch(() => [])).filter((a) => normKey(a.customer) === normKey(cust) && s(a.from_date) <= iso && (!s(a.to_date) || iso <= s(a.to_date)));
  const owner = s(asg[asg.length - 1]?.sales_user);
  // Reject cross-customer reuse before any write, even when overwrite was selected.
  const customerOrders = await fetchAll("db_customer_orders");
  const collisions = [...new Set(customerOrders.filter((r) =>
    s(r.po_number).toUpperCase() === po.toUpperCase() && normKey(r.customer) !== normKey(cust)
  ).map((r) => s(r.customer)).filter(Boolean))];
  if (collisions.length) throw new Error(
    `Số PO ${po} đã được khách hàng khác sử dụng: ${collisions.join(", ")}. Không thể tạo hoặc ghi đè; hãy kiểm tra số PO.`
  );
  if (q.overwrite === false && customerOrders.some((r) => same(r, "po_number")))
    throw new Error("PO đã tồn tại – tick 'Ghi đè' nếu muốn lưu lại.");
  // tính trước số PO NCC (giữ mã đơn chung khi lưu lại)
  const allSup = await fetchAll("db_supplier_orders"), olds = allSup.filter((r) => same(r, "customer_po"));
  const keep = new Map(olds.filter((r) => s(r.po_number)).map((r) => [s(r.supplier).toUpperCase(), s(r.po_number)]));
  const taken = new Set([...allSup.map((r) => s(r.po_number).toUpperCase()), ...(await fetchAll("crm_tracking")).map((r) => s(r.po_no).toUpperCase())]);
  const cores = new Set([...taken].map((x) => x.match(PN_SEQ_RE)?.[2]).filter(Boolean));
  let core = [...keep.values()].map((v) => v.toUpperCase().match(PN_SEQ_RE)?.[2]).find(Boolean);
  while (!core) { const c = Array.from({ length: 5 }, () => PN_ALPHA[randomInt(PN_ALPHA.length)]).join(""); if (!cores.has(c)) core = c; }
  const sups = new Map((await fetchAll("crm_suppliers")).map((r) => [s(r.short_name).toUpperCase(), r]));
  const groups = new Map<string, number[]>(); lines.forEach((l, i) => { const k = s(l.supplier).toUpperCase(); groups.set(k, [...(groups.get(k) ?? []), i]); });
  const names = [...groups.keys()].sort(), plan = names.map((sup, i) => {
    const code = s(sups.get(sup)?.supp_code).toUpperCase() || sup.replace(/[^A-Z0-9]/g, "").slice(0, 6) || "NCC", old = keep.get(sup) ?? "";
    return { sup, old, no: old && !PN_SEQ_RE.test(old.toUpperCase()) ? old : `${code}-${core}-${i + 1}-${names.length}`, idx: groups.get(sup)! };
  });
  if (MOCK) return { po, ncc: q.salesOnly ? [] : plan.map((p) => `${p.sup}: ${p.no}`) };
  const db = writeDb(), chk = (r: { error: any }) => { if (r.error) throw new Error(r.error.message); };
  // insert bỏ has_logo/customs_method nếu DB chưa chạy sql/PO_LOGO_KHAI_BAO.sql (giống db_insert Streamlit)
  const ins = async (t: string, rows: Row[]) => { let r = await db.from(t).insert(rows);
    if (r.error && /has_logo|customs_method/.test(r.error.message)) r = await db.from(t).insert(rows.map(({ has_logo, customs_method, ...x }) => x));
    chk(r); };
  const ld = (l: Line) => ({ has_logo: s(l.logo), customs_method: s(l.customs) });
  // 1. PO khách (ghi đè) – bỏ qua khi chỉ Đặt hàng NCC
  if (!q.nccOnly) {
  const oldC = (await fetchAll("db_customer_orders")).filter((r) => same(r, "po_number")).map((r) => r.id).filter((x) => x != null);
  if (oldC.length) chk(await db.from("db_customer_orders").delete().in("id", oldC));
  await ins("db_customer_orders", lines.map((l, i) => ({ ...ld(l), po_number: po, customer: cust, order_date: poDay, item_code: l.code, item_name: l.name, specs: l.specs,
    qty: calc[i].qty, unit_price: calc[i].unit, total_price: calc[i].total, eta: eta(l.leadtime), category: l.category, created_by: u.username, quote_ref: s(q.quoteNo) || s(q.srcQuotes?.[i]), sales_owner: owner })));
  if (q.quoteNo) await recordOutcome(u, q.quoteNo, cust, lines.map((l, i) => ({ code: l.code, name: l.name, specs: l.specs, qty: calc[i].qty })), true, po, "", "").catch(() => {});
  else for (const qn of new Set((q.srcQuotes ?? []).filter(Boolean)))   // dòng khớp báo giá cũ -> ghi TRÚNG cho báo giá đó
    await recordOutcome(u, qn, cust, lines.flatMap((l, i) => (q.srcQuotes![i] === qn ? [{ code: l.code, name: l.name, specs: l.specs, qty: calc[i].qty }] : [])), true, po, "", "").catch(() => {});
  // item báo giá không có trong PO -> TRƯỢT tự động (ghi rõ PO)
  for (const qn of new Set([s(q.quoteNo), ...(q.srcQuotes ?? []).map(s)].filter(Boolean))) await autoLost(u, qn, cust, po, lines).catch(() => 0);
  if (q.salesOnly) { await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: `Lưu PO ${po} chỉ doanh số (web)`, tbl: "db_customer_orders", detail: `${cust} · ${lines.length} dòng` }); return { po, ncc: [] }; }
  await upsertTracking(po, cust, "KH", "Waiting", maxEta(lines.map((l) => l.leadtime)));
  // đếm ngược giao hàng (follow_from_crm_po + follow_sync: chỉ thêm dòng mới, giữ trạng thái dòng cũ)
  const have = new Set((await fetchAll("crm_po_follow").catch(() => [])).map((r) => s(r.follow_key))), seen = new Map<string, number>();
  const fl = lines.map((l, i) => { const r: Row = { source: "CRM", sheet: "", po_no: po, customer: cust, po_date: pd, deadline: addDays(vnNow(), leadtimeDays(l.leadtime) || 30).toISOString().slice(0, 10),
    item_code: s(l.code), item_name: s(l.name), qty: calc[i].qty, unit: "", unit_price: calc[i].unit, amount: calc[i].total, note: "" };
    const k0 = followKey(r, 0), n = seen.get(k0) ?? 0; seen.set(k0, n + 1); r.follow_key = followKey(r, n); return r; }).filter((r) => !have.has(r.follow_key));
  if (fl.length) await db.from("crm_po_follow").insert(fl.map((r) => ({ ...r, status: "open" })));
  }
  // 2. PO NCC
  const oldS = olds.map((r) => r.id).filter((x) => x != null);
  if (oldS.length) chk(await db.from("db_supplier_orders").delete().in("id", oldS));
  for (const p of plan) {
    if (p.old && p.old.toUpperCase() !== p.no) await db.from("crm_tracking").update({ po_no: p.no }).eq("po_no", p.old);
    const recs = p.idx.map((i) => ({ ...ld(lines[i]), po_number: p.no, customer_po: po, customer: cust, supplier: p.sup, order_date: today, item_code: lines[i].code,
      item_name: lines[i].name, specs: lines[i].specs, qty: calc[i].qty, buying_price_rmb: calc[i].rmb, total_rmb: calc[i].rmb * calc[i].qty, exchange_rate: calc[i].rate,
      buying_price_vnd: calc[i].buy, total_vnd: calc[i].btotal, leadtime: s(lines[i].leadtime), eta: eta(lines[i].leadtime) }));
    await ins("db_supplier_orders", recs);
    const exportRows = recs.map((row, index) => {
      const code = s(lines[p.idx[index]].replacement);
      if (!code) return row;
      const original = s(row.item_code) || s(row.item_name);
      return { ...row, item_code: code, item_name: `Replacement part ${code}`, specs: `${code} (Customer item: ${original})` };
    });
    await storeSupplierPo(p.no, p.sup, po, cust, today, exportRows).catch(() => ""); // lỗi Drive không chặn chốt PO
    await upsertTracking(p.no, p.sup, "NCC", ORDER_WAIT, maxEta(p.idx.map((i) => lines[i].leadtime)));
  }
  // 3. chi phí (Dashboard)
  const oldH = (await fetchAll("crm_shared_history")).filter((r) => same(r, "quote_no")).map((r) => r.id).filter((x) => x != null);
  if (oldH.length) chk(await db.from("crm_shared_history").delete().in("id", oldH));
  const ts = Math.floor(Date.now() / 1000), cfg = JSON.stringify({ full_data: fullData(lines, q.params).map((d, i) => ({ ...d, Logo: s(lines[i].logo), "Khai báo": s(lines[i].customs), "Tên quy đổi": s(lines[i].replacement) })) });
  chk(await db.from("crm_shared_history").insert(lines.map((l, i) => ({ history_id: `PO_${po}_${ts}_${i}`, date: iso, quote_no: po, customer: cust, item_code: l.code, qty: calc[i].qty,
    unit_price: calc[i].unit, total_price_vnd: calc[i].total, profit_vnd: calc[i].profit, config_data: cfg }))));
  await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: `Xác nhận PO ${po} (web)`, tbl: "db_customer_orders", detail: `${cust} · ${lines.length} dòng · ${plan.length} PO NCC` });
  return { po, ncc: plan.map((p) => `${p.sup}: ${p.no}`) };
}
