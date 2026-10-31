import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { masterRows, MASTER, MKey, PARTNER_COLS } from "@/lib/master";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { saveMasterAction } from "./actions";

export const dynamic = "force-dynamic";
const SHOW = ["short_name", "eng_name", "contact_person", "phone", "tax_code", "payment_term"];

export default async function Master({ searchParams: f }: { searchParams: { k?: string; q?: string; edit?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Master data")) return <NoAccess page="Master data" />;
  const k = (f.k && f.k in MASTER ? f.k : "kh") as MKey, rows = await masterRows(k, f.q);
  const cur = f.edit ? rows.find((r) => String(r.id) === f.edit) ?? {} : null;
  return (
    <div className="space-y-[1vw]">
      <div className="flex gap-2">{(Object.keys(MASTER) as MKey[]).map((x) => <Link key={x} href={`/master?k=${x}`} className={`rounded-lg px-3 py-1.5 text-sm ${x === k ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{MASTER[x].label}</Link>)}
        <Link href={`/master?k=${k}&edit=new`} className="ml-auto rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">＋ Thêm</Link></div>
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cur && <form action={saveMasterAction} className="glass grid gap-2 p-4 md:grid-cols-4">
        <input type="hidden" name="k" value={k} /><input type="hidden" name="id" value={cur.id ?? ""} />
        {PARTNER_COLS.map((c) => <label key={c} className="text-xs text-sub">{c}<input name={c} defaultValue={cur[c] ?? ""} className={`${inputCls} mt-1 text-ink`} /></label>)}
        <div className="flex items-end gap-2"><button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">💾 Lưu</button><Link href={`/master?k=${k}`} className="text-sm text-sub">Hủy</Link></div>
      </form>}
      <FilterBar><input type="hidden" name="k" value={k} /><input name="q" defaultValue={f.q} placeholder="Tìm tên, MST, liên hệ…" className={inputCls} /></FilterBar>
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub">{SHOW.map((c) => <th key={c} className="px-3 py-2">{c}</th>)}<th /></tr></thead>
        <tbody>{rows.slice(0, 500).map((r) => <tr key={r.id ?? r.short_name} className="border-t border-white/5">{SHOW.map((c) => <td key={c} className="px-3 py-1.5">{r[c]}</td>)}
          <td className="px-3"><Link href={`/master?k=${k}&edit=${r.id}`} className="text-electric">Sửa</Link></td></tr>)}</tbody></table>
        <p className="p-3 text-xs text-sub">{rows.length} dòng</p></div>
    </div>
  );
}
