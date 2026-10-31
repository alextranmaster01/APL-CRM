import Link from "next/link";
import UserTabs from "./tabs";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { users, ROLES } from "@/lib/users";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { saveUserAction } from "./actions";

export const dynamic = "force-dynamic";

export default async function Users({ searchParams: f }: { searchParams: { edit?: string; ok?: string; err?: string; t?: string; fu?: string; q?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Người dùng")) return <NoAccess page="Người dùng" />;
  const tabs = <div className="flex gap-2 text-sm">{[["", "Tài khoản"], ["perm", "Phân quyền"], ["log", "Nhật ký"], ["bk", "Sao lưu"], ["tg", "📣 Thông báo"]].map(([k, l]) => <Link key={k} href={`/users${k ? `?t=${k}` : ""}`} className={`rounded-lg px-3 py-1.5 ${(f.t ?? "") === k ? "bg-electric/70 text-ink" : "glass"}`}>{l}</Link>)}</div>;
  if (f.t) return <div className="space-y-[1vw]">{tabs}<UserTabs f={f} /></div>;
  const rows = await users(), isNew = f.edit === "new", cur = isNew ? {} : f.edit ? rows.find((r) => r.username === f.edit) : null;
  return (
    <div className="space-y-[1vw]">{tabs}
      <div className="flex"><Link href="/users?edit=new" className="ml-auto rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">＋ Thêm tài khoản</Link></div>
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cur && <form action={saveUserAction} className="glass grid gap-2 p-4 md:grid-cols-5">
        <input type="hidden" name="isNew" value={isNew ? "1" : ""} />
        <label className="text-xs text-sub">Tên đăng nhập<input name="username" defaultValue={cur.username ?? ""} readOnly={!isNew} className={`${inputCls} mt-1 text-ink`} /></label>
        <label className="text-xs text-sub">Họ tên<input name="full_name" defaultValue={cur.full_name ?? ""} className={`${inputCls} mt-1 text-ink`} /></label>
        <label className="text-xs text-sub">Vai trò<select name="role" defaultValue={cur.role ?? "Sales"} className={`${inputCls} mt-1 text-ink`}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></label>
        <label className="text-xs text-sub">Trạng thái<select name="active" defaultValue={cur.active ?? "Y"} className={`${inputCls} mt-1 text-ink`}><option value="Y">Hoạt động</option><option value="N">Khóa</option></select></label>
        <label className="text-xs text-sub">{isNew ? "Mật khẩu" : "Mật khẩu mới (bỏ trống = giữ)"}<input name="pw" type="password" className={`${inputCls} mt-1 text-ink`} /></label>
        <div className="flex gap-2"><button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">💾 Lưu</button><Link href="/users" className="self-center text-sm text-sub">Hủy</Link></div>
      </form>}
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">Tài khoản</th><th>Họ tên</th><th>Vai trò</th><th>Trạng thái</th><th /></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.username} className="border-t border-white/5"><td className="px-3 py-1.5">{r.username}</td><td>{r.full_name}</td><td>{r.role}</td><td>{r.active === "N" ? "🔒 Khóa" : "✅"}</td>
          <td className="px-3"><Link href={`/users?edit=${r.username}`} className="text-electric">Sửa</Link></td></tr>)}</tbody></table></div>
    </div>
  );
}
