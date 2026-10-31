"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { can } from "@/lib/roles";
import { dedup, codeImport, codeReset, imgReset, saveImages } from "@/lib/khoTools";

export async function toolAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const op = String(fd.get("op")), pw = String(fd.get("pw") ?? "");
  let err = "", msg = "";
  try {
    if (!can("see_cost", u.role)) throw new Error("Không có quyền ghi Kho.");
    if (op !== "img" && !can("danger", u.role)) throw new Error("Chỉ Giám đốc / Admin.");
    msg = op === "dedup" ? await dedup(u, pw) : op === "codeimp" ? await codeImport(u, fd.get("file") as File) : op === "codereset" ? await codeReset(u, pw)
      : op === "imgreset" ? await imgReset(u, pw, fd.get("scope") !== "all")
      : await saveImages(u, [...fd.getAll("pick").map((v) => [Number(v), String(fd.get(`h_${v}`) ?? "{}")] as const),
          ...[...fd.keys()].filter((k) => /^s_\d+$/.test(k)).map((k) => [Number(k.slice(2)), String(fd.get(`sv_${k.slice(2)}_${fd.get(k)}`) ?? "{}")] as const)]
          .map(([id, s]) => { const j = JSON.parse(s); return { id, urls: j.urls ?? [], page: j.page ?? "", pn: j.pn ?? "" }; }));
  } catch (e: any) { err = e?.message ?? String(e); }
  redirect(`${op === "img" ? "/kho/images" : "/kho/tools"}?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
