import "server-only";
import { fetchAll } from "./db";
import { emptyLine, Line, DEFAULT_PARAMS } from "./quoteCalc";

const txt = (x: unknown) => String(x ?? "").trim();
const key = (x: unknown) => txt(x).toUpperCase().replace(/\s+/g, " ");
/** Open PO warehouse items in existing quotation editor; no sale price or buying price is inferred. */
export async function stockQuote(customer: string, po: string) {
  if (!key(customer) || !key(po)) throw new Error("Cần khách hàng và số PO");
  const [stock, customers] = await Promise.all([fetchAll("crm_purchases"), fetchAll("crm_customers")]);
  const c = customers.filter((r) => key(r.short_name) === key(customer));
  if (c.length !== 1 || !txt(c[0].cust_code)) throw new Error("Khách chưa có mã quản lý nội bộ hoặc danh mục bị trùng");
  const chosen = stock.filter((r) => key(r.customer) === key(customer) && key(r.po_no) === key(po));
  if (!chosen.length) throw new Error("PO không có item kho khớp khách hàng");
  const ids = chosen.map((r) => Number(r.id));
  if (ids.some((x) => !Number.isInteger(x) || x <= 0) || new Set(ids).size !== ids.length) throw new Error("Item thiếu hoặc trùng ID kho");
  if (chosen.some((r) => !(Number(r.qty) > 0))) throw new Error("Có item không có số lượng hợp lệ");
  const lines: Line[] = chosen.map((r) => ({ ...emptyLine(), code: txt(r.item_code) || txt(r.hev_code) || txt(r.imv_code),
    code2: txt(r.hev_code), name: txt(r.item_name), specs: txt(r.specs), qty: String(Number(r.qty)),
    supplier: txt(r.supplier_name), category: "Spare Part", unit: "EA", note: "Từ kho: kiểm tra và xác nhận giá mua, phí, giá bán trước khi lưu chính thức" }));
  return { customer: txt(c[0].short_name), quoteNo: "", entity: "", warranty: "12 tháng", params: DEFAULT_PARAMS, lines,
    stock: { customer: txt(c[0].short_name), po: txt(po), ids } };
}
