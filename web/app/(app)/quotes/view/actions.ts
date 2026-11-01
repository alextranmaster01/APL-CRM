"use server";
import { redirect } from "next/navigation";
import { filesFrom, saveDocs } from "@/lib/docs";
import { getUser } from "@/lib/auth";
import { loadQuote, recordOutcome } from "@/lib/quoteSave";
import { confirmPo } from "@/lib/poSave";
import { canPage } from "@/lib/roles";

/** 1 form kết quả: tick item -> Trúng PO (có quyền Quản lý PO: tạo PO khách + PO NCC + tracking; không có: chỉ ghi TRÚNG) hoặc Trượt. */
export async function resultAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const no = String(fd.get("no")), c = String(fd.get("c")), back = `/quotes/view?no=${encodeURIComponent(no)}&c=${encodeURIComponent(c)}`;
  const won = fd.get("kind") === "won", po = String(fd.get("po") ?? "").trim();
  let m = "";
  try {
    const q = await loadQuote(no, c); if (!q) throw new Error("Không tìm thấy báo giá.");
    const idx = new Set(fd.getAll("it").map(Number)), ld = { logo: String(fd.get("logo") ?? ""), customs: String(fd.get("customs") ?? "") };
    const lines = q.lines.filter((_, i) => idx.has(i)).map((l) => ({ ...l, ...ld }));   // PO khách: Logo + Khai báo áp cả PO
    if (!lines.length) throw new Error("Tick ít nhất 1 item.");
    if (won && !po) throw new Error("Nhập số PO khách.");
    if (won && canPage(u.role, "Quản lý PO")) {
      const r = await confirmPo(u, { poNo: po, customer: q.customer, quoteNo: q.quoteNo, params: q.params, lines, salesOnly: fd.get("sales") === "1" });
      const fs = await filesFrom(fd); let w = "";
      if (fs.length) try { const d = await saveDocs(u, fs, { doc_type: "PO khách hàng", doc_no: r.po, customer: q.customer, po_no: r.po }); w = ` · lưu ${d.saved.length} file PO khách`; } catch (e: any) { w = ` · ⚠️ chưa lưu file PO (${e?.message})`; }
      m = (r.ncc.length ? `TRÚNG ${lines.length} item · đã lưu PO ${r.po} + ${r.ncc.length} PO NCC (${r.ncc.join(", ")}) + chi phí + tracking.` : `TRÚNG ${lines.length} item · đã lưu PO ${r.po} vào doanh số (không đặt NCC).`) + w;
    } else {
      const n = await recordOutcome(u, no, c, lines.map((l) => ({ code: l.code, name: l.name, specs: l.specs, qty: Number(l.qty) || 1 })), won, po, String(fd.get("reason") ?? ""), String(fd.get("note") ?? ""));
      m = `Đã ghi ${n} item ${won ? "TRÚNG" : "TRƯỢT"}.`;
    }
    m = `ok=${encodeURIComponent(m)}`;
  } catch (e: any) { m = `err=${encodeURIComponent(e?.message ?? String(e))}`; }
  redirect(`${back}&${m}`);
}
