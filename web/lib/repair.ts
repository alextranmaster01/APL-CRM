import "server-only";
import { createHash, randomBytes } from "crypto";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { parseDate } from "./today";
import type { User } from "./auth";

// Port render_repair_jobs: phiếu giao nhận / sửa chữa / bảo hành (crm_repair_jobs).
const s = (v: any) => (v == null ? "" : String(v).trim()), yes = (v: any) => v === true || ["true", "1", "y", "yes"].includes(s(v).toLowerCase());
const vnToday = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
export const METHODS = ["Taxi", "Xe ghép", "CPN", "Giao tận nơi", "Lái xe công ty", "Khác"];
export const DATES = ["received_on", "sent_on", "expected_return_on", "returned_on", "delivered_on", "warranty_claim_on"] as const;

export function stage(r: Row) {
  return parseDate(r.delivered_on) ? "Đã trả khách" : parseDate(r.returned_on) ? "Đã nhận về" : parseDate(r.sent_on) ? "Đang sửa tại NCC" : "Đã nhận từ khách";
}
/** Port repair_warranty: BH tính từ ngày nhận về khi sửa thành công. */
export function warranty(r: Row) {
  const st = parseDate(r.returned_on), m = Math.trunc(toFloat(r.warranty_months));
  if (!yes(r.warranty_required) || !yes(r.repair_success) || !st || m <= 0) return null;
  const y = st.getFullYear(), mo = st.getMonth() + m, last = new Date(y, mo + 1, 0).getDate(), end = new Date(y, mo, Math.min(st.getDate(), last));
  const t = new Date(vnToday() + "T00:00:00");
  return { start: st, end, days: Math.round((end.getTime() - t.getTime()) / 864e5) };
}
/** Port validate_repair. Ngày dạng yyyy-mm-dd. */
export function validate(r: Row) {
  const e: string[] = [], d: Record<string, string> = Object.fromEntries(DATES.map((k) => [k, s(r[k])])), today = vnToday();
  if (!s(r.item_name) || !s(r.customer)) e.push("Điền tên hàng và khách hàng.");
  if (toFloat(r.qty) <= 0) e.push("Số lượng phải lớn hơn 0.");
  if (toFloat(r.repair_cost) < 0) e.push("Giá sửa không được âm.");
  if (!d.received_on) e.push("Chọn ngày nhận hàng từ khách.");
  if (d.sent_on && !s(r.supplier)) e.push("Chọn NCC trước khi ghi ngày gửi sửa.");
  const lbl: Record<string, string> = { received_on: "nhận từ khách", sent_on: "gửi sửa", expected_return_on: "dự kiến nhận về", returned_on: "nhận về", delivered_on: "trả khách" };
  for (const [a, b] of [["sent_on", "received_on"], ["expected_return_on", "sent_on"], ["returned_on", "sent_on"], ["returned_on", "received_on"], ["delivered_on", "returned_on"]])
    if (d[a] && d[b] && d[a] < d[b]) e.push(`Ngày ${lbl[a]} không được trước ngày ${lbl[b]}.`);
  if (d.delivered_on && !d.returned_on) e.push("Ghi ngày nhận về trước khi trả khách.");
  if (d.delivered_on && !s(r.delivery_method)) e.push("Chọn phương thức gửi trả khách.");
  if (["received_on", "sent_on", "returned_on", "delivered_on", "warranty_claim_on"].some((k) => d[k] && d[k] > today)) e.push("Ngày thực tế không được ở tương lai; dùng ngày dự kiến nhận về để lập kế hoạch.");
  if (yes(r.warranty_required) && Math.trunc(toFloat(r.warranty_months)) <= 0) e.push("Nhập số tháng bảo hành lớn hơn 0.");
  return [...new Set(e)];
}

export async function repairs(q = "") {
  const [rows, cus, sup] = await Promise.all([fetchAll("crm_repair_jobs").catch(() => [] as Row[]), fetchAll("crm_customers"), fetchAll("crm_suppliers")]);
  const k = q.toLowerCase();
  const list = rows.filter((r) => !yes(r.archived) && (!k || ["job_key", "item_name", "specs", "serial_no", "customer", "supplier"].map((c) => s(r[c])).join(" ").toLowerCase().includes(k)))
    .sort((a, b) => s(b.received_on).localeCompare(s(a.received_on)));
  return { list, customers: [...new Set(cus.map((r) => s(r.short_name)).filter(Boolean))].sort(), suppliers: [...new Set(sup.map((r) => s(r.short_name)).filter(Boolean))].sort() };
}
export const newKey = () => `SC-${vnToday().replace(/-/g, "")}-${randomBytes(3).toString("hex").toUpperCase()}`;

/** Port save_repair_job: khóa lạc quan theo updated_at; ảnh -> Drive GIAO_NHAN/năm/khách/phiếu. */
export async function saveRepair(u: User, d: Row, photos: { name: string; data: Buffer; type: string }[], seeCost: boolean) {
  const all = await fetchAll("crm_repair_jobs").catch(() => [] as Row[]), orig = all.find((r) => s(r.job_key) === s(d.job_key));
  const p: Row = { job_key: s(d.job_key), item_name: s(d.item_name), specs: s(d.specs), serial_no: s(d.serial_no), qty: toFloat(d.qty) || 0, unit: s(d.unit) || "EA",
    customer: s(d.customer), supplier: s(d.supplier), repair_success: d.result === "ok" ? true : d.result === "fail" ? false : null,
    repair_cost: seeCost ? toFloat(d.repair_cost) : toFloat(orig?.repair_cost), warranty_required: d.warranty_required === "1", warranty_months: Math.trunc(toFloat(d.warranty_months)),
    delivery_method: s(d.delivery_method), note: s(d.note) };
  for (const k of DATES) p[k] = s(d[k]) || null;
  const err = validate(p); if (photos.length > 4) err.push("Mỗi lần tối đa 4 ảnh."); if (err.length) throw new Error(err.join(" "));
  let images: Row[] = orig?.images ? (typeof orig.images === "string" ? JSON.parse(orig.images || "[]") : orig.images) : [];
  if (MOCK) return p.job_key;
  if (photos.length) {
    const { upload, safeName, driveReady } = await import("./drive"); if (!driveReady()) throw new Error("Chưa nối Google Drive – bỏ ảnh hoặc thử lại.");
    for (const f of photos) {
      const h = createHash("sha256").update(f.data).digest("hex"); if (images.some((i) => i.sha256 === h)) continue;
      const ext = (f.name.split(".").pop() || "jpg").toLowerCase();
      const { id } = await upload(f.data, ["GIAO_NHAN", p.received_on.slice(0, 4), safeName(p.customer), p.job_key], `${h.slice(0, 12)}.${ext}`, f.type || "image/jpeg");
      images = [...images, { file_id: id, file_name: f.name, sha256: h }];
    }
  }
  const pay = { ...p, images, updated_at: new Date().toISOString() }, db = writeDb();
  if (orig) {
    const { data, error } = await db.from("crm_repair_jobs").update(pay).eq("job_key", p.job_key).eq("updated_at", orig.updated_at).select("job_key");
    if (error) throw new Error(error.message); if (!data?.length) throw new Error("Phiếu đã được người khác sửa. Tải lại phiếu trước khi lưu để không ghi đè.");
  } else { const { error } = await db.from("crm_repair_jobs").insert({ ...pay, created_by: u.username }); if (error) throw new Error(error.message); }
  await db.from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: orig ? "sửa phiếu giao nhận (web)" : "tạo phiếu giao nhận (web)", tbl: "crm_repair_jobs", detail: `${p.job_key} · ${p.item_name} · ${p.customer}` });
  return p.job_key;
}
