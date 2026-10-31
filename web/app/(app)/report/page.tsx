import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { report, periodRange, PERIODS } from "@/lib/report";
import NoAccess from "@/components/NoAccess";

export const dynamic = "force-dynamic";
const m = (v: number) => Math.round(v).toLocaleString("vi-VN"), dm = (d: Date) => d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });

export default async function Report({ searchParams: f }: { searchParams: { k?: string; d?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Báo cáo quản trị")) return <NoAccess page="Báo cáo quản trị" />;
  const k = PERIODS.includes(f.k ?? "") ? f.k! : "Tháng", ref = f.d ? new Date(f.d) : new Date(), [a, b] = periodRange(k, ref), r = await report(a, b);
  const card = (t: string, v: string, sub: string, tone = "") => <div key={t} className="glass p-3"><div className="text-xs text-sub">{t}</div><div className={`text-xl font-semibold ${tone}`}>{v}</div><div className="text-xs text-sub">{sub}</div></div>;
  return (
    <div className="space-y-[1vw]">
      <form className="flex flex-wrap items-center gap-2">{PERIODS.map((p) => <Link key={p} href={`/report?k=${p}${f.d ? `&d=${f.d}` : ""}`} className={`rounded-lg px-3 py-1.5 text-sm ${p === k ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{p}</Link>)}
        <input type="hidden" name="k" value={k} /><input type="date" name="d" defaultValue={f.d} className="rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm" /><button className="text-sm text-electric">Xem</button>
        <span className="text-sm text-sub">Từ {a.toLocaleDateString("vi-VN")} đến {b.toLocaleDateString("vi-VN")}</span></form>
      <div className="grid grid-cols-2 gap-2 md:grid-cols-5">
        {card("📨 Báo giá", `${r.nQuote} BG`, `${r.nQuoteCust} khách · ${m(r.quoteValue)}`)}{card("🧾 PO khách", `${r.nPo} PO`, `${r.nPoCust} khách`)}
        {card("💰 Doanh số PO", m(r.revenue), "VND")}{card("📈 Lãi dự kiến", m(r.profitExp), "theo bảng chi phí PO")}{card("✅ Lãi thực", m(r.profitReal), `chênh ${m(r.profitReal - r.profitExp)}`)}
        {card("🏦 Đã trả NCC", m(r.paidSup), "VND thực trả")}{card("🛃 Thuế NK", m(r.importTax), "theo tờ khai")}{card("🧮 VAT nhập", m(r.vatIn), "khấu trừ")}
        {card("🚚 Cước + phí", m(r.freight), "theo tờ khai")}{card("💵 Đã thu", m(r.received), "khách đã trả trong kỳ")}
        {card("🔴 Khách nợ quá hạn", m(r.overdue), "đến hôm nay", r.overdue ? "text-rose-400" : "")}{card("🟠 Sắp thu ≤ 30 ngày", m(r.due30), "theo hạn hóa đơn")}
      </div>
      <div className="grid gap-[1vw] lg:grid-cols-2">
        <div className="glass overflow-x-auto"><div className="p-3 font-semibold">📊 Lãi theo PO</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">PO</th><th>Khách</th><th className="text-right">Doanh số</th><th className="text-right">Lãi DK</th><th className="text-right">Lãi thực</th><th className="px-3">Nguồn</th></tr></thead>
          <tbody>{r.rows.map((x) => <tr key={x.cus + x.po} className="border-t border-white/5"><td className="px-3 py-1">{x.po}</td><td>{x.cus}</td><td className="text-right">{m(x.rev)}</td><td className="text-right">{m(x.exp)}</td>
            <td className={`text-right ${x.real < x.exp ? "text-rose-400" : ""}`}>{m(x.real)}</td><td className="px-3 text-xs text-sub">{x.src}</td></tr>)}</tbody></table>{!r.rows.length && <p className="p-3 text-sm text-sub">Không có PO khách trong kỳ.</p>}</div>
        <div className="glass overflow-x-auto"><div className="p-3 font-semibold">💸 Dòng tiền 8 tuần</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">Tuần</th><th className="text-right">Tiền vào</th><th className="text-right">Trả NCC</th><th className="px-3 text-right">Ròng</th></tr></thead>
          <tbody>{r.weeks.map((w, i) => <tr key={i} className="border-t border-white/5"><td className="px-3 py-1">{dm(w.wa)}–{dm(w.wb)}</td><td className="text-right">{m(w.vi)}</td><td className="text-right">{m(w.vo)}</td>
            <td className={`px-3 text-right ${w.vi - w.vo < 0 ? "text-rose-400" : ""}`}>{m(w.vi - w.vo)}</td></tr>)}</tbody></table>
          <p className="p-3 text-xs text-sub">Tiền vào = hóa đơn chưa thu theo hạn (quá hạn dồn vào tuần này). Tiền ra = đợt trả NCC chưa trả theo hạn.</p></div>
      </div>
    </div>
  );
}
