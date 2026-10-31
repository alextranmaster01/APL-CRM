"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveMaster, MKey } from "@/lib/master";

export async function saveMasterAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const k = String(fd.get("k")) as MKey, id = Number(fd.get("id")) || null, back = `/master?k=${k}`;
  let err = "";
  try { if (!canPage(u.role, "Master data")) throw new Error("Không có quyền sửa master data."); await saveMaster(u, k, id, Object.fromEntries(fd)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `${back}&edit=${id ?? "new"}&err=${encodeURIComponent(err)}` : `${back}&ok=1`);
}
