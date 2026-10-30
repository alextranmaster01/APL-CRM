import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { kho } from "@/lib/lists";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";

export const dynamic = "force-dynamic";
const n0 = (v: number) => (v ? v.toLocaleString("vi-VN") : "");

export default async function Kho({ searchParams: f }: { searchParams: { q?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng")) return <NoAccess page="Kho hàng" />;
  const { rows, total, cost, price } = await kho(f, u.role);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · tra giá mua</h1>
      <FilterBar><input name="q" defaultValue={f.q} autoFocus placeholder="Mã, tên, specs, HEV, NCC… (nhiều từ = phải có đủ)" className={`${inputCls} min-w-[260px] flex-1`} /></FilterBar>
      <div className="glass overflow-x-auto p-4">
        <div className="mb-2 text-sm text-sub">{rows.length.toLocaleString("vi-VN")} / {total.toLocaleString("vi-VN")} dòng{rows.length > 300 ? " · hiện 300 dòng mới nhất" : ""}</div>
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-2"></th><th className="pr-3">Mã / Tên</th><th className="pr-3">Specs</th><th className="pr-3">NCC</th><th className="pr-3">Khách · PO</th><th className="pr-3">Ngày</th><th className="pr-3 text-right">SL</th>
            {cost && <><th className="pr-3 text-right">Mua RMB</th><th className="pr-3 text-right">Mua VND</th></>}{price && <th className="text-right">Bán VND</th>}</tr></thead>
          <tbody>{rows.slice(0, 300).map((r, i) => (
            <tr key={i} className="border-t border-white/5 align-top">
              <td className="py-1.5 pr-2">{r.img ? <a href={r.img} target="_blank" rel="noreferrer" className="text-cyan">🖼</a> : null}</td>
              <td className="pr-3"><div className="font-mono">{r.code}</div><div className="text-sub">{r.name}</div>{r.hev && <div className="text-xs text-sub">HEV {r.hev}</div>}</td>
              <td className="max-w-[28ch] pr-3 text-sub">{r.specs}</td><td className="pr-3">{r.sup}</td>
              <td className="pr-3">{r.cust}<div className="font-mono text-xs text-sub">{r.po}</div></td><td className="pr-3">{r.d}</td><td className="pr-3 text-right">{n0(r.qty)}</td>
              {cost && <><td className="pr-3 text-right">{n0(r.rmb)}</td><td className="pr-3 text-right">{n0(r.vnd)}</td></>}{price && <td className="text-right">{n0(r.sell)}</td>}
            </tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
