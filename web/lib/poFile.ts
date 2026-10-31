import "server-only";
import * as XLSX from "xlsx";
import { writeDb, Row, fetchAll } from "./db";
import { driveReady, upload, safeName, download } from "./drive";
import { createHash } from "crypto";

/** Port supplier_po_text: bảng chữ căn cột để dán chat/email NCC. */
export function poText(recs: Row[]) {
  const rmb = recs.some((r) => Number(r.buying_price_rmb) > 0), pk = rmb ? "buying_price_rmb" : "buying_price_vnd";
  const num = (v: number) => (Math.round(v * 100) / 100).toLocaleString("en-US", { maximumFractionDigits: 2 });
  const sp = (v: any) => String(v ?? "").split(/\s+/).filter(Boolean).join(" ");
  const cells = recs.map((r, i) => [String(i + 1), sp(r.item_name), sp(r.specs || r.item_code), num(Number(r.qty) || 0), num(Number(r[pk]) || 0), num((Number(r.qty) || 0) * (Number(r[pk]) || 0))]);
  const heads = ["No", "Item Name", "Specs/Part Number", "Q'ty", "Unit Price", "Amount"], w = heads.map((h, i) => Math.max(h.length, ...cells.map((c) => c[i].length)));
  const lines = [heads.map((h, i) => h.padEnd(w[i])).join(" | "), ...cells.map((c) => c.map((v, i) => (i < 3 ? v.padEnd(w[i]) : v.padStart(w[i]))).join(" | "))];
  lines.push("-".repeat(lines[0].length), "Total Amount: " + num(recs.reduce((a, r) => a + (Number(r.qty) || 0) * (Number(r[pk]) || 0), 0)));
  return lines.join("\n") + "\n";
}

// File PO NCC: form QUOTE-APL (fill_supplier_po), lỗi thì bảng (fallback _wb_from) -> Drive PO_NCC/năm/NCC/tháng/PO khách + crm_po_files.
const NOTE = "MUST write this PO No. on invoice, packing list, cartons and DHL Shipper's Reference / 请务必在发票、装箱单、外箱及DHL运单参考号上注明此PO号";
/** Form QUOTE-APL (Master data › Template) -> PO NCC qua hàm Python /api/po_form (đúng code app cũ). Lỗi -> null (dùng bảng). */
async function formPo(no: string, sup: string, recs: Row[]) {
  const host = process.env.VERCEL_PROJECT_PRODUCTION_URL; if (!host) return null;
  const t = (await fetchAll("crm_templates")).reverse().find((r) => String(r.template_name ?? "").trim().toUpperCase() === "QUOTE-APL" && r.file_id); if (!t) return null;
  const tpl = Buffer.from(await (await download(String(t.file_id))).arrayBuffer()).toString("base64");
  const sr = (await fetchAll("crm_suppliers")).find((r) => String(r.short_name ?? "") === sup) ?? {}, rmb = recs.some((r) => Number(r.buying_price_rmb) > 0);
  const lts = recs.map((r) => String(r.leadtime ?? "")).filter(Boolean), ltd = (v: string) => Number(v.match(/\d+/)?.[0] ?? 0);
  const r = await fetch(`https://${host}/api/py?f=po_form`, { method: "POST", headers: { "content-type": "application/json", "x-key": createHash("sha256").update(process.env.GOOGLE_CLIENT_SECRET ?? "").digest("hex") },
    body: JSON.stringify({ template: tpl, entity: "APL", po_no: no, currency: rmb ? "CNY" : "VND", leadtime: lts.sort((a, b) => ltd(b) - ltd(a))[0] ?? "",
      supplier: { short: sup, name: sr.eng_name || sr.vn_name || sup, address: sr.address_1 ?? "", contact: sr.contact_person ?? "", phone: sr.phone ?? "" },
      lines: recs.map((x) => ({ name: x.item_name, code: x.item_code, specs: x.specs, qty: Number(x.qty) || 0, unit: "EA", price: Number(rmb ? x.buying_price_rmb : x.buying_price_vnd) || 0 })) }) });
  return r.ok ? Buffer.from(await r.arrayBuffer()) : null;
}

export async function storeSupplierPo(no: string, sup: string, cpo: string, cus: string, date: string, recs: Row[]) {
  if (!driveReady()) return "";
  const cols = ["item_code", "item_name", "specs", "qty", "buying_price_rmb", "total_rmb", "exchange_rate", "buying_price_vnd", "total_vnd", "leadtime"];
  const sum = (k: string) => recs.reduce((a, r) => a + (Number(r[k]) || 0), 0);
  const ws = XLSX.utils.aoa_to_sheet([["PO No.", no, "", "Date", date], [NOTE], [], cols, ...recs.map((r) => cols.map((c) => r[c] ?? "")),
    ["TOTAL", "", "", sum("qty"), "", sum("total_rmb"), "", "", sum("total_vnd"), ""]]);
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, "PO NCC");
  const d = new Date(Date.now() + 7 * 36e5), path = ["PO_NCC", String(d.getUTCFullYear()), safeName(sup), String(d.getUTCMonth() + 1).padStart(2, "0"), safeName(cpo)], name = `${safeName(no)}.xlsx`;
  const data = (await formPo(no, sup, recs).catch(() => null)) ?? Buffer.from(XLSX.write(wb, { type: "buffer", bookType: "xlsx" }));
  const { id, folderId } = await upload(data, path, name, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
  const link = `https://drive.google.com/file/d/${id}/view`;
  await upload(Buffer.from(poText(recs), "utf8"), path, `${safeName(no)}.txt`, "text/plain").catch(() => null);
  await writeDb().from("crm_po_files").upsert({ supplier_po: no, supplier: sup, customer_po: cpo, customer: cus, file_name: name, file_id: id, folder_link: `https://drive.google.com/drive/folders/${folderId}`, file_link: link, stored_path: [...path, name].join(" / ") }, { onConflict: "supplier_po" });
  return link;
}
