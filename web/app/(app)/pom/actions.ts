"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { delPo, restorePo } from "@/lib/pom";
import { renamePo } from "@/lib/poReg";
import { confirmSupplierOrder } from "@/lib/track";

export async function pomAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? ""), c = g("c"), pw = g("pw"), op = g("op");
  const back = g("back").startsWith("/pom") ? g("back") : "/pom";
  let err = "", msg = "";
  try { if (!canPage(u.role, "Quản lý PO")) throw new Error("Không có quyền.");
    if (op === "restore") msg = await restorePo(u, Number(fd.get("aid")), pw);
    else if (op === "rename") msg = await renamePo(u, c, g("old"), g("new"), pw, g("ok") === "1");
    else if (op === "confirm") msg = (await confirmSupplierOrder(u, g("po"))) ? "Đã xác nhận đặt hàng với NCC." : "PO NCC này đã xác nhận trước đó.";
    else msg = await delPo(u, c, fd.getAll("n").map(String), pw, g("ok") === "1"); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`${back}${back.includes("?") ? "&" : "?"}${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
