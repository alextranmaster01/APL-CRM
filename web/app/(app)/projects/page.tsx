import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { projects, PRJ_STAGES, PRJ_TYPES } from "@/lib/projects";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { projectAction } from "./actions";

export const dynamic = "force-dynamic";
const today = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);

export default async function Projects({ searchParams: f }: { searchParams: { all?: string; p?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Dự án")) return <NoAccess page="Dự án" />;
  const { view, P, logs } = await projects(!!f.all, f.p), t = today();
  return (
    <div className="space-y-[1vw]">
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <form action={projectAction} className="glass flex flex-wrap gap-2 p-3">
        <input name="project_name" placeholder="Tên dự án mới *" className={`${inputCls} flex-1`} /><input name="customer_name" placeholder="Khách hàng" className={inputCls} />
        <select name="ptype" defaultValue="Hàng mới" className={inputCls}>{PRJ_TYPES.map((x) => <option key={x}>{x}</option>)}</select>
        <input name="next_action" placeholder="Bước tiếp theo" className={inputCls} /><input name="next_due" type="date" className={inputCls} />
        <button className="rounded-lg bg-electric/70 px-3 text-sm text-ink">＋ Tạo dự án</button></form>
      {P && <div className="glass space-y-3 p-4">
        <div className="flex flex-wrap items-baseline gap-2"><b className="text-lg">{P.project_name}</b><span className="text-sm text-sub">{P.project_code} · {P.customer_name || "-"} · {P.ptype} · PIC {P.owner || "-"}</span>
          <Link href="/projects" className="ml-auto text-sm text-sub">Đóng ✕</Link></div>
        <form action={projectAction} className="flex flex-wrap gap-2">
          <input type="hidden" name="code" value={P.project_code} /><input type="hidden" name="old_stage" value={P.stage} />
          <select name="stage" defaultValue={P.stage} className={inputCls}>{PRJ_STAGES.map((x) => <option key={x}>{x}</option>)}</select>
          <input name="note" placeholder="Hôm nay làm gì / khách phản hồi gì?" className={`${inputCls} flex-1`} />
          <input name="next_action" placeholder={P.next_action || "Bước tiếp theo"} className={inputCls} /><input name="next_due" type="date" className={inputCls} />
          <button className="rounded-lg bg-electric/70 px-3 text-sm text-ink">💾 Lưu</button></form>
        <ul className="space-y-1 text-sm">{logs.map((l, i) => <li key={i}><span className="text-sub">{l.ts} · {l.username}:</span> {l.note}</li>)}{!logs.length && <li className="text-sub">Chưa có nhật ký.</li>}</ul>
      </div>}
      <div className="flex"><Link href={f.all ? "/projects" : "/projects?all=1"} className="ml-auto text-sm text-electric">{f.all ? "Chỉ dự án đang chạy" : "Hiện cả dự án đã đóng"}</Link></div>
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">Dự án</th><th>Khách</th><th>Giai đoạn</th><th>PIC</th><th>Bước tiếp theo</th><th>Hạn</th></tr></thead>
        <tbody>{view.map((p) => <tr key={p.project_code} className="border-t border-white/5">
          <td className="px-3 py-1.5"><Link href={`/projects?p=${encodeURIComponent(p.project_code)}${f.all ? "&all=1" : ""}`} className="text-electric">{p.project_name}</Link></td>
          <td>{p.customer_name}</td><td>{p.stage}</td><td>{p.owner}</td><td>{p.next_action}</td>
          <td className={p.next_due && p.next_due < t && !p.stage.startsWith("Đóng") ? "text-rose-400" : ""}>{String(p.next_due ?? "").slice(0, 10)}</td></tr>)}</tbody></table></div>
    </div>
  );
}
