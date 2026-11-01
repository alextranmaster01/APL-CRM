import "server-only";
import { fetchAll } from "./db";
import { DEFAULT_PARAMS, emptyLine, type Line } from "./quoteCalc";
import { normKey } from "./num";
import type { User } from "./auth";
import { canPage, can } from "./roles";

const s = (v: any) => String(v ?? "").trim();
const n = (v: any) => Number(v) || 0;
/** Nguồn PO chỉ đọc, không ghi kho hoặc lịch sử khi chưa bấm Lưu ở Báo giá. */
export async function quoteDraftFromKho(u: User, pair: string, mode: string) {
  if (!canPage(u.role, "Kho hàng") || !canPage(u.role, "Báo giá")) throw new Error("Thiếu quyền Kho hàng hoặc Báo giá.");
  const [customer, po, extra] = pair.split("\t");
  if (!customer || !po || extra !== undefined) throw new Error("PO không hợp lệ.");
  const all = await fetchAll("crm_purchases");
  const rows = all.filter(r => s(r.customer) === customer && s(r.po_no) === po).sort((a,b) => n(a.row_order) - n(b.row_order) || n(a.id) - n(b.id));
  if (!rows.length) throw new Error("PO không còn tồn tại trong Kho.");
  if (rows.length > 500) throw new Error("PO có hơn 500 dòng; cần kiểm tra dữ liệu trước khi tạo báo giá.");
  const history = mode === "history" ? (await fetchAll("crm_quotations_log"))
    .filter(r => s(r.customer) === customer && !s(r.history_id).startsWith("IMP-") && n(r.unit_price) > 0)
    .sort((a,b) => (Date.parse(s(b.date)) || 0) - (Date.parse(s(a.date)) || 0) || n(b.id) - n(a.id)) : [];
  const norm = (v:any) => normKey(s(v));
  const match = (r:any) => {
    const code = norm(r.item_code || r.hev_code), specs = norm(r.specs), name = norm(r.item_name);
    return history.find(h => (code && norm(h.item_code) === code && (specs ? norm(h.specs) === specs : !norm(h.specs))) ||
      (!code && name && specs && norm(h.item_name) === name && norm(h.specs) === specs));
  };
  let matched = 0;
  const lines: Line[] = rows.map(r => {
    const h = match(r); if (h) matched++;
    const prev = h && n(h.unit_price) > 0 ? h : null;
    const line = emptyLine();
    line.code = s(r.item_code || r.hev_code); line.name = s(r.item_name); line.specs = s(r.specs);
    line.qty = String(n(r.qty) || 1); line.supplier = s(r.supplier_name); line.leadtime = s(r.leadtime) || line.leadtime;
    if (can("see_cost", u.role)) {
      line.rmb = n(r.buying_price_rmb) > 0 ? String(r.buying_price_rmb) : "";
      line.rate = n(r.exchange_rate) > 0 ? String(r.exchange_rate) : "";
      line.buyVnd = !line.rmb && n(r.buying_price_vnd) > 0 ? String(r.buying_price_vnd) : "";
    }
    // KHÔNG thay qty/specs bằng lịch sử: giá quá khứ chỉ là một lựa chọn tham khảo.
    line.price = prev ? String(prev.unit_price) : n(r.po_unit_price_vnd) > 0 ? String(r.po_unit_price_vnd) : "";
    line.ap = prev && n(prev.ap_price_vnd) > 0 ? String(prev.ap_price_vnd) : "";
    line.note = prev ? `PO nguồn ${po} | Giá lịch sử: ${s(prev.quote_no)} (${s(prev.date)}) | Cần kiểm tra giá` : `PO nguồn ${po}${mode === "history" ? " | Chưa có giá lịch sử khớp chính xác, giữ giá PO nếu có" : ""}`;
    return line;
  });
  return { customer, quoteNo: "", entity: "", warranty: "", params: {...DEFAULT_PARAMS}, lines, sourcePo: po, sourceMode: mode, matched };
}
