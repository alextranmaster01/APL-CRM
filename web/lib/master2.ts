import "server-only";
import * as XLSX from "xlsx";
import { fetchAll, findUser, MOCK, writeDb } from "./db";
import { checkPw, type User } from "./auth";
import { upload } from "./drive";

// Các tab Master data còn lại: SKU, Giá cũ, Tồn MISA (xem/tìm), Template (upload/xoá), Import data (ghi đè).
export const XTAB = {
  sku: { t: "crm_items", label: "Mã hàng (SKU)", cols: ["sku", "item_name", "specs", "unit", "item_type", "vat_pct", "source", "misa_synced"], perm: "" },
  gia: { t: "crm_quotations_log", label: "Giá cũ", cols: ["history_id", "date", "customer", "item_code", "item_name", "specs", "qty", "unit_price"], perm: "see_price" },
  misa: { t: "crm_misa_stock", label: "Tồn MISA", cols: ["misa_code", "item_name", "unit", "qty", "value", "updated_at"], perm: "" },
  tmpl: { t: "crm_templates", label: "Template", cols: ["template_name", "file_id", "last_updated"], perm: "" },
  imp: { t: "crm_import_data", label: "Import data", cols: ["no", "name_in_forwarder", "name_in_supplier", "name_in_customer", "qty", "uom", "import_price_usd", "import_tax_percent", "hscode", "clearance_custom_info"], perm: "see_cost" },
} as const;
export type XKey = keyof typeof XTAB;
export const ENTITIES = ["APL", "CSG", "OLP", "NEXGA"];
const audit = (u: User, action: string, tbl: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl, detail });

export async function xRows(k: XKey, q = "") {
  const rows = await fetchAll(XTAB[k].t), w = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const cols = rows.length ? Object.keys(rows[0]).filter((c) => !["created_at", "pw_hash"].includes(c)) : [...XTAB[k].cols];
  const show = (XTAB[k].cols as readonly string[]).filter((c) => cols.includes(c)); const use = show.length ? show : cols.slice(0, 8);
  return { cols: use, rows: w.length ? rows.filter((r) => { const t = Object.values(r).join(" ").toLowerCase(); return w.every((x) => t.includes(x)); }) : rows, total: rows.length };
}
export async function saveTemplate(u: User, file: File, name: string) {
  name = name.trim(); if (!file?.size) throw new Error("Chưa chọn file template."); if (!name) throw new Error("Chưa nhập tên template.");
  if (/^QUOTE-/i.test(name)) { name = name.toUpperCase(); if (!ENTITIES.includes(name.slice(6))) throw new Error(`Tên form pháp nhân phải là: ${ENTITIES.map((e) => "QUOTE-" + e).join(", ")}`); }
  if (MOCK) return `MOCK: lưu ${name}.`;
  const { id } = await upload(Buffer.from(await file.arrayBuffer()), ["CRM_TEMPLATES"], `TMP_${name}.xlsx`, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
  const d = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10).split("-").reverse().join("/");
  const { error } = await writeDb().from("crm_templates").insert({ template_name: name, file_id: id, last_updated: d }); if (error) throw new Error(error.message);
  await audit(u, "Lưu template (web)", "crm_templates", name);
  return `Đã lưu template '${name}'.`;
}
async function pwOk(u: User, pw: string) { const me = await findUser(u.username); return !!pw && !!me && checkPw(pw, me.pw_hash); }
export async function delTemplates(u: User, ids: number[], pw: string) {
  if (!ids.length) throw new Error("Chưa chọn template."); if (!(await pwOk(u, pw))) throw new Error("Sai mật khẩu.");
  if (MOCK) return "MOCK: đã xoá.";
  const { error } = await writeDb().from("crm_templates").delete().in("id", ids); if (error) throw new Error(error.message);
  await audit(u, "Xoá template (web)", "crm_templates", ids.join(","));
  return `Đã xoá ${ids.length} template.`;
}
export async function importData(u: User, file: File, pw: string) {
  if (!file?.size) throw new Error("Chưa chọn file."); if (!(await pwOk(u, pw))) throw new Error("Cần mật khẩu đúng (ghi đè toàn bộ).");
  const ws = XLSX.read(Buffer.from(await file.arrayBuffer())).Sheets; const sh = ws[Object.keys(ws)[0]];
  const aoa = XLSX.utils.sheet_to_json<any[]>(sh, { header: 1, raw: false, defval: "" }).slice(1).filter((r) => r.some((v) => String(v).trim()));
  if (!aoa.length) throw new Error("File rỗng!"); if (aoa[0].length < 10 && aoa.every((r) => r.length < 10)) throw new Error("File Excel không đủ 10 cột.");
  const C = XTAB.imp.cols, recs = aoa.map((r) => Object.fromEntries(C.map((c, i) => [c, String(r[i] ?? "").trim()])));
  if (MOCK) return `MOCK: ${recs.length} dòng.`;
  let { error } = await writeDb().from("crm_import_data").delete().neq("id", 0); if (error) throw new Error(error.message);
  for (let i = 0; i < recs.length; i += 200) { ({ error } = await writeDb().from("crm_import_data").insert(recs.slice(i, i + 200))); if (error) throw new Error(error.message); }
  await audit(u, "Import IMPORT DATA (web)", "crm_import_data", `${file.name}: ${recs.length} dòng`);
  return `Đã import ${recs.length} dòng.`;
}
