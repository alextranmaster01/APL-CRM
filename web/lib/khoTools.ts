import "server-only";
import * as XLSX from "xlsx";
import { fetchAll, findUser, MOCK, Row, writeDb } from "./db";
import { checkPw, type User } from "./auth";
import { pyPost } from "./py";

// Kho › ⋯ Công cụ của Streamlit: ♊ Dọn dòng trùng (kho_dup_plan), 🏷 Import mã nội bộ (code_import_plan), 🧹 Xoá mã nội bộ,
// 🗑 Xoá toàn bộ ảnh (image_reset_plan), 🖼 Tự tìm ảnh hàng tiêu chuẩn (find_item_image chạy Python).
const s = (v: any) => (v == null ? "" : String(v).trim()), num = (v: any) => Number(String(v ?? "").replace(/,/g, "")) || 0;
const nk = (v: any) => s(v).toLowerCase().replace(/đ/g, "d").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]/g, "");
const isUrl = (v: any) => /^https?:\/\//i.test(s(v));
const MISA_CODE_MAX = 25, DUP_SKIP = new Set(["id", "created_at", "row_order", "no"]);
const audit = (u: User, action: string, detail: string) => writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action, tbl: "crm_purchases", detail: detail.slice(0, 500) });
async function pwOk(u: User, pw: string) { const me = await findUser(u.username); if (!pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Sai mật khẩu – chưa thực hiện."); }
/** Cột image_auto có thể chưa có ở DB cũ -> thử lại không có cột đó (như Streamlit). */
async function updImg(load: Row, col: "id", val: any | any[]) {
  const go = (l: Row) => (Array.isArray(val) ? writeDb().from("crm_purchases").update(l).in(col, val) : writeDb().from("crm_purchases").update(l).eq(col, val));
  let { error } = await go(load); if (error && "image_auto" in load) { const { image_auto, ...rest } = load; ({ error } = await go(rest)); }
  if (error) throw new Error(error.message);
}
const chunks = <T,>(a: T[], n = 200) => Array.from({ length: Math.ceil(a.length / n) }, (_, i) => a.slice(i * n, i * n + n));

/** kho_sig: khoá trùng (dòng PO: PO+khách+ngày+HEV+tên+specs+SL+giá; giá NCC mới; dòng giá mua kiểu cũ). */
export function khoSig(r: Row) {
  const c = (v: any) => s(v).replace(/\s+/g, "").toLowerCase();
  if (s(r.note).startsWith("Giá NCC mới")) return JSON.stringify(["Q", c(r.customer), c(r.item_code), c(r.item_name), c(r.specs), num(r.buying_price_vnd), c(r.supplier_name), c(r.po_no), c(r.po_date)]);
  if (c(r.po_no) || c(r.po_date) || c(r.customer)) return JSON.stringify(["PO", c(r.po_no), c(r.customer), c(r.po_date).slice(0, 10), c(r.hev_code), c(r.item_name), c(r.specs), Math.round(num(r.qty) * 1000) / 1000, Math.round(num(r.po_unit_price_vnd))]);
  return JSON.stringify([c(r.item_code), c(r.item_name), c(r.specs), c(r.nuoc)]);
}
/** kho_dup_plan: giữ dòng có Code nội bộ, rồi có ảnh, rồi id nhỏ nhất; ô trống của dòng giữ lấy từ dòng bỏ. */
export function dupPlan(rows: Row[]) {
  const g = new Map<string, Row[]>(); for (const r of rows) { const k = khoSig(r); g.set(k, [...(g.get(k) ?? []), r]); }
  const empty = (v: any) => v == null || s(v) === "" || (typeof v === "number" && !v);
  const upd = new Map<number, Row>(), drop: number[] = [];
  for (const grp of g.values()) {
    if (grp.length < 2) continue;
    const [keep, ...rest] = [...grp].sort((a, b) => Number(!s(a.item_code)) - Number(!s(b.item_code)) || Number(!s(a.image_path)) - Number(!s(b.image_path)) || num(a.id) - num(b.id));
    const pay: Row = {};
    for (const r of rest) { drop.push(r.id); for (const [k, v] of Object.entries(r)) if (!DUP_SKIP.has(k) && !(k in pay) && empty(keep[k]) && !empty(v)) pay[k] = v; }
    if (Object.keys(pay).length) upd.set(keep.id, pay);
  }
  return { upd, drop };
}
export async function dedup(u: User, pw: string) {
  await pwOk(u, pw);
  const { upd, drop } = dupPlan(await fetchAll("crm_purchases"));
  if (!drop.length) return "Kho không có dòng trùng.";
  if (MOCK) return `MOCK: dọn ${drop.length} dòng trùng.`;
  for (const [id, pay] of upd) { const { error } = await writeDb().from("crm_purchases").update(pay).eq("id", id); if (error) throw new Error(error.message); }
  for (const c of chunks(drop)) { const { error } = await writeDb().from("crm_purchases").delete().in("id", c); if (error) throw new Error(error.message); }
  await audit(u, "Dọn dòng trùng kho (web)", `${drop.length} dòng`);
  return `Đã dọn ${drop.length.toLocaleString("vi-VN")} dòng trùng · cập nhật ${upd.size.toLocaleString("vi-VN")} dòng giữ lại.`;
}

/** code_import_plan: cột Code + (id | HEV CODE | Name + Specs); 1 mã = 1 sản phẩm (Name + Specs), gán cho mọi dòng của sản phẩm. */
export function codePlan(rows: Row[], data: Buffer) {
  const wb = XLSX.read(data, { type: "buffer" }), raw = XLSX.utils.sheet_to_json<Row>(wb.Sheets[wb.SheetNames[0]], { defval: "", raw: false });
  const col = new Map(Object.keys(raw[0] ?? {}).map((c) => [nk(c), c])), pick = (...ks: string[]) => ks.map((k) => col.get(k)).find(Boolean);
  const cCode = pick("code", "itemcode", "manoibo", "codenoibo", "mahang"), cId = pick("id"), cHev = pick("hevcode"), cName = pick("name", "itemname", "tenhang"), cSpecs = pick("specs", "spec", "quycach");
  if (!cCode) return { plan: new Map<number, string>(), errs: ["File thiếu cột Code"] };
  const item = (r: Row) => `${nk(r.item_name)}|${nk(r.specs)}`;
  const byId = new Map(rows.map((r) => [s(r.id), r])), byHev = new Map<string, Row[]>(), byItem = new Map<string, Row[]>(), owner = new Map<string, string>();
  for (const r of rows) { if (s(r.hev_code)) byHev.set(nk(r.hev_code), [...(byHev.get(nk(r.hev_code)) ?? []), r]); byItem.set(item(r), [...(byItem.get(item(r)) ?? []), r]); }
  for (const r of rows) if (s(r.item_code) && !owner.has(nk(r.item_code))) owner.set(nk(r.item_code), item(r));
  const plan = new Map<number, string>(), errs: string[] = [];
  raw.forEach((x, idx) => {
    const i = idx + 2, code = s(x[cCode]); if (!code) return;
    if (code.length > MISA_CODE_MAX) { errs.push(`Dòng ${i}: mã '${code}' dài quá ${MISA_CODE_MAX} ký tự`); return; }
    const hit = cId && byId.has(s(x[cId])) ? [byId.get(s(x[cId]))!] : cHev && s(x[cHev]) ? byHev.get(nk(x[cHev])) ?? [] : cName ? byItem.get(`${nk(x[cName])}|${nk(cSpecs ? x[cSpecs] : "")}`) ?? [] : [];
    if (!hit.length) { errs.push(`Dòng ${i}: không tìm thấy item trong kho cho mã '${code}'`); return; }
    const its = new Set(hit.map(item)); if (its.size > 1) { errs.push(`Dòng ${i}: '${code}' khớp nhiều sản phẩm khác nhau – dùng cột id hoặc Name + Specs`); return; }
    const it = [...its][0], k = nk(code);
    if ((owner.get(k) ?? it) !== it) { errs.push(`Dòng ${i}: mã '${code}' đã dùng cho sản phẩm khác – 1 mã chỉ cho 1 sản phẩm`); return; }
    owner.set(k, it); for (const r of byItem.get(it)!) plan.set(r.id, code);
  });
  return { plan, errs };
}
export async function codeImport(u: User, file: File) {
  if (!file?.size) throw new Error("Chọn file mã nội bộ.");
  const { plan, errs } = codePlan(await fetchAll("crm_purchases"), Buffer.from(await file.arrayBuffer()));
  const tail = errs.length ? ` · ${errs.length} dòng bị bỏ qua: ${errs.slice(0, 5).join("; ")}${errs.length > 5 ? " …" : ""}` : "";
  if (!plan.size) throw new Error(`Không gán được mã nào${tail}`);
  const by = new Map<string, number[]>(); for (const [id, c] of plan) by.set(c, [...(by.get(c) ?? []), id]);
  if (!MOCK) {
    for (const [c, ids] of by) for (const ch of chunks(ids)) { const { error } = await writeDb().from("crm_purchases").update({ item_code: c }).in("id", ch); if (error) throw new Error(error.message); }
    await audit(u, "Import mã nội bộ (web)", `${plan.size} dòng / ${by.size} sản phẩm`);
  }
  return `Đã gán mã nội bộ cho ${plan.size.toLocaleString("vi-VN")} dòng (${by.size.toLocaleString("vi-VN")} sản phẩm)${tail}`;
}
export async function codeReset(u: User, pw: string) {
  await pwOk(u, pw);
  const n = (await fetchAll("crm_purchases")).filter((r) => s(r.item_code)).length;
  if (!MOCK) { const { error } = await writeDb().from("crm_purchases").update({ item_code: "" }).neq("item_code", ""); if (error) throw new Error(error.message); await audit(u, "Xoá toàn bộ mã nội bộ (web)", `${n} dòng`); }
  return `Đã xoá mã nội bộ ở ${n.toLocaleString("vi-VN")} dòng.`;
}

/** image_reset_plan: dòng bỏ ảnh + file Drive cho vào Thùng rác (file còn dòng khác dùng thì giữ). */
const DRIVE_ID = /(?:thumbnail\?id=|[?&]id=|\/file\/d\/|\/d\/)([A-Za-z0-9_-]{20,})/;
const isAuto = (r: Row) => isUrl(r.image_path) && isUrl(r.image_source);
export function imgResetPlan(rows: Row[], onlyAuto: boolean) {
  const pick = rows.filter((r) => (onlyAuto ? isAuto(r) : isUrl(r.image_path))), ids = new Set(pick.map((r) => r.id));
  const fid = (r: Row) => DRIVE_ID.exec(s(r.image_path))?.[1] ?? "";
  const keep = new Set(rows.filter((r) => !ids.has(r.id) && isUrl(r.image_path)).map(fid));
  return { ids: [...ids], files: [...new Set(pick.map(fid).filter((f) => f && !keep.has(f)))] };
}
export async function imgReset(u: User, pw: string, onlyAuto: boolean) {
  await pwOk(u, pw);
  const { ids, files } = imgResetPlan(await fetchAll("crm_purchases"), onlyAuto);
  if (MOCK) return `MOCK: xoá ảnh ${ids.length} dòng, ${files.length} file Drive.`;
  for (const c of chunks(ids)) await updImg({ image_path: "", image_source: "", image_auto: "" }, "id", c);
  let n = 0; const { trash } = await import("./drive"); for (const f of files) n += await trash(f).then(() => 1, () => 0);
  await audit(u, "Xoá toàn bộ ảnh kho (web)", `${ids.length} dòng, ${n}/${files.length} file`);
  return `Đã xoá ảnh ở ${ids.length.toLocaleString("vi-VN")} dòng · ${n}/${files.length} file ảnh trên Google Drive đã vào Thùng rác.`;
}
export async function imgCounts() {
  const rows = await fetchAll("crm_purchases");
  return { auto: imgResetPlan(rows, true).ids.length, all: imgResetPlan(rows, false).ids.length, codes: rows.filter((r) => s(r.item_code)).length, dups: dupPlan(rows).drop.length };
}

/** 🖼 Tự tìm ảnh: hàng tiêu chuẩn chưa có ảnh -> Python find_item_image (khớp đúng mã) -> xem trước -> lưu Drive CRM_PRODUCT_IMAGES. */
const IMG_F = ["id", "item_name", "specs", "item_code", "type", "hev_code", "imv_code"];
const slim = (r: Row) => Object.fromEntries(IMG_F.map((k) => [k, r[k] ?? ""]));
export async function findImages(n: number) {
  const rows = await fetchAll("crm_purchases"), noImg = rows.filter((r) => !isUrl(r.image_path));
  const codes = [...new Set(rows.flatMap((r) => [s(r.hev_code), s(r.imv_code)]).filter(Boolean))];
  if (MOCK) return { todo: 0, other: noImg.length, prov: "free", hits: [] as any[], err: "" };
  const { std, prov } = await (await pyPost("kho_img", { op: "count", rows: noImg.map(slim) })).json();
  const stdSet = new Set(std), todo = noImg.filter((r) => stdSet.has(r.id));
  if (!n || !todo.length) return { todo: todo.length, other: noImg.length - todo.length, prov, hits: [] as any[], err: "" };
  const { hits, err } = await (await pyPost("kho_img", { op: "find", rows: todo.slice(0, n).map(slim), codes, budget: 45 })).json();
  const byId = new Map(todo.map((r) => [r.id, r]));
  return { todo: todo.length, other: noImg.length - todo.length, prov, err, hits: (hits as any[]).map((h) => ({ ...h, row: byId.get(h.id) })) };
}
export async function saveImages(u: User, picks: { id: number; urls: string[]; page: string; pn: string }[]) {
  if (!picks.length) throw new Error("Chưa tick ảnh nào.");
  if (MOCK) return `MOCK: lưu ${picks.length} ảnh.`;
  const { upload, shareLink, driveReady } = await import("./drive"); if (!driveReady()) throw new Error("Web chưa nối Google Drive.");
  const rows = new Map((await fetchAll("crm_purchases")).map((r) => [r.id, r]));
  let ok = 0; const bad: string[] = [];
  for (const p of picks) {
    const row = rows.get(p.id); if (!row) continue;
    try {
      const j = await (await pyPost("kho_img", { op: "fetch", urls: p.urls, row: slim(row), pn: p.pn })).json();
      if (!j.jpeg) { bad.push(p.pn); continue; }
      const { id } = await upload(Buffer.from(j.jpeg, "base64"), ["CRM_PRODUCT_IMAGES"], j.name, "image/jpeg"), link = await shareLink(id);
      await updImg({ image_path: link, ...(p.page ? { image_source: p.page } : {}), image_auto: "ok" }, "id", p.id); ok++;
    } catch { bad.push(p.pn); }
  }
  await audit(u, "Tự tìm ảnh kho (web)", `${ok} ảnh`);
  return `Đã lưu ${ok} ảnh lên Google Drive${bad.length ? ` · không tải / lưu được ${bad.length} ảnh (trang chặn tải hoặc Drive lỗi): ${bad.slice(0, 10).join(", ")}` : ""}.`;
}
