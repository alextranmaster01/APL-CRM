import { getUser } from "@/lib/auth";
import { can } from "@/lib/roles";
import { supPay } from "@/lib/supPay";
import { badge, parseDate } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { payAction, planAction } from "./actions";

export const dynamic = "force-dynamic";
const m = (v: number) => Math.round(v).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";
const iso = (v: any) => { const d = parseDate(v); return d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` : ""; };

export default async function SupPay({ searchParams: f }: { searchParams: { ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!can("pay_supplier", u.role)) return <NoAccess page="Trả NCC" />;
  const r = await supPay(), today = iso(new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Ho_Chi_Minh" }));
  const card = (t: string, v: string, sub: string) => <div className="glass p-3"><div className="text-xs text-sub">{t}</div><div className="text-xl font-semibold">{v}</div><div className="text-xs text-sub">{sub}</div></div>;
  return (
    <div className="space-y-[1vw]">
      <div className="grid grid-cols-3 gap-2">{card("🔴 Quá hạn", `${r.late[0]} đợt`, `${m(r.late[1])} VND`)}{card("🟠 Đến hạn ≤ 7 ngày", `${r.near[0]} đợt`, `${m(r.near[1])} VND`)}{card("✅ Đã trả tháng này", `${m(r.month[1])} VND`, `${r.month[0]} đợt`)}</div>
      <form action={planAction}><button className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">🗓 Tạo lịch trả cho PO NCC chưa có lịch</button></form>
      {f.ok && <p className="text-sm text-emerald-400">{f.ok === "1" ? "Đã lưu." : f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <p className="text-xs text-sub">Trả xong: điền ngày trả + VND thực trả (số trên UNC) rồi bấm Lưu – tỷ giá thực tự tính. Muốn dời lịch: chỉ đổi Hạn trả rồi Lưu.</p>
      {r.todo.length ? r.todo.map((x) => (
        <form key={x.id} action={payAction} className="glass flex flex-wrap items-center gap-2 p-3 text-sm">
          <input type="hidden" name="id" value={x.id} />
          <div className="min-w-[14rem] flex-1"><b>{x.supplier}</b> · {x.supplier_po} · {x.stage}<div className="text-xs text-sub">PO khách {x.customer_po || "-"} · dự kiến {m(Number(x.amount_vnd_est) || 0)} VND{Number(x.amount_fc) ? ` (${x.amount_fc} ${x.currency})` : ""} · <span className="text-amber-300">{badge(x.due_date)}</span></div></div>
          <label className="text-xs text-sub">Hạn trả <input name="due" type="date" defaultValue={iso(x.due_date)} className={sm} /></label>
          <label className="text-xs text-sub">Ngày trả <input name="paid" type="date" defaultValue="" max={today} className={sm} /></label>
          <input name="vnd" defaultValue={x.amount_vnd_est || ""} placeholder="VND thực trả" className={`${sm} w-32`} />
          <input name="unc" placeholder="Số UNC" className={`${sm} w-24`} /><input name="files" type="file" multiple title="File UNC (tuỳ chọn)" className="w-40 text-xs" />
          <button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">Lưu</button>
        </form>)) : <p className="text-sm text-sub">Không còn đợt nào chờ trả NCC.</p>}
      {r.paid.length > 0 && <details className="glass p-3 text-sm"><summary className="cursor-pointer">📜 Đã trả gần đây ({r.paid.length})</summary>
        <table className="mt-2 w-full"><tbody>{r.paid.map((x) => <tr key={x.id} className="border-t border-white/5"><td className="py-1">{x.paid_date}</td><td>{x.supplier_po}</td><td>{x.supplier}</td><td>{x.stage}</td><td className="text-right">{m(Number(x.amount_vnd_paid) || 0)}</td><td className="px-2">{x.ref_no}</td></tr>)}</tbody></table></details>}
    </div>
  );
}
