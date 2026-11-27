import "server-only";
import crypto from "crypto";
import { cookies } from "next/headers";

// Mật khẩu: cùng định dạng hash_pw của Streamlit "pbkdf2$<vòng>$<salt>$<hex>" -> dùng chung tài khoản crm_users.
export function checkPw(pw: string, stored: string): boolean {
  try {
    const [, it, salt, hex] = String(stored).split("$");
    const h = crypto.pbkdf2Sync(String(pw), salt, Number(it), 32, "sha256").toString("hex");
    return crypto.timingSafeEqual(Buffer.from(h), Buffer.from(hex));
  } catch { return false; }
}

export type User = { username: string; full_name: string; role: string };
const COOKIE = "apl_s", HOURS = 12;
const secret = () => {
  const value = process.env.SESSION_SECRET;
  if (!value || value.length < 32) {
    throw new Error("SESSION_SECRET must be configured with at least 32 characters.");
  }
  return value;
};
const sign = (b: string) => crypto.createHmac("sha256", secret()).update(b).digest("base64url");

export function setSession(u: User) {
  const body = Buffer.from(JSON.stringify({ ...u, exp: Date.now() + HOURS * 3600e3 })).toString("base64url");
  cookies().set(COOKIE, `${body}.${sign(body)}`, { httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", maxAge: HOURS * 3600, path: "/" });
}

export function getUser(): User | null {
  const v = cookies().get(COOKIE)?.value;
  if (!v) return null;
  const [body, sig] = v.split(".");
  if (!sig || sign(body) !== sig) return null;
  try {
    const u = JSON.parse(Buffer.from(body, "base64url").toString());
    return u.exp > Date.now() ? { username: u.username, full_name: u.full_name, role: u.role } : null;
  } catch { return null; }
}

export const clearSession = () => cookies().delete(COOKIE);
