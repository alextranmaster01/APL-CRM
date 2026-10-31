"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveIssue } from "@/lib/issues";

export async function saveIssueAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "";
  try { if (!canPage(u.role, "Issue")) throw new Error("Không có quyền."); await saveIssue(u, Number(fd.get("id")) || null, Object.fromEntries(fd)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `/issues?err=${encodeURIComponent(err)}` : "/issues?ok=1");
}
