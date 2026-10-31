"use server";
import { getUser } from "@/lib/auth";
import { saveQuote, suggestNo, QuoteIn } from "@/lib/quoteSave";
import type { Line, Params } from "@/lib/quoteCalc";
import { matchQuote, newBuyRows, saveNewBuy } from "@/lib/quoteMatch";
import { can } from "@/lib/roles";

export async function saveQuoteAction(q: QuoteIn & { project?: { code: string; ids: unknown[] } }) {
  const u = getUser(); if (!u) return { ok: false, msg: "Hết phiên đăng nhập – đăng nhập lại." };
  try { const r = await saveQuote(u, q);
    if (q.project && r.status !== "same") await (await import("@/lib/projectQuote")).linkProjectQuote(u, q.project.code, q.project.ids, r.no).catch(() => {});   // gắn số BG vào dự án như Streamlit
    return { ok: true, ...r }; }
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

/** 🔗 Matching & tính giá tại bảng này (đúng logic app cũ). */
export async function matchAction(lines: Line[], params: Params, customer: string, quoteNo: string) {
  const u = getUser(); if (!u) return { ok: false as const, msg: "Hết phiên đăng nhập – đăng nhập lại." };
  try { return { ok: true as const, res: await matchQuote(lines, params, customer, quoteNo) }; } catch (e: any) { return { ok: false as const, msg: e?.message ?? String(e) }; }
}
/** 💲 Lưu giá mua mới vào kho: bước 1 so với kho, bước 2 ghi các dòng đã tick. */
export async function newBuyAction(lines: Line[], params: Params, customer: string) {
  const u = getUser(); if (!u || !can("see_cost", u.role)) return { ok: false as const, msg: "Không có quyền xem giá mua." };
  try { return { ok: true as const, rows: await newBuyRows(lines, params, customer) }; } catch (e: any) { return { ok: false as const, msg: e?.message ?? String(e) }; }
}
export async function newBuySaveAction(picks: { rec: Record<string, any>; supplier: string }[], quoteNo: string) {
  const u = getUser(); if (!u || !can("see_cost", u.role)) return { ok: false as const, msg: "Không có quyền." };
  try { return { ok: true as const, n: await saveNewBuy(u, picks, quoteNo) }; } catch (e: any) { return { ok: false as const, msg: e?.message ?? String(e) }; }
}
