// Báo giá làm từ dự án (?prj=): nạp hạng mục nháp + lưu xong gắn số BG vào dự án (port prj_items_to_quote / prj_link của Streamlit).
import "server-only";
import { fetchAll, MOCK, writeDb } from "./db";
import { PRJ_STAGES, stageOf } from "./projects";
import { emptyLine, Line } from "./quoteCalc";
import type { User } from "./auth";

const s = (v: unknown) => String(v ?? "").trim();
const nowS = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 16).replace("T", " ");

export async function projectQuote(code: string) {
  const [prj, items] = await Promise.all([fetchAll("crm_projects").catch(() => []), fetchAll("crm_project_items").catch(() => [])]);
  const P = prj.find((p) => s(p.project_code) === s(code)); if (!P) return null;
  const todo = items.filter((it) => s(it.project_code) === s(code) && s(it.status) !== "quoted" && (s(it.description) || s(it.item_code)));
  const lines: Line[] = todo.map((it) => ({ ...emptyLine(), code: s(it.item_code), name: s(it.description), specs: s(it.specs), qty: String(Number(it.qty) || 1),
    unit: s(it.unit) || emptyLine().unit, buyVnd: Number(it.est_price) > 0 ? String(it.est_price) : "" }));
  return { code: s(code), name: s(P.project_name) || s(code), customer: s(P.customer_name), ids: todo.map((it) => it.id), lines };
}

export async function linkProjectQuote(u: User, code: string, ids: unknown[], no: string) {
  if (MOCK || !code || !no) return;
  const db = writeDb(), P = (await fetchAll("crm_projects")).find((p) => s(p.project_code) === code); if (!P) return;
  const refs = s(P.quote_refs).split(",").map((x) => x.trim()).filter(Boolean);
  if (!refs.includes(no)) {
    const cur = stageOf(P), tgt = "4. Báo giá", nxt = !cur.startsWith("Đóng") && PRJ_STAGES.includes(cur) && PRJ_STAGES.indexOf(cur) < PRJ_STAGES.indexOf(tgt) ? tgt : "";
    const { error } = await db.from("crm_projects").update({ quote_refs: [...refs, no].join(", "), updated_at: nowS(), ...(nxt ? { stage: nxt } : {}) }).eq("project_code", code);
    if (!error) await db.from("crm_project_logs").insert({ project_code: code, ts: nowS(), username: u.full_name || u.username, kind: "system", note: `Báo giá ${no}` + (nxt ? ` · giai đoạn → ${nxt}` : ""), files: "" });
  }
  if (ids.length) await db.from("crm_project_items").update({ status: "quoted", quote_no: no }).in("id", ids as any[]);
}
