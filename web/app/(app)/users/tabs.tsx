import { writeDb, MOCK } from "@/lib/db";
import { can, pagesOf } from "@/lib/roles";
import { ROLES } from "@/lib/users";
import { inputCls } from "@/components/Filter";

const ok = (b: boolean) => (b ? "✓" : "—");
export default async function UserTabs({ f }: { f: { t?: string; fu?: string; q?: string } }) {
  if (f.t === "perm") return (
    <div className="glass overflow-x-auto p-4"><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Vai trò</th><th className="pr-3">Được vào trang</th><th className="pr-3">Giá vốn</th><th className="pr-3">Giá bán</th><th>Trả NCC</th></tr></thead>
      <tbody>{ROLES.map((r) => <tr key={r} className="border-t border-white/5 align-top"><td className="py-1.5 pr-3 font-semibold">{r}</td><td className="pr-3 text-sub">{pagesOf(r)}</td><td className="pr-3">{ok(can("see_cost", r))}</td><td className="pr-3">{ok(can("see_price", r))}</td><td>{ok(can("pay_supplier", r))}</td></tr>)}</tbody></table>
      <p className="mt-2 text-xs text-sub">Lãi / GAP suy ra giá vốn + giá bán nên ẩn cùng.</p></div>);
  if (f.t === "bk") return (
    <div className="glass space-y-2 p-4 text-sm"><p className="text-sub">Supabase gói Free không tự sao lưu. Nên tải ít nhất 1 lần/tuần, cất trên Drive / ổ cứng.</p>
      <a href="/api/backup" className="inline-block rounded-lg bg-electric/70 px-3 py-1.5 text-ink">📦 Tải file sao lưu (Excel, mỗi bảng 1 sheet)</a></div>);
  const logs = MOCK ? [] : (await writeDb().from("crm_audit").select("*").order("id", { ascending: false }).limit(2000)).data ?? [];
  const q = (f.q ?? "").toLowerCase(), who = [...new Set(logs.map((l: any) => String(l.username ?? "")))].sort();
  const rows = logs.filter((l: any) => (!f.fu || l.username === f.fu) && (!q || `${l.action} ${l.detail} ${l.tbl}`.toLowerCase().includes(q)));
  return (
    <div className="glass overflow-x-auto p-4">
      <form className="mb-3 flex gap-2"><input type="hidden" name="t" value="log" /><select name="fu" defaultValue={f.fu} className={inputCls}><option value="">Tất cả người dùng</option>{who.map((w) => <option key={w}>{w}</option>)}</select>
        <input name="q" defaultValue={f.q} placeholder="Tìm nội dung" className={inputCls} /><button className="rounded-lg bg-cyan/20 px-3 text-sm text-cyan">Lọc</button></form>
      <table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Lúc</th><th className="pr-3">Người</th><th className="pr-3">Thao tác</th><th className="pr-3">Bảng</th><th>Chi tiết</th></tr></thead>
        <tbody>{rows.slice(0, 500).map((l: any) => <tr key={l.id} className="border-t border-white/5 align-top"><td className="whitespace-nowrap py-1 pr-3 text-sub">{String(l.ts ?? "").slice(0, 16).replace("T", " ")}</td><td className="pr-3">{l.username}</td><td className="pr-3">{l.action}</td><td className="pr-3 text-sub">{l.tbl}</td><td className="text-sub">{l.detail}</td></tr>)}</tbody></table>
      <p className="mt-2 text-xs text-sub">{rows.length} dòng (hiện 500 gần nhất).</p></div>);
}
