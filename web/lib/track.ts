import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { checkPw, type User } from "./auth";
import { findUser } from "./db";
import { badge, ORDER_WAIT, parseDate } from "./today";
import { toFloat } from "./num";
import { nccKids, poState } from "./poState";
import { PAID } from "./invoices";

// Port tab Tracking › THEO DÕI (ACTIVE) + LỊCH SỬ của Streamlit (if t5:).
const s = (v: any) => (v == null ? "" : String(v).trim()), K = (v: any) => s(v).toUpperCase();
const dmyNow = () => new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Ho_Chi_Minh" });
const vnNow = () => new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).slice(0, 16);
export const BILL_OPEN = [ORDER_WAIT, "Ordered", "Shipping", "Waiting", ""];
export const CARRIERS = ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"];
const link = (v: any) => s(v).length > 10 && s(v).toLowerCase().startsWith("http");
export const isPaidRow = (r: Row) => s(r.payment_status) === PAID && !!parseDate(r.payment_date);
// PO khách: chỉ Chưa giao / Đã giao – các bước đặt NCC, chờ hàng về… tự tính từ PO NCC con (poState), tránh lệch giữa các tab
export const statusOps = (ot: string) => (ot === "NCC" ? [ORDER_WAIT, "Ordered", "Shipping", "Arrived", "Delivered"] : ["Waiting", "Delivered"]);
const audit = (u: User, action: string, tbl: string, detail: string) =>
  writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl, detail: detail.slice(0, 500) });
const upd = async (tbl: string, load: Row, col: string, val: any) => { const { error } = await writeDb().from(tbl).update(load).eq(col, val); if (error) throw new Error(error.message); };

/** Fail closed when a PO maps to multiple tracking rows; never update or delete by PO alone. */
async function uniqueTracking(po: string, type?: string): Promise<Row> {
  const matches = (await fetchAll("crm_tracking")).filter((r) => K(r.po_no) === K(po) && (!type || s(r.order_type) === type));
  if (matches.length !== 1 || matches[0].id == null) throw new Error(`PO ${po}: có ${matches.length} bản ghi Tracking phù hợp; dừng để tránh cập nhật nhầm.`);
  return matches[0];
}
async function uniquePayment(po: string): Promise<Row> {
  const matches = (await fetchAll("crm_payments")).filter((r) => K(r.po_no) === K(po));
  if (matches.length !== 1 || matches[0].id == null) throw new Error(`PO ${po}: có ${matches.length} phiếu thanh toán; phải xử lý theo ID, không thao tác hàng loạt.`);
  return matches[0];
}
/** Tách Active / Lịch sử như Streamlit: NCC về + có ảnh, KH đã giao + đã thu tiền -> Lịch sử. */
export async function trackBoard() {
  const [trk, pays, supp] = await Promise.all([fetchAll("crm_tracking"), fetchAll("crm_payments"), fetchAll("db_supplier_orders").catch(() => [] as Row[])]);
  const kids = nccKids(trk, supp);
  const paidSet = new Set(pays.filter(isPaidRow).map((p) => K(p.po_no)).filter(Boolean));
  const active: Row[] = [], hist: Row[] = [];
  for (const r of trk) {
    const ot = s(r.order_type), st = s(r.status), paid = paidSet.has(K(r.po_no));
    const toHist = (ot === "NCC" && ["Arrived", "Delivered"].includes(st) && link(r.proof_image)) || (ot === "KH" && st === "Delivered" && paid);
    const done = (ot === "NCC" && ["Arrived", "Delivered"].includes(st)) || (ot === "KH" && st === "Delivered");
    const x = { ...r, money: ot === "KH" ? (paid ? "✅ ĐÃ TRẢ" : "❌ CHƯA") : "—", due: done ? "✅ Xong" : badge(r.eta), stVi: poState(r, kids) };
    (toHist ? hist : active).push(x);
  }
  return { active, hist, payHist: pays.filter(isPaidRow), trk };
}

/** Nhận hàng theo số PO NCC ghi trên kiện. */
export async function receiveLookup(pn: string) {
  const P = K(pn); if (!P) return null;
  const [items, trk, lines] = await Promise.all([fetchAll("db_supplier_orders"), fetchAll("crm_tracking"), fetchAll("crm_shipment_lines").catch(() => [] as Row[])]);
  const its = items.filter((r) => K(r.po_number) === P), hits = trk.filter((r) => K(r.po_no) === P && s(r.order_type) === "NCC");
  if (hits.length > 1) throw new Error("PO NCC trùng bản ghi Tracking; dừng nhận hàng.");
  const t = hits[0] ?? null;
  const ids = new Set(its.map((r) => r.id)), managed = lines.some((l) => ids.has(l.supplier_order_id));
  return { pn: P, items: its, trk: t, managed };
}

export async function saveReceived(u: User, pn: string, qty: Record<number, number | null>, all: boolean) {
  const L = await receiveLookup(pn); if (!L || (!L.items.length && !L.trk)) throw new Error(`❌ Không có PO NCC ${K(pn)} trong hệ thống.`);
  if (L.managed) throw new Error("PO này đã được chia kiện – cập nhật nhận từng item ở tab Kiện hàng.");
  if (MOCK) return all ? "Đã ghi hàng về kho." : "Đã lưu SL nhận.";
  let full = true;
  for (const r of L.items) {
    const v = all ? toFloat(r.qty) : qty[r.id] ?? null;
    await upd("db_supplier_orders", { qty_received: v }, "id", r.id);
    if ((v ?? 0) < toFloat(r.qty)) full = false;
  }
  if (L.trk) await upd("crm_tracking", all ? { status: "Arrived", last_update: dmyNow() }
    : { status: full ? "Arrived" : "Shipping", bill_note: full ? "" : "Nhận thiếu – chờ đợt sau", last_update: dmyNow() }, "id", L.trk.id);
  if (full || all) await import("./customs").then((m) => m.urgentRelease()).catch(() => 0);
  await audit(u, all ? "Xác nhận hàng về kho (web)" : "Lưu SL nhận (web)", "db_supplier_orders", L.pn);
  return all ? "Đã ghi hàng về kho. Về đủ các PO NCC của PO khách -> app tự báo 'cần giao'." : `Đã lưu SL nhận.${full ? "" : " Còn thiếu → xem bảng Matching ở trang PO."}`;
}

export async function billApply(u: User, pn: string, awb: string, carrier: string) {
  if (!s(awb)) throw new Error("Thiếu số bill / AWB.");
  const r = await uniqueTracking(pn, "NCC");
  if (!r) throw new Error(`❌ Không có PO NCC ${K(pn)} trong Tracking.`);
  const load: Row = { awb: K(awb), carrier, bill_note: "Nhập tay", bill_at: vnNow(), last_update: dmyNow() };
  if (BILL_OPEN.includes(s(r.status))) load.status = "Shipping";
  if (!MOCK) { await upd("crm_tracking", load, "id", r.id); await audit(u, "Gán bill NCC (web)", "crm_tracking", `${r.po_no} · ${K(awb)}`); }
  return `Đã gán bill ${K(awb)} → ${r.po_no} (Đang vận chuyển).`;
}

/** confirm_supplier_order – dùng chung Quản lý PO và Tracking. */
export async function confirmSupplierOrder(u: User, po: string) {
  const trk = (await fetchAll("crm_tracking")).find((r) => s(r.po_no) === po && r.order_type === "NCC");
  if (trk && s(trk.ordered_at)) return false;
  const orders = trk ? [] : (await fetchAll("db_supplier_orders")).filter((r) => s(r.po_number) === po);
  if (!trk && !orders.length) throw new Error("Không tìm thấy PO nhà cung cấp.");
  if (MOCK) return true;
  if (!trk) { const { error } = await writeDb().from("crm_tracking").insert({ po_no: po, partner: s(orders[0].supplier), order_type: "NCC", status: ORDER_WAIT, eta: s(orders[0].eta), last_update: dmyNow() }); if (error) throw new Error(error.message); }
  const load: Row = { ordered_at: vnNow(), ordered_by: u.username, last_update: dmyNow() };
  if (!trk || ["", ORDER_WAIT, "Waiting"].includes(s(trk.status))) load.status = "Ordered";
  const { error } = await writeDb().from("crm_tracking").update(load).eq("po_no", po).eq("order_type", "NCC"); if (error) throw new Error(error.message);
  await import("./supPay").then((m) => m.createPlans(u)).catch(() => 0);   // lịch trả NCC tự sinh
  await audit(u, "Xác nhận đã đặt hàng NCC (web)", "crm_tracking", po);
  return true;
}

/** 💾 LƯU TRẠNG THÁI (PO NCC / PO khách chưa giao). KH -> Delivered đi qua 1 điểm chốt giao (deliver) như Streamlit #83. */
export async function saveStatus(u: User, po: string, st: string, eta: string, day: string, files: { name: string; data: Buffer; type: string }[], qcOk: boolean) {
  const cur = await uniqueTracking(po);
  const ot = s(cur.order_type), now = s(cur.status) === "Waiting" && ot === "NCC" ? ORDER_WAIT : s(cur.status) || "Ordered";
  if (!statusOps(ot).includes(st)) throw new Error("Trạng thái không hợp lệ.");
  if (ot === "NCC" && ["Arrived", "Delivered"].includes(st) && (await receiveLookup(po))?.managed)
    throw new Error("PO đã chia kiện: cập nhật nhận item trong tab Kiện hàng, không chốt toàn PO tại đây.");
  if (ot === "KH" && st === "Delivered" && now !== "Delivered") {
    const has = files.length || link(cur.proof_image) || link(cur.proof_folder);
    if (!has) throw new Error("📎 Bắt buộc đính kèm bằng chứng giao hàng (ảnh / biên bản / file bất kỳ) trước khi chuyển sang 'Đã giao'.");
    const { delivery, deliver } = await import("./delivery");
    const g = (await delivery()).find((r) => K(r.po) === K(po));
    if (g) return deliver(u, g.cus, g.po, [], day, files, qcOk);
  }
  const eD = parseDate(eta), load: Row = { status: st, last_update: dmyNow(), eta: eD ? eD.toLocaleDateString("en-GB") : s(cur.eta) };
  if (ot === "NCC" && st === "Arrived") load.received_on = day;
  if (ot === "KH" && st === "Delivered") load.delivered_on = day;
  if (ot === "NCC" && now === ORDER_WAIT && st !== ORDER_WAIT) Object.assign(load, { ordered_at: vnNow(), ordered_by: u.username });
  if (MOCK) return "Đã lưu!";
  if (files.length) {
    const { upload, safeName, driveReady } = await import("./drive");
    if (!driveReady()) throw new Error("☁️ Chưa lưu được file lên Google Drive – trạng thái CHƯA đổi.");
    let fid = ""; for (const f of files) fid = (await upload(f.data, ["CRM_PROOF", safeName(K(po))], f.name, f.type || "application/octet-stream")).folderId;
    load.proof_folder = `https://drive.google.com/drive/folders/${fid}`; load.proof_files = files.map((f) => f.name).join(", ");
  }
  await upd("crm_tracking", load, "id", cur.id);
  if (ot === "NCC" && ["Arrived", "Delivered"].includes(st)) await import("./customs").then((m) => m.urgentRelease()).catch(() => 0);
  await audit(u, "Lưu trạng thái Tracking (web)", "crm_tracking", `${po}: ${now} → ${st}`);
  return "Đã lưu!";
}

async function pwOk(u: User, pw: string) { const me = await findUser(u.username); return !!pw && !!me && checkPw(pw, me.pw_hash); }
export async function delTracking(u: User, po: string, pw: string) {
  if (!(await pwOk(u, pw))) throw new Error("Sai mật khẩu!");
  const target = await uniqueTracking(po);
  if (!MOCK) { const { error } = await writeDb().from("crm_tracking").delete().eq("id", target.id); if (error) throw new Error(error.message); await audit(u, "Xóa tracking (web)", "crm_tracking", po); }
  return `Đã xóa tracking ${po}.`;
}
export async function payRevert(u: User, po: string) {
  const target = await uniquePayment(po);
  if (!MOCK) { await upd("crm_payments", { payment_status: "Đợi thanh toán", payment_date: "" }, "id", target.id); await audit(u, "Quay lại Đợi thanh toán (web)", "crm_payments", po); }
  return `Đã đưa ${po} về 'Đợi thanh toán'.`;
}
export async function payDelete(u: User, po: string, pw: string) {
  if (!(await pwOk(u, pw))) throw new Error("Sai mật khẩu!");
  const target = await uniquePayment(po);
  if (!MOCK) { const { error } = await writeDb().from("crm_payments").delete().eq("id", target.id); if (error) throw new Error(error.message); await audit(u, "Xóa vĩnh viễn payment (web)", "crm_payments", po); }
  return `Đã xóa thanh toán ${po}.`;
}
