// Dữ liệu giả cho MOCK=1 (chụp ảnh / thử giao diện không cần Supabase).
const C = ["Samsung Electronics", "Amphenol VN", "Onsemi VN", "Luxshare ICT", "Techvalley", "Nexga", "OLP DRT"];
const S = ["Ordered", "Shipping", "Arrived", "Delivered", "Waiting"];
export function mockRows(t: string): Record<string, any>[] {
  const now = new Date(), r: Record<string, any>[] = [];
  const d = (i: number) => { const x = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i * 9); return x.toISOString().slice(0, 10); };
  if (t === "db_customer_orders") for (let i = 0; i < 40; i++) r.push({ po_number: `PO-2026-${100 + i}`, customer: C[i % C.length], order_date: d(i), total_price: 80e6 + ((i * 7919) % 50) * 9e6 });
  if (t === "db_supplier_orders") for (let i = 0; i < 40; i++) r.push({ order_date: d(i), total_vnd: 55e6 + ((i * 31) % 40) * 6e6 });
  if (t === "crm_shared_history") for (let i = 0; i < 40; i++) r.push({ date: d(i), profit_vnd: 18e6 + ((i * 13) % 20) * 2e6 });
  const f = (n: number) => { const x = new Date(now.getFullYear(), now.getMonth(), now.getDate() + n); return x.toISOString().slice(0, 10); };
  if (t === "crm_payments") for (let i = 0; i < 20; i++) r.push({ id: i + 1, po_no: `PO-2026-${100 + i}`, partner: C[i % C.length], amount: 120e6 + i * 7e6, eta_payment: f(i * 3 - 12),
    invoice_no: i % 4 ? `HD${2300 + i}` : "", payment_status: i % 3 ? (i % 4 ? "Đợi thanh toán" : "Đợi xuất hóa đơn") : "Đã nhận thanh toán", payment_date: i % 3 ? "" : d(i) });
  if (t === "crm_tracking") for (let i = 0; i < 40; i++) {
    r.push({ id: i + 1, po_no: `PO-2026-${100 + i}`, partner: C[i % C.length], status: S[i % 5], order_type: "KH", eta: f(i * 2 - 10) });
    if (i < 12) r.push({ id: 100 + i, po_no: `PO-2026-${100 + i}-SKM`, partner: ["SMC", "Keyence", "Omron"][i % 3], order_type: "NCC", eta: f(i - 4),
      status: i % 4 === 0 ? "Chờ đặt hàng" : ["Ordered", "Shipping", "Arrived"][i % 3], created_ts: new Date(now.getTime() - (i * 7 + 2) * 36e5).toISOString().slice(0, 19) });
  }
  if (t === "crm_supplier_payments") for (let i = 0; i < 6; i++) r.push({ id: i + 1, supplier_po: `PO-2026-${100 + i}-SKM`, supplier: ["SMC", "Keyence", "Omron"][i % 3],
    stage: i % 2 ? "Còn lại 70%" : "Cọc 30%", due_date: f(i * 3 - 5), amount_vnd_est: 40e6 + i * 5e6, status: i === 4 ? "Đã trả" : "Chưa trả" });
  if (t === "crm_quote_outcomes") r.push({ quote_no: "Q-26-0811", customer: "Amphenol VN", po_no: "PO-2026-101", status: "won" }, { quote_no: "Q-26-905", customer: "Nexga", status: "won" }, { quote_no: "Q-26-906", customer: "OLP DRT", status: "lost" });
  if (t === "crm_documents") r.push({ id: 1, po_no: "PO-2026-101", doc_type: "Biên bản giao hàng", customer: "Amphenol VN", doc_date: "20/10/2026", file_id: "f1", orig_name: "bbgh.pdf" }, { po_no: "PO-2026-101", doc_type: "Hóa đơn GTGT" });
  if (t === "crm_sales_assignments") r.push({ sales_user: "sale", customer: "Amphenol", from_date: "2026-01-01" });
  if (t === "crm_purchases") for (let i = 0; i < 30; i++) r.push({ item_code: `KHD${200 + i}-30${i % 7}`, item_name: ["Cylinder", "Sensor", "Valve", "Nozzle"][i % 4], specs: `Bore ${10 + i}mm, stroke ${50 + i * 5}mm`,
    supplier_name: ["SMC", "Keyence", "Omron"][i % 3], customer: C[i % C.length], po_no: `PO-2026-${100 + i}`, po_date: d(i), qty: 1 + (i % 5), buying_price_rmb: 120 + i * 15, buying_price_vnd: (120 + i * 15) * 3500, po_unit_price_vnd: (120 + i * 15) * 5200, hev_code: i % 2 ? "" : `0200${i % 10}-NOZZL-00${i % 9}` });
  if (t === "crm_quotations_log") for (let i = 0; i < 8; i++) for (let j = 0; j <= i % 3; j++) r.push({ quote_no: `Q-26-${900 + i}`, customer: C[i % C.length], date: d(i + 1), item_code: `KHD${300 + j}`, item_name: "Valve", supplier_name: ["SKM", "Misumi"][j % 2], leadtime: "4 weeks", qty: 1, unit_price: 15e6 + i * 4e6, ap_price_vnd: 15e6 + i * 4e6, buying_price_vnd: 9e6, history_id: `H${i}`, total_price_vnd: 15e6 + i * 4e6, profit_vnd: 3e6 + i * 5e5, created_by: ["alex", "linh"][i % 2] });
  if (t === "crm_quotations_log") r.push({ quote_no: "Q-25-777", customer: C[0], date: `${now.getFullYear() - 1}-06-15`, item_code: "KHD100", item_name: "Valve cũ", qty: 1, unit_price: 9e6, total_price_vnd: 9e6, profit_vnd: 1e6, history_id: "HOLD", created_by: "alex" });
  if (t === "crm_quotations_log") r.push({ quote_no: "", customer: C[1], date: d(2), item_code: "OLD1", item_name: "Giá cũ nhập", qty: 1, unit_price: 5e6, total_price_vnd: 5e6, history_id: "IMP-261031000000", created_by: "alex" });   // giá cũ nhập (IMP-) không hiện ở Lịch sử   // báo giá năm trước (test ẩn/hiện)
  if (t === "crm_audit") ["lưu báo giá Q-26-1030", "xác nhận đặt hàng NCC", "cập nhật tracking PO-2026-118", "ghi nhận thanh toán", "thêm mã hàng KHD200-306"]
    .forEach((a, i) => r.push({ ts: `2026-10-30 ${String(10 - i).padStart(2, "0")}:2${i}:00`, username: ["alex", "linh", "hung"][i % 3], action: a }));
  if (t === "crm_customers") C.forEach((c: string, i: number) => r.push({ id: i + 1, no: i + 1, short_name: c, eng_name: `${c} Co., Ltd`, vn_name: "", address_1: "KCN Quế Võ, Bắc Ninh", contact_person: "Mr. A", phone: "0900000000", tax_code: `23001${i}`, payment_term: "30 days" }));
  if (t === "crm_suppliers") ["SKM", "Misumi", "Omron"].forEach((c, i) => r.push({ id: i + 1, no: i + 1, short_name: c, eng_name: `${c} Ltd`, phone: "", tax_code: "", payment_term: "TT" }));
  if (t === "crm_issues") ["Máy CNC lỗi trục Z", "Thiếu CO hàng Omron", "Khách đổi spec sensor"].forEach((x, i) => r.push({ id: i + 1, description: x, customer_name: C[i], assignee: "Linh Nguyen", status: i === 2 ? "Resolved" : "Open", progress_pct: i * 30, date_reported: d(i * 2), last_updated: d(i * 2) }));
  if (t === "crm_shipments") r.push({ id: 1, version: 1, bill_no: "DHL-7788", carrier: "DHL", dispatched_on: d(1), eta: d(0), status: "In transit", phase: "In transit" });
  if (t === "crm_shipment_lines") r.push({ id: 1, shipment_id: 1, supplier_order_id: 1, qty: 2, received_qty: 0 });
  if (t === "db_supplier_orders") for (let i = 0; i < 3; i++) r.push({ id: i + 1, po_number: `SKM-ABCDE-${i + 1}-3`, customer_po: "PO-2026-101", customer: C[1], supplier: "SKM", item_code: `KHD${i}`, item_name: "Valve", qty: 5, qty_received: i ? 0 : 5 });
  if (t === "crm_po_follow") for (let i = 0; i < 6; i++) r.push({ id: i + 1, po_no: `PO-2026-${100 + (i % 3)}`, customer: C[i % 3], item_code: `KHD${i}`, qty: 2, status: "open", deadline: d(i - 2) });
  if (t === "crm_projects") ["Cải tạo line SMT", "Jig test sensor", "Phần mềm OEE"].forEach((x, i) => r.push({ project_code: `PRJ-2610-0${i + 1}`, project_name: x, customer_name: C[i], ptype: "Cải tiến", stage: ["2. Chuẩn bị data / giải pháp", "4. Báo giá", "Đóng – Thắng"][i], owner: "Linh Nguyen", next_action: "Gửi bản vẽ", next_due: d(i), updated_at: d(i) }));
  if (t === "crm_project_logs") r.push({ project_code: "PRJ-2610-01", ts: "2026-10-30 09:00", username: "Linh Nguyen", kind: "log", note: "Khảo sát line xong" });
  if (t === "crm_users") for (const [un, fn, ro] of [["ketoan", "Mai Pham", "Kế toán"], ["admin", "Hung Le", "Admin"]]) r.push({ username: un, full_name: fn, role: ro, active: "Y",
    pw_hash: "pbkdf2$1000$abc$" + require("crypto").pbkdf2Sync("demo1234", "abc", 1000, 32, "sha256").toString("hex") });
  if (t === "crm_users") r.push({ username: "sale", full_name: "Linh Nguyen", role: "Sales", active: "Y",
    pw_hash: "pbkdf2$1000$abc$" + require("crypto").pbkdf2Sync("demo1234", "abc", 1000, 32, "sha256").toString("hex") }, { username: "demo", full_name: "Alex Tran", role: "Giám đốc", active: "Y",
    pw_hash: "pbkdf2$1000$abc$" + require("crypto").pbkdf2Sync("demo1234", "abc", 1000, 32, "sha256").toString("hex") });
  return r;
}
