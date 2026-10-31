"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { deliver } from "@/lib/delivery";
import { filesFrom } from "@/lib/docs";
import { driveReady } from "@/lib/drive";
import { MOCK } from "@/lib/db";

export async function deliverAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "";
  try { if (!canPage(u.role, "Tracking")) throw new Error("Không có quyền.");
    if (!MOCK && !driveReady()) throw new Error("☁️ Chưa nối Google Drive – chưa chốt giao được.");
    msg = await deliver(u, String(fd.get("cus") ?? ""), String(fd.get("po") ?? ""), fd.getAll("id").map(Number), String(fd.get("day") ?? ""), await filesFrom(fd), fd.get("qc") === "1"); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/delivery?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
