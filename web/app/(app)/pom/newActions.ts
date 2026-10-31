"use server";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { MOCK, fetchAll } from "@/lib/db";
import { pyPost } from "@/lib/py";
import { confirmPo } from "@/lib/poSave";
import { filesFrom, saveDocs } from "@/lib/docs";
import { DEFAULT_PARAMS, type Line } from "@/lib/quoteCalc";

// ☰ Nhập PO mới (Quản lý PO): cấu hình chi phí mặc định theo khách, 🚀 Tải PO & Load lịch sử (Python = đúng code app cũ), lưu PO.
export type Cfg = { tax: number; end: number; buy: number; vat: number; mgmt: number; pay: number };
export type PoRow = { warn: string; code: string; name: string; specs: string; qty: number; sku: string; quote_no: string; quote_price: number | null; category: string;
  rmb: number; rate: number; buy: number; ap: number; price: number; tax: number; vat: number; end: number; buyer: number; mgmt: number; pay: number; trans: number;
  supplier: string; leadtime: string; src_quote: string };
const need = () => { const u = getUser(); if (!u || !canPage(u.role, "Quản lý PO")) throw new Error("Không có quyền."); return u; };

export async function poDefaultsAction(customer: string): Promise<Cfg> {
  need();
  const zero = { tax: 0, end: 0, buy: 0, vat: 0, mgmt: 0, pay: 0 };
  if (MOCK || !customer) return zero;
  try { return await (await pyPost("po_read", { mode: "defaults", customer })).json(); } catch { return zero; }
}

export async function poLoadAction(fd: FormData): Promise<{ rows?: PoRow[]; msgs?: string[]; po_no?: string; po_date?: string; customer?: string; err?: string }> {
  try {
    need();
    const fs = fd.getAll("files").filter((f): f is File => f instanceof File && f.size > 0);
    if (!fs.length) throw new Error("Chưa upload file PO!");
    const customer = String(fd.get("customer") ?? ""), params = JSON.parse(String(fd.get("params") ?? "{}"));
    if (MOCK) return { rows: [
      { warn: "✓ Khớp báo giá Q-001", code: "KHD-01", name: "Valve", specs: "DN15", qty: 3, sku: "", quote_no: "Q-001", quote_price: 1200000, category: "Spare part", rmb: 200, rate: 3600, buy: 720000, ap: 1100000, price: 1200000, tax: 5, vat: 0, end: 0, buyer: 0, mgmt: 0, pay: 0, trans: 0, supplier: "SKM", leadtime: "2-4WKS", src_quote: "Q-001" },
      { warn: "⚠️ New Item | ⚠️ Chưa xác định NCC – chọn Supplier trước khi đặt hàng", code: "XYZ-9", name: "Pump", specs: "", qty: 1, sku: "", quote_no: "", quote_price: null, category: "", rmb: 0, rate: 0, buy: 0, ap: 5000000, price: 5000000, tax: 0, vat: 0, end: 0, buyer: 0, mgmt: 0, pay: 0, trans: 0, supplier: "", leadtime: "", src_quote: "" }],
      msgs: [], po_no: "", po_date: "", customer: customer || "Samsung Electronics" };
    const files = await Promise.all(fs.map(async (f) => ({ name: f.name, b64: Buffer.from(await f.arrayBuffer()).toString("base64") })));
    const custList = [...new Set((await fetchAll("crm_customers")).map((r) => String(r.short_name ?? "").trim()).filter(Boolean))];
    return await (await pyPost("po_read", { mode: "load", customer, cust_list: custList, params, files })).json();
  } catch (e: any) { return { err: e?.message ?? String(e) }; }
}

/** kind: all = ✅ XÁC NHẬN PO · sales = 💰 Chỉ lưu doanh số · ncc = 🏭 Đặt hàng NCC (+ chi phí). */
export async function poSaveAction(fd: FormData): Promise<{ ok?: string; warn?: string; err?: string }> {
  try {
    const u = need(), p = JSON.parse(String(fd.get("payload")));
    const kind = String(fd.get("kind")), lines: Line[] = p.lines, src: string[] = p.srcQuotes ?? [];
    const r = await confirmPo(u, { poNo: p.poNo, customer: p.customer, quoteNo: "", params: { ...DEFAULT_PARAMS, ...p.params }, lines, srcQuotes: src,
      poDate: p.poDate, overwrite: !!p.overwrite, salesOnly: kind === "sales", nccOnly: kind === "ncc" });
    let warn = "";
    const fs = kind === "ncc" ? [] : await filesFrom(fd);
    if (fs.length) try { const d = await saveDocs(u, fs, { doc_type: "PO khách hàng", doc_no: r.po, customer: p.customer, po_no: r.po }); warn = `Đã lưu ${d.saved.length} file PO khách vào Chứng từ.`; }
      catch (e: any) { warn = `⚠️ Chưa lưu file PO (${e?.message}) – thêm tay ở Hóa đơn & Chứng từ.`; }
    const ok = kind === "sales" ? `✅ Đã lưu PO ${r.po} vào doanh số: ${lines.length} dòng.`
      : kind === "ncc" ? `✅ Đã đặt ${r.ncc.length} PO NCC (${r.ncc.join(", ")}) + lưu chi phí.`
      : `✅ Đã lưu PO ${r.po}: PO khách + ${r.ncc.length} PO NCC (${r.ncc.join(", ")}) + chi phí + tracking!`;
    return { ok, warn };
  } catch (e: any) { return { err: e?.message ?? String(e) }; }
}
