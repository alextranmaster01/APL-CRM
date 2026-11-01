import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { upload, safeName } from "./drive";
import { saveDocs } from "./docs";
import { INVOICE_WAIT } from "./invoices";
import type { User } from "./auth";
import { toFloat } from "./num";
import { parseDate, daysLeft } from "./today";

// Đếm ngược giao hàng (crm_po_follow chưa giao) + cảnh báo QC (port qc_block) + 1 điểm chốt giao kèm bằng chứng.
const s = (v: any) => (v == null ? "" : String(v).trim()), K = (v: any) => s(v).toUpperCase();
export async function delivery(q = "", view: "open" | "done" | "all" = "open") {
  const [fol, orders] = await Promise.all([fetchAll("crm_po_follow").catch(() => [] as Row[]), fetchAll("db_supplier_orders")]);
  const qc = (po: string) => orders.filter((o) => K(o.customer_po) === K(po) && toFloat(o.qty_received) > 0).flatMap((o) => {
    const n = s(o.item_code) || s(o.item_name);
    return s(o.qc_status) === "Lỗi" ? [`${n}: QC LỖI (${toFloat(o.qc_fail_qty)}) – ${s(o.qc_note)}`] : s(o.qc_status) !== "Đạt" ? [`${n}: chưa QC`] : [];
  });
  const groups = new Map<string, Row>();
  for (const r of fol) {
    const dv = s(r.status) === "delivered"; if (view === "open" ? dv : view === "done" ? !dv : false) continue;
    if (q && !`${r.po_no} ${r.customer} ${r.item_code} ${r.item_name}`.toLowerCase().includes(q.toLowerCase())) continue;
    const k = `${s(r.customer)}\u0000${s(r.po_no)}`, g = groups.get(k) ?? { po: s(r.po_no), cus: s(r.customer), lines: [] as Row[], done: [] as Row[], deadline: null as Date | null };
    if (dv) { g.done.push(r); groups.set(k, g); continue; }
    g.lines.push(r); const d = parseDate(r.deadline); if (d && (!g.deadline || d < g.deadline)) g.deadline = d; groups.set(k, g);
  }
  return [...groups.values()].filter((g) => view !== "open" || g.lines.length).map((g): Row => ({ ...g, days: g.deadline ? daysLeft(g.deadline.toISOString().slice(0, 10)) : null, qc: qc(g.po) }))
    .sort((a, b) => (a.days ?? 1e9) - (b.days ?? 1e9));
}

const dmy = (d: string) => d.split("-").reverse().join("/");
/** 1 điểm chốt giao (port _confirm ở Tracking): bằng chứng -> Drive CRM_PROOF/<PO> + kho chứng từ, follow delivered, phiếu chờ HĐ (needed/topup), tracking KH Delivered. */
export async function deliver(u: User, cus: string, po: string, ids: number[], day: string, files: { name: string; data: Buffer; type: string }[], qcOk: boolean) {
  if (!files.length) throw new Error("📎 Bắt buộc đính kèm bằng chứng giao hàng (ảnh / biên bản / file bất kỳ).");
  if (!day) throw new Error("Chọn ngày giao.");
  const g = (await delivery()).find((r) => r.cus === cus && r.po === po); if (!g) throw new Error("PO không còn chờ giao.");
  if (g.qc.length && !qcOk) throw new Error("PO còn cảnh báo QC – tick 'Vẫn giao' nếu đã kiểm tra.");
  const t: Row[] = g.lines.filter((l: Row) => !ids.length || ids.includes(Number(l.id))); if (!t.length) throw new Error("Chọn ít nhất 1 dòng.");
  let folderLink = "", docErr = "";
  if (!MOCK) {
    for (const f of files) { const { folderId } = await upload(f.data, ["CRM_PROOF", safeName(K(po))], f.name, f.type || "application/octet-stream"); folderLink = `https://drive.google.com/drive/folders/${folderId}`; }
    try { await saveDocs(u, files, { doc_type: "Biên bản giao hàng", doc_date: dmy(day), customer: cus, po_no: po, amount: t.reduce((a, r) => a + toFloat(r.amount), 0) }); }
    catch (e: any) { docErr = `chưa lưu vào kho chứng từ (${e?.message}) – thêm tay ở Hóa đơn & Chứng từ`; }
  }
  const dd = new Date(day + "T00:00:00Z"), names = files.map((f) => f.name).join(", ");
  const loads = t.map((r) => { const dl = parseDate(r.deadline); return { id: r.id, late: dl ? Math.max(0, Math.round((dd.getTime() - dl.getTime()) / 864e5)) : 0 }; });
  const amt = t.reduce((a, r) => a + toFloat(r.amount), 0), pays = await fetchAll("crm_payments");
  const matching = pays.filter((p) => K(p.po_no) === K(po) && K(p.partner) === K(cus));
  const foreign = pays.filter((p) => K(p.po_no) === K(po) && K(p.partner) !== K(cus));
  if (foreign.length) throw new Error("Trùng PO với phiếu thanh toán khách khác; dừng để tránh cập nhật nhầm.");
  const waits = matching.filter((p) => s(p.payment_status) === INVOICE_WAIT);
  if (waits.length > 1) throw new Error("Nhiều phiếu chờ hóa đơn cho cùng PO; cần xử lý thủ công.");
  const wait = waits[0], has = matching.length > 0, allDone = g.lines.length === t.length;
  if (!MOCK) {
    const db = writeDb();
    for (const l of loads) { const { error } = await db.from("crm_po_follow").update({ status: "delivered", delivered_date: day, late_days: l.late, delivered_by: u.username, proof_folder: folderLink, proof_files: names }).eq("id", l.id); if (error) throw new Error(error.message); }
    if (!has) await db.from("crm_payments").insert({ po_no: po, partner: cus, payment_status: INVOICE_WAIT, eta_payment: "", delivered_date: dmy(day), amount: amt, source: "giao hàng" });
    else if (wait) { const pd = parseDate(wait.delivered_date); await db.from("crm_payments").update({ amount: toFloat(wait.amount) + amt, delivered_date: !pd || dd > pd ? dmy(day) : s(wait.delivered_date) }).eq("id", wait.id); }
    if (allDone) for (const tr of (await fetchAll("crm_tracking")).filter((x) => K(x.po_no) === K(po) && s(x.order_type) === "KH" && s(x.status) !== "Delivered")) {
      const load: Row = { status: "Delivered", delivered_on: day, last_update: dmy(day) }; if (folderLink && !s(tr.proof_folder).startsWith("http")) load.proof_folder = folderLink;
      await db.from("crm_tracking").update(load).eq("id", tr.id).eq("order_type", "KH"); }
    await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "Chốt giao hàng (web)", tbl: "crm_po_follow", detail: `${po} · ${cus} · ${t.length} dòng · ${files.length} file` });
  }
  const nLate = loads.filter((l) => l.late > 0).length;
  return `Đã chốt giao ${t.length} dòng${nLate ? ` – ${nLate} dòng TRỄ` : " – đúng hạn"} · ${files.length} file bằng chứng${!has ? " · tạo phiếu chờ xuất HĐ" : ""}${docErr ? ` · ⚠️ ${docErr}` : ""}`;
}

/** ↩️ Bỏ đã giao (Streamlit btn_pf_undo, sau PR #82): dòng về 'open'; phiếu chờ HĐ của PO còn dòng đã giao -> giữ, amount = tổng còn lại; hết -> xoá. */
export async function undeliver(u: User, cus: string, po: string) {
  const fol = await fetchAll("crm_po_follow"), sel = fol.filter((r) => s(r.customer) === cus && s(r.po_no) === po && s(r.status) === "delivered");
  if (!sel.length) throw new Error("PO không có dòng đã giao.");
  if (MOCK) return `Đã bỏ đã giao ${sel.length} dòng.`;
  const db = writeDb(), ids = new Set(sel.map((r) => r.id));
  for (const r of sel) await db.from("crm_po_follow").update({ status: "open", delivered_date: "", late_days: 0 }).eq("id", r.id);
  const left = fol.filter((r) => K(r.po_no) === K(po) && K(r.customer) === K(cus) && s(r.status) === "delivered" && !ids.has(r.id)).reduce((a, r) => a + toFloat(r.amount), 0);
  const hasLeft = fol.some((r) => K(r.po_no) === K(po) && K(r.customer) === K(cus) && s(r.status) === "delivered" && !ids.has(r.id));
  for (const p of (await fetchAll("crm_payments")).filter((p) => K(p.po_no) === K(po) && K(p.partner) === K(cus) && s(p.payment_status) === INVOICE_WAIT))
    hasLeft ? await db.from("crm_payments").update({ amount: left }).eq("id", p.id) : await db.from("crm_payments").delete().eq("id", p.id);
  await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "Bỏ đã giao (web)", tbl: "crm_po_follow", detail: `${po} · ${cus} · ${sel.length} dòng` });
  return `Đã bỏ đã giao ${sel.length} dòng – PO trở lại chờ giao.`;
}
