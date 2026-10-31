"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveDecl } from "@/lib/customs";
import { filesFrom } from "@/lib/docs";

export async function declAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "";
  try { if (!canPage(u.role, "Invoice(HQ)")) throw new Error("Không có quyền.");
    const [f] = await filesFrom(fd); if (!f) throw new Error("Chọn file tờ khai ECUS (.xls / .xlsx).");
    msg = await saveDecl(u, f, fd.getAll("pos").map(String).filter(Boolean), Number(fd.get("freight") || 0)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/shipments?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
