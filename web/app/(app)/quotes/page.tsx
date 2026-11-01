import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, myCustomers, normRole } from "@/lib/roles";
import { quotes, QH_ALL } from "@/lib/lists";
import { fmtShort } from "@/lib/fmt";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls, Select } from "@/components/Filter";
import QuoteArchiveSelection from "@/components/QuoteArchiveSelection";
import { can } from "@/lib/roles";

export const dynamic = "force-dynamic";
const TONE: Record<string, string> = { "Trúng": "bg-ok/80 text-midnight", "Trượt": "bg-bad/80", "Trúng một phần": "bg-warn/80 text-midnight", "Chờ phản hồi": "bg-white/10" };

export default async function Quotes({ searchParams: f }: { searchParams: { q?: string; all?: string; old?: string; m?: string; r?: string; c?: string; y?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Báo giá")) return <NoAccess page="Báo giá" />;
  const sales = normRole(u.role) === "Sales", mine = sales && !f.all ? await myCustomers(u.username) : [];
  const { rows, price, customers, years, year } = await quotes(f, u.role, mine);
  const won = rows.filter((r) => r.result.startsWith("Trúng")).length;
  return (
    <div className="space-y-[1vw]">
      <div className="flex items-end gap-3 pt-2"><h1 className="font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Lịch sử báo giá</h1><Link href="/pom/history" className="ml-auto text-cyan hover:underline">🗂 Lịch sử PO (đơn đã upload)</Link><Link href="/quotes/new" className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">＋ Làm báo giá</Link></div>
      <section className="grid grid-cols-2 gap-[1vw] md:grid-cols-4">
        {[["Báo giá", rows.length, "memo"], ["Trúng", won, "target"], ["Tỷ lệ trúng", rows.length ? Math.round((won / rows.length) * 100) + "%" : "–", "chart_up"],
          ...(price ? [["Giá trị", fmtShort(rows.reduce((a, r) => a + r.total, 0)), "moneybag"]] : [])].map(([t, v, i]) => (
          <div key={t as string} className="glass lift flex items-center justify-between p-[1.1vw]">
            <div><div className="text-sm font-semibold">{t}</div><div className="font-display text-[clamp(22px,1.9vw,40px)] font-extrabold">{v}</div></div>
            <img src={`/3d/${i}.png`} alt="" className="ico3d h-[clamp(48px,3.6vw,80px)]" />
          </div>))}
      </section>
      <FilterBar>
        <Select name="c" value={f.c} opts={customers} all="Khách hàng: (Tất cả)" />
        <select name="y" defaultValue={year} className={inputCls}><option value={QH_ALL}>Năm: (Tất cả)</option>{years.map((y) => <option key={y} value={y}>Năm {y}</option>)}</select>
        <select name="m" defaultValue={f.m ?? ""} className={inputCls}><option value="">Tháng: (Tất cả)</option>{Array.from({ length: 12 }, (_, i) => <option key={i} value={i + 1}>Tháng {String(i + 1).padStart(2, "0")}</option>)}</select>
        <input name="q" defaultValue={f.q} placeholder="Tìm trong báo giá: số BG, item name, item code, specs…" className={`${inputCls} min-w-[240px] flex-1`} />
        <Select name="r" value={f.r} opts={["Chờ phản hồi", "Trúng", "Trúng một phần", "Trượt"]} all="Mọi kết quả" />
        {sales && <label className="flex items-center gap-2 px-2 text-sm text-sub"><input type="checkbox" name="all" value="1" defaultChecked={!!f.all} />Mọi khách</label>}
      </FilterBar>
      {can("danger",u.role) && <div className="glass p-4"><QuoteArchiveSelection rows={rows.slice(0,500).map((r)=>({customer:r.customer,no:r.no,d:r.d,n:r.n,total:r.total,label:r.label}))}/></div>}<div className="glass overflow-x-auto p-4">
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Ngày</th><th className="pr-3">Khách</th><th className="pr-3">Số BG</th><th className="pr-3 text-right">Số dòng</th>
            {price && <th className="pr-3 text-right">Tổng (VND)</th>}<th className="pr-3">Kết quả</th><th></th></tr></thead>
          <tbody>{rows.slice(0, 500).map((r, i) => (
            <tr key={i} className="border-t border-white/5">
              <td className="py-1.5 pr-3">{r.d}</td><td className="pr-3">{r.customer}</td><td className="pr-3 font-mono"><Link href={`/quotes/view?no=${encodeURIComponent(r.no)}&c=${encodeURIComponent(r.customer)}`} className="text-cyan hover:underline">{r.no}</Link></td><td className="pr-3 text-right">{r.n}</td>
              {price && <td className="pr-3 text-right">{r.total.toLocaleString("vi-VN")}</td>}
              <td className="pr-3"><span className={`pill ${TONE[r.result] ?? "bg-white/10"}`}>{r.label}</span></td><td><Link href={`/quotes/view?no=${encodeURIComponent(r.no)}&c=${encodeURIComponent(r.customer)}`} className="mr-3 whitespace-nowrap text-cyan hover:underline">👁 Xem / in</Link><Link href={`/quotes/new?open=${encodeURIComponent(r.no)}&c=${encodeURIComponent(r.customer)}`} className="whitespace-nowrap text-cyan hover:underline">✏️ Sửa</Link></td>
            </tr>))}</tbody>
        </table>
        {!rows.length && <p className="py-3 text-sm text-sub">Không tìm thấy báo giá phù hợp.</p>}
      </div>
      {year !== QH_ALL && <p className="text-xs text-sub">Đang hiện báo giá năm {year}. Chọn "Năm: (Tất cả)" rồi bấm Lọc để xem cả các năm trước.</p>}
    </div>
  );
}
