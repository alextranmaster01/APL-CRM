"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { markPaid, issueInvoice } from "@/lib/invoices";
import { filesFrom, saveDocs, docTrash } from "@/lib/docs";
import { driveReady } from "@/lib/drive";
import { MOCK } from "@/lib/db";

export async function paidAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "";
  try { if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền."); await markPaid(u, Number(fd.get("id")), String(fd.get("day") ?? "")); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/invoices?t=pay&${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}

export async function invAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "1";
  try { if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền.");
    if (!MOCK && !driveReady()) throw new Error("Chưa nối Google Drive (thiếu GOOGLE_* trên Vercel).");
    const r = await issueInvoice(u, fd.getAll("id").map(Number), String(fd.get("no") ?? ""), String(fd.get("day") ?? ""), await filesFrom(fd));
    msg = `HĐ ${fd.get("no")} · hạn TT ${r.load.eta_payment}${r.dups.length ? ` · file trùng: ${r.dups.join("; ")}` : ""}`; }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/invoices?t=inv&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}

export async function docAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "1";
  try { if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền.");
    if (fd.get("trash")) await docTrash(u, Number(fd.get("trash")), fd.get("restore") === "1");
    else if (fd.get("edit")) { const { docEdit } = await import("@/lib/docs"); const d = Object.fromEntries(fd); if (d.doc_date) d.doc_date = String(d.doc_date).split("-").reverse().join("/"); await docEdit(u, Number(fd.get("edit")), d); }
    else { if (!MOCK && !driveReady()) throw new Error("Chưa nối Google Drive.");
      const g = (k: string) => String(fd.get(k) ?? "").trim(), day = g("day");
      if (!g("customer") || !g("po_no")) throw new Error("Nhập khách và số PO.");
      const r = await saveDocs(u, await filesFrom(fd), { doc_type: g("doc_type"), doc_no: g("doc_no"), doc_date: day && day.split("-").reverse().join("/"), customer: g("customer"), po_no: g("po_no"), note: g("note"), entity: g("entity") || undefined, amount: Number(g("amount")) || 0 });
      if (!r.saved.length && !r.dups.length) throw new Error("Chọn file."); if (!r.saved.length) throw new Error(`File này đã có trong kho, không lưu lại: ${r.dups.join("; ")}`); msg = `${r.saved.length} file${r.dups.length ? ` · bỏ qua file trùng: ${r.dups.join("; ")}` : ""}`; } }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/invoices?t=docs&${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}

export async function payAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const g = (k: string) => String(fd.get(k) ?? "").trim(), op = g("op");
  let err = "", t = "pay";
  try { if (!canPage(u.role, "Hóa đơn & Chứng từ")) throw new Error("Không có quyền.");
    const { savePayment, delPayment, releaseUrgent } = await import("@/lib/invoices");
    if (op === "del") await delPayment(u, Number(g("id")), g("pw"));
    else if (op === "urgent") { await releaseUrgent(u, fd.getAll("uid").map(Number)); t = "inv"; }
    else { const files = await filesFrom(fd); if (files.length && !MOCK && !driveReady()) throw new Error("Chưa nối Google Drive.");
      await savePayment(u, Number(g("id")), g("inv"), g("inv_day"), g("st"), g("paid_day"), files); } }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/invoices?t=${t}&${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}
