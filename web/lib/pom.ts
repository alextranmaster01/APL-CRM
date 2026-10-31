import "server-only";
import { fetchAll, findUser, MOCK, writeDb } from "./db";
import { checkPw, type User } from "./auth";

// Port render_po_manager: xoá PO (RPC crm_archive_po, có bản khôi phục) / khôi phục (crm_restore_po). Cần mật khẩu người đang đăng nhập.
const s = (v: any) => (v == null ? "" : String(v).trim());
export async function pomData(cust: string) {
  const rows = await fetchAll("db_customer_orders");
  const custs = [...new Set(rows.map((r) => s(r.customer)))].filter(Boolean).sort();
  const nums = [...new Set(rows.filter((r) => s(r.customer) === cust).map((r) => s(r.po_number)))].filter(Boolean).sort();
  const arch = (await fetchAll("crm_po_archive")).filter((r) => !r.restored_at).map((r) => ({ id: r.id, label: `${r.customer} · ${(r.po_numbers ?? []).join(", ")}` }));
  return { custs, nums, arch };
}
async function pwOk(u: User, pw: string) { const me = await findUser(u.username); return !!pw && !!me && checkPw(pw, me.pw_hash); }
export async function delPo(u: User, cust: string, nums: string[], pw: string, ok: boolean) {
  if (!nums.length) throw new Error("Chọn PO cần xoá.");
  if (!ok || !(await pwOk(u, pw))) throw new Error("Cần xác nhận và mật khẩu đúng.");
  if (MOCK) return `MOCK: xoá ${nums.length} PO.`;
  const { error } = await writeDb().rpc("crm_archive_po", { p_customer: cust, p_numbers: nums, p_actor: u.username }); if (error) throw new Error(error.message);
  return `Đã xoá ${nums.length} PO (có bản khôi phục).`;
}
export async function restorePo(u: User, id: number, pw: string) {
  if (!(await pwOk(u, pw))) throw new Error("Mật khẩu chưa đúng.");
  if (MOCK) return "MOCK: đã khôi phục.";
  const { data } = await writeDb().from("crm_po_archive").select("snapshot").eq("id", id).single();
  let snap: any = data?.snapshot ?? {}; if (typeof snap === "string") snap = JSON.parse(snap);
  const { error } = snap._dashboard_only ? await writeDb().from("crm_po_archive").update({ restored_at: new Date().toISOString() }).eq("id", id) : await writeDb().rpc("crm_restore_po", { p_id: id });
  if (error) throw new Error(error.message);
  return "Đã khôi phục PO.";
}
