"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveUser } from "@/lib/users";

export async function saveUserAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? ""), isNew = g("isNew") === "1";
  let err = "";
  try { if (!canPage(u.role, "Người dùng")) throw new Error("Không có quyền."); await saveUser(u, { username: g("username"), full_name: g("full_name"), role: g("role"), active: g("active"), pw: g("pw"), isNew }); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `/users?edit=${isNew ? "new" : g("username")}&err=${encodeURIComponent(err)}` : "/users?ok=1");
}

import { saveRecipient, delRecipient, testMail } from "@/lib/notify";
export async function notifyAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (n: string) => String(fd.get(n) ?? ""); let err = "", msg = "";
  try { if (!canPage(u.role, "Người dùng")) throw new Error("Không có quyền.");
    msg = g("op") === "test" ? await testMail(u) : g("op") === "del" ? await delRecipient(Number(g("id"))) : await saveRecipient(u, Number(g("id") || 0), g("name"), g("email"), g("active")); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/users?t=tg&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
