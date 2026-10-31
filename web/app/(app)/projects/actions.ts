"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage, normRole } from "@/lib/roles";
import { createProject, updateProject, editProject, saveGrid, setBudget, delProject, ITEM_COLS, TASK_COLS, COST_COLS } from "@/lib/projects";

const GRID: Record<string, [string, string[]]> = { items: ["crm_project_items", ITEM_COLS], tasks: ["crm_project_tasks", TASK_COLS], costs: ["crm_project_costs", COST_COLS] };

export async function projectAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const d = Object.fromEntries(fd) as Record<string, any>, code = String(d.code ?? ""), op = String(d.op ?? "");
  let err = "", sel = code, tab = String(d.tab ?? "");
  try {
    if (!canPage(u.role, "Dự án")) throw new Error("Không có quyền.");
    if (op === "edit") await editProject(u, code, d);
    else if (op === "del") { if (!["Giám đốc", "Admin"].includes(normRole(u.role))) throw new Error("Không có quyền xoá."); await delProject(u, code, String(d.pw ?? "")); sel = ""; }
    else if (op in GRID) {
      if (op === "costs" && normRole(u.role) !== "Giám đốc") throw new Error("Chỉ Giám đốc.");
      const n = Number(d.n) || 0, [tbl, cols] = GRID[op], recs = [];
      for (let i = 0; i < n; i++) { const r: Record<string, any> = { id: d[`id_${i}`] || null, _del: d[`del_${i}`] === "1" };
        for (const c of cols) { const v = String(d[`${c}_${i}`] ?? "").trim(); r[c] = ["qty", "est_price", "amount_vnd"].includes(c) ? (v === "" ? null : Number(v)) : c === "progress_pct" ? (v === "" ? "" : `${Math.round(Number(v) || 0)}%`) : v; }
        if (op === "tasks" && !r.status) r.status = "To-do"; recs.push(r); }
      await saveGrid(u, tbl, code, cols, recs, op === "items" ? { status: "draft" } : {});
      if (op === "costs" && d.budget !== undefined) await setBudget(code, Number(d.budget) || 0);
    }
    else if (code) await updateProject(u, code, d, String(d.old_stage ?? "")); else sel = await createProject(u, d);
  } catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/projects?${sel ? `p=${encodeURIComponent(sel)}&` : ""}${tab ? `tab=${tab}&` : ""}${err ? `err=${encodeURIComponent(err)}` : "ok=1"}`);
}
