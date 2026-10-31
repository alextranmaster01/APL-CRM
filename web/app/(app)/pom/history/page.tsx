import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, myCustomers, normRole } from "@/lib/roles";
import { poHistory, QH_ALL } from "@/lib/lists";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls, Select } from "@/components/Filter";

export const dynamic = "force-dynamic";
const vnd = (n: number) => Math.round(n).toLocaleString("vi-VN");

/** Lịch sử PO: đơn hàng cũ đã upload (trước đây hiện nhầm ở Lịch sử báo giá). */
export default async function PoHistory({ searchParams: f }: { searchParams: { q?: string; c?: string; y?: string; m?: string; all?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Quản lý PO") && !canPage(u.role, "Báo giá")) return <NoAccess page="Quản lý PO" />;
  const sales = normRole(u.role) === "Sales", mine = sales && !f.all ? await myCustomers(u.username) : [];
  const { rows, customers, years, year, price } = await poHistory(f, u.role, mine);
  return (
    <div className="space-y-[1vw]">
      <div className="flex items-end gap-3 pt-2"><h1 className="font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Lịch sử PO</h1>
        <span className="pb-1 text-sm text-sub">Đơn hàng cũ đã upload · {rows.length} dòng{price ? ` · ${vnd(rows.reduce((a, r) => a + r.total, 0))} VND` : ""}</span>
        <Link href="/pom" className="ml-auto text-cyan hover:underline">← Quản lý PO</Link></div>
      <FilterBar>
        <Select name="c" value={f.c} opts={customers} all="Khách hàng: (Tất cả)" />
        <select name="y" defaultValue={year} className={inputCls}><option value={QH_ALL}>Năm: (Tất cả)</option>{years.map((y) => <option key={y} value={y}>Năm {y}</option>)}</select>
        <select name="m" defaultValue={f.m ?? ""} className={inputCls}><option value="">Tháng: (Tất cả)</option>{Array.from({ length: 12 }, (_, i) => <option key={i} value={i + 1}>Tháng {String(i + 1).padStart(2, "0")}</option>)}</select>
        <input name="q" defaultValue={f.q} placeholder="Tìm: số PO, item code, item name, specs…" className={`${inputCls} min-w-[220px] flex-1`} />
        {sales && <label className="flex items-center gap-2 px-2 text-sm text-sub"><input type="checkbox" name="all" value="1" defaultChecked={!!f.all} />Mọi khách</label>}
      </FilterBar>
      <div className="glass overflow-x-auto p-4">
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Ngày</th><th className="pr-3">Khách</th><th className="pr-3">Số PO</th><th className="pr-3">Item code</th><th className="pr-3">Item name</th><th className="pr-3">Specs</th><th className="pr-3 text-right">Q&apos;ty</th>
            {price && <><th className="pr-3 text-right">Unit price (VND)</th><th className="pr-3 text-right">Total (VND)</th></>}</tr></thead>
          <tbody>{rows.slice(0, 1000).map((r, i) => (
            <tr key={i} className="border-t border-white/5">
              <td className="py-1.5 pr-3 whitespace-nowrap">{r.d}</td><td className="pr-3">{r.customer}</td><td className="pr-3 font-mono">{r.no}</td><td className="pr-3 font-mono">{r.code}</td><td className="pr-3">{r.name}</td><td className="pr-3 text-sub">{r.specs}</td><td className="pr-3 text-right">{r.qty}</td>
              {price && <><td className="pr-3 text-right">{vnd(r.unit)}</td><td className="pr-3 text-right">{vnd(r.total)}</td></>}
            </tr>))}</tbody>
        </table>
        {!rows.length && <p className="py-3 text-sm text-sub">Không có đơn phù hợp.</p>}
        {rows.length > 1000 && <p className="pt-2 text-xs text-sub">Hiện 1000/{rows.length} dòng – lọc thêm để xem đủ.</p>}
      </div>
    </div>
  );
}
