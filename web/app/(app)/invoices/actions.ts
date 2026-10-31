"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { markPaid } from "@/lib/invoices";

export async function paidAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "";
  try { if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền."); await markPaid(u, Number(fd.get("id")), String(fd.get("day") ?? "")); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/invoices?t=pay&${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}
