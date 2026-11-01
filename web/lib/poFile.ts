import "server-only";
import * as XLSX from "xlsx";
import { writeDb, Row, fetchAll } from "./db";
import { driveReady, upload, safeName, download } from "./drive";
import { createHash } from "crypto";

/** Same TXT-only layout as Streamlit supplier_po_text; never alter the XLSX form. */
export function poText(recs: Row[]) {
  const rmb = recs.some((r) => Number(r.buying_price_rmb) > 0);
  const priceKey = rmb ? "buying_price_rmb" : "buying_price_vnd";
  const clean = (v: unknown) => String(v ?? "").replace(/\|/g, "¦").trim().replace(/\s+/g, " ");
  const amount = (v: unknown) => Number(v) || 0;
  const num = (v: number) => Number(v.toFixed(2)).toLocaleString("en-US", { maximumFractionDigits: 2 });
  const nameWithCode = (r: Row) => {
    const name = clean(r.item_name), code = clean(r.item_code);
    if (!name) return code; // Fall back only to the actual item code; no inferred value.
    if (!code) return name;
    const safe = code.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(^|[^A-Za-z0-9])${safe}(?=$|[^A-Za-z0-9])`, "i").test(name) ? name : `${name} ${code}`;
  };
  // Unicode full-/wide-width glyphs must take two monospace columns.
  const isWide = (cp: number) => (cp >= 0x1100 && (cp <= 0x115f || cp === 0x2329 || cp === 0x232a ||
    (cp >= 0x2e80 && cp <= 0xa4cf && cp !== 0x303f) || (cp >= 0xac00 && cp <= 0xd7a3) ||
    (cp >= 0xf900 && cp <= 0xfaff) || (cp >= 0xfe10 && cp <= 0xfe19) ||
    (cp >= 0xfe30 && cp <= 0xfe6f) || (cp >= 0xff00 && cp <= 0xff60) ||
    (cp >= 0xffe0 && cp <= 0xffe6) || (cp >= 0x20000 && cp <= 0x3fffd)));
  const width = (v: string) => [...v].reduce((n, c) => n + (isWide(c.codePointAt(0) || 0) ? 2 : 1), 0);
  const pad = (v: string, w: number, right = false) => {
    const spaces = " ".repeat(Math.max(0, w - width(v)));
    return right ? spaces + v : v + spaces;
  };
  const headers = ["No", "Item Name", "Specs / Part Number", "Q'ty", "Unit Price", "Amount"];
  const cells = recs.map((r, i) => {
    const qty = amount(r.qty), unit = amount(r[priceKey]);
    return [String(i + 1), nameWithCode(r), clean(r.specs || r.item_code), num(qty), num(unit), num(qty * unit)];
  });
  const widths = headers.map((h, i) => Math.max(width(h), ...cells.map((c) => width(c[i]))));
  const lines = [headers.map((h, i) => pad(h, widths[i])).join(" | "),
    ...cells.map((c) => c.map((v, i) => pad(v, widths[i], i >= 3)).join(" | "))];
  lines.push("-".repeat(width(lines[0])), "TOTAL AMOUNT: " + num(recs.reduce((sum, r) => sum + amount(r.qty) * amount(r[priceKey]), 0)));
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
