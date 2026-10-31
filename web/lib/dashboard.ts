import "server-only";
import { fetchAll, Row } from "./db";
import { khoSalesOrders } from "./khoSales";

// Số liệu Dashboard – cùng nguồn với Streamlit (render_dashboard): Doanh thu = PO khách (db_customer_orders.total_price),
// Chi phí mua = PO NCC (db_supplier_orders.total_vnd), Lợi nhuận = crm_shared_history.profit_vnd. + doanh số Kho (kho_sales_orders, chống trùng) khi bật "Tính cả Kho" (mặc định như Streamlit).
const num = (v: any) => { const n = Number(String(v ?? "").replace(/,/g, "")); return Number.isFinite(n) ? n : 0; };
const str = (v: any) => (v == null ? "" : String(v).trim());
export function parseDate(v: any): Date | null {
  const s = str(v); if (!s) return null;
  let m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/); if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
  m = s.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})/); if (m) return new Date(+m[3], +m[2] - 1, +m[1]);
  return null;
}
const PAID = "Đã nhận thanh toán";
const TRACK_VI: Record<string, string> = { Ordered: "Đã đặt hàng", Shipping: "Đang vận chuyển", Arrived: "Hàng đã về kho", Delivered: "Đã giao", Waiting: "Chờ hàng về" };

export type Period = "month" | "year" | "all";
export async function dashboard(period: Period, useKho = true) {
  const [appPo, spo, hist, pays, track, audit, items, custs, arch] = await Promise.all(
    ["db_customer_orders", "db_supplier_orders", "crm_shared_history", "crm_payments", "crm_tracking", "crm_audit", ...(useKho ? ["crm_purchases", "crm_customers", "crm_po_archive"] : [])]
      .map((t) => fetchAll(t).catch(() => [] as Row[])));
  const khoRev = useKho && items?.length ? khoSalesOrders(items, appPo, custs ?? [], arch ?? []) : [];
  const cpo = appPo.concat(khoRev);
  const now = new Date();
  const inP = (d: Date | null) => period === "all" || (!!d && d.getFullYear() === now.getFullYear() && (period === "year" || d.getMonth() === now.getMonth()));
  const sum = (rows: Row[], dc: string, ac: string) => rows.filter((r) => inP(parseDate(r[dc]))).reduce((a, r) => a + num(r[ac]), 0);
  const revenue = sum(cpo, "order_date", "total_price"), cost = sum(spo, "order_date", "total_vnd");
  const histP = hist.filter((r) => inP(parseDate(r.date)));
  const profit = histP.length ? histP.reduce((a, r) => a + num(r.profit_vnd), 0) : revenue - cost;
  const unpaid = pays.filter((r) => str(r.payment_status) !== PAID);
  const receivable = unpaid.reduce((a, r) => a + num(r.amount), 0);

  // Xu hướng 12 tháng gần nhất theo PO khách
  const months = Array.from({ length: 12 }, (_, i) => new Date(now.getFullYear(), now.getMonth() - 11 + i, 1));
  const trend = months.map((m) => ({
    label: `T${m.getMonth() + 1}`,
    value: cpo.reduce((a, r) => { const d = parseDate(r.order_date); return d && d.getFullYear() === m.getFullYear() && d.getMonth() === m.getMonth() ? a + num(r.total_price) : a; }, 0),
  }));
  // Trạng thái đơn (Tracking PO khách)
  const st: Record<string, number> = {};
  track.filter((t) => str(t.order_type) !== "NCC").forEach((t) => { const k = TRACK_VI[str(t.status)] ?? (str(t.status) || "Chưa rõ"); st[k] = (st[k] ?? 0) + 1; });
  const status = Object.entries(st).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
  // Top khách
  const byC: Record<string, number> = {};
  cpo.filter((r) => inP(parseDate(r.order_date))).forEach((r) => { const c = str(r.customer) || "?"; byC[c] = (byC[c] ?? 0) + num(r.total_price); });
  const topCustomers = Object.entries(byC).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value).slice(0, 5);
  // Đơn gần đây: gộp theo số PO
  const po: Record<string, { po: string; customer: string; date: string; amount: number; status: string; t: number }> = {};
  const tr = Object.fromEntries(track.filter((t) => str(t.order_type) !== "NCC").map((t) => [str(t.po_no), TRACK_VI[str(t.status)] ?? str(t.status)]));
  cpo.forEach((r) => {
    const k = str(r.po_number); if (!k) return;
    const d = parseDate(r.order_date);
    po[k] ??= { po: k, customer: str(r.customer), date: d ? d.toLocaleDateString("vi-VN") : str(r.order_date), amount: 0, status: tr[k] ?? "Chưa có tracking", t: d?.getTime() ?? 0 };
    po[k].amount += num(r.total_price);
  });
  const recentOrders = Object.values(po).sort((a, b) => b.t - a.t).slice(0, 6);
  const activities = audit.slice().sort((a, b) => str(b.ts).localeCompare(str(a.ts))).slice(0, 6)
    .map((a) => ({ who: str(a.username), action: str(a.action), detail: str(a.detail).slice(0, 80), ts: str(a.ts) }));
  return { revenue, cost, profit, margin: revenue ? (profit / revenue) * 100 : 0, receivable, unpaidCount: unpaid.length,
           orders: Object.keys(po).length, khoList: khoRev.filter((r) => inP(parseDate(r.order_date))), allRev: cpo, khoRevenue: sum(khoRev, "order_date", "total_price"), khoRows: khoRev.length, trend, status, topCustomers, recentOrders, activities };
}
