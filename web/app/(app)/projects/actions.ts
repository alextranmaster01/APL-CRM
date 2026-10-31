"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { createProject, updateProject } from "@/lib/projects";

export async function projectAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const d = Object.fromEntries(fd), code = String(d.code ?? "");
  let err = "", sel = code;
  try {
    if (!canPage(u.role, "Dự án")) throw new Error("Không có quyền.");
    if (code) await updateProject(u, code, d, String(d.old_stage ?? "")); else sel = await createProject(u, d);
  } catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/projects?${sel ? `p=${encodeURIComponent(sel)}&` : ""}${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}
