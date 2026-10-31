import Link from "next/link";
import { today, Group } from "@/lib/today";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import NoAccess from "@/components/NoAccess";

export const dynamic = "force-dynamic";
const TONE = { bad: "border-bad/60 text-bad", warn: "border-warn/60 text-warn", info: "border-cyan/50 text-cyan" };

function List({ g, canEdit }: { g: Group; canEdit: boolean }) {
  return (
    <details id={g.key} open={g.level === "bad"} className="glass p-4">
      <summary className="flex cursor-pointer items-center gap-3 font-semibold">
        <span className={`pill border ${TONE[g.level]}`}>{g.items.length}</span>{g.title}
      </summary>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Số PO / BG</th><th className="pr-3">Đối tác</th><th className="pr-3">Trạng thái</th><th className="pr-3">Ngày</th><th className="pr-3">Hạn</th>{canEdit && <th></th>}</tr></thead>
          <tbody>{g.items.map((it, i) => (
            <tr key={i} className="border-t border-white/5">
              <td className="py-1.5 pr-3 font-mono"><Link href={`/po?q=${encodeURIComponent(it.po)}`} className="hover:text-cyan">{it.po}</Link></td>
              <td className="pr-3">{it.who}</td><td className="pr-3 text-sub">{it.status}</td><td className="pr-3">{it.date}</td>
              <td className={`pr-3 ${TONE[it.level].split(" ")[1]}`}>{it.note}</td>{canEdit && <td>{it.edit && <Link href={it.edit} className="whitespace-nowrap text-cyan hover:underline">✏️ Cập nhật</Link>}</td>}
            </tr>))}</tbody>
        </table>
      </div>
    </details>
  );
}

export default async function Today() {
  const u = getUser()!;
  if (!canPage(u.role, "Việc hôm nay")) return <NoAccess page="Việc hôm nay" />;
  const { tiles, groups, mine } = await today(u);
  const hit = groups.filter((g) => g.items.length);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Việc cần làm hôm nay</h1>
      {mine.length > 0 && <p className="text-sm text-sub">Báo giá lọc theo khách của bạn: {mine.join(", ")}</p>}
      <section className="grid grid-cols-2 gap-[1vw] md:grid-cols-3 xl:grid-cols-[repeat(auto-fit,minmax(0,1fr))]">
        {tiles.map((t) => (
          <a key={t.t} href={`#${t.g}`} className="glass lift flex min-h-[10vw] flex-col p-[1.1vw] max-lg:min-h-[150px]">
            <div className="text-[clamp(13px,.95vw,20px)] font-semibold">{t.t}</div>
            <div className={`font-display text-[clamp(26px,2.4vw,52px)] font-extrabold ${t.v ? "text-ink" : "text-ok"}`}>{t.v}</div>
            <div className="text-xs text-sub">{t.sub}</div>
            <div className="relative mt-auto flex justify-end"><span className="pedestal" /><img src={`/3d/${t.ico}.png`} alt="" className="ico3d relative h-[clamp(52px,4.6vw,110px)] w-auto" /></div>
          </a>))}
      </section>
      {hit.length ? <div className="space-y-3">{hit.map((g) => <List key={g.key} g={g} canEdit={canPage(u.role, "Tracking")} />)}</div>
        : <div className="glass p-6 text-ok">✅ Không có đơn hàng / công nợ nào cần cảnh báo.</div>}
      <p className="text-xs text-sub">Bấm ✏️ Cập nhật để ghi tiến độ; bấm số PO để xem hồ sơ PO.</p>
    </div>
  );
}
