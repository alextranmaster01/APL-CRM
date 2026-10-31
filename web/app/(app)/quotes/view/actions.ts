"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { loadQuote, recordOutcome } from "@/lib/quoteSave";
import { confirmPo } from "@/lib/poSave";
import { canPage } from "@/lib/roles";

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

export async function poAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const no = String(fd.get("no")), c = String(fd.get("c")), back = `/quotes/view?no=${encodeURIComponent(no)}&c=${encodeURIComponent(c)}`;
  let m = "";
  try {
    if (!canPage(u.role, "Quản lý PO")) throw new Error("Không có quyền tạo PO.");
    const q = await loadQuote(no, c); if (!q) throw new Error("Không tìm thấy báo giá.");
    const r = await confirmPo(u, { poNo: String(fd.get("po") ?? ""), customer: q.customer, quoteNo: q.quoteNo, params: q.params, lines: q.lines, salesOnly: fd.get("sales") === "1" });
    m = `ok=${encodeURIComponent(r.ncc.length ? `Đã lưu PO ${r.po} + ${r.ncc.length} PO NCC (${r.ncc.join(", ")}) + chi phí + tracking.` : `Đã lưu PO ${r.po} vào doanh số (không đặt NCC).`)}`;
  } catch (e: any) { m = `err=${encodeURIComponent(e?.message ?? String(e))}`; }
  redirect(`${back}&${m}`);
}
