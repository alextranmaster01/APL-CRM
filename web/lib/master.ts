import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import type { User } from "./auth";

// Master data: Khách hàng / NCC (PARTNER_COLS của Streamlit). Sửa/thêm có ghi crm_audit.
export const MASTER = { kh: { t: "crm_customers", label: "Khách hàng" }, ncc: { t: "crm_suppliers", label: "Nhà cung cấp" } } as const;
export type MKey = keyof typeof MASTER;
export const PARTNER_COLS = ["no", "short_name", "eng_name", "vn_name", "address_1", "address_2", "contact_person", "director", "phone", "fax", "tax_code", "destination", "payment_term"];

export async function masterRows(k: MKey, q = ""): Promise<Row[]> {
  const s = q.trim().toLowerCase(), rows = await fetchAll(MASTER[k].t);
  return s ? rows.filter((r) => PARTNER_COLS.some((c) => String(r[c] ?? "").toLowerCase().includes(s))) : rows;
}

export async function saveMaster(u: User, k: MKey, id: number | null, data: Row) {
  const t = MASTER[k].t, rec: Row = {};
  for (const c of PARTNER_COLS) if (c in data) rec[c] = String(data[c] ?? "").trim();
  if (!rec.short_name) throw new Error("Thiếu tên viết tắt (short_name).");
  if (MOCK) return;
  const q = id ? writeDb().from(t).update(rec).eq("id", id) : writeDb().from(t).insert(rec);
  const { error } = await q; if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: `${id ? "Sửa" : "Thêm"} ${MASTER[k].label} ${rec.short_name} (web)`, tbl: t, detail: JSON.stringify(rec).slice(0, 500) });
}
