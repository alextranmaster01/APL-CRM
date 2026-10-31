"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage, can, normRole } from "@/lib/roles";
import { saveRepair } from "@/lib/repair";
import { filesFrom } from "@/lib/docs";

export async function repairAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", key = String(fd.get("job_key") ?? "");
  try { if (!canPage(u.role, "Giao nhận & sửa chữa") || !["Giám đốc", "Sales", "Admin"].includes(normRole(u.role))) throw new Error("Tài khoản này chỉ xem; Sales/Admin/Giám đốc cập nhật phiếu.");
    key = await saveRepair(u, Object.fromEntries(fd), await filesFrom(fd, "photos"), can("see_cost", u.role)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/repair?k=${encodeURIComponent(key)}&${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}
