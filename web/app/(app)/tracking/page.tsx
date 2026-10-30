import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, myCustomers, normRole } from "@/lib/roles";
import { tracking } from "@/lib/lists";
import NoAccess from "@/components/NoAccess";
import { FilterBar, Select, inputCls } from "@/components/Filter";

export const dynamic = "force-dynamic";
type SP = { q?: string; t?: string; st?: string; open?: string; all?: string };
const tone = (n: number | null) => (n == null ? "text-sub" : n < 0 ? "text-bad" : n <= 7 ? "text-warn" : "text-ok");

export default async function Tracking({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Tracking" />;
  const sales = normRole(u.role) === "Sales", mine = sales && !f.all ? await myCustomers(u.username) : [];
  const open = f.open !== "0";
  const { rows, statuses } = await tracking({ ...f, open }, mine);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Tracking</h1>
      <FilterBar>
        <input name="q" defaultValue={f.q} placeholder="Số PO, đối tác…" className={`${inputCls} min-w-[220px] flex-1`} />
        <Select name="t" value={f.t} opts={["KH", "NCC"]} all="KH + NCC" />
        <Select name="st" value={f.st} opts={statuses} all="Mọi trạng thái" />
        <select name="open" defaultValue={open ? "1" : "0"} className={inputCls}><option value="1">Đang theo dõi</option><option value="0">Gồm cả đã xong</option></select>
        {sales && <label className="flex items-center gap-2 px-2 text-sm text-sub"><input type="checkbox" name="all" value="1" defaultChecked={!!f.all} />Mọi khách</label>}
      </FilterBar>
      <div className="glass overflow-x-auto p-4">
        <div className="mb-2 text-sm text-sub">{rows.length} dòng{rows.length > 500 ? " · hiện 500 dòng gấp nhất" : ""} · sắp theo hạn gần nhất</div>
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Số PO</th><th className="pr-3">Loại</th><th className="pr-3">Đối tác</th><th className="pr-3">Trạng thái</th><th className="pr-3">ETA</th><th className="pr-3">Hạn</th><th>Cập nhật</th></tr></thead>
          <tbody>{rows.slice(0, 500).map((r, i) => (
            <tr key={i} className="border-t border-white/5">
              <td className="py-1.5 pr-3 font-mono"><Link href={`/po?q=${encodeURIComponent(r.po)}`} className="hover:text-cyan">{r.po}</Link></td>
              <td className="pr-3"><span className={`pill ${r.ot === "NCC" ? "bg-royal/60" : "bg-electric/60"}`}>{r.ot}</span></td>
              <td className="pr-3">{r.who}</td><td className="pr-3">{r.st}</td><td className="pr-3">{r.eta}</td>
              <td className={`pr-3 ${tone(r.n)}`}>{r.due || (r.done ? "Xong" : "")}</td><td className="text-sub">{r.upd}</td>
            </tr>))}</tbody>
        </table>
      </div>
      <p className="text-xs text-sub">Cập nhật trạng thái vẫn làm ở app hiện tại.</p>
    </div>
  );
}
