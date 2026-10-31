import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { qcRows, QC_OK, QC_FAIL } from "@/lib/qc";
import NoAccess from "@/components/NoAccess";
import { qcAction } from "./actions";

export const dynamic = "force-dynamic";
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Qc({ searchParams: f }: { searchParams: { ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="QC" />;
  const { pend, fail } = await qcRows();
  return (
    <div className="space-y-[1vw]">
      <p className="text-sm text-sub">🔍 Hàng đã nhận về kho → chọn <b>Đạt</b> / <b>Lỗi</b>. Chỉ hàng Đạt mới giao khách không cần xác nhận thêm.</p>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {pend.length ? <form action={qcAction} className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">PO khách</th><th>PO NCC</th><th>Hàng</th><th>Đã nhận</th><th>QC</th><th>SL lỗi</th><th>Ghi chú</th></tr></thead>
        <tbody>{pend.map((o) => <tr key={o.id} className="border-t border-white/5"><td className="px-3 py-1.5">{o.customer_po}<input type="hidden" name="id" value={o.id} /></td><td>{o.po_number}</td><td>{[o.item_code, o.item_name].filter(Boolean).join(" · ")}</td><td>{o.qty_received}</td>
          <td><select name={`qc_${o.id}`} className={sm}><option value=""></option><option>{QC_OK}</option><option>{QC_FAIL}</option></select></td>
          <td><input name={`bad_${o.id}`} type="number" min="0" step="any" className={`${sm} w-20`} /></td><td><input name={`note_${o.id}`} className={sm} /></td></tr>)}</tbody></table>
        <div className="p-3"><button className="rounded-lg bg-electric/70 px-4 py-1.5 text-ink">💾 Lưu kết quả QC</button></div></form>
      : <p className="text-sm text-sub">Không có hàng đã nhận chờ QC.</p>}
      {fail.length > 0 && <div className="glass overflow-x-auto"><div className="p-3 font-semibold">Hàng QC lỗi – xử lý với NCC (đổi / trả / giảm giá)</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">PO NCC</th><th>NCC</th><th>Hàng</th><th>SL lỗi</th><th>Ghi chú</th><th>Ngày QC</th></tr></thead>
        <tbody>{fail.map((o) => <tr key={o.id} className="border-t border-white/5"><td className="px-3 py-1">{o.po_number}</td><td>{o.supplier}</td><td>{o.item_code || o.item_name}</td><td>{o.qc_fail_qty}</td><td>{o.qc_note}</td><td>{o.qc_at}</td></tr>)}</tbody></table></div>}
    </div>
  );
}
