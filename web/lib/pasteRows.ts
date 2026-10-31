// Dán bảng từ Excel / RFQ (tab giữa các cột). Có dòng tiêu đề -> nhận cột theo tên (QF_COLS của Streamlit); không có -> Mã | Tên | Specs | SL | ĐVT.
import { normKey } from "./num";
import { emptyLine, Line } from "./quoteCalc";

const QF: Record<string, string[]> = {
  code: ["itemcode", "code", "mahang", "partnumber", "partno", "pn"], name: ["itemname", "name", "tenhang", "description", "namedescription", "tenhanghoa", "itemdescriptiondetailedspecifications"],
  specs: ["specs", "specspartnumber", "quycach", "specification"], qty: ["qty", "quantity", "soluong", "sl", "estqty"], unit: ["unit", "uom", "donvi", "dvt", "donvitinh"],
  price: ["unitprice", "dongia", "price"], leadtime: ["leadtime", "thoigiangiao"], category: ["category", "loaihang"],
};
const MAP: Record<string, keyof Line> = { code: "code", name: "name", specs: "specs", qty: "qty", unit: "unit", price: "price", leadtime: "leadtime", category: "category" };

export function parsePaste(text: string): Line[] {
  const rows = text.replace(/\r/g, "").split("\n").filter((l) => l.trim()).map((l) => l.split("\t").map((c) => c.trim()));
  if (!rows.length) return [];
  const head = rows[0].map((h) => Object.keys(QF).find((k) => QF[k].includes(normKey(h).replace(/\(.*\)/, ""))) ?? "");
  const hasHead = head.filter(Boolean).length >= 2;
  const cols = hasHead ? head : ["code", "name", "specs", "qty", "unit"];
  return (hasHead ? rows.slice(1) : rows).map((r) => {
    const l = emptyLine();
    cols.forEach((k, i) => { if (k && r[i] != null && r[i] !== "") (l as any)[MAP[k]] = r[i]; });
    if (!l.qty) l.qty = "1";
    return l;
  }).filter((l) => l.code || l.name || l.specs);
}
