"use server";
import { getUser } from "@/lib/auth";
import { saveQuote, suggestNo, QuoteIn } from "@/lib/quoteSave";
import type { Line } from "@/lib/quoteCalc";

export async function saveQuoteAction(q: QuoteIn) {
  const u = getUser(); if (!u) return { ok: false, msg: "Hết phiên đăng nhập – đăng nhập lại." };
  try { const r = await saveQuote(u, q); return { ok: true, ...r }; }
  catch (e: any) { return { ok: false, msg: e?.message ?? String(e) }; }
}
export async function linkCustAction(lines: Line[], customer: string) {
  if (!getUser()) return { lines, n: 0 };
  const { linkCust } = await import("@/lib/linkCust"); return linkCust(lines, customer);
}
export async function suggestNoAction() { return suggestNo(); }

/** Tra Kho cho 1 dòng báo giá: mã / tên / specs -> giá mua gần nhất (chỉ vai trò thấy giá vốn). */
export async function lookupKho(q: string) {
  const u = getUser(); if (!u || q.trim().length < 2) return [];
  const { kho } = await import("@/lib/lists");
  const r = await kho({ q }, u.role);
  return r.cost ? r.rows.slice(0, 8).map((x) => ({ code: x.code, name: x.name, specs: x.specs, sup: x.sup, rmb: x.rmb, vnd: x.vnd, sell: r.price ? x.sell : 0, d: x.d })) : [];
}
