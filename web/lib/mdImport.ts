import "server-only";
import { fetchAll, MOCK, writeDb } from "./db";
import { pyPost } from "./py";
import { normKey } from "./num";
import type { User } from "./auth";

// Port render_misa_import / render_price_history_import / render_item_master (phần ghi). Đọc file = Python (api/md.py, code app cũ).
const s = (v: any) => (v == null ? "" : String(v).trim());
const b64 = async (f: File) => { if (!f?.size) throw new Error("Chưa chọn file."); return Buffer.from(await f.arrayBuffer()).toString("base64"); };
const audit = (u: User, action: string, tbl: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl, detail: detail.slice(0, 500) });
async function ins(t: string, rows: any[], n = 200) { for (let i = 0; i < rows.length; i += n) { const { error } = await writeDb().from(t).insert(rows.slice(i, i + n)); if (error) throw new Error(error.message); } }
async function upd(t: string, pay: any, id: any) { const { error } = await writeDb().from(t).update(pay).eq("id", id); if (error) throw new Error(error.message); }
export const SKU_PREFIX: Record<string, string> = { "Hàng hóa": "HH", "Dịch vụ": "DV", "Công cụ dụng cụ": "CC" };

export async function syncPartners(u: User, file: File, table: "crm_customers" | "crm_suppliers") {
  const label = table === "crm_customers" ? "Khách hàng" : "Nhà cung cấp", data = await b64(file);
  if (MOCK) return `MOCK: đồng bộ ${label}.`;
  const { rows } = await (await pyPost("md", { op: "partners", file: data })).json();
  if (!rows.length) throw new Error(`Không đọc được file ${label} (cần cột 'Mã khách hàng'/'Mã nhà cung cấp').`);
  const crm = await fetchAll(table), byMst = new Map<string, any[]>(), byMisa = new Map<string, any[]>();
  const push = (m: Map<string, any[]>, k: string, r: any) => m.set(k, [...(m.get(k) ?? []), r]);
  for (const r of crm) { const d = s(r.tax_code).replace(/\D/g, ""); if (d) push(byMst, d, r); if (s(r.misa_code)) push(byMisa, s(r.misa_code).toUpperCase(), r); }
  const shorts = new Set(crm.map((r) => s(r.short_name).toUpperCase())), news: any[] = []; let link = 0;
  for (const m of rows) {
    const mst = s(m.tax_code).replace(/\D/g, "") || (/^[\d-]+$/.test(m.misa_code) ? m.misa_code.replace(/\D/g, "") : "");
    const hits = new Map<any, any>(); for (const h of [...(byMisa.get(m.misa_code.toUpperCase()) ?? []), ...(mst ? byMst.get(mst) ?? [] : [])]) hits.set(h.id, h);
    if (hits.size) {
      for (const h of hits.values()) { const pay: any = { misa_code: m.misa_code }; if (!s(h.tax_code) && m.tax_code) pay.tax_code = m.tax_code; if (!s(h.address_1) && m.address) pay.address_1 = m.address;
        if (s(h.misa_code) !== m.misa_code || Object.keys(pay).length > 1) await upd(table, pay, h.id); }
      link++;
    } else {
      let sh = m.short, k = 2; while (shorts.has(sh.toUpperCase())) sh = `${m.short} ${k++}`; shorts.add(sh.toUpperCase());
      news.push({ short_name: sh, eng_name: m.name, vn_name: m.name, address_1: m.address, tax_code: m.tax_code || mst, misa_code: m.misa_code });
    }
  }
  await ins(table, news, 100);
  const msg = `${label}: nối được ${link}, thêm mới ${news.length} (tên viết tắt tự gợi ý – nên kiểm tra).`;
  await audit(u, "Đồng bộ MISA (web)", table, msg); return msg;
}

export async function importStock(u: User, file: File) {
  const data = await b64(file); if (MOCK) return "MOCK: nhập tồn MISA.";
  const { as_of, rows } = await (await pyPost("md", { op: "stock", file: data })).json();
  if (!rows.length) throw new Error("Không đọc được file Tổng hợp tồn kho (cần cột 'Mã hàng').");
  const have = new Map((await fetchAll("crm_items")).map((i) => [s(i.sku).toUpperCase(), i]));
  const typ = (w: string) => Object.keys(SKU_PREFIX).find((t) => normKey(w).includes(normKey(t))) ?? "Hàng hóa";
  const news: any[] = [], seen = new Set<string>(); let n = 0;
  for (const r of rows) { if (seen.has(r.sku)) continue; seen.add(r.sku); const it = have.get(r.sku);
    if (it) { const pay: any = {}; if (r.item_name && s(it.item_name) !== r.item_name) pay.item_name = r.item_name; if (r.unit && s(it.unit) !== r.unit) pay.unit = r.unit; if (s(it.misa_synced) !== "Y") pay.misa_synced = "Y";
      if (Object.keys(pay).length) { await upd("crm_items", pay, it.id); n++; } }
    else news.push({ sku: r.sku, item_name: r.item_name, unit: r.unit, item_type: typ(r.warehouse), source: "MISA", misa_synced: "Y" }); }
  await ins("crm_items", news);
  const old = (await fetchAll("crm_misa_stock")).filter((x) => s(x.as_of) === as_of).map((x) => x.id);
  for (let i = 0; i < old.length; i += 200) await writeDb().from("crm_misa_stock").delete().in("id", old.slice(i, i + 200));
  await ins("crm_misa_stock", rows.map((r: any) => ({ ...r, as_of })));
  const msg = `Tồn kho MISA ${as_of || "?"}: thêm ${news.length} mã hàng mới, cập nhật ${n} mã, lưu ${rows.length} dòng tồn.`;
  await audit(u, "Nhập tồn MISA (web)", "crm_misa_stock", msg); return msg;
}

export async function importPrice(u: User, file: File, mapText = "") {
  const override = Object.fromEntries(mapText.split(/\n/).map((l) => l.split("=").map((x) => x.trim())).filter((a) => a.length === 2 && a[0] && a[1]));
  const data = await b64(file); if (MOCK) return "MOCK: nhập giá cũ.";
  const pick = (r: any, ks: string[]) => Object.fromEntries(ks.map((k) => [k, r[k]]));
  const customers = (await fetchAll("crm_customers")).map((c) => pick(c, ["short_name", "cust_code", "eng_name", "vn_name", "misa_code"]));
  const logs = (await fetchAll("crm_quotations_log")).map((r) => pick(r, ["customer", "item_code", "item_name", "date", "unit_price"]));
  const batch = "IMP-" + new Date(Date.now() + 7 * 36e5).toISOString().replace(/\D/g, "").slice(2, 14);
  const { recs, dup, nocust, skip } = await (await pyPost("md", { op: "price", file: data, customers, logs, batch, override })).json();
  await ins("crm_quotations_log", recs, 500);
  const msg = `Đã nhập ${recs.length} dòng giá cũ` + (dup ? ` · bỏ ${dup} dòng đã có` : "") + (nocust ? ` · bỏ ${nocust} dòng chưa ghép được khách (${skip.slice(0, 8).join(", ")}) – ghép tay ở ô 'Tên trong file = Khách CRM' rồi nhập lại` : "") + ".";
  await audit(u, "Nhập giá cũ (web)", "crm_quotations_log", `${file.name}: ${msg}`); return msg;
}

export async function newSku(u: User, type: string, name: string, specs: string, unit: string, vat: number, force: boolean) {
  name = name.trim(); if (!name) throw new Error("Nhập tên hàng!"); const pre = SKU_PREFIX[type] ?? "HH";
  const items = await fetchAll("crm_items"), reg = (await fetchAll("crm_code_registry")).filter((r) => r.kind === "SKU").map((r) => r.code);
  const t = normKey(name + specs), sim = items.filter((i) => { const k = normKey(s(i.item_name) + s(i.specs)); return k && (k === t || (t.length > 5 && (k.includes(t) || t.includes(k)))); });
  if (sim.length && !force) throw new Error(`Đã có mã gần giống: ${sim.slice(0, 5).map((i) => `${i.sku} – ${i.item_name}`).join("; ")}. Tick 'Vẫn là hàng KHÁC' nếu chắc chắn.`);
  const nums = [...items.map((i) => i.sku), ...reg].map((c) => s(c).toUpperCase().match(new RegExp(`^${pre}(\\d+)$`))).filter(Boolean).map((m) => Number(m![1]));
  const code = `${pre}${String((nums.length ? Math.max(...nums) : 0) + 1).padStart(5, "0")}`;
  if (MOCK) return `MOCK: mã ${code}.`;
  await ins("crm_items", [{ sku: code, item_name: name, specs: specs.trim(), unit: unit.trim(), item_type: type, vat_pct: vat, source: "CRM", misa_synced: "" }]);
  await ins("crm_code_registry", [{ code, kind: "SKU", owner: name }]);
  await audit(u, "Tạo mã hàng (web)", "crm_items", code);
  return `Đã tạo mã ${code}. Nhớ xuất file 'Mã mới cho MISA' gửi kế toán.`;
}
export async function markSynced(u: User, ids: number[]) {
  if (!ids.length) throw new Error("Chưa chọn mã."); if (MOCK) return "MOCK.";
  const { error } = await writeDb().from("crm_items").update({ misa_synced: "Y" }).in("id", ids); if (error) throw new Error(error.message);
  await audit(u, "Đánh dấu đã có trong MISA (web)", "crm_items", ids.join(",")); return `Đã đánh dấu ${ids.length} mã đã có trong MISA.`;
}
export async function addAlias(u: User, sku: string, pt: string, partner: string, ct: string, code: string) {
  sku = sku.trim().toUpperCase(); code = code.trim(); if (!sku || !code) throw new Error("Cần mã hàng + mã bí danh.");
  const al = await fetchAll("crm_item_aliases"), clash = al.find((a) => s(a.partner).toLowerCase() === partner.trim().toLowerCase() && normKey(a.alias_code) === normKey(code) && s(a.sku).toUpperCase() !== sku);
  if (clash) throw new Error(`${partner} – ${code} đang thuộc mã ${clash.sku}.`);
  if (!(await fetchAll("crm_items")).some((i) => s(i.sku).toUpperCase() === sku)) throw new Error(`Không có mã hàng ${sku}.`);
  if (MOCK) return "MOCK.";
  await ins("crm_item_aliases", [{ sku, partner_type: pt || "KH", partner: partner.trim(), code_type: ct.trim(), alias_code: code, alias_name: "" }]);
  await audit(u, "Thêm mã bí danh (web)", "crm_item_aliases", `${sku}: ${partner} ${code}`); return `Đã thêm mã bí danh cho ${sku}.`;
}
export async function delAlias(u: User, id: number) {
  if (MOCK) return "MOCK."; const { error } = await writeDb().from("crm_item_aliases").delete().eq("id", id); if (error) throw new Error(error.message);
  await audit(u, "Xoá mã bí danh (web)", "crm_item_aliases", String(id)); return "Đã xoá mã bí danh.";
}
