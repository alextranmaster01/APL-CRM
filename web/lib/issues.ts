import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import type { User } from "./auth";

export const ISSUE_STATUS = ["Open", "In Progress", "Resolved", "Closed"];
export const STATUS_VI: Record<string, string> = { Open: "Mới", "In Progress": "Đang xử lý", Resolved: "Đã xử lý", Closed: "Đóng" };
const isOpen = (r: Row) => !["Resolved", "Closed"].includes(String(r.status ?? ""));

export async function issues(all: boolean) {
  const rows = await fetchAll("crm_issues"), open = rows.filter(isOpen), limit = Date.now() - 2 * 864e5;
  const stale = open.filter((r) => { const t = Date.parse(String(r.last_updated ?? "").slice(0, 10)); return !isNaN(t) && t <= limit; }).length;
  const view = (all ? rows : open).sort((a, b) => String(b.last_updated ?? "").localeCompare(String(a.last_updated ?? "")));
  const people = Array.from(new Set((await fetchAll("crm_users")).map((u) => String(u.full_name || u.username || "")).filter(Boolean))).sort();
  return { view, open: open.length, stale, people };
}

export async function saveIssue(u: User, id: number | null, d: Row) {
  const now = new Date().toISOString(), desc = String(d.description ?? "").trim();
  if (!id && !desc) throw new Error("Chưa nhập mô tả.");
  const rec: Row = id
    ? { status: ISSUE_STATUS.includes(d.status) ? d.status : "Open", progress_pct: Math.max(0, Math.min(100, Number(d.progress_pct) || 0)), assignee: String(d.assignee ?? ""), resolution_note: String(d.resolution_note ?? ""), last_updated: now }
    : { description: desc, customer_name: String(d.customer_name ?? "").trim(), assignee: String(d.assignee ?? ""), status: "Open", progress_pct: 0, date_reported: now.slice(0, 10), last_updated: now };
  rec.watch = d.watch === "1";
  if (MOCK) return;
  let { error } = id ? await writeDb().from("crm_issues").update(rec).eq("id", id) : await writeDb().from("crm_issues").insert(rec);
  if (error && /watch/.test(error.message)) { delete rec.watch; ({ error } = id ? await writeDb().from("crm_issues").update(rec).eq("id", id) : await writeDb().from("crm_issues").insert(rec)); }
  if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: now, username: u.username, role: u.role, action: `${id ? "Cập nhật" : "Tạo"} issue (web)`, tbl: "crm_issues", detail: id ? `#${id} ${rec.status} ${rec.progress_pct}%` : desc.slice(0, 80) });
}
