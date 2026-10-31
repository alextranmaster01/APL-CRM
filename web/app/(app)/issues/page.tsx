import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { issues, ISSUE_STATUS, STATUS_VI } from "@/lib/issues";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { saveIssueAction } from "./actions";

export const dynamic = "force-dynamic";
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Issues({ searchParams: f }: { searchParams: { all?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Issue")) return <NoAccess page="Issue" />;
  const { view, open, stale, people } = await issues(!!f.all);
  const pic = (v: string) => <select name="assignee" defaultValue={v} className={sm}><option value="">(chưa giao)</option>{people.map((p) => <option key={p}>{p}</option>)}</select>;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2 text-sm"><span className="rounded-full bg-amber-500/20 px-3 py-1">Đang mở: {open}</span>
        <span className={`rounded-full px-3 py-1 ${stale ? "bg-rose-500/20" : "bg-emerald-500/20"}`}>≥ 2 ngày chưa cập nhật: {stale}</span>
        <Link href={f.all ? "/issues" : "/issues?all=1"} className="ml-auto text-electric">{f.all ? "Chỉ issue đang mở" : "Hiện cả issue đã xong"}</Link></div>
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <form action={saveIssueAction} className="glass flex flex-wrap gap-2 p-3">
        <input name="description" placeholder="Mô tả vấn đề mới *" className={`${inputCls} flex-1`} /><input name="customer_name" placeholder="Khách hàng" className={inputCls} />{pic("")}<label className="flex items-center gap-1 text-sm"><input type="checkbox" name="watch" value="1" />📌 Cả team cùng theo dõi</label>
        <button className="rounded-lg bg-electric/70 px-3 text-sm text-ink">＋ Tạo issue</button></form>
      {view.length ? view.map((r) => (
        <form key={r.id} action={saveIssueAction} className="glass flex flex-wrap items-center gap-2 p-3 text-sm">
          <input type="hidden" name="id" value={r.id} />
          <div className="min-w-[14rem] flex-1"><b>{r.watch === true || r.watch === "true" ? "📌 " : ""}{r.description}</b><div className="text-xs text-sub">{r.customer_name || "-"} · báo {String(r.date_reported ?? "").slice(0, 10)}</div></div>
          {pic(r.assignee ?? "")}<label className="flex items-center gap-1 text-xs"><input type="checkbox" name="watch" value="1" defaultChecked={r.watch === true || r.watch === "true"} />📌</label>
          <select name="status" defaultValue={r.status || "Open"} className={sm}>{ISSUE_STATUS.map((s) => <option key={s} value={s}>{STATUS_VI[s]}</option>)}</select>
          <input name="progress_pct" type="number" min={0} max={100} step={10} defaultValue={Number(r.progress_pct) || 0} className={`${sm} w-20`} />%
          <input name="resolution_note" defaultValue={r.resolution_note ?? ""} placeholder="Cách xử lý / ghi chú" className={`${sm} w-56`} />
          <button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">Lưu</button>
        </form>)) : <p className="text-sm text-sub">Không có issue đang mở.</p>}
    </div>
  );
}
