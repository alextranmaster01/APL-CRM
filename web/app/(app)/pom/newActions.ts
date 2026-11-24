"use server";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { MOCK, fetchAll } from "@/lib/db";
import { pyPost } from "@/lib/py";
import { confirmPo } from "@/lib/poSave";
import type { PoLine } from "@/lib/poSave";
import { filesFrom, saveDocs } from "@/lib/docs";
import { DEFAULT_PARAMS } from "@/lib/quoteCalc";

// ☰ Nhập PO mới (Quản lý PO): cấu hình chi phí mặc định theo khách, 🚀 Tải PO & Load lịch sử (Python = đúng code app cũ), lưu PO.
export type Cfg = { tax: number; end: number; buy: number; vat: number; mgmt: number; pay: number };
export type PoRow = { warn: string; code: string; name: string; specs: string; qty: number; sku: string; quote_no: string; quote_price: number | null; quote_total?: number | null; category: string;
  rmb: number; rate: number; buy: number; ap: number; price: number; tax: number; vat: number; end: number; buyer: number; mgmt: number; pay: number; trans: number;
  supplier: string; leadtime: string; src_quote: string; logo?: string; customs?: string; replacement?: string;
  // PR #138 Streamlit: tính theo công thức Báo giá (auto) – công thức AP/Unit của dòng báo giá, round_step, AP/SL báo giá để đối chiếu
  forms?: Record<string, string>; round_step?: number; auto?: boolean; bg_ap?: number; bg_qty?: number };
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
      { warn: "✓ Khớp báo giá Q-001", code: "KHD-01", name: "Valve", specs: "DN15", qty: 3, sku: "", quote_no: "Q-001", quote_price: 1200000, quote_total: 3600000, category: "Spare part", rmb: 200, rate: 3600, buy: 720000, ap: 1100000, price: 1200000, tax: 5, vat: 0, end: 0, buyer: 0, mgmt: 0, pay: 0, trans: 0, supplier: "SKM", leadtime: "2-4WKS", src_quote: "Q-001", auto: true, forms: { "AP price(VND)": "=BUY*1.5278" }, round_step: 0, bg_ap: 1100000, bg_qty: 3 },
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
    const kind = String(fd.get("kind")), lines: PoLine[] = p.lines, src: string[] = p.srcQuotes ?? [];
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

/** 📥 Mở sửa PO (po_open_saved): bản chi phí đã lưu (full_data) -> nạp nguyên; chưa có -> dòng PO khách + giá mua gần nhất Kho. */
export type Money = { mEnd: number; mBuyer: number; mTax: number; mVat: number; mMgmt: number; mTrans: number; mPay: number };
export async function poOpenAction(customer: string, number: string): Promise<{ poNo?: string; customer?: string; poDate?: string; rows?: (PoRow & Partial<Money>)[]; msgs?: string[]; err?: string }> {
  try {
    need();
    const K = (c: any, n: any) => `${String(c ?? "").trim().toLowerCase()}\u0001${String(n ?? "").trim().toLowerCase()}`, key = K(customer, number);
    const chosen = (await fetchAll("db_customer_orders")).filter((r) => K(r.customer, r.po_number) === key);
    if (!chosen.length) throw new Error("PO này chưa có trong PO khách đã lưu. Xem dữ liệu nguồn trước khi nhập PO mới.");
    const d0 = String(chosen[0].order_date ?? ""), m = d0.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/), poDate = m ? `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}` : d0.slice(0, 10);
    let saved: any[] = [];
    for (const r of await fetchAll("crm_shared_history")) {
      if (K(r.customer, r.quote_no) !== key) continue;
      try { let c = r.config_data ?? {}; if (typeof c === "string") c = JSON.parse(c); if (Array.isArray(c?.full_data) && c.full_data.length) saved = c.full_data; } catch { /* bỏ qua */ }
    }
    const n = (v: any) => Number(String(v ?? "").replace(/,/g, "")) || 0, t = (v: any) => String(v ?? "").trim();
    if (saved.length) return { poNo: number, customer, poDate, msgs: [], rows: saved.filter((x) => x && typeof x === "object").map((x) => ({
      warn: t(x["Cảnh báo"]), code: t(x["Item code"]), name: t(x["Item name"]), specs: t(x.SPECS ?? x.Specs), replacement: t(x["Tên quy đổi"]), qty: n(x["Q'ty"]) || 1, sku: t(x.SKU), quote_no: t(x["Báo giá nguồn"]),
      quote_price: x["Giá báo giá(VND)"] == null || x["Giá báo giá(VND)"] === "" ? null : n(x["Giá báo giá(VND)"]),
      quote_total: x["Total báo giá(VND)"] == null || x["Total báo giá(VND)"] === "" ? null : n(x["Total báo giá(VND)"]), category: t(x["Loại hàng"]), logo: t(x.Logo), customs: t(x["Khai báo"]),
      rmb: n(x["Buying price(RMB)"]), rate: n(x["Exchange rate"]), buy: n(x["Buying price(VND)"]), ap: n(x["AP price(VND)"]), price: n(x["Unit price(VND)"]),
      tax: 0, vat: 0, end: 0, buyer: 0, mgmt: 0, pay: 0, trans: 0, supplier: t(x.Supplier), leadtime: t(x.Leadtime), src_quote: t(x._quote_no ?? x["Báo giá nguồn"]),
      mEnd: n(x["End user(%)"]), mBuyer: n(x["Buyer(%)"]), mTax: n(x["Import tax(%)"]), mVat: n(x.VAT), mMgmt: n(x["Management fee(%)"]), mTrans: n(x.Transportation), mPay: n(x["Payback(%)"]) })) };
    const lines = chosen.map((r) => ({ code: r.item_code, name: r.item_name, specs: r.specs, qty: r.qty, unit_price: r.unit_price, po_no: number, po_date: r.order_date, logo: r.has_logo, customs: r.customs_method }));
    if (MOCK) return { poNo: number, customer, poDate, msgs: [], rows: lines.map((l) => ({ warn: "💰 Giá mua gần nhất Kho", code: t(l.code), name: t(l.name), specs: t(l.specs), qty: n(l.qty) || 1, sku: "", quote_no: "", quote_price: null, category: "",
      rmb: 0, rate: 0, buy: 0, ap: n(l.unit_price), price: n(l.unit_price), tax: 0, vat: 0, end: 0, buyer: 0, mgmt: 0, pay: 0, trans: 0, supplier: "", leadtime: "", src_quote: "", logo: t(l.logo), customs: t(l.customs) })) };
    const cfg = await poDefaultsAction(customer);
    const r = await (await pyPost("po_read", { mode: "load", customer, params: cfg, lines })).json();
    const rows = (r.rows ?? []).map((x: PoRow, i: number) => (r.rows.length === chosen.length ? { ...x, logo: t(chosen[i].has_logo), customs: t(chosen[i].customs_method) } : x));
    return { poNo: number, customer, poDate, rows, msgs: r.msgs };
  } catch (e: any) { return { err: e?.message ?? String(e) }; }
}
