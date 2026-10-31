"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { filesFrom } from "@/lib/docs";
import { billApply, confirmSupplierOrder, delTracking, payDelete, payRevert, saveReceived, saveStatus } from "@/lib/track";

export async function trackAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? "").trim(), op = g("op"), back = g("back") || "/tracking";
  let msg = "", err = "";
  try {
    if (!canPage(u.role, "Tracking")) throw new Error("Không có quyền.");
    if (op === "rcv" || op === "rcv_all") {
      const qty: Record<number, number | null> = {};
      for (const [k, v] of fd.entries()) if (k.startsWith("q_")) qty[Number(k.slice(2))] = String(v).trim() === "" ? null : Number(v);
      msg = await saveReceived(u, g("pn"), qty, op === "rcv_all");
    } else if (op === "bill") msg = await billApply(u, g("pn"), g("awb"), g("carrier"));
    else if (op === "ordered") msg = (await confirmSupplierOrder(u, g("po"))) ? "Đã xác nhận đặt hàng." : "PO đã được xác nhận trước đó.";
    else if (op === "status") msg = await saveStatus(u, g("po"), g("st"), g("eta"), g("day"), await filesFrom(fd), fd.get("qc") === "1");
    else if (op === "del") msg = await delTracking(u, g("po"), g("pw"));
    else if (op === "pay_revert") msg = await payRevert(u, g("po"));
    else if (op === "pay_del") msg = await payDelete(u, g("po"), g("pw"));
  } catch (e: any) { err = e?.message ?? String(e); }
  redirect(`${back}${back.includes("?") ? "&" : "?"}${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
