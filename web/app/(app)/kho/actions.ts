"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { can } from "@/lib/roles";
import { importKho, saveKhoRow, delKhoRow, renameCustomerPo } from "@/lib/kho";

export async function khoAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "";
  try { if (!can("see_cost", u.role)) throw new Error("Không có quyền ghi Kho.");
    const op = String(fd.get("op")), id = Number(fd.get("id") || 0);
    msg = op === "rename" ? await renameCustomerPo(u, String(fd.get("pair") ?? ""), String(fd.get("new") ?? ""), String(fd.get("pw") ?? ""), fd.get("confirm") === "1") : op === "import" ? await importKho(u, fd.get("file") as File, Number(fd.get("rate") || 0), String(fd.get("mode"))) : op === "del" ? await delKhoRow(u, id) : await saveKhoRow(u, id, fd); }
  catch (e: any) { err = e?.message ?? String(e); }
  const back = String(fd.get("back") ?? "");
  redirect(`/kho?${back ? back + "&" : ""}${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
