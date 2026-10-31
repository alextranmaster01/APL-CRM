"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { createBbgh, BBGH_COLS, BLine } from "@/lib/bbgh";

export async function bbghAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? "").trim();
  let url = "";
  try {
    if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền.");
    const n = Number(g("n")) || 0, lines: BLine[] = [];
    for (let i = 0; i < n; i++) lines.push(Object.fromEntries(BBGH_COLS.map((c, j) => [c, c === "SL" ? Number(g(`b${j}_${i}`)) || 0 : g(`b${j}_${i}`)])) as BLine);
    const mode = g("mode"), newCus = mode === "new" ? { vn_name: g("new_name"), address_1: g("new_addr"), save: fd.get("new_save") === "1" } : undefined;
    const r = await createBbgh(u, { cus: mode === "new" ? g("new_short") : g("cus"), newCus, entity: g("entity"), date: g("date"), receiver: g("receiver"), seller: g("seller") || g("entity"),
      seller_addr: g("seller_addr"), phone: g("phone"), place: g("place"), po: mode === "po" ? g("po") : "", note: g("note") }, lines);
    url = `/invoices/bbgh?print=${Buffer.from(JSON.stringify(r)).toString("base64url")}`;
  } catch (e: any) { url = `/invoices/bbgh?err=${encodeURIComponent(e?.message ?? String(e))}`; }
  redirect(url);
}
