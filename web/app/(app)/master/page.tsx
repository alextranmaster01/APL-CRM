import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { masterRows, MASTER, MKey, PARTNER_COLS } from "@/lib/master";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { saveMasterAction } from "./actions";
import Extra from "./extra";
import PartnerTools from "./partnerTools";
import { XTAB, XKey } from "@/lib/master2";

export const dynamic = "force-dynamic";

export default async function Master({ searchParams: f }: { searchParams: { k?: string; q?: string; edit?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Master data")) return <NoAccess page="Master data" />;
  const tabs = [...(Object.keys(MASTER) as string[]).map((x) => [x, MASTER[x as MKey].label]), ...(Object.keys(XTAB) as XKey[]).map((x) => [x, XTAB[x].label])];
  const nav = <div className="flex flex-wrap gap-2">{tabs.map(([x, l]) => <Link key={x} href={`/master?k=${x}`} className={`rounded-lg px-3 py-1.5 text-sm ${x === (f.k ?? "kh") ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{l}</Link>)}</div>;
  if (f.k && f.k in XTAB) return <div className="space-y-[1vw]">{nav}{f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}<Extra k={f.k as XKey} q={f.q} role={u.role} sugg={!!(f as any).sugg} /></div>;
  const k = (f.k && f.k in MASTER ? f.k : "kh") as MKey, rows = await masterRows(k, f.q);
  const code = MASTER[k].code;
  const columns = ["short_name", code, "eng_name", "contact_person", "phone", "tax_code", "payment_term"];
  const cur = f.edit ? rows.find((r) => String(r.id) === f.edit) ?? {} : null;
  return (
    <div className="space-y-[1vw]">
      <div className="flex gap-2">{nav}
        <Link href={`/master?k=${k}&edit=new`} className="ml-auto rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">＋ Thêm</Link></div>
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cur && <form action={saveMasterAction} className="glass grid gap-2 p-4 md:grid-cols-4">
        <input type="hidden" name="k" value={k} /><input type="hidden" name="id" value={cur.id ?? ""} />
        {[...PARTNER_COLS, code].map((c) => <label key={c} className="text-xs text-sub">{c === code ? "Mã kín" : c}<input name={c} defaultValue={cur[c] ?? ""} className={`${inputCls} mt-1 text-ink`} /></label>)}
        <div className="flex items-end gap-2"><button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">💾 Lưu</button><Link href={`/master?k=${k}`} className="text-sm text-sub">Hủy</Link></div>
      </form>}
      <FilterBar><input type="hidden" name="k" value={k} /><input name="q" defaultValue={f.q} placeholder="Tìm tên, MST, liên hệ…" className={inputCls} /></FilterBar>
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub">{columns.map((c) => <th key={c} className="px-3 py-2">{c === code ? "Mã kín" : c}</th>)}<th /></tr></thead>
        <tbody>{rows.slice(0, 500).map((r) => <tr key={r.id ?? r.short_name} className="border-t border-white/5">{columns.map((c) => <td key={c} className="px-3 py-1.5">{r[c]}</td>)}
          <td className="px-3"><Link href={`/master?k=${k}&edit=${r.id}`} className="text-electric">Sửa</Link></td></tr>)}</tbody></table>
        <p className="p-3 text-xs text-sub">{rows.length} dòng</p></div>
      <PartnerTools k={k} />
    </div>
  );
}
