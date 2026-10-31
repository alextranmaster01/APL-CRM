import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { pomData } from "@/lib/pom";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { pomAction } from "./actions";

export const dynamic = "force-dynamic";
const btn = "rounded-lg px-3 py-1.5 text-sm";
export default async function Pom({ searchParams: f }: { searchParams: { c?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Quản lý PO")) return <NoAccess page="Quản lý PO" />;
  const c = f.c ?? "", { custs, nums, arch } = await pomData(c);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Quản lý PO</h1>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <form className="glass flex gap-2 p-4"><select name="c" defaultValue={c} className={inputCls}><option value="">— Khách hàng —</option>{custs.map((x) => <option key={x}>{x}</option>)}</select><button className={`${btn} bg-cyan/20 text-cyan`}>Xem PO</button></form>
      {c && <form action={pomAction} className="glass space-y-3 p-4"><input type="hidden" name="c" value={c} />
        <div className="flex flex-wrap gap-3 text-sm">{nums.map((n) => <label key={n} className="flex items-center gap-1"><input type="checkbox" name="n" value={n} />{n} <a href={`/po?q=${encodeURIComponent(n)}`} className="text-cyan">↗</a></label>)}{!nums.length && <span className="text-sub">Khách này chưa có PO.</span>}</div>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="ok" value="1" />Xác nhận xoá PO đã chọn cùng tracking, NCC, chi phí (lưu bản khôi phục)</label>
        <div className="flex gap-2"><input type="password" name="pw" placeholder="Mật khẩu của bạn" required className={inputCls} /><button className={`${btn} bg-rose-500/20 text-rose-300`}>🗑 Xoá PO đã chọn</button></div></form>}
      {arch.length > 0 && <form action={pomAction} className="glass flex flex-wrap gap-2 p-4"><input type="hidden" name="op" value="restore" /><input type="hidden" name="c" value={c} />
        <b className="w-full text-sm">↩ Khôi phục PO đã xoá</b><select name="aid" className={inputCls}>{arch.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}</select>
        <input type="password" name="pw" placeholder="Mật khẩu" required className={inputCls} /><button className={`${btn} bg-cyan/20 text-cyan`}>Khôi phục</button></form>}
    </div>
  );
}
