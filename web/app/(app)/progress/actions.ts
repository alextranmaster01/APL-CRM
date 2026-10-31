"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { updateProgress, Kind } from "@/lib/progress";
import { filesFrom } from "@/lib/docs";

export async function saveProgress(fd: FormData) {
  const u = getUser(), kind = String(fd.get("kind")) as Kind, id = Number(fd.get("id")), back = `/progress?kind=${kind}&id=${id}`;
  if (!u) redirect("/login");
  if (fd.get("confirm") !== "1") redirect(`${back}&err=${encodeURIComponent("Cần xác nhận trước khi lưu.")}`);
  let err = "";
  try { await updateProgress(u, kind, id, String(fd.get("action")), String(fd.get("day")), String(fd.get("note") ?? ""), await filesFrom(fd)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `${back}&err=${encodeURIComponent(err)}` : `${back}&ok=1`);
}
