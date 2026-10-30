"use server";
import { redirect } from "next/navigation";
import { checkPw, setSession, clearSession } from "@/lib/auth";
import { findUser, touchLogin } from "@/lib/db";

export async function login(_: string | null, fd: FormData): Promise<string | null> {
  const un = String(fd.get("username") ?? "").trim().toLowerCase(), pw = String(fd.get("password") ?? "");
  let u;
  try { u = await findUser(un); } catch (e) { return `Lỗi kết nối dữ liệu: ${(e as Error).message}`; }
  if (!u || String(u.active ?? "Y") === "N" || !checkPw(pw, u.pw_hash)) return "Sai tên đăng nhập hoặc mật khẩu.";
  setSession({ username: u.username, full_name: u.full_name || u.username, role: u.role });
  await touchLogin(u.username).catch(() => {});
  redirect("/");
}

export async function logout() { clearSession(); redirect("/login"); }
