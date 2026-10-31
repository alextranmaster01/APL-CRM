"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveQc } from "@/lib/qc";

export async function qcAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "";
  try { if (!canPage(u.role, "Tracking")) throw new Error("Không có quyền.");
    msg = await saveQc(u, fd.getAll("id").map((v) => { const id = Number(v); return { id, qc: String(fd.get(`qc_${id}`) ?? ""), bad: Number(fd.get(`bad_${id}`) || 0), note: String(fd.get(`note_${id}`) ?? "") }; })); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/qc?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
