// Dữ liệu giả cho MOCK=1 (chụp ảnh / thử giao diện không cần Supabase).
const C = ["Samsung Electronics", "Amphenol VN", "Onsemi VN", "Luxshare ICT", "Techvalley", "Nexga", "OLP DRT"];
const S = ["Ordered", "Shipping", "Arrived", "Delivered", "Waiting"];
export function mockRows(t: string): Record<string, any>[] {
  const now = new Date(), r: Record<string, any>[] = [];
  const d = (i: number) => { const x = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i * 9); return x.toISOString().slice(0, 10); };
  if (t === "db_customer_orders") for (let i = 0; i < 40; i++) r.push({ po_number: `PO-2026-${100 + i}`, customer: C[i % C.length], order_date: d(i), total_price: 80e6 + ((i * 7919) % 50) * 9e6 });
  if (t === "db_supplier_orders") for (let i = 0; i < 40; i++) r.push({ order_date: d(i), total_vnd: 55e6 + ((i * 31) % 40) * 6e6 });
  if (t === "crm_shared_history") for (let i = 0; i < 40; i++) r.push({ date: d(i), profit_vnd: 18e6 + ((i * 13) % 20) * 2e6 });
  if (t === "crm_payments") for (let i = 0; i < 20; i++) r.push({ amount: 120e6 + i * 7e6, payment_status: i % 3 ? "Đợi thanh toán" : "Đã nhận thanh toán" });
  if (t === "crm_tracking") for (let i = 0; i < 40; i++) r.push({ po_no: `PO-2026-${100 + i}`, status: S[i % 5], order_type: "KH" });
  if (t === "crm_audit") ["lưu báo giá Q-26-1030", "xác nhận đặt hàng NCC", "cập nhật tracking PO-2026-118", "ghi nhận thanh toán", "thêm mã hàng KHD200-306"]
    .forEach((a, i) => r.push({ ts: `2026-10-30 ${String(10 - i).padStart(2, "0")}:2${i}:00`, username: ["alex", "linh", "hung"][i % 3], action: a }));
  if (t === "crm_users") r.push({ username: "demo", full_name: "Alex Tran", role: "Giám đốc", active: "Y",
    pw_hash: "pbkdf2$1000$abc$" + require("crypto").pbkdf2Sync("demo1234", "abc", 1000, 32, "sha256").toString("hex") });
  return r;
}
