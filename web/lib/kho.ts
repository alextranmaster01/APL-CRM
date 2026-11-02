import "server-only";
import { fetchAll, MOCK, writeDb } from "./db";
import { pyPost } from "./py";
import type { User } from "./auth";

// ERP-V2: import is one atomic SQL transaction. Existing rows are enriched only;
// no delete-then-insert, no loss of buying prices, images, PO IDs or manual notes.
const F = ["id", "note", "customer", "item_code", "item_name", "specs", "buying_price_vnd", "supplier_name", "po_no", "po_date", "hev_code", "qty", "po_unit_price_vnd", "nuoc"];
const SNAPSHOT = ["customer", "po_no", "po_date", "item_name", "specs", "hev_code", "qty", "po_unit_price_vnd"] as const;
const audit = (u: User, action: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl: "crm_purchases", detail });

export async function importKho(u: User, file: File, rate: number, mode: string) {
  if (!file?.size) throw new Error("Chọn file Excel Kho.");
  if (!["new", "overwrite"].includes(mode)) throw new Error("Chế độ import không hợp lệ.");
  if (MOCK) return `MOCK: đọc ${file.name} (không ghi dữ liệu).`;
  const originals = await fetchAll("crm_purchases");
  const old = originals.map((r) => Object.fromEntries(F.map((k) => [k, r[k]])));
  const response = await pyPost("kho", { file: Buffer.from(await file.arrayBuffer()).toString("base64"), rate, old });
  if (!response.ok) throw new Error(`Không đọc được Excel Kho (HTTP ${response.status}): ${(await response.text()).slice(0, 200)}`);
  const parsed = await response.json();
  if (!Array.isArray(parsed.recs)) throw new Error("Kết quả đọc Excel không hợp lệ; không ghi dữ liệu.");
  const best = new Map<string, any>();
  for (const r of parsed.recs) {
    if (!r || typeof r !== "object" || typeof r._sig !== "string") throw new Error("File Excel có dòng không hợp lệ.");
    const b = best.get(r._sig);
    if (!b || (Number(r.buying_price_rmb) || 0) < (Number(b.buying_price_rmb) || 0)) best.set(r._sig, r);
  }
  const all = [...best.values()];
  if (all.length > 5000) throw new Error("File chứa hơn 5000 dòng khác nhau; hãy chia file để import an toàn.");
  const clean = ({ _sig, _dup, _row, id, created_at, ...row }: any) => row;
  const index = new Map(originals.map((r) => [Number(r.id), r]));
  const seen = new Set<number>();
  const existing = mode === "overwrite" ? all.filter((r) => r._dup != null).map((r) => {
    const id = Number(r._dup), previous = index.get(id);
    if (!Number.isSafeInteger(id) || id <= 0 || !previous || seen.has(id)) throw new Error("Dòng bị trùng hoặc có ID nguồn không hợp lệ; hãy tải lại.");
    seen.add(id);
    return {
      id,
      expected: Object.fromEntries(SNAPSHOT.map((k) => [k, previous[k] ?? null])),
      record: clean(r),
    };
  }) : [];
  const fresh = all.filter((r) => r._dup == null).map(clean);
  // All rows are committed together by the staging RPC or all rolled back.
  const { data, error } = await writeDb().rpc("crm_import_kho_safe", {
    p_new: fresh, p_existing: existing, p_actor: u.username,
  });
  if (error) throw new Error(`Chưa import Kho: ${error.message}. Không có xóa/gõ đè dòng cũ.`);
  const inserted = Number(data?.inserted ?? 0), enriched = Number(data?.enriched ?? 0);
  const skipped = all.length - inserted - enriched;
  const msg = `Đọc ${parsed.recs.length} dòng · thêm mới ${inserted} · bổ sung ô trống ${enriched} · bỏ qua trùng ${skipped}. Không ghi đè giá mua và ghi chú thủ công.`;
  await audit(u, "Import Kho an toàn (web)", `${file.name}: ${msg}`);
  return msg;
}

const EDIT = ["item_code", "item_name", "specs", "supplier_name", "customer", "po_no", "qty", "buying_price_rmb", "buying_price_vnd", "po_unit_price_vnd"];
export async function saveKhoRow(u: User, id: number, fd: FormData) {
  const row: any = {}; for (const k of EDIT) { const v = String(fd.get(k) ?? "").trim(); row[k] = /qty|price/.test(k) ? Number(v.replace(/,/g, "")) || 0 : v; }
  if (!row.item_code && !row.item_name) throw new Error("Cần Mã hoặc Tên.");
  if (MOCK) return id ? "MOCK: đã sửa." : "MOCK: đã thêm.";
  const img = fd.get("img") as File | null;
  if (img?.size) {   // 🖼 Ảnh upload tay -> Drive CRM_PRODUCT_IMAGES, bảng giữ link thumbnail (như save_item_image)
    const { upload, shareLink } = await import("./drive"), name = `${[row.item_code, row.specs || row.item_name].filter(Boolean).join(" - ") || `ITEM ${id}`}`.replace(/[\\/*?:"<>|\r\n\t]+/g, " ").slice(0, 120);
    const { id: fid } = await upload(Buffer.from(await img.arrayBuffer()), ["CRM_PRODUCT_IMAGES"], `${name}${img.name.match(/\.\w+$/)?.[0] ?? ".jpg"}`, img.type || "image/jpeg");
    row.image_path = await shareLink(fid); row.image_source = "";
  }
  const { error } = id ? await writeDb().from("crm_purchases").update(row).eq("id", id) : await writeDb().from("crm_purchases").insert(row);
  if (error) throw new Error(error.message);
  await audit(u, id ? "Sửa Kho (web)" : "Thêm Kho (web)", `${id || ""} ${row.item_code || row.item_name}`);
  return id ? "Đã sửa dòng." : "Đã thêm dòng.";
}
export async function delKhoRow(u: User, id: number) {
  if (MOCK) return "MOCK: đã xoá.";
  const { error } = await writeDb().from("crm_purchases").delete().eq("id", id); if (error) throw new Error(error.message);
  await audit(u, "Xoá Kho (web)", String(id));
  return "Đã xoá dòng.";
}

/** ✏️ Rename only unlinked stock PO; DB RPC enforces checks and audit atomically. */
export async function renameCustomerPo(u: User, pair: string, nw: string, pw: string, ok: boolean) {
  const [customer, old] = pair.split("\t").map((x) => x.trim()), neu = nw.trim();
  if (!customer || !old || !neu) throw new Error("Điền đủ khách hàng, số PO cũ và số PO final.");
  const { findUser } = await import("./db"), { checkPw } = await import("./auth"), me = await findUser(u.username);
  if (!ok || !pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Chưa đổi số PO: Cần mật khẩu và xác nhận.");
  if (neu === old) return "Số PO không đổi.";
  if (MOCK) return `MOCK: ${customer} · ${old} → ${neu}.`;
  const { can } = await import("./roles");
  if (!can("danger", u.role)) throw new Error("Chỉ Giám đốc / Admin được đổi số PO.");
  const { error } = await writeDb().rpc("crm_rename_unlinked_stock_po", { p_customer: customer, p_old: old, p_new: neu, p_actor: u.username });
  if (error) throw new Error(`Chưa đổi số PO: ${error.message}`);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "đổi PO kho chưa liên kết (web)", tbl: "crm_purchases", detail: `${customer}: ${old} -> ${neu}` });
  return "Đã đổi toàn bộ item của PO kho chưa liên kết và ghi lịch sử.";
}

/** Gán khách hàng cho các dòng Kho đang thiếu Customer của cùng PO.
 * Không chấp nhận sửa Customer đã có; RPC kiểm tra xung đột và cập nhật nguyên tử.
 */
export async function assignMissingKhoCustomer(u: User, po: string, customer: string, pw: string, ok: boolean) {
  const oldPo = po.trim(), cust = customer.trim();
  if (!oldPo || !cust) throw new Error("Chọn PO và khách hàng hợp lệ.");
  if (!ok) throw new Error("Cần tick xác nhận gán khách hàng cho toàn bộ PO.");
  const { findUser } = await import("./db"), { checkPw } = await import("./auth");
  const me = await findUser(u.username);
  if (!pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Mật khẩu xác nhận không đúng.");
  if (MOCK) return `MOCK: gán ${cust} cho PO ${oldPo}`;
  const custs = await fetchAll("crm_customers");
  if (!custs.some(r => String(r.short_name ?? "").trim() === cust)) throw new Error("Khách hàng không tồn tại trong danh mục CRM. Hãy chọn lại.");
  const rows = (await fetchAll("crm_purchases")).filter(r => String(r.po_no ?? "").trim() === oldPo);
  if (!rows.length) throw new Error("Không tìm thấy PO trong Kho. Hãy tải lại trang.");
  if (rows.some(r => String(r.customer ?? "").trim() && String(r.customer ?? "").trim() !== cust))
    throw new Error("PO đang gắn một khách hàng khác; từ chối ghi đè để bảo vệ liên kết.");
  if (!rows.some(r => !String(r.customer ?? "").trim())) return "PO đã có đủ Customer, không cần sửa.";
  const { data, error } = await writeDb().rpc("crm_assign_kho_po_customer", { p_po: oldPo, p_customer: cust });
  if (error) throw new Error(`Không thể gán Customer: ${error.message}. Kiểm tra SQL migration V5 đã chạy.`);
  const changed = Number(data?.changed ?? 0);
  if (!changed) throw new Error("Không có dòng được cập nhật; dữ liệu có thể vừa thay đổi. Hãy tải lại trang.");
  await audit(u, "Gán Customer trống theo PO", `${oldPo} -> ${cust}; ${changed} item`);
  return `Đã gán Customer ${cust} cho ${changed} item của PO ${oldPo}.`;
}
