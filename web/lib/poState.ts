import type { Row } from "./db";

// Trạng thái PO thống nhất mọi tab (anh Alex 01/11) – bản port của cust_po_state / ncc_children (streamlit_app.py).
// PO NCC: theo Tracking NCC. PO khách: TÍNH từ các PO NCC con, không dùng trạng thái gõ tay Ordered/Shipping của dòng KH.
export const ORDER_WAIT = "Chờ đặt hàng";
export const CUST_WAIT_ORDER = "Chờ đặt hàng NCC", CUST_WAIT_GOODS = "Đã đặt NCC – chờ hàng về", ARRIVED = "Hàng đã về kho", DELIVERED = "Đã giao";
const NCC_VI: Record<string, string> = { Ordered: "Đã đặt hàng", Shipping: "Đang vận chuyển", Arrived: ARRIVED, Delivered: DELIVERED };
const s = (v: any) => (v == null ? "" : String(v).trim());

export const nccState = (st: string) => (["", "Waiting", ORDER_WAIT].includes(st) ? ORDER_WAIT : NCC_VI[st] ?? st);

/** {PO khách (HOA): [tracking NCC con]} – PO NCC nối qua db_supplier_orders.customer_po hoặc số dạng {PO khách}-{NCC}. */
export function nccKids(trk: Row[], supp: Row[]) {
  const links = new Map(supp.filter((r) => s(r.po_number)).map((r) => [s(r.po_number).toUpperCase(), s(r.customer_po).toUpperCase()]));
  const out = new Map<string, Row[]>();
  for (const k of trk) {
    if (s(k.order_type) !== "NCC") continue;
    const n = s(k.po_no).toUpperCase(), parents = new Set<string>();
    for (let i = 0; i < n.length; i++) if (n[i] === "-") parents.add(n.slice(0, i));
    if (links.get(n)) parents.add(links.get(n)!);
    for (const p of parents) out.set(p, [...(out.get(p) ?? []), k]);
  }
  return out;
}

/** PO khách: Đã giao > NCC về đủ = Hàng đã về kho > còn PO NCC chưa xác nhận đặt = Chờ đặt hàng NCC > Đã đặt NCC – chờ hàng về. */
export function custState(st: string, kids: Row[]) {
  if (st === "Delivered") return DELIVERED;
  const ks = kids.map((k) => s(k.status));
  if (!ks.length) return st === "Arrived" ? ARRIVED : CUST_WAIT_ORDER;
  if (ks.every((k) => k === "Arrived" || k === "Delivered")) return ARRIVED;
  if (ks.some((k) => ["", "Waiting", ORDER_WAIT].includes(k))) return CUST_WAIT_ORDER;
  return CUST_WAIT_GOODS;
}

/** Nhãn 1 dòng tracking (KH hoặc NCC). */
export const poState = (r: Row, kids: Map<string, Row[]>) =>
  s(r.order_type) === "NCC" ? nccState(s(r.status)) : custState(s(r.status), kids.get(s(r.po_no).toUpperCase()) ?? []);
