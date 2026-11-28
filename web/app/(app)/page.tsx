import DashExtra from "@/components/DashExtra";
import Territory from "@/components/Territory";
import Link from "next/link";
import { getUser } from "@/lib/auth";
import { dashboard, Period } from "@/lib/dashboard";
import { TrendChart, StatusDonut } from "@/components/Charts";
import { fmtShort } from "@/lib/fmt";
import { can, canPage } from "@/lib/roles";
import NoAccess from "@/components/NoAccess";
import { NAV } from "@/lib/nav";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";
const PERIODS: [Period, string][] = [["month", "Tháng này"], ["year", "Năm nay"], ["all", "Tất cả"]];
const PILL: Record<string, string> = { "Đã giao": "bg-ok/90", "Đang vận chuyển": "bg-electric", "Hàng đã về kho": "bg-cyan/80 text-midnight", "Đã đặt NCC – chờ hàng về": "bg-electric", "Chờ đặt hàng NCC": "bg-warn/90 text-midnight" };
const greet = (h: number) => (h < 11 ? "Chào buổi sáng" : h < 13 ? "Chào buổi trưa" : h < 18 ? "Chào buổi chiều" : "Chào buổi tối");

function Kpi({ label, value, unit, note, tone = "text-ok", ico }: { label: string; value: string; unit?: string; note: string; tone?: string; ico: string }) {
  return (
    <div className="glass erp-kpi lift flex min-h-[198px] min-w-0 flex-col p-4 xl:min-h-[218px] xl:p-[1.05vw]">
      <div className="text-[clamp(13px,.95vw,20px)] font-semibold text-ink/90">{label}</div>
      <div className="mt-1 break-words font-display text-[clamp(22px,1.65vw,34px)] font-extrabold leading-tight tracking-tight tabular-nums">{value}{unit && <span className="ml-1 text-[.55em] font-bold text-sub">{unit}</span>}</div>
      <div className={`text-[clamp(12px,.85vw,18px)] font-semibold ${tone}`}>{note}</div>
      <div className="relative mt-auto flex justify-end"><span className="pedestal" /><img src={`/3d/${ico}.png`} alt="" className="ico3d relative h-[clamp(64px,6.2vw,140px)] w-auto" /></div>
    </div>
  );
}

export default async function Dashboard({ searchParams }: { searchParams: { p?: Period; kho?: string; wr?: string; tg?: string; ok?: string; err?: string; tb?: string; off?: string; rg?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Dashboard")) {   // vai trò không có Dashboard (Admin) -> trang React đầu tiên được phép
    const first = NAV.flatMap((x) => x.items).find(([n, , h]) => h && canPage(u.role, n));
    if (first) redirect(first[2]!);
    return <NoAccess page="Dashboard" />;
  }
  const p: Period = PERIODS.some(([k]) => k === searchParams.p) ? searchParams.p! : "month";
  const kho = searchParams.kho !== "0", d = await dashboard(p, kho), q = kho ? "" : "&kho=0";
  const nw = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh" })), inP = (x: Date | null) => p === "all" || (!!x && x.getFullYear() === nw.getFullYear() && (p === "year" || x.getMonth() === nw.getMonth()));
  const now = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh" }));
  const seePrice = can("see_price", u.role), seeCost = can("see_cost", u.role), both = seePrice && seeCost;
  const total = d.status.reduce((a, s) => a + s.value, 0);
  const maxC = Math.max(1, ...d.topCustomers.map((c) => c.value));
  return (
    <div className="space-y-4 lg:space-y-5">
      <section className="flex flex-wrap items-end gap-4 pt-2">
        <div>
          <h1 className="font-display text-[clamp(28px,2.5vw,56px)] font-extrabold tracking-tight [text-shadow:0_2px_18px_rgba(47,155,255,.35)]">{greet(now.getHours())}, {u.full_name} ☀️</h1>
          <p className="text-[clamp(14px,1.05vw,22px)] text-sub">Mỗi ngày một bước tiến – cơ hội mới luôn ở phía trước.</p>
        </div>
        <div className="ml-auto flex items-center gap-3">
          <div className="glass flex items-center gap-3 px-4 py-2"><img src="/3d/calendar.png" alt="" className="h-8 w-8" /><div className="leading-tight"><div className="font-semibold">{now.toLocaleDateString("vi-VN", { day: "2-digit", month: "short", year: "numeric" })}</div><div className="text-xs text-sub">{now.toLocaleDateString("vi-VN", { weekday: "long" })}, {now.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}</div></div></div>
          <div className="glass flex gap-1 !rounded-full p-1">
            {PERIODS.map(([k, l]) => <Link key={k} href={`/?p=${k}${q}`} className={`rounded-full px-4 py-1.5 text-sm transition ${k === p ? "bg-gradient-to-b from-electric to-royal font-semibold shadow-[0_4px_14px_-4px_rgba(20,121,255,.9)]" : "text-sub hover:text-ink"}`}>{l}</Link>)}
          </div>
          <Link href={`/?p=${p}${kho ? "&kho=0" : ""}`} title={kho ? `Đang cộng ${d.khoRows} dòng doanh số từ Kho (PO không lưu trong app)` : "Chỉ PO lưu trong app"} className={`glass !rounded-full px-4 py-2 text-sm ${kho ? "text-cyan" : "text-sub"}`}>{kho ? "☑" : "☐"} Tính cả Kho</Link>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
        <Kpi label="Doanh thu (PO khách)" value={seePrice ? fmtShort(d.revenue) : "🔒"} unit={seePrice ? "VND" : ""} note={`${d.orders} PO`} ico="chart_up" />
        <Kpi label="Chi phí mua (PO NCC)" value={seeCost ? fmtShort(d.cost) : "🔒"} unit={seeCost ? "VND" : ""} note="Theo PO nhà cung cấp" tone="text-sub" ico="package" />
        <Kpi label="Lợi nhuận" value={both ? fmtShort(d.profit) : "🔒"} unit={both ? "VND" : ""} note="Theo bảng chi phí PO" ico="moneybag" />
        <Kpi label="Biên lợi nhuận" value={both ? d.margin.toFixed(1) : "🔒"} unit={both ? "%" : ""} note="Lợi nhuận / doanh thu" tone={d.margin >= 0 ? "text-ok" : "text-bad"} ico="target" />
        <Kpi label="Phải thu (chưa TT)" value={fmtShort(d.receivable)} unit="VND" note={`${d.unpaidCount} khoản`} tone="text-warn" ico="calendar" />
        <Kpi label="Đơn đang theo dõi" value={String(total)} note="PO khách có tracking" tone="text-cyan" ico="truck" />
      </section>

      <section className="grid gap-3 xl:grid-cols-[42fr_29fr_29fr]">
        <div className="glass flex h-[clamp(280px,22vw,420px)] min-w-0 flex-col p-4 sm:p-5"><h2 className="erp-panel-title mb-2">Xu hướng doanh số <span className="text-sub">(VND, 12 tháng)</span></h2><div className="flex-1"><TrendChart data={d.trend} /></div></div>
        <div className="glass flex h-[clamp(280px,22vw,420px)] min-w-0 flex-col p-4 sm:p-5"><h2 className="erp-panel-title mb-2">Trạng thái đơn</h2><div className="flex-1"><StatusDonut data={d.status} total={total} /></div></div>
        <div className="glass flex h-[clamp(280px,22vw,420px)] min-w-0 flex-col p-4 sm:p-5">
          <h2 className="erp-panel-title mb-2">Top khách hàng <span className="text-sub">({PERIODS.find(([k]) => k === p)![1]})</span></h2>
          <div className="flex min-h-0 flex-1 items-stretch justify-around gap-2 pb-1">
            {d.topCustomers.length ? d.topCustomers.map((c, i) => (
              <div key={c.name} className="flex min-w-0 flex-1 flex-col items-center justify-end gap-1">
                <span className="grid h-6 w-6 place-items-center rounded-full bg-gradient-to-b from-gold to-champagne text-xs font-bold text-midnight shadow">{i + 1}</span>
                <div className="w-full rounded-t-lg border border-ice/30 bg-gradient-to-b from-cyan/80 via-electric/70 to-royal/60 shadow-[0_0_18px_rgba(47,155,255,.45),inset_0_1px_0_rgba(255,255,255,.5)]" style={{ height: `${Math.max(10, (c.value / maxC) * 62)}%` }} />
                <div className="w-full truncate text-center text-[11px] text-sub" title={c.name}>{c.name}</div>
                <div className="text-xs font-semibold tabular-nums">{fmtShort(c.value)}</div>
              </div>)) : <p className="self-center text-sm text-sub">Chưa có PO trong kỳ.</p>}
          </div>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-6">
        {[["Báo giá mới", "memo", "/quotes/new"], ["PO khách / NCC", "cart", "/pom"], ["Hàng về & giao", "truck", "/tracking"], ["Hóa đơn & chứng từ", "receipt", "/invoices"], ["Tra kho / giá mua", "package", "/kho"], ["Báo cáo", "chart_up", "/report"]].map(([l, i, h]) => (
          <Link key={l} href={h} className="glass erp-action lift flex min-h-[106px] flex-col items-center justify-center gap-2 px-2 py-3 text-center text-[clamp(12px,.9vw,17px)] font-semibold">
            <img src={`/3d/${i}.png`} alt="" className="ico3d h-[clamp(40px,3vw,72px)] w-auto" />{l}
          </Link>))}
      </section>

      <section className="grid gap-3 xl:grid-cols-[58fr_42fr]">
        <div className="glass min-w-0 p-4 sm:p-5">
          <h2 className="erp-panel-title mb-3">Đơn hàng gần đây</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-sub"><tr className="border-b border-white/10"><th className="py-2">Số PO</th><th>Khách hàng</th><th>Ngày</th><th className="text-right">Giá trị (VND)</th><th className="pl-4">Trạng thái</th></tr></thead>
              <tbody>{d.recentOrders.map((o) => (
                <tr key={o.po} className="border-b border-white/5 last:border-0">
                  <td className="py-2.5 font-mono text-xs">{o.po}</td><td>{o.customer}</td><td className="tabular-nums text-sub">{o.date}</td>
                  <td className="text-right tabular-nums">{o.amount.toLocaleString("vi-VN")}</td>
                  <td className="pl-4"><span className={`pill ${PILL[o.status] ?? "bg-white/15"}`}>{o.status}</span></td>
                </tr>))}
              </tbody>
            </table>
            {!d.recentOrders.length && <p className="py-6 text-center text-sm text-sub">Chưa có PO.</p>}
          </div>
        </div>
        <div className="glass min-w-0 p-4 sm:p-5">
          <h2 className="erp-panel-title mb-3">Hoạt động gần đây</h2>
          <ul className="space-y-1">{d.activities.map((a, i) => (
            <li key={i} className="flex items-center gap-3 rounded-xl px-2 py-2 hover:bg-white/5">
              <img src={`/3d/${["memo", "cart", "truck", "banknote", "package", "receipt"][i % 6]}.png`} alt="" className="h-9 w-9" />
              <div className="min-w-0 flex-1"><div className="truncate font-medium">{a.action}</div><div className="truncate text-xs text-sub">{a.who}{a.detail && ` · ${a.detail}`}</div></div>
              <span className="text-xs tabular-nums text-sub">{a.ts.slice(11, 16) || a.ts}</span>
            </li>))}
            {!d.activities.length && <p className="py-6 text-center text-sm text-sub">Chưa có nhật ký.</p>}
          </ul>
        </div>
      </section>
      {searchParams.ok && <p className="text-sm text-emerald-400">✅ {searchParams.ok}</p>}{searchParams.err && <p className="text-sm text-rose-400">{searchParams.err}</p>}
      {seePrice && <Territory allRev={d.allRev} inP={inP} sp={searchParams} />}
      {seePrice && <DashExtra allRev={d.allRev} khoList={d.khoList} wr={searchParams.wr} tg={searchParams.tg} />}
    </div>
  );
}
