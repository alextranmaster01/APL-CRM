import "server-only";
import { fetchAll, MOCK, writeDb } from "./db";
import { pyPost } from "./py";
import type { User } from "./auth";

// Port import Kho (read_kho_file + kho_sig chạy Python). mode new = bỏ dòng trùng; overwrite = xoá dòng cũ trùng rồi ghi mới.
const F = ["id", "note", "customer", "item_code", "item_name", "specs", "buying_price_vnd", "supplier_name", "po_no", "po_date", "hev_code", "qty", "po_unit_price_vnd", "nuoc"];
const audit = (u: User, action: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl: "crm_purchases", detail });

export async function importKho(u: User, file: File, rate: number, mode: string) {
  if (!file?.size) throw new Error("Chọn file Excel Kho.");
  if (mode === "overwrite") throw new Error("Chế độ ghi đè Kho tạm khóa vì xóa rồi ghi không có transaction; dùng nhập mới, dữ liệu cũ được giữ nguyên.");
  if (MOCK) return `MOCK: đọc ${file.name}.`;
  const old = (await fetchAll("crm_purchases")).map((r) => Object.fromEntries(F.map((k) => [k, r[k]])));
  const { recs } = await (await pyPost("kho", { file: Buffer.from(await file.arrayBuffer()).toString("base64"), rate, old })).json();
  const best = new Map<string, any>();
  for (const r of recs as any[]) { const b = best.get(r._sig); if (!b || (Number(r.buying_price_rmb) || 0) < (Number(b.buying_price_rmb) || 0)) best.set(r._sig, r); }
  const all = [...best.values()], dup = all.filter((r) => r._dup != null);
  const ins = (mode === "overwrite" ? all : all.filter((r) => r._dup == null)).map(({ _sig, _dup, id, ...r }) => r);
  if (mode === "overwrite") for (let i = 0; i < dup.length; i += 200) { const { error } = await writeDb().from("crm_purchases").delete().in("id", dup.slice(i, i + 200).map((r) => r._dup)); if (error) throw new Error(error.message); }
  for (let i = 0; i < ins.length; i += 500) { const { error } = await writeDb().from("crm_purchases").insert(ins.slice(i, i + 500)); if (error) throw new Error(error.message); }
  const msg = `Đọc ${recs.length} dòng · ghi ${ins.length} · trùng ${dup.length}${mode === "overwrite" ? " (đã ghi đè)" : " (bỏ qua)"}.`;
  await audit(u, "Import Kho (web)", `${file.name}: ${msg}`);
  return msg;
}

const EDIT = ["item_code", "item_name", "specs", "supplier_name", "customer", "po_no", "qty", "buying_price_rmb", "buying_price_vnd", "po_unit_price_vnd"];
export async function saveKhoRow(u: User, id: number, fd: FormData) {
  const row: any = {}; for (const k of EDIT) { const v = String(fd.get(k) ?? "").trim(); row[k] = /qty|price/.test(k) ? Number(v.replace(/,/g, "")) || 0 : v; }
  if (!row.item_code && !row.item_name) throw new Error("Cần Mã hoặc Tên.");
  // Đổi PO là nghiệp vụ độc lập. Không bao giờ đổi PO trước rồi lưu item sau.
  // Tránh partial success và tránh việc một item bị tách khỏi nhóm PO.
  if (id && !MOCK) {
    const { data: old, error: oldErr } = await writeDb().from("crm_purchases").select("customer,po_no").eq("id", id).single();
    if (oldErr || !old) throw new Error("Không tìm thấy item Kho cần sửa.");
    if (String(old.customer ?? "").trim() !== row.customer) throw new Error("Không thể đổi khách hàng từ form item.");
    if (String(old.po_no ?? "").trim() !== row.po_no) throw new Error("Để đổi PO cho TẤT CẢ item, sử dụng nút ‘Đổi PO đồng bộ’ riêng. Chưa ghi bất kỳ thay đổi nào.");
    delete row.customer;
    delete row.po_no;
  }
  if (MOCK) return id ? "MOCK: đã sửa." : "MOCK: đã thêm.";
  const img = fd.get("img") as File | null;
  if (img?.size) {   // 🖼 Ảnh upload tay -> Drive CRM_PRODUCT_IMAGES, bảng giữ link thumbnail (như save_item_image)
    const { upload, shareLink } = await import("./drive"), name = `${[row.item_code, row.specs || row.item_name].filter(Boolean).join(" - ") || `ITEM ${id}`}`.replace(/[\\/*?:"<>|\r\n\t]+/g, " ").slice(0, 120);
    const { id: fid } = await upload(Buffer.from(await img.arrayBuffer()), ["CRM_PRODUCT_IMAGES"], `${name}${img.name.match(/\.\w+$/)?.[0] ?? ".jpg"}`, img.type || "image/jpeg");
    row.image_path = await shareLink(fid); row.image_source = "";
  }
  const { error } = id ? await writeDb().from("crm_purchases").update(row).eq("id", id) : await writeDb().from("crm_purchases").insert(row);
  if (error) throw new Error(error.message);
  await audit(u, id ? "Sửa Kho (web)" : "Thêm Kho (web)", `${id || ""} ${row.item_code || row.item_name}`);
  return id ? "Đã sửa dòng." : "Đã thêm dòng.";
}
export async function delKhoRow(u: User, id: number) {
  if (MOCK) return "MOCK: đã xoá.";
  const { error } = await writeDb().from("crm_purchases").delete().eq("id", id); if (error) throw new Error(error.message);
  await audit(u, "Xoá Kho (web)", String(id));
  return "Đã xoá dòng.";
}

/** ✏️ Đổi số PO đồng bộ (rename_customer_po → RPC crm_rename_customer_po, đổi ở kho + mọi bảng liên quan). Cần mật khẩu + xác nhận. */
export async function renameCustomerPo(u: User, pair: string, nw: string, pw: string, ok: boolean) {
  const [customer, old] = pair.split("\t").map((x) => x.trim()), neu = nw.trim();
  if (!customer || !old || !neu) throw new Error("Điền đủ khách hàng, số PO cũ và số PO final.");
  const { findUser } = await import("./db"), { checkPw } = await import("./auth"), me = await findUser(u.username);
  if (!ok || !pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Chưa đổi số PO: Cần mật khẩu và xác nhận.");
  if (neu === old) return "Số PO không đổi.";
  if (MOCK) return `MOCK: ${customer} · ${old} → ${neu}.`;
  // Chặn đổi tên nếu PO mới đã tồn tại ở bất kỳ khách hàng nào trong nguồn PO/Kho.
  // RPC bên DB vẫn là nơi kiểm tra và cập nhật nguyên tử cuối cùng.
  const [purchases, customerOrders] = await Promise.all([fetchAll("crm_purchases"), fetchAll("db_customer_orders")]);
  const normPo = (x: unknown) => String(x ?? "").trim().toLocaleUpperCase("en-US");
  const target = normPo(neu);
  if (purchases.some(r => normPo(r.po_no) === target) || customerOrders.some(r => normPo(r.po_number) === target))
    throw new Error("PO mới đang tồn tại trong Kho hoặc PO khách hàng; không được gộp nhầm đơn.");
  if (!purchases.some(r => String(r.customer ?? "").trim() === customer && String(r.po_no ?? "").trim() === old))
    throw new Error("PO nguồn không còn tồn tại trong Kho. Tải lại trang.");
  const { error } = await writeDb().rpc("crm_rename_customer_po", { p_customer: customer, p_old: old, p_new: neu });
  if (error) throw new Error(`Chưa đổi số PO: ${error.message}`);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "đổi số PO khách (web)", tbl: "db_customer_orders", detail: `${customer}: ${old} -> ${neu}` });
  return "Đã đồng bộ số PO.";
}
