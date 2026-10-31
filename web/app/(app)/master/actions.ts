"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveMaster, MKey } from "@/lib/master";

export async function saveMasterAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const k = String(fd.get("k")) as MKey, id = Number(fd.get("id")) || null, back = `/master?k=${k}`;
  let err = "";
  try { if (!canPage(u.role, "Master data")) throw new Error("Không có quyền sửa master data."); await saveMaster(u, k, id, Object.fromEntries(fd)); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(err ? `${back}&edit=${id ?? "new"}&err=${encodeURIComponent(err)}` : `${back}&ok=1`);
}

import { saveTemplate, delTemplates, importData } from "@/lib/master2";
export async function xAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const k = String(fd.get("k")); let err = "", msg = "";
  try { if (!canPage(u.role, "Master data")) throw new Error("Không có quyền.");
    const op = fd.get("op"), pw = String(fd.get("pw") ?? "");
    msg = op === "tmpl" ? await saveTemplate(u, fd.get("file") as File, String(fd.get("name") ?? "")) : op === "tdel" ? await delTemplates(u, fd.getAll("id").map(Number), pw) : await importData(u, fd.get("file") as File, pw); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/master?k=${k}&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}

import { syncPartners, importStock, importPrice, newSku, markSynced, addAlias, delAlias } from "@/lib/mdImport";
export async function mdAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const k = String(fd.get("k")), g = (n: string) => String(fd.get(n) ?? ""), f = fd.get("file") as File; let err = "", msg = "";
  try { if (!canPage(u.role, "Master data")) throw new Error("Không có quyền.");
    const op = g("op");
    msg = op === "kh" ? await syncPartners(u, f, "crm_customers") : op === "ncc" ? await syncPartners(u, f, "crm_suppliers") : op === "stock" ? await importStock(u, f)
      : op === "price" ? await importPrice(u, f, g("map")) : op === "sku" ? await newSku(u, g("type"), g("name"), g("specs"), g("unit"), Number(g("vat")), g("force") === "1")
      : op === "sync" ? await markSynced(u, fd.getAll("id").map(Number)) : op === "alias" ? await addAlias(u, g("sku"), g("pt"), g("partner"), g("ct"), g("code")) : await delAlias(u, Number(g("aid"))); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/master?k=${k}&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}

import { applyCodes, assignSales, importAssign, tgTest, linkSku, tgDigestSend } from "@/lib/mdMore";
export async function ptAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const k = String(fd.get("k")), g = (n: string) => String(fd.get(n) ?? ""), f = fd.get("file") as File; let err = "", msg = "";
  try { if (!canPage(u.role, "Master data")) throw new Error("Không có quyền.");
    const op = g("op");
    msg = op === "codes" ? await applyCodes(u, f, k === "ncc" ? "NCC" : "KH", g("ow") === "1", g("cr") === "1") : op === "assign" ? await assignSales(u, fd.getAll("cust").map(String), g("who"), g("eff"))
      : op === "aimp" ? await importAssign(u, f, g("eff")) : op === "link" ? await linkSku(u, fd.getAll("id").map((v) => ({ id: Number(v), sku: g(`sku_${v}`) })))
      : op === "digest" ? await tgDigestSend(u) : await tgTest(u); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`${k === "tg" ? "/users?t=tg" : `/master?k=${k}`}&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
