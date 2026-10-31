import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { saveDocs, poEntity } from "./docs";
import type { User } from "./auth";
import { toFloat } from "./num";

// Port 📁 Chứng từ › 🚚 Tạo biên bản giao (bbgh_number, bbgh_lines_from_po, build_bbgh_wb qua /api/bbgh).
const s = (v: any) => (v == null ? "" : String(v).trim()), K = (v: any) => s(v).toUpperCase();
export const BBGH_COLS = ["Mã hàng", "Tên hàng", "Quy cách", "ĐVT", "SL", "Ghi chú"] as const;
export type BLine = Record<(typeof BBGH_COLS)[number], any>;
export type BInfo = { no: string; date: string; entity: string; seller: string; seller_addr: string; customer: string; cust_addr: string; receiver: string; phone: string; place: string; po: string; note: string };

export async function bbghForm(po: string, cus: string) {
  const [follow, orders, custs] = await Promise.all([fetchAll("crm_po_follow").catch(() => [] as Row[]), fetchAll("db_customer_orders"), fetchAll("crm_customers")]);
  const open = [...new Set(follow.filter((r) => s(r.status) !== "delivered" && s(r.po_no)).map((r) => s(r.po_no)))];
  const all = [...new Set([...open, ...orders.map((o) => s(o.po_number)).filter(Boolean)])];
  let c = cus, lines: BLine[] = [], ent = "";
  if (po) {
    c = s(follow.find((r) => K(r.po_no) === K(po))?.customer) || s(orders.find((o) => K(o.po_number) === K(po))?.customer) || c;
    const f = follow.filter((r) => K(r.po_no) === K(po));
    lines = f.length ? f.map((r) => ({ "Mã hàng": s(r.item_code), "Tên hàng": s(r.item_name), "Quy cách": "", ĐVT: s(r.unit), SL: toFloat(r.qty), "Ghi chú": "" }))
      : orders.filter((o) => K(o.po_number) === K(po)).map((o) => ({ "Mã hàng": s(o.item_code), "Tên hàng": s(o.item_name), "Quy cách": s(o.specs), ĐVT: "", SL: toFloat(o.qty), "Ghi chú": "" }));
    ent = await poEntity(po);
  }
  const cr = custs.find((x) => s(x.short_name) === c) ?? {};
  return { open, all, cus: c, cr, lines, ent, custs: custs.map((x) => s(x.short_name)).filter(Boolean).sort() };
}

export async function createBbgh(u: User, info: Omit<BInfo, "no" | "customer" | "cust_addr"> & { cus: string; newCus?: Row }, lines: BLine[]) {
  const ls = lines.filter((r) => (s(r["Tên hàng"]) || s(r["Mã hàng"])) && toFloat(r.SL) > 0);
  const custs = await fetchAll("crm_customers"), miss = [["pháp nhân", info.entity], ["khách hàng", info.cus], ["dòng hàng có SL > 0", ls.length]].filter(([, v]) => !v).map(([k]) => k);
  if (info.newCus && !s(info.newCus.vn_name)) miss.push("tên công ty");
  if (info.newCus && custs.some((c) => K(c.short_name) === K(info.cus))) miss.push(`tên viết tắt khác ('${info.cus}' đã có – chọn Khách cũ)`);
  if (miss.length) throw new Error("Thiếu: " + miss.join(", ") + ". Chưa tạo.");
  const cr = info.newCus ?? custs.find((c) => s(c.short_name) === info.cus) ?? {};
  const docs = await fetchAll("crm_documents").catch(() => [] as Row[]), pre = `BBGH-${info.entity || "APL"}-${info.date.replace(/-/g, "")}-`;
  const no = `${pre}${String(docs.filter((d) => s(d.doc_no).startsWith(pre)).length + 1).padStart(2, "0")}`;
  const full: BInfo = { ...info, no, customer: s(cr.vn_name) || s(cr.eng_name) || info.cus, cust_addr: s(cr.address_1) };
  let fileId = "";
  if (!MOCK) {
    if (info.newCus?.save) await writeDb().from("crm_customers").insert(Object.fromEntries(Object.entries({ short_name: info.cus, vn_name: info.newCus.vn_name, eng_name: info.newCus.vn_name, address_1: info.newCus.address_1 }).filter(([, v]) => v)));
    const { pyPost } = await import("./py");
    const xb = Buffer.from(await (await pyPost("bbgh", { info: full, lines: ls })).arrayBuffer());
    const r = await saveDocs(u, [{ name: `${no}.xlsx`, data: xb, type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }],
      { doc_type: "Biên bản giao hàng (bản in)", doc_no: no, doc_date: info.date.split("-").reverse().join("/"), entity: info.entity, customer: info.cus, po_no: info.po, note: `Bản in chưa ký · ${ls.length} dòng hàng${info.note ? ` · ${info.note}` : ""}` });
    fileId = s(r.saved[0]?.file_id);
    await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "tạo biên bản giao hàng (web)", tbl: "crm_documents", detail: `${no} · ${info.cus} · PO ${info.po || "-"}` });
  }
  return { info: full, lines: ls, fileId };
}
