import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { delivery } from "@/lib/delivery";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { deliverAction } from "./actions";

export const dynamic = "force-dynamic";

export default async function Delivery({ searchParams: f }: { searchParams: { q?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Giao hàng" />;
  const rows = await delivery(f.q), today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
  const late = rows.filter((r) => (r.days ?? 0) < 0).length, soon = rows.filter((r) => r.days != null && r.days >= 0 && r.days <= 7).length;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2 text-sm"><span className="rounded-full bg-rose-500/20 px-3 py-1">Trễ hạn: {late}</span><span className="rounded-full bg-amber-500/20 px-3 py-1">≤ 7 ngày: {soon}</span><span className="rounded-full bg-white/10 px-3 py-1">Chờ giao: {rows.length} PO</span></div>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <FilterBar><input name="q" defaultValue={f.q} placeholder="Tìm PO, khách, mã hàng…" className={inputCls} /></FilterBar>
      {rows.map((r) => <div key={r.cus + r.po} className="glass p-3 text-sm">
        <div className="flex flex-wrap items-baseline gap-2"><Link href={`/po?po=${encodeURIComponent(r.po)}`} className="font-semibold text-electric">{r.po}</Link><span className="text-sub">{r.cus} · {r.lines.length} dòng</span>
          <span className={`ml-auto ${r.days == null ? "text-sub" : r.days < 0 ? "text-rose-400" : r.days <= 7 ? "text-amber-300" : "text-emerald-400"}`}>{r.days == null ? "Thiếu hạn giao" : r.days < 0 ? `Trễ ${-r.days} ngày` : r.days === 0 ? "Hạn hôm nay" : `Còn ${r.days} ngày`}</span></div>
        <div className="text-xs text-sub">{r.lines.slice(0, 6).map((l: any) => `${l.item_code || l.item_name} ×${l.qty}`).join(" · ")}{r.lines.length > 6 ? " …" : ""}</div>
        {r.qc.length > 0 && <div className="mt-1 text-xs text-amber-300"><a href="/qc" className="underline">🔍 QC</a> {r.qc.slice(0, 4).join("; ")}{r.qc.length > 4 ? " …" : ""}</div>}
        <details className="mt-2"><summary className="cursor-pointer text-electric">🚚 Chốt giao</summary>
          <form action={deliverAction} className="mt-2 space-y-2"><input type="hidden" name="cus" value={r.cus} /><input type="hidden" name="po" value={r.po} />
            <div className="flex flex-wrap gap-3 text-xs">{r.lines.map((l: any) => <label key={l.id} className="flex items-center gap-1"><input type="checkbox" name="id" value={l.id} defaultChecked />{l.item_code || l.item_name} ×{l.qty}</label>)}</div>
            <div className="flex flex-wrap items-center gap-2"><input name="day" type="date" required defaultValue={today} max={today} className={inputCls} />
              <input name="files" type="file" required multiple className="text-xs" title="Ảnh / biên bản / phiếu xuất kho" />
              {r.qc.length > 0 && <label className="text-xs text-amber-300"><input type="checkbox" name="qc" value="1" /> Vẫn giao (đã kiểm QC)</label>}
              <button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">✅ Xác nhận đã giao</button></div>
          </form></details>
      </div>)}
      {!rows.length && <p className="text-sm text-sub">Không còn PO nào chờ giao.</p>}
    </div>
  );
}
