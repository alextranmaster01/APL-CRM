"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { can } from "@/lib/roles";
import { savePay } from "@/lib/supPay";

export async function payAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "";
  try { if (!can("pay_supplier", u.role)) throw new Error("Không có quyền ghi trả NCC."); await savePay(u, Number(fd.get("id")), Object.fromEntries(fd)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `/suppay?err=${encodeURIComponent(err)}` : "/suppay?ok=1");
}
