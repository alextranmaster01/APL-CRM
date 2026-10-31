import "server-only";
import { pbkdf2Sync, randomBytes } from "crypto";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import type { User } from "./auth";

export const ROLES = ["Giám đốc", "Sales", "Kế toán", "Admin"];
// Port hash_pw: pbkdf2$<it>$<salt>$<hex>
export const hashPw = (pw: string, salt = randomBytes(16).toString("hex"), it = 200_000) => `pbkdf2$${it}$${salt}$${pbkdf2Sync(pw, salt, it, 32, "sha256").toString("hex")}`;

export const users = async (): Promise<Row[]> => (await fetchAll("crm_users")).map(({ pw_hash, ...r }) => r);

export async function saveUser(u: User, d: { username: string; full_name: string; role: string; active: string; pw: string; isNew: boolean }) {
  const un = d.username.trim().toLowerCase();
  if (!un) throw new Error("Thiếu tên đăng nhập.");
  if (!ROLES.includes(d.role)) throw new Error("Vai trò không hợp lệ.");
  if (d.isNew && d.pw.length < 6) throw new Error("Mật khẩu tối thiểu 6 ký tự.");
  const pay: Row = { full_name: d.full_name.trim() || un, role: d.role, active: d.active === "N" ? "N" : "Y" };
  if (d.pw) pay.pw_hash = hashPw(d.pw);
  if (MOCK) return;
  const { error } = d.isNew ? await writeDb().from("crm_users").insert({ username: un, ...pay }) : await writeDb().from("crm_users").update(pay).eq("username", un);
  if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: `${d.isNew ? "Tạo" : "Sửa"} tài khoản (web)`, tbl: "crm_users", detail: un + (d.pw ? " · đổi mật khẩu" : "") });
}
