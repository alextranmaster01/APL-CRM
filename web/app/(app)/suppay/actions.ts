"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { can } from "@/lib/roles";
import { savePay, createPlans } from "@/lib/supPay";
import { filesFrom } from "@/lib/docs";

export async function payAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", warn = "";
  try { if (!can("pay_supplier", u.role)) throw new Error("Không có quyền ghi trả NCC."); warn = (await savePay(u, Number(fd.get("id")), Object.fromEntries(fd), await filesFrom(fd))) || ""; }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err || warn ? `/suppay?err=${encodeURIComponent(err || warn)}` : "/suppay?ok=1");
}

export async function planAction() {
  const u = getUser(); if (!u) redirect("/login");
  let msg = "";
  try { if (!can("pay_supplier", u.role)) throw new Error("Không có quyền."); const n = await createPlans(u); msg = `ok=${encodeURIComponent(n ? `Đã tạo lịch trả cho ${n} PO NCC.` : "Không còn PO NCC nào thiếu lịch trả.")}`; }
  catch (e: any) { msg = `err=${encodeURIComponent(e?.message ?? String(e))}`; }
  redirect(`/suppay?${msg}`);
}
