import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import { parseDate, daysLeft, SUP_PAY, SUP_PAY_DONE, WARN_DAYS } from "./today";
import type { User } from "./auth";

const s = (v: any) => (v == null ? "" : String(v).trim());
const vnd = (rs: Row[]) => rs.reduce((t, r) => t + (toFloat(r.amount_vnd_paid) || toFloat(r.amount_vnd_est)), 0);
const dmy = (iso: string) => iso.split("-").reverse().join("/");

export async function supPay() {
  const rows = await fetchAll(SUP_PAY).catch(() => [] as Row[]), now = new Date();
  const todo = rows.filter((r) => s(r.status) !== SUP_PAY_DONE).sort((a, b) => (parseDate(a.due_date)?.getTime() ?? 0) - (parseDate(b.due_date)?.getTime() ?? 0));
  const late = todo.filter((r) => (daysLeft(r.due_date) ?? 1) < 0), near = todo.filter((r) => { const d = daysLeft(r.due_date); return d != null && d >= 0 && d <= WARN_DAYS; });
  const paid = rows.filter((r) => s(r.status) === SUP_PAY_DONE).sort((a, b) => (parseDate(b.paid_date)?.getTime() ?? 0) - (parseDate(a.paid_date)?.getTime() ?? 0));
  const month = paid.filter((r) => { const d = parseDate(r.paid_date); return d && d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear(); });
  return { todo, paid: paid.slice(0, 50), late: [late.length, vnd(late)], near: [near.length, vnd(near)], month: [month.length, vnd(month)] };
}

/** Ghi 1 đợt: đã trả (ngày + VND thực + UNC -> tỷ giá thực) hoặc chỉ đổi hạn. */
export async function savePay(u: User, id: number, d: Row) {
  const o = (await fetchAll(SUP_PAY)).find((r) => Number(r.id) === id); if (!o) throw new Error("Không tìm thấy đợt trả.");
  const pay: Row = {};
  if (s(d.due) && dmy(s(d.due)) !== s(o.due_date)) pay.due_date = dmy(s(d.due));
  if (s(d.paid)) {
    const v = toFloat(d.vnd); if (v <= 0) throw new Error("Thiếu VND thực trả.");
    const fc = toFloat(o.amount_fc);
    Object.assign(pay, { status: SUP_PAY_DONE, paid_date: dmy(s(d.paid)), amount_vnd_paid: v, rate_paid: fc ? Math.round((v / fc) * 100) / 100 : 0, ref_no: s(d.unc), paid_by: u.username });
  }
  if (!Object.keys(pay).length) throw new Error("Chưa có gì thay đổi.");
  if (MOCK) return;
  const { error } = await writeDb().from(SUP_PAY).update(pay).eq("id", id); if (error) throw new Error(error.message);
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "ghi trả NCC (web)", tbl: SUP_PAY, detail: `${o.supplier_po} · ${o.stage} · ${pay.status ? "đã trả" : "đổi hạn"}` });
}
