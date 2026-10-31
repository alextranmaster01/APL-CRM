import "server-only";
import { createHash } from "crypto";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { safeName, upload } from "./drive";
import type { User } from "./auth";

// Port doc_save / doc_link_po / doc_folder / doc_file_name: Drive trước, DB sau; chặn trùng SHA-256.
export const DOC_TYPES: Record<string, string> = { "Hóa đơn GTGT": "HD", "Biên bản nghiệm thu": "BBNT", "Biên bản giao hàng": "BBGH", "Biên bản giao hàng (bản in)": "BBGH-IN", "Phiếu xuất kho": "PXK",
  "Hợp đồng": "HDONG", "PO khách hàng": "PO", "Tờ khai hải quan": "TKHQ", "Ủy nhiệm chi (trả NCC)": "UNC", "Chứng từ khác": "CT" };
const ENTITIES = ["APL", "CSG", "OLP", "NEXGA"];
const s = (v: any) => (v == null ? "" : String(v).trim()), yes = (v: any) => ["true", "1", "y", "yes", "x"].includes(s(v).toLowerCase());
const vn = () => new Date(Date.now() + 7 * 36e5);
const ymd = (dmy: string) => { const [d, m, y] = dmy.split("/"); return `${y}${m}${d}`; };

export async function poEntity(po: string) {
  const o = (await fetchAll("db_customer_orders")).find((r) => s(r.po_number).toUpperCase() === po.toUpperCase() && ENTITIES.includes(s(r.quote_ref).split("-")[0].toUpperCase()));
  return o ? s(o.quote_ref).split("-")[0].toUpperCase() : "";
}

export type DocMeta = { doc_type: string; doc_no?: string; doc_date?: string; entity?: string; customer: string; po_no: string; amount?: number; note?: string };
/** files: [{ name, data, type }]. Trả { saved, dups } – lỗi Drive thì throw, không ghi DB. */
export async function saveDocs(u: User, files: { name: string; data: Buffer; type: string }[], m: DocMeta) {
  const existing = await fetchAll("crm_documents").catch(() => [] as Row[]);
  const have = new Map(existing.filter((r) => s(r.sha256) && !yes(r.purged)).map((r) => [s(r.sha256), r]));
  const date = m.doc_date || `${String(vn().getUTCDate()).padStart(2, "0")}/${String(vn().getUTCMonth() + 1).padStart(2, "0")}/${vn().getUTCFullYear()}`;
  const ent = m.entity || (await Promise.all(m.po_no.split(";").map((p) => poEntity(p.trim())))).find(Boolean) || "";
  const path = ["CRM_CHUNG_TU", safeName(ent || "CHUA_RO_PHAP_NHAN"), date.split("/")[2], safeName(m.customer || "CHUA_RO_KHACH"), safeName(m.po_no.toUpperCase() || "KHONG_PO")];
  const saved: Row[] = [], dups: string[] = [];
  for (const f of files) {
    const h = createHash("sha256").update(f.data).digest("hex");
    if (have.has(h)) { const o = have.get(h)!; dups.push(`${f.name} (đã có: ${o.doc_type} ${s(o.doc_no)} · ${o.customer})`); continue; }
    const name = [ymd(date), DOC_TYPES[m.doc_type] ?? "CT", s(m.doc_no) ? safeName(m.doc_no) : "", safeName(f.name)].filter(Boolean).join("_");
    const rec: Row = { doc_type: m.doc_type, doc_no: s(m.doc_no), doc_date: date, entity: ent, customer: m.customer, po_no: m.po_no, amount: m.amount ?? 0, note: m.note ?? "",
      file_name: name, orig_name: f.name, sha256: h, size_kb: Math.round(f.data.length / 102.4) / 10, uploaded_by: u.username, uploaded_at: vn().toISOString().slice(0, 16).replace("T", " "), deleted: false };
    if (!MOCK) { const { id, folderId } = await upload(f.data, path, name, f.type || "application/octet-stream"); rec.file_id = id; rec.folder_id = folderId;
      const { error } = await writeDb().from("crm_documents").insert(rec); if (error) throw new Error(error.message); }
    saved.push(rec); have.set(h, rec);
  }
  if (saved.length && !MOCK) await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "thêm chứng từ (web)", tbl: "crm_documents", detail: saved.map((r) => r.file_name).join(", ").slice(0, 500) });
  return { saved, dups };
}

export const filesFrom = async (fd: FormData, key = "files") =>
  Promise.all((fd.getAll(key) as File[]).filter((f) => f && f.size > 0).map(async (f) => ({ name: f.name, type: f.type, data: Buffer.from(await f.arrayBuffer()) })));

const norm = (v: any) => s(v).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase();
/** Port doc_filter: tìm không dấu, mới nhất trước. trash=true -> chỉ thùng rác. */
export async function docList(q = "", type = "", trash = false) {
  const k = norm(q), dt = (r: Row) => s(r.doc_date).split("/").reverse().join("");
  return (await fetchAll("crm_documents").catch(() => [] as Row[]))
    .filter((r) => !yes(r.purged) && yes(r.deleted) === trash && (!type || r.doc_type === type)
      && (!k || norm(["doc_no", "po_no", "customer", "note", "file_name", "orig_name", "doc_type"].map((c) => r[c]).join(" ")).includes(k)))
    .sort((a, b) => (dt(b) + s(b.uploaded_at)).localeCompare(dt(a) + s(a.uploaded_at)));
}
/** Port doc_trash: vào/ra thùng rác (không xoá thật). */
export async function docTrash(u: User, id: number, restore: boolean) {
  if (MOCK) return;
  const pay = restore ? { deleted: false, deleted_by: "", deleted_at: "" } : { deleted: true, deleted_by: u.username, deleted_at: vn().toISOString().slice(0, 16).replace("T", " ") };
  const { error } = await writeDb().from("crm_documents").update(pay).eq("id", id); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: restore ? "khôi phục chứng từ (web)" : "cho chứng từ vào thùng rác (web)", tbl: "crm_documents", detail: String(id) });
}
/** 💾 Lưu sửa thông tin chứng từ (không đổi file). */
export async function docEdit(u: User, id: number, d: Row) {
  const pick = Object.fromEntries(["doc_no", "doc_date", "entity", "customer", "po_no", "amount", "note"].filter((k) => k in d).map((k) => [k, k === "amount" ? Number(d[k]) || 0 : s(d[k])]));
  if (MOCK) return;
  const { error } = await writeDb().from("crm_documents").update(pick).eq("id", id); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "sửa thông tin chứng từ (web)", tbl: "crm_documents", detail: String(id) });
}
export const DOC_ENTITIES = ENTITIES;
