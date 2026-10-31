"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { can, canPage } from "@/lib/roles";
import { saveTargets, setExcluded } from "@/lib/dash2";
import { toFloat } from "@/lib/num";

export async function dashAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? "").trim(), op = g("op");
  let msg = "", err = "";
  try {
    if (!canPage(u.role, "Dashboard") || !can("see_price", u.role)) throw new Error("Không có quyền.");
    if (op === "target") { const fixed: Record<number, number> = {}; for (let m = 1; m <= 12; m++) if (g(`m${m}`)) fixed[m] = toFloat(g(`m${m}`));
      const y = Number(g("year")), t = await saveTargets(u, y, toFloat(g("annual")), fixed); msg = `Đã lưu mục tiêu doanh số ${y}: ${Math.round(t).toLocaleString("vi-VN")} VND.`; }
    else if (op === "excl" || op === "restore") { await setExcluded(u, fd.getAll("wid").map(Number), op === "excl"); msg = op === "excl" ? "Đã loại lượt trùng, giữ nguyên lịch sử." : "Đã khôi phục lượt thống kê."; }
  } catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}#extra`);
}
