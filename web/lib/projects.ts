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
  const rec = { project_code: code, project_name: name, customer_name: String(d.customer_name ?? "").trim(), ptype: PRJ_TYPES.includes(d.ptype) ? d.ptype : "Khác",
    stage: PRJ_STAGES[0], status: "In Progress", owner: String(d.owner ?? "").trim() || u.full_name || u.username, next_action: String(d.next_action ?? "").trim(),
    next_due: String(d.next_due ?? ""), start_date: vnNow().toISOString().slice(0, 10), updated_at: nowS() };
  if (MOCK) return code;
  const { error } = await writeDb().from("crm_projects").insert(rec); if (error) throw new Error(error.message);
  await log(u, code, `Tạo dự án · ${rec.ptype} · ${rec.stage}` + (rec.next_action ? ` · bước tiếp theo: ${rec.next_action}` : ""), "system");
  return code;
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
