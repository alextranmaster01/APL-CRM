import "server-only";
import { fetchAll, MOCK, Row, writeDb } from "./db";
import { canPage } from "./roles";
import type { User } from "./auth";

// Ghi tiến độ = đúng RPC crm_update_progress của Streamlit (update_progress): RPC tự ghi crm_progress_events (audit) + kiểm p_expected chống ghi đè.
const sb = writeDb;
export const TABLE = { tracking: "crm_tracking", payment: "crm_payments" } as const;
export type Kind = keyof typeof TABLE;

export function actionsFor(_kind: Kind, _row: Row): Record<string, string> {
  // Keep web + Streamlit aligned: no bypass of delivery proof, QC, quantities or invoicing.
  // Finalize these transactions only through the owning workflow screens.
  return { reschedule: "Hẹn lại / cập nhật hạn mới" };
}

export async function loadTarget(kind: Kind, id: number) {
  return (await fetchAll(TABLE[kind])).find((r) => Number(r.id) === id) ?? null;
}

export async function events(kind: Kind, id: number): Promise<Row[]> {
  if (MOCK) return [];
  const { data } = await sb().from("crm_progress_events").select("action,effective_date,new_status,note,actor,created_at")
    .eq("target_kind", kind).eq("target_id", id).order("created_at", { ascending: false }).limit(20);
  return data ?? [];
}

export async function updateProgress(u: User, kind: Kind, id: number, action: string, day: string, note: string, files: { name: string; data: Buffer; type: string }[] = []) {
  if (!canPage(u.role, "Tracking")) throw new Error("Không có quyền cập nhật tiến độ.");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) throw new Error("Chọn ngày thực tế.");
  const row = await loadTarget(kind, id);
  if (!row) throw new Error("Dòng đã bị xóa hoặc thay đổi.");
  if (action !== "reschedule") throw new Error("Hành động này phải thực hiện tại giao hàng, nhận hàng hoặc hóa đơn chính để đảm bảo kiểm tra liên động.");
  if (kind === "tracking" && row.order_type === "NCC" && action === "received") {   // shipment_order_managed
    const ids = new Set((await fetchAll("db_supplier_orders")).filter((r) => String(r.po_number ?? "").toUpperCase() === String(row.po_no ?? "").toUpperCase()).map((r) => r.id));
    if ((await fetchAll("crm_shipment_lines").catch(() => [])).some((r) => ids.has(r.supplier_order_id)))
      throw new Error("PO đã chia kiện: nhận từng item tại Kiện hàng / Invoice(HQ) ở app hiện tại.");
  }
  if (MOCK) return;
  let proof = "";
  if (files.length) { const { upload, safeName, driveReady } = await import("./drive"); if (!driveReady()) throw new Error("Chưa nối Google Drive – bỏ file hoặc thêm GOOGLE_* trên Vercel.");
    for (const f of files) proof = `https://drive.google.com/drive/folders/${(await upload(f.data, ["CRM_PROOF", safeName(String(row.po_no ?? id).toUpperCase())], f.name, f.type || "application/octet-stream")).folderId}`; }
  const { error } = await sb().rpc("crm_update_progress", { p_kind: kind, p_id: id, p_action: action, p_date: day, p_note: note.trim(),
    p_actor: u.username, p_proof: proof, p_expected: String((kind === "payment" ? row.payment_status : row.status) ?? "") });
  if (error) throw new Error(error.message);
}
