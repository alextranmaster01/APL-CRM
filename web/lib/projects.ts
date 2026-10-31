import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import type { User } from "./auth";

export const PRJ_STAGES = ["1. Yêu cầu / khảo sát", "2. Chuẩn bị data / giải pháp", "3. Gửi KH đánh giá / thử nghiệm", "4. Báo giá", "5. Có PO",
  "6. Thực hiện / giao", "7. Nghiệm thu / bảo hành", "Đóng – Thắng", "Đóng – Thua", "Đóng – Hoãn"];
export const PRJ_TYPES = ["Sửa chữa", "Cải tiến", "Phần mềm", "Hàng mới", "Khác"];
const LEGACY: Record<string, string> = { Completed: "Đóng – Thắng", Cancelled: "Đóng – Thua", "On Hold": "Đóng – Hoãn", "In Progress": "6. Thực hiện / giao" };
export const stageOf = (p: Row) => String(p.stage || LEGACY[p.status] || PRJ_STAGES[0]);
const vnNow = () => new Date(Date.now() + 7 * 36e5);
const nowS = () => vnNow().toISOString().slice(0, 16).replace("T", " ");

export function nextCode(codes: string[]) {
  const d = vnNow(), pre = `PRJ-${String(d.getUTCFullYear()).slice(2)}${String(d.getUTCMonth() + 1).padStart(2, "0")}-`;
  const nums = codes.map((c) => c.toUpperCase()).filter((c) => c.startsWith(pre) && /^\d+$/.test(c.slice(pre.length))).map((c) => +c.slice(pre.length));
  return pre + String(nums.length ? Math.max(...nums) + 1 : 1).padStart(2, "0");
}

export async function projects(all: boolean, sel?: string) {
  const rows = (await fetchAll("crm_projects")).map((p): Row => ({ ...p, stage: stageOf(p) }));
  const view = rows.filter((p) => all || !p.stage.startsWith("Đóng")).sort((a, b) => String(a.next_due || "9").localeCompare(String(b.next_due || "9")));
  const P = sel ? rows.find((p) => p.project_code === sel) ?? null : null;
  const logs = P ? (await fetchAll("crm_project_logs")).filter((l) => l.project_code === sel).sort((a, b) => String(b.ts).localeCompare(String(a.ts))) : [];
  return { view, P, logs, codes: rows.map((p) => String(p.project_code ?? "")) };
}

async function log(u: User, code: string, note: string, kind = "log") {
  await writeDb().from("crm_project_logs").insert({ project_code: code, ts: nowS(), username: u.full_name || u.username, kind, note, files: "" });
}

export async function createProject(u: User, d: Row) {
  const name = String(d.project_name ?? "").trim(); if (!name) throw new Error("Chưa nhập tên dự án.");
  const { codes } = await projects(true), code = nextCode(codes);
  if (d.project_code && codes.some((c) => c.toUpperCase() === String(d.project_code).trim().toUpperCase())) throw new Error("Mã dự án đã có.");
  const rec: Row = { project_code: String(d.project_code ?? "").trim() || code, project_name: name, customer_name: String(d.customer_name ?? "").trim(), ptype: PRJ_TYPES.includes(d.ptype) ? d.ptype : "Khác",
    stage: PRJ_STAGES.includes(d.stage) ? d.stage : PRJ_STAGES[0], watch: d.watch === "1", status: "In Progress", owner: String(d.owner ?? "").trim() || u.full_name || u.username, next_action: String(d.next_action ?? "").trim(),
    next_due: String(d.next_due ?? ""), start_date: vnNow().toISOString().slice(0, 10), updated_at: nowS() };
  if (MOCK) return rec.project_code;
  let { error } = await writeDb().from("crm_projects").insert(rec);
  if (error && /watch/.test(error.message)) { delete rec.watch; ({ error } = await writeDb().from("crm_projects").insert(rec)); }
  if (error) throw new Error(error.message);
  await log(u, rec.project_code, `Tạo dự án · ${rec.ptype} · ${rec.stage}` + (rec.next_action ? ` · bước tiếp theo: ${rec.next_action}` : ""), "system");
  return rec.project_code;
}

/** 1 form: đổi giai đoạn (nếu khác) + ghi nhật ký + bước tiếp theo. */
export async function updateProject(u: User, code: string, d: Row, oldStage: string) {
  const note = String(d.note ?? "").trim(), next = String(d.next_action ?? "").trim(), due = String(d.next_due ?? ""), stage = String(d.stage ?? oldStage);
  if (!note && !next && stage === oldStage) throw new Error("Chưa nhập nội dung.");
  const pay: Row = { updated_at: nowS() };
  if (next) pay.next_action = next; if (due) pay.next_due = due;
  if (stage !== oldStage && PRJ_STAGES.includes(stage)) pay.stage = stage;
  if (MOCK) return;
  const { error } = await writeDb().from("crm_projects").update(pay).eq("project_code", code); if (error) throw new Error(error.message);
  if (pay.stage) await log(u, code, `Đổi giai đoạn: ${oldStage} → ${stage}`, "system");
  if (note) await log(u, code, note);
}

export const TASK_STATUS = ["To-do", "Doing", "Review", "Done"];
export const ITEM_COLS = ["item_code", "description", "specs", "qty", "unit", "supplier_asked", "est_price", "note"];
export const TASK_COLS = ["task_name", "assignee", "start_date", "end_date", "progress_pct", "status"];
export const COST_COLS = ["cost_type", "amount_vnd", "ref_po", "description"];
const s = (v: any) => (v == null ? "" : String(v).trim());
const CLOSE: Record<string, string> = { "Đóng – Thắng": "Completed", "Đóng – Thua": "Cancelled", "Đóng – Hoãn": "On Hold" };

export async function projectDetail(code: string) {
  const f = (t: string) => fetchAll(t).then((r) => r.filter((x) => s(x.project_code) === code)).catch(() => [] as Row[]);
  const [items, tasks, costs, users, custs] = await Promise.all([f("crm_project_items"), f("crm_project_tasks"), f("crm_project_costs"), fetchAll("crm_users"), fetchAll("crm_customers")]);
  return { items, tasks, costs, people: [...new Set(users.map((u) => s(u.full_name) || s(u.username)).filter(Boolean))].sort(), custs: custs.map((c) => s(c.short_name)).filter(Boolean).sort() };
}

/** 📋 Tổng quan › 💾 Lưu: chỉ ghi trường đổi + nhật ký hệ thống (như Streamlit). */
export async function editProject(u: User, code: string, d: Row) {
  const P = (await fetchAll("crm_projects")).find((p) => s(p.project_code) === code); if (!P) throw new Error("Không tìm thấy dự án.");
  const nw: Row = { project_name: s(d.project_name), customer_name: s(d.customer_name), ptype: s(d.ptype), stage: s(d.stage), owner: s(d.owner), next_action: s(d.next_action), next_due: s(d.next_due), close_note: s(d.close_note), watch: d.watch === "1" };
  const old: Row = Object.fromEntries(Object.keys(nw).map((k) => [k, k === "stage" ? stageOf(P) : k === "watch" ? [true, "true", 1].includes(P.watch) : s(P[k]).slice(0, k === "next_due" ? 10 : undefined)]));
  const pay: Row = Object.fromEntries(Object.entries(nw).filter(([k, v]) => v !== old[k]));
  if (!Object.keys(pay).length) return;
  if (pay.stage) pay.status = CLOSE[pay.stage] ?? "In Progress";
  pay.updated_at = nowS();
  const notes = [pay.stage && `Giai đoạn: ${old.stage} → ${pay.stage}`, ("next_action" in pay || "next_due" in pay) && `Bước tiếp theo: ${nw.next_action || "(trống)"}${nw.next_due ? ` – hạn ${nw.next_due.split("-").reverse().join("/")}` : ""}`,
    "owner" in pay && `Phụ trách: ${nw.owner}`, pay.close_note && `Kết quả: ${nw.close_note}`].filter(Boolean);
  if (MOCK) return;
  let { error } = await writeDb().from("crm_projects").update(pay).eq("project_code", code);
  if (error && /watch|close_note/.test(error.message)) { delete pay.watch; delete pay.close_note; ({ error } = await writeDb().from("crm_projects").update(pay).eq("project_code", code)); }
  if (error) throw new Error(error.message);
  await log(u, code, notes.join(" · ") || "Cập nhật thông tin dự án", "system");
}

/** Lưu bảng (hạng mục / công việc / chi phí): id có -> sửa, không id có dữ liệu -> thêm, tick xoá -> xoá. */
export async function saveGrid(u: User, table: string, code: string, cols: string[], recs: Row[], extra: Row = {}) {
  const cur = (await fetchAll(table).catch(() => [] as Row[])).filter((x) => s(x.project_code) === code), byId = new Map(cur.map((x) => [String(x.id), x]));
  const ins: Row[] = [], upd: [any, Row][] = [], dels: any[] = [];
  for (const r of recs) {
    if (r.id && r._del) { dels.push(r.id); continue; }
    const v = Object.fromEntries(cols.map((c) => [c, r[c] ?? ""]));
    if (!r.id) { if (cols.some((c) => s(v[c]))) ins.push({ ...v, ...extra, project_code: code }); continue; }
    const o = byId.get(String(r.id)); if (!o) continue;
    const pay = Object.fromEntries(cols.filter((c) => s(v[c]) !== s(o[c])).map((c) => [c, v[c]])); if (Object.keys(pay).length) upd.push([r.id, pay]);
  }
  if (MOCK) return [ins.length, upd.length, dels.length];
  const db = writeDb();
  if (ins.length) { const { error } = await db.from(table).insert(ins); if (error) throw new Error(error.message); }
  for (const [id, pay] of upd) { const { error } = await db.from(table).update(pay).eq("id", id); if (error) throw new Error(error.message); }
  if (dels.length) await db.from(table).delete().in("id", dels);
  if (ins.length || upd.length || dels.length) { await db.from("crm_projects").update({ updated_at: nowS() }).eq("project_code", code);
    if (table === "crm_project_items") await log(u, code, `Hạng mục nháp: +${ins.length} · sửa ${upd.length} · xoá ${dels.length}`, "system"); }
  return [ins.length, upd.length, dels.length];
}

export async function setBudget(code: string, v: number) { if (!MOCK) await writeDb().from("crm_projects").update({ budget_vnd: v }).eq("project_code", code); }

export async function delProject(u: User, code: string, pw: string) {
  const { findUser } = await import("./db"), { checkPw } = await import("./auth"), me = await findUser(u.username);
  if (!pw || !me || !checkPw(pw, me.pw_hash)) throw new Error("Sai mật khẩu – chưa xoá.");
  if (MOCK) return;
  for (const t of ["crm_project_tasks", "crm_project_costs", "crm_project_logs", "crm_project_items", "crm_projects"]) await writeDb().from(t).delete().eq("project_code", code);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "xoá dự án (web)", tbl: "crm_projects", detail: code });
}
