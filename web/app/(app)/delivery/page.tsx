import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { delivery } from "@/lib/delivery";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";

export const dynamic = "force-dynamic";

export default async function Delivery({ searchParams: f }: { searchParams: { q?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Giao hàng" />;
  const rows = await delivery(f.q), legacy = process.env.STREAMLIT_URL || "#";
  const late = rows.filter((r) => (r.days ?? 0) < 0).length, soon = rows.filter((r) => r.days != null && r.days >= 0 && r.days <= 7).length;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2 text-sm"><span className="rounded-full bg-rose-500/20 px-3 py-1">Trễ hạn: {late}</span><span className="rounded-full bg-amber-500/20 px-3 py-1">≤ 7 ngày: {soon}</span><span className="rounded-full bg-white/10 px-3 py-1">Chờ giao: {rows.length} PO</span>
        <a href={legacy} target="_blank" rel="noreferrer" className="ml-auto text-electric">🚚 Chốt giao (kèm ảnh/biên bản) ở app cũ ↗</a></div>
      <FilterBar><input name="q" defaultValue={f.q} placeholder="Tìm PO, khách, mã hàng…" className={inputCls} /></FilterBar>
      {rows.map((r) => <div key={r.cus + r.po} className="glass p-3 text-sm">
        <div className="flex flex-wrap items-baseline gap-2"><Link href={`/po?po=${encodeURIComponent(r.po)}`} className="font-semibold text-electric">{r.po}</Link><span className="text-sub">{r.cus} · {r.lines.length} dòng</span>
          <span className={`ml-auto ${r.days == null ? "text-sub" : r.days < 0 ? "text-rose-400" : r.days <= 7 ? "text-amber-300" : "text-emerald-400"}`}>{r.days == null ? "Thiếu hạn giao" : r.days < 0 ? `Trễ ${-r.days} ngày` : r.days === 0 ? "Hạn hôm nay" : `Còn ${r.days} ngày`}</span></div>
        <div className="text-xs text-sub">{r.lines.slice(0, 6).map((l: any) => `${l.item_code || l.item_name} ×${l.qty}`).join(" · ")}{r.lines.length > 6 ? " …" : ""}</div>
        {r.qc.length > 0 && <div className="mt-1 text-xs text-amber-300">🔍 {r.qc.slice(0, 4).join("; ")}{r.qc.length > 4 ? " …" : ""}</div>}
      </div>)}
      {!rows.length && <p className="text-sm text-sub">Không còn PO nào chờ giao.</p>}
    </div>
  );
}
