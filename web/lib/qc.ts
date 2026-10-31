import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { toFloat } from "./num";
import type { User } from "./auth";

// Port render_qc: hàng đã nhận (qty_received > 0) -> QC Đạt / Lỗi (SL lỗi + ghi chú bắt buộc khi Lỗi).
export const QC_OK = "Đạt", QC_FAIL = "Lỗi";
const s = (v: any) => (v == null ? "" : String(v).trim());
export async function qcRows() {
  const o = await fetchAll("db_supplier_orders");
  return { pend: o.filter((r) => toFloat(r.qty_received) > 0 && ![QC_OK, QC_FAIL].includes(s(r.qc_status))), fail: o.filter((r) => s(r.qc_status) === QC_FAIL) };
}
export async function saveQc(u: User, picks: { id: number; qc: string; bad: number; note: string }[]) {
  picks = picks.filter((p) => [QC_OK, QC_FAIL].includes(p.qc));
  if (!picks.length) throw new Error("Chọn Đạt / Lỗi cho ít nhất 1 dòng.");
  const bad = picks.filter((p) => p.qc === QC_FAIL && (p.bad <= 0 || !p.note.trim()));
  if (bad.length) throw new Error(`Dòng Lỗi cần SL lỗi + ghi chú (${bad.length} dòng).`);
  const nf = picks.filter((p) => p.qc === QC_FAIL).length;
  if (MOCK) return `Đã ghi QC ${picks.length} dòng (${nf} lỗi).`;
  const at = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 16).replace("T", " ").replace(/^(\d+)-(\d+)-(\d+)/, "$3/$2/$1");
  for (const p of picks) {
    const { error } = await writeDb().from("db_supplier_orders").update({ qc_status: p.qc, qc_fail_qty: p.qc === QC_FAIL ? p.bad : 0, qc_note: p.note.trim(), qc_by: u.username, qc_at: at }).eq("id", p.id);
    if (error) throw new Error(error.message);
  }
  await writeDb().from("crm_audit").insert({ ts: new Date().toISOString(), username: u.username, role: u.role, action: "QC hàng về (web)", tbl: "db_supplier_orders", detail: `${picks.length} dòng, ${nf} lỗi` });
  return `Đã ghi QC ${picks.length} dòng (${nf} lỗi).`;
}
