import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fmtDate } from "@/lib/today";
import { nccKids, nccState, poState } from "@/lib/poState";
import { fetchAll } from "@/lib/db";
import { actionsFor, events, loadTarget, Kind, TABLE } from "@/lib/progress";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { saveProgress } from "./actions";

export const dynamic = "force-dynamic";

export default async function Progress({ searchParams: f }: { searchParams: { kind?: string; id?: string; err?: string; ok?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Cập nhật tiến độ" />;
  const kind = f.kind as Kind, id = Number(f.id);
  const row = kind in TABLE && id ? await loadTarget(kind, id) : null;
  if (!row) return <div className="glass mt-6 p-6 text-sub">Không tìm thấy dòng cần cập nhật (có thể đã bị xóa). <Link href="/today" className="text-cyan">← Việc hôm nay</Link></div>;
  const acts = actionsFor(kind, row), ev = await events(kind, id), today = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
  const st = kind === "payment" ? String(row.payment_status ?? "")
    : String(row.order_type ?? "") === "NCC" ? nccState(String(row.status ?? ""))
    : poState(row, nccKids(...(await Promise.all([fetchAll("crm_tracking"), fetchAll("db_supplier_orders").catch(() => [])])) as [any[], any[]]));
  return (
    <div className="max-w-3xl space-y-[1vw]">
      <Link href="/today" className="text-sm text-sub hover:text-ink">← Việc hôm nay</Link>
      <h1 className="font-display text-[clamp(24px,2vw,44px)] font-extrabold tracking-tight">Cập nhật tiến độ · <span className="font-mono">{row.po_no}</span></h1>
      <div className="glass grid grid-cols-2 gap-2 p-4 text-sm md:grid-cols-4">
        <div><div className="text-sub">Đối tác</div>{row.partner}</div><div><div className="text-sub">Loại</div>{kind === "payment" ? "Công nợ" : row.order_type}</div>
        <div><div className="text-sub">Trạng thái</div>{st}</div><div><div className="text-sub">Hạn</div>{fmtDate(kind === "payment" ? row.eta_payment : row.eta)}</div>
      </div>
      {f.ok && <div className="glass border-ok/60 p-4 text-ok">✅ Đã ghi tiến độ và ngày thực tế; cảnh báo đã cập nhật.</div>}
      {f.err && <div className="glass border-bad/60 p-4 text-bad">Chưa lưu tiến độ: {f.err}</div>}
      <div className="glass p-4 text-sm text-sub">
        Chốt giao hàng, nhận hàng, xác nhận NCC hoặc thanh toán tại màn hình nghiệp vụ chính để kiểm tra QC, số lượng và chứng từ.
        <div className="mt-2"><Link href={kind === "payment" ? "/invoices" : row.order_type === "NCC" ? "/tracking" : "/delivery"} className="text-cyan font-semibold">➡️ Mở màn hình xử lý chính</Link></div>
      </div>
      <form action={saveProgress} className="glass space-y-3 p-4">
        <input type="hidden" name="kind" value={kind} /><input type="hidden" name="id" value={id} />
        <label className="block text-sm text-sub">Tiến độ mới<select name="action" className={`${inputCls} mt-1 block w-full text-ink`}>{Object.entries(acts).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label className="block text-sm text-sub">Ngày thực tế / hạn mới<input type="date" name="day" defaultValue={today} required className={`${inputCls} mt-1 block text-ink [color-scheme:dark]`} /></label>
        <label className="block text-sm text-sub">Ghi chú / lý do hẹn lại<textarea name="note" rows={2} className={`${inputCls} mt-1 block w-full text-ink`} /></label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="confirm" value="1" />Xác nhận tiến độ và ngày đã nhập chính xác</label>
        <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">💾 Lưu tiến độ mới</button>
        <p className="text-xs text-sub">Chỉ cập nhật hạn. Giao hàng, QC, xuất hóa đơn và thanh toán thực hiện qua màn hình nghiệp vụ chính.</p>
      </form>
      {ev.length > 0 && <div className="glass overflow-x-auto p-4"><div className="mb-2 font-semibold">Lịch sử tiến độ</div><table className="w-full text-sm"><tbody>
        {ev.map((e, i) => <tr key={i} className="border-t border-white/5"><td className="py-1.5 pr-3">{fmtDate(e.effective_date)}</td><td className="pr-3">{e.action}</td><td className="pr-3">{e.new_status}</td><td className="pr-3 text-sub">{e.note}</td><td className="text-sub">{e.actor}</td></tr>)}</tbody></table></div>}
    </div>
  );
}
