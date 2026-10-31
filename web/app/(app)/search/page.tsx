import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, myCustomers, normRole } from "@/lib/roles";
import { poList } from "@/lib/today";
import { tracking, quotes, kho } from "@/lib/lists";

export const dynamic = "force-dynamic";

function Box({ title, n, href, children }: { title: string; n: number; href: string; children: React.ReactNode }) {
  return (
    <div className="glass p-4">
      <div className="mb-2 flex items-center gap-2 font-semibold">{title}<span className="pill bg-electric/60">{n}</span>{n > 8 && <Link href={href} className="ml-auto text-sm text-cyan">Xem tất cả →</Link>}</div>
      {n ? <div className="divide-y divide-white/5 text-sm">{children}</div> : <div className="text-sm text-sub">Không có kết quả.</div>}
    </div>
  );
}

export default async function Search({ searchParams }: { searchParams: { q?: string } }) {
  const u = getUser()!, q = (searchParams.q ?? "").trim(), e = encodeURIComponent(q);
  if (!q) return <div className="glass mt-6 p-6 text-sub">Gõ từ khóa ở ô tìm kiếm trên cùng.</div>;
  const mine = normRole(u.role) === "Sales" ? await myCustomers(u.username) : [];
  const ql = q.toLowerCase(), ok = (p: string) => canPage(u.role, p);
  const [pos, trk, qs, kh] = await Promise.all([
    ok("Hồ sơ PO") ? poList(mine).then((l) => l.filter((x) => `${x.po} ${x.customer}`.toLowerCase().includes(ql))) : null,
    ok("Tracking") ? tracking({ q, open: false }, mine).then((r) => r.rows) : null,
    ok("Báo giá") ? quotes({ q, old: "1" }, u.role, mine).then((r) => r.rows) : null,
    ok("Kho hàng") ? kho({ q }, u.role).then((r) => r.rows) : null,
  ]);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(24px,2vw,44px)] font-extrabold tracking-tight">Tìm “{q}”</h1>
      <div className="grid gap-[1vw] xl:grid-cols-2">
        {pos && <Box title="PO khách" n={pos.length} href={`/po?q=${e}`}>{pos.slice(0, 8).map((x) => <Link key={x.po} href={`/po?q=${encodeURIComponent(x.po)}`} className="flex gap-3 py-1.5 hover:text-cyan"><span className="font-mono">{x.po}</span><span className="text-sub">{x.customer}</span></Link>)}</Box>}
        {trk && <Box title="Tracking" n={trk.length} href={`/tracking?q=${e}&open=0`}>{trk.slice(0, 8).map((r, i) => <div key={i} className="flex gap-3 py-1.5"><span className="font-mono">{r.po}</span><span>{r.who}</span><span className="ml-auto text-sub">{r.st} · {r.eta}</span></div>)}</Box>}
        {qs && <Box title="Báo giá" n={qs.length} href={`/quotes?q=${e}`}>{qs.slice(0, 8).map((r, i) => <div key={i} className="flex gap-3 py-1.5"><span className="font-mono">{r.no}</span><span>{r.customer}</span><span className="ml-auto text-sub">{r.d} · {r.result}</span></div>)}</Box>}
        {kh && <Box title="Kho hàng" n={kh.length} href={`/kho?q=${e}`}>{kh.slice(0, 8).map((r, i) => <div key={i} className="flex gap-3 py-1.5"><span className="font-mono">{r.code}</span><span className="truncate text-sub">{r.name} {r.specs}</span><span className="ml-auto whitespace-nowrap">{r.sup}</span></div>)}</Box>}
      </div>
    </div>
  );
}
