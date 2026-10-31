"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { delPo, restorePo } from "@/lib/pom";

export async function pomAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const c = String(fd.get("c") ?? ""), pw = String(fd.get("pw") ?? "");
  let err = "", msg = "";
  try { if (!canPage(u.role, "Quản lý PO")) throw new Error("Không có quyền.");
    msg = fd.get("op") === "restore" ? await restorePo(u, Number(fd.get("aid")), pw) : await delPo(u, c, fd.getAll("n").map(String), pw, fd.get("ok") === "1"); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/pom?c=${encodeURIComponent(c)}&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
