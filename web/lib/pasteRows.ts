// Dán bảng từ Excel / RFQ (tab giữa các cột). Có dòng tiêu đề -> nhận cột theo tên (QF_COLS của Streamlit); không có -> Mã | Tên | Specs | SL | ĐVT.
import { normKey } from "./num";
import { emptyLine, Line } from "./quoteCalc";

const QF: Record<string, string[]> = {
  code: ["itemcode", "code", "mahang", "partnumber", "partno", "pn"], name: ["itemname", "name", "tenhang", "description", "namedescription", "tenhanghoa", "itemdescriptiondetailedspecifications"],
  specs: ["specs", "specspartnumber", "quycach", "specification"], qty: ["qty", "quantity", "soluong", "sl", "estqty"], unit: ["unit", "uom", "donvi", "dvt", "donvitinh"],
  price: ["unitprice", "dongia", "price", "unitpricevnd", "giaban", "dongiavnd"], leadtime: ["leadtime", "thoigiangiao"], category: ["category", "loaihang"],
  buyVnd: ["buyingpricevnd", "giavon", "giamua", "giamuavnd", "buyingprice"], ap: ["ap", "appricevnd", "apprice", "giaap"], rmb: ["buyingpricermb", "giamuarmb", "rmb"],
  rate: ["exchangerate", "tygia", "rate"], supplier: ["supplier", "ncc", "nhacungcap"],
};
const MAP: Record<string, keyof Line> = { code: "code", name: "name", specs: "specs", qty: "qty", unit: "unit", price: "price", leadtime: "leadtime", category: "category",
  buyVnd: "buyVnd", ap: "ap", rmb: "rmb", rate: "rate", supplier: "supplier" };
const ALIAS: Record<string, keyof Line> = Object.fromEntries(Object.entries(QF).flatMap(([k, a]) => a.map((x) => [x, MAP[k]])));
// Thêm nhãn cột của chính bảng web (Part number/ code, Tên hạng mục, Q'ty, ĐVT…)
Object.assign(ALIAS, { partnumbercode: "code", tenhangmuc: "name", qty: "qty", dvt: "unit" });
/** Tên cột (tiếng Việt/Anh, có dấu, ngoặc…) -> trường của dòng báo giá; "" nếu không nhận ra. */
export const headKey = (h: string): keyof Line | "" => ALIAS[normKey(h)] ?? "";

/** Tách text clipboard Excel/Google Sheets (TSV): ô có xuống dòng / tab được Excel bọc trong "…" ("" = dấu "). */
export function parseTSV(text: string): string[][] {
  const t = text.replace(/\r\n?/g, "\n"), rows: string[][] = []; let row: string[] = [], cell = "", q = false, start = true;
  for (let i = 0; i < t.length; i++) { const ch = t[i];
    if (q) { if (ch === '"') { if (t[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; continue; }
    if (ch === '"' && start) { q = true; start = false; continue; }
    start = false;
    if (ch === "\t") { row.push(cell); cell = ""; start = true; } else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; start = true; } else cell += ch; }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  while (rows.length && rows[rows.length - 1].every((c) => !c.trim())) rows.pop();
  return rows.map((r) => r.map((c) => c.trim()));
}
/** Dòng tổng cuối bảng Excel (Total / Tổng cộng) – bỏ qua khi dán. */
export const isTotalRow = (r: string[]) => r.slice(0, 3).some((c) => /^(grand)?total$|^tong(cong)?$/.test(normKey(c)));

export function parsePaste(text: string): Line[] {
  const rows = parseTSV(text).filter((r) => r.some(Boolean) && !isTotalRow(r));
  if (!rows.length) return [];
  const head = rows[0].map(headKey);
  const hasHead = head.filter(Boolean).length >= 2;
  const cols: (keyof Line | "")[] = hasHead ? head : ["code", "name", "specs", "qty", "unit"];
  return (hasHead ? rows.slice(1) : rows).map((r) => {
    const l = emptyLine();
    cols.forEach((k, i) => { if (k && r[i] != null && r[i] !== "") (l as any)[k] = r[i]; });
    if (!l.qty) l.qty = "1";
    return l;
  }).filter((l) => l.code || l.name || l.specs);
}
