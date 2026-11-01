import "server-only";
import { checkPw, type User } from "./auth";
import { fetchAll, findUser, MOCK, writeDb } from "./db";
import { can, canPage } from "./roles";
import { qBase } from "./quoteRecs";

const s = (v: unknown) => String(v ?? "").trim();
const id = (customer: string, no: string) => `${customer.trim().toLowerCase()}|${qBase(no).toLowerCase()}`;

/** An archive is an intentionally reversible hide, never a delete of financial records. */
export async function archivedQuoteKeys() {
  // Fail closed: a missing migration must never silently show archived data as active.
  const rows = await fetchAll("crm_quote_archives");
  return new Set(rows.map((r) => id(s(r.customer), s(r.quote_no))));
}
export function isQuoteArchived(keys: Set<string>, customer: unknown, quoteNo: unknown) {
  return keys.has(id(s(customer), s(quoteNo)));
}

async function authorized(u: User, pw: string) {
  if (!canPage(u.role, "Báo giá") || !can("danger", u.role)) throw new Error("Chỉ tài khoản có quyền quản lý/xóa dữ liệu mới được thực hiện.");
  if (!pw) throw new Error("Nhập mật khẩu xác nhận.");
  const me = await findUser(u.username);
  if (!me || s(me.active || "Y").toUpperCase() === "N" || !checkPw(pw, s(me.pw_hash))) throw new Error("Sai mật khẩu; chưa thay đổi dữ liệu.");
  if (MOCK) throw new Error("Không được xóa trong chế độ dữ liệu giả lập.");
}
export type QuoteSelection = { customer: string; no: string };
export async function archiveQuotes(u: User, selected: QuoteSelection[], pw: string, reason: string) {
  await authorized(u, pw);
  if (!reason.trim()) throw new Error("Phải nhập lý do xóa để lưu nhật ký.");
  if (!selected.length || selected.length > 100) throw new Error("Chọn từ 1 đến 100 báo giá mỗi lần.");
  const unique = [...new Map(selected.map((x) => [id(x.customer, x.no), { customer: s(x.customer), no: qBase(s(x.no)) }])).values()];
  const [logs, outcomes, orders, archived] = await Promise.all([
    fetchAll("crm_quotations_log"), fetchAll("crm_quote_outcomes"), fetchAll("crm_purchases"), archivedQuoteKeys(),
  ]);
  // Refuse the entire batch if ANY selected quote has an outcome or a customer PO.
  for (const x of unique) {
    if (!x.no || !x.customer || !logs.some((r) => id(s(r.customer), s(r.quote_no)) === id(x.customer, x.no) && !s(r.history_id).startsWith("IMP-"))) throw new Error(`Không tìm thấy báo giá ${x.no} / ${x.customer}.`);
    if (archived.has(id(x.customer, x.no))) throw new Error(`Báo giá ${x.no} đã nằm trong Thùng rác.`);
    if (outcomes.some((o) => id(s(o.customer), s(o.quote_no)) === id(x.customer, x.no))) throw new Error(`Không thể xóa ${x.no}: đã có kết quả Trúng/Trượt.`);
    if (orders.some((o) => s(o.customer).toLowerCase() === x.customer.toLowerCase() && id(x.customer, s(o.quote_ref)) === id(x.customer, x.no))) throw new Error(`Không thể xóa ${x.no}: đã liên kết PO.`);
  }
  const db = writeDb();
  const now = new Date().toISOString();
  const { error } = await db.from("crm_quote_archives").insert(unique.map((x) => ({customer:x.customer, quote_no:x.no, archived_at:now, archived_by:u.username, reason:reason.trim()})));
  if (error) throw new Error(`Không ghi được Thùng rác: ${error.message}`);
  await db.from("crm_audit").insert({ts:now,username:u.username,role:u.role,action:`Ẩn ${unique.length} báo giá (web)`,tbl:"crm_quote_archives",detail:unique.map((x)=>`${x.customer}/${x.no}`).join(", ").slice(0,1000)});
  return unique.length;
}
export async function restoreQuote(u: User, x: QuoteSelection, pw: string) {
  await authorized(u,pw);
  const { error } = await writeDb().from("crm_quote_archives").delete().eq("customer",s(x.customer)).eq("quote_no",qBase(s(x.no)));
  if(error) throw new Error(error.message);
  const now=new Date().toISOString();
  await writeDb().from("crm_audit").insert({ts:now,username:u.username,role:u.role,action:`Khôi phục báo giá ${x.no}`,tbl:"crm_quote_archives",detail:s(x.customer)});
}
