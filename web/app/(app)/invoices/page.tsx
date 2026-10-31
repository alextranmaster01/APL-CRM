import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { invoices, BUCKET_NAMES } from "@/lib/invoices";
import { badge } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { paidAction } from "./actions";

export const dynamic = "force-dynamic";
const m = (v: any) => Math.round(Number(v) || 0).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Invoices({ searchParams: f }: { searchParams: { t?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Hóa đơn & Chứng từ")) return <NoAccess page="Hóa đơn & Chứng từ" />;
  const { check, aging, active } = await invoices(), t = f.t === "pay" ? "pay" : "po", nMiss = check.filter((c) => c.miss).length, legacy = process.env.STREAMLIT_URL || "#";
  const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), seePrice = can("see_price", u.role);
  const tab = (k: string, l: string) => <Link href={`/invoices?t=${k}`} className={`rounded-lg px-3 py-1.5 text-sm ${t === k ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{l}</Link>;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2">{tab("po", `📋 Theo PO (${nMiss} thiếu)`)}{tab("pay", "💸 Thanh toán")}{can("pay_supplier", u.role) && <Link href="/suppay" className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">🏦 Trả NCC</Link>}
        <a href={legacy} target="_blank" rel="noreferrer" className="ml-auto text-sm text-electric">🧾 Xuất hoá đơn / tải chứng từ (app cũ, cần file) ↗</a></div>
      {f.ok && <p className="text-sm text-emerald-400">Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {t === "po" ? <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">PO</th><th>Khách</th><th>Ngày giao</th><th>Thanh toán</th><th>Số HĐ</th><th>🚚 BB</th><th>🧾 HĐ</th><th>Khác</th><th>Còn thiếu</th></tr></thead>
        <tbody>{check.map((c, i) => <tr key={i} className="border-t border-white/5"><td className="px-3 py-1.5"><Link href={`/po?po=${encodeURIComponent(c.po)}`} className="text-electric">{c.po}</Link></td><td>{c.cus}</td><td>{c.delivered}</td><td>{c.status}</td><td>{c.inv}</td>
          <td>{c.bb}</td><td>{c.hd}</td><td>{c.other}</td><td className={c.miss ? "text-amber-300" : "text-emerald-400"}>{c.miss || "✅ Đủ"}</td></tr>)}</tbody></table></div>
      : <>
        {seePrice && aging.length > 0 && <div className="glass overflow-x-auto"><div className="p-3 font-semibold">📊 Tuổi nợ phải thu</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">Khách</th>{BUCKET_NAMES.map((b) => <th key={b} className="text-right">{b}</th>)}<th className="px-3 text-right">Tổng nợ</th></tr></thead>
          <tbody>{aging.map((r) => <tr key={r.cus} className="border-t border-white/5"><td className="px-3 py-1">{r.cus}</td>{BUCKET_NAMES.map((b, i) => <td key={b} className={`text-right ${i && r[b] ? "text-rose-400" : ""}`}>{r[b] ? m(r[b]) : ""}</td>)}<td className="px-3 text-right font-semibold">{m(r.total)}</td></tr>)}</tbody></table></div>}
        {active.length ? active.map((p) => <form key={p.id} action={paidAction} className="glass flex flex-wrap items-center gap-2 p-3 text-sm">
          <input type="hidden" name="id" value={p.id} />
          <div className="min-w-[14rem] flex-1"><b>{p.po_no}</b> · {p.partner}<div className="text-xs text-sub">{p.invoice_no ? `HĐ ${p.invoice_no} · hạn ${p.eta_payment} · ` : "🧾 Chờ xuất hoá đơn · "}{seePrice ? `${m(p.amount)} VND · ` : ""}<span className="text-amber-300">{p.eta_payment ? badge(p.eta_payment) : ""}</span></div></div>
          {p.invoice_no ? <><label className="text-xs text-sub">Ngày nhận tiền <input name="day" type="date" defaultValue={today} max={today} className={sm} /></label><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">✅ Đã nhận tiền</button></> : <span className="text-xs text-sub">Xuất HĐ ở app cũ</span>}
        </form>) : <p className="text-sm text-sub">👏 Không còn đơn nào chưa thu tiền.</p>}
      </>}
    </div>
  );
}
