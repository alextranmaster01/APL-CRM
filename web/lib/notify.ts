import "server-only";
import { fetchAll, MOCK, writeDb } from "./db";
import { pyPost } from "./py";
import type { User } from "./auth";

// Tab Thông báo (Người dùng): danh sách nhận email cảnh báo (crm_notify_recipients) + gửi thử. Email tự động vẫn do app cũ gửi.
const RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
export const recipients = () => fetchAll("crm_notify_recipients").catch(() => []);
export async function saveRecipient(u: User, id: number, name: string, email: string, active: string) {
  email = email.trim(); if (!RE.test(email)) throw new Error(`Email sai định dạng: ${email}`);
  if (MOCK) return "MOCK.";
  const row = { name: name.trim(), email, active: active === "N" ? "N" : "Y" };
  const { error } = id ? await writeDb().from("crm_notify_recipients").update(row).eq("id", id) : await writeDb().from("crm_notify_recipients").insert(row);
  if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "Lưu người nhận email (web)", tbl: "crm_notify_recipients", detail: email });
  return "Đã lưu.";
}
export async function delRecipient(id: number) { if (MOCK) return "MOCK."; const { error } = await writeDb().from("crm_notify_recipients").delete().eq("id", id); if (error) throw new Error(error.message); return "Đã xoá."; }
export async function testMail(u: User) {
  const to = (await recipients()).filter((r) => r.active !== "N" && RE.test(String(r.email ?? ""))).map((r) => String(r.email));
  if (!to.length) throw new Error("Chưa có người nhận.");
  if (MOCK) return `MOCK: gửi ${to.length} người.`;
  const t = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 16).replace("T", " ");
  await pyPost("mail", { to, subject: "[CRM] Email thử", html: `✅ CRM gửi email OK · ${t} · bởi ${u.full_name}` });
  return `Đã gửi tới ${to.length} người.`;
}
