import "server-only";
import * as XLSX from "xlsx";
import { writeDb, Row } from "./db";
import { driveReady, upload, safeName } from "./drive";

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

// File PO NCC dạng bảng (fallback _wb_from của app cũ) -> Drive PO_NCC/năm/NCC/tháng/PO khách + crm_po_files.
const NOTE = "MUST write this PO No. on invoice, packing list, cartons and DHL Shipper's Reference / 请务必在发票、装箱单、外箱及DHL运单参考号上注明此PO号";
export async function storeSupplierPo(no: string, sup: string, cpo: string, cus: string, date: string, recs: Row[]) {
  if (!driveReady()) return "";
  const cols = ["item_code", "item_name", "specs", "qty", "buying_price_rmb", "total_rmb", "exchange_rate", "buying_price_vnd", "total_vnd", "leadtime"];
  const sum = (k: string) => recs.reduce((a, r) => a + (Number(r[k]) || 0), 0);
  const ws = XLSX.utils.aoa_to_sheet([["PO No.", no, "", "Date", date], [NOTE], [], cols, ...recs.map((r) => cols.map((c) => r[c] ?? "")),
    ["TOTAL", "", "", sum("qty"), "", sum("total_rmb"), "", "", sum("total_vnd"), ""]]);
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, "PO NCC");
  const d = new Date(Date.now() + 7 * 36e5), path = ["PO_NCC", String(d.getUTCFullYear()), safeName(sup), String(d.getUTCMonth() + 1).padStart(2, "0"), safeName(cpo)], name = `${safeName(no)}.xlsx`;
  const { id, folderId } = await upload(Buffer.from(XLSX.write(wb, { type: "buffer", bookType: "xlsx" })), path, name, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
  const link = `https://drive.google.com/file/d/${id}/view`;
  await upload(Buffer.from(poText(recs), "utf8"), path, `${safeName(no)}.txt`, "text/plain").catch(() => null);
  await writeDb().from("crm_po_files").upsert({ supplier_po: no, supplier: sup, customer_po: cpo, customer: cus, file_name: name, file_id: id, folder_link: `https://drive.google.com/drive/folders/${folderId}`, file_link: link, stored_path: [...path, name].join(" / ") }, { onConflict: "supplier_po" });
  return link;
}
