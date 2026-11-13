import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { pyPost } from "./py";
import type { User } from "./auth";

// Port render_customs_decl + save_declaration + urgent_release. Đọc file ECUS bằng hàm Python /api/ecus (đúng code app cũ).
const s = (v: any) => (v == null ? "" : String(v).trim()), K = (v: any) => s(v).toUpperCase();
export const URGENT_SRC = "giao gấp", URGENT_DONE = "giao gấp · NK đã về";
export async function decls() { return fetchAll("crm_customs_decl").catch(() => null as Row[] | null); }

/** Phiếu giao gấp mà hàng NK đã về đủ -> source = URGENT_DONE (mở xuất HĐ). */
export async function urgentRelease() {
  const [pays, track, sup, dc] = await Promise.all([fetchAll("crm_payments"), fetchAll("crm_tracking"), fetchAll("db_supplier_orders"), fetchAll("crm_customs_decl").catch(() => [] as Row[])]);
  const links = new Map(sup.filter((r) => s(r.po_number)).map((r) => [K(r.po_number), K(r.customer_po)]));
  const dpos = new Set(dc.filter((d) => s(d.kind) === "IMP").flatMap((d) => s(d.supplier_pos).split(",").map(K).filter(Boolean)));
  const ready = pays.filter((p) => s(p.source) === URGENT_SRC && s(p.payment_status) === "Đợi xuất hóa đơn").filter((p) => {
    const po = K(p.po_no), kids = track.filter((t) => s(t.order_type) === "NCC" && (links.get(K(t.po_no)) === po || K(t.po_no).startsWith(po + "-")));
    return kids.length > 0 && kids.every((t) => ["Arrived", "Delivered"].includes(s(t.status)) || dpos.has(K(t.po_no)));
  });
  for (const p of ready) await writeDb().from("crm_payments").update({ source: URGENT_DONE }).eq("id", p.id);
  return ready.length;
}

export async function saveDecl(u: User, file: { name: string; data: Buffer; type: string }, pos: string[], freight: number,
  method = "kg", manualValues?: unknown[], manualUnit = "amount") {
  const { h, lines } = await (await pyPost("ecus", { file: file.data.toString("base64"), freight, method, manual_values: manualValues, manual_unit: manualUnit })).json() as { h: Row; lines: Row[] };
  // Dùng tổng nguyên đồng do hàm Python tính, tránh lệch làm tròn giữa hai ngôn ngữ.
  freight = lines.reduce((a, l) => a + Number(l.freight_vnd), 0);
  const no = s(h.decl_no); if (!no) throw new Error("File chưa có số tờ khai (bản nháp / bản xác nhận). Lấy file tờ khai đã đăng ký trong ECUS.");
  const imp = h.kind === "IMP";
  const head: Row = Object.fromEntries(["decl_no", "kind", "type_code", "reg_date", "release_date", "importer", "exporter", "invoice_no", "invoice_date", "currency", "invoice_value", "customs_value_vnd", "fx_rate", "import_tax", "vat", "gross_kg", "bill_no"].map((k) => [k, h[k] ?? null]));
  Object.assign(head, { supplier_pos: imp ? pos.join(", ") : "", customer_pos: imp ? "" : pos.join(", "), freight_vnd: freight, file_name: file.name, created_by: u.username });
  const chk = [lines.reduce((a, l) => a + toFloat(l.import_tax), 0), lines.reduce((a, l) => a + toFloat(l.vat), 0)];
  const warn = imp && (Math.abs(chk[0] - toFloat(h.import_tax)) > 2 || Math.abs(chk[1] - toFloat(h.vat)) > 2) ? " ⚠️ Tổng thuế từng dòng lệch tổng tờ khai – kiểm tra lại file." : "";
  if (MOCK) return `Đã đọc tờ khai ${no}.${warn}`;
  const db = writeDb(), chkE = ({ error }: any) => { if (error) throw new Error(error.message); };
  chkE(await db.from("crm_customs_lines").delete().eq("decl_no", no)); chkE(await db.from("crm_customs_decl").delete().eq("decl_no", no));
  chkE(await db.from("crm_customs_decl").insert(head));
  chkE(await db.from("crm_customs_lines").insert(lines.map((l) => ({ decl_no: no, ...Object.fromEntries(["line_no", "hs_code", "description", "qty", "uom", "invoice_value", "unit_price", "customs_value_vnd", "import_tax_rate", "import_tax", "vat_rate", "vat", "est_kg", "freight_vnd"].map((k) => [k, l[k] ?? null])) }))));
  await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "lưu tờ khai HQ (web)", tbl: "crm_customs_decl", detail: `${no} · ${pos.join(", ")} · ${method} · ${manualUnit} · ${freight} VND` });
  let extra = "";
  if (imp && pos.length) { const n = await urgentRelease().catch(() => 0); if (n) extra += ` · mở xuất HĐ ${n} PO giao gấp`; }
  if (imp) try {   // tự học vào IMPORT DATA
    const lib = await fetchAll("crm_import_data"), norm = (v: any) => s(v).toLowerCase().replace(/\s+/g, " ");
    const seen = new Set(lib.map((r) => `${s(r.hscode)}|${norm(r.clearance_custom_info)}`)); let n0 = Math.max(0, ...lib.map((r) => Math.trunc(toFloat(r.no))));
    const add = lines.filter((l) => s(l.hs_code)).filter((l) => { const k = `${s(l.hs_code)}|${norm(l.description)}`; if (seen.has(k)) return false; seen.add(k); return true; }).map((l) => {
      const usd = s(h.currency) === "USD" ? toFloat(l.unit_price) : 0;
      return { no: String(++n0), name_in_forwarder: s(l.description).split(",")[0].slice(0, 120), qty: String(toFloat(l.qty)), uom: s(l.uom), import_price_usd: usd ? String(usd) : "", import_tax_percent: String(toFloat(l.import_tax_rate)), hscode: s(l.hs_code), clearance_custom_info: s(l.description) };
    });
    if (add.length) await db.from("crm_import_data").insert(add);
  } catch { /* không chặn lưu tờ khai */ }
  if (pos.length) try {
    const { saveDocs } = await import("./docs"), src = await fetchAll(imp ? "db_supplier_orders" : "db_customer_orders");
    const cus = s(src.find((o) => s(o.po_number) === pos[0])?.customer), rd = s(h.reg_date);
    await saveDocs(u, [file], { doc_type: "Tờ khai hải quan", doc_no: no, doc_date: /^\d{4}-\d{2}-\d{2}/.test(rd) ? rd.slice(0, 10).split("-").reverse().join("/") : undefined, customer: cus, po_no: pos.join(";"), amount: toFloat(h.customs_value_vnd) || toFloat(h.invoice_value) });
  } catch (e: any) { extra += ` · ⚠️ File chưa vào kho chứng từ: ${e?.message}`; }
  return `Đã lưu tờ khai ${no} (${lines.length} dòng${pos.length ? `, gắn ${pos.join(", ")}` : ""}).${warn}${extra}`;
}
