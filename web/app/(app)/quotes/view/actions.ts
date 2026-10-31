"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { recordOutcome } from "@/lib/quoteSave";

export async function outcomeAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const no = String(fd.get("no")), c = String(fd.get("c")), back = `/quotes/view?no=${encodeURIComponent(no)}&c=${encodeURIComponent(c)}`;
  const items = fd.getAll("it").map((v) => JSON.parse(String(v)));
  let m = "";
  try { const n = await recordOutcome(u, no, c, items, fd.get("kind") === "won", String(fd.get("po") ?? ""), String(fd.get("reason") ?? ""), String(fd.get("note") ?? ""));
    m = `ok=${encodeURIComponent(`Đã ghi ${n} item ${fd.get("kind") === "won" ? "TRÚNG" : "TRƯỢT"}.`)}`; }
  catch (e: any) { m = `err=${encodeURIComponent(e?.message ?? String(e))}`; }
  redirect(`${back}&${m}`);
}
