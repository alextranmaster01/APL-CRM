import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, customerMatch, myCustomers, normRole } from "@/lib/roles";
import { delivery } from "@/lib/delivery";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { deliverAction, undeliverAction } from "./actions";

export const dynamic = "force-dynamic";

export default async function Delivery({ searchParams: f }: { searchParams: { q?: string; v?: string; mine?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Giao hàng" />;
  const view = (["done", "all"].includes(f.v ?? "") ? f.v : "open") as "open" | "done" | "all", my = normRole(u.role) === "Sales" && f.mine !== "0" ? await myCustomers(u.username) : [];
  const rows = (await delivery(f.q, view)).filter((r) => !my.length || my.some((c) => customerMatch(c, r.cus))), danger = ["Giám đốc", "Admin"].includes(normRole(u.role)), today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
  const late = rows.filter((r) => (r.days ?? 0) < 0).length, soon = rows.filter((r) => r.days != null && r.days >= 0 && r.days <= 7).length;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2 text-sm"><span className="rounded-full bg-rose-500/20 px-3 py-1">Trễ hạn: {late}</span><span className="rounded-full bg-amber-500/20 px-3 py-1">≤ 7 ngày: {soon}</span><span className="rounded-full bg-white/10 px-3 py-1">Chờ giao: {rows.length} PO</span></div>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <FilterBar><input name="q" defaultValue={f.q} placeholder="Tìm PO, khách, mã hàng…" className={inputCls} /><select name="v" defaultValue={view} className={inputCls}><option value="open">Chưa giao</option><option value="done">Đã giao</option><option value="all">Tất cả</option></select>{normRole(u.role) === "Sales" && <select name="mine" defaultValue={f.mine ?? "1"} className={inputCls}><option value="1">👤 Khách của tôi</option><option value="0">Mọi khách</option></select>}</FilterBar>
      {rows.map((r) => <div key={r.cus + r.po} className="glass p-3 text-sm">
        <div className="flex flex-wrap items-baseline gap-2"><Link href={`/po?q=${encodeURIComponent(r.po)}`} className="font-semibold text-electric">{r.po}</Link><span className="text-sub">{r.cus} · {r.lines.length} dòng</span>
          <span className={`ml-auto ${r.days == null ? "text-sub" : r.days < 0 ? "text-rose-400" : r.days <= 7 ? "text-amber-300" : "text-emerald-400"}`}>{r.days == null ? "Thiếu hạn giao" : r.days < 0 ? `Trễ ${-r.days} ngày` : r.days === 0 ? "Hạn hôm nay" : `Còn ${r.days} ngày`}</span></div>
        <div className="text-xs text-sub">{r.lines.slice(0, 6).map((l: any) => `${l.item_code || l.item_name} ×${l.qty}`).join(" · ")}{r.lines.length > 6 ? " …" : ""}</div>
        {r.qc.length > 0 && <div className="mt-1 text-xs text-amber-300"><a href="/qc" className="underline">🔍 QC</a> {r.qc.slice(0, 4).join("; ")}{r.qc.length > 4 ? " …" : ""}</div>}
        {r.lines.length > 0 && <details className="mt-2"><summary className="cursor-pointer text-electric">🚚 Chốt giao</summary>
          <form action={deliverAction} className="mt-2 space-y-2"><input type="hidden" name="cus" value={r.cus} /><input type="hidden" name="po" value={r.po} />
            <div className="flex flex-wrap gap-3 text-xs">{r.lines.map((l: any) => <label key={l.id} className="flex items-center gap-1"><input type="checkbox" name="id" value={l.id} defaultChecked />{l.item_code || l.item_name} ×{l.qty}</label>)}</div>
            <div className="flex flex-wrap items-center gap-2"><input name="day" type="date" required defaultValue={today} max={today} className={inputCls} />
              <input name="files" type="file" required multiple className="text-xs" title="Ảnh / biên bản / phiếu xuất kho" />
              {r.qc.length > 0 && <label className="text-xs text-amber-300"><input type="checkbox" name="qc" value="1" /> Vẫn giao (đã kiểm QC)</label>}
              <button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">✅ Xác nhận đã giao</button></div>
          </form></details>}
        {r.done.length > 0 && <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-emerald-300">✅ Đã giao {r.done.length} dòng ({r.done.map((l: any) => `${l.item_code || l.item_name} – ${String(l.delivered_date ?? "").slice(0, 10)}`).slice(0, 4).join("; ")}{r.done.length > 4 ? " …" : ""})
          {danger && <form action={undeliverAction}><input type="hidden" name="cus" value={r.cus} /><input type="hidden" name="po" value={r.po} /><button title="Đánh dấu nhầm -> trở lại đang chờ giao" className="rounded-lg border border-white/15 px-2 py-0.5 text-xs text-sub">↩️ Bỏ đã giao</button></form>}</div>}
      </div>)}
      {!rows.length && <p className="text-sm text-sub">Không có PO nào khớp bộ lọc.</p>}
    </div>
  );
}
