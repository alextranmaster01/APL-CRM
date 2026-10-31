import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { invoices, BUCKET_NAMES, waiting, rushLocked } from "@/lib/invoices";
import { driveReady } from "@/lib/drive";
import { MOCK } from "@/lib/db";
import { urgentRelease } from "@/lib/customs";
import { badge } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { paidAction, invAction, docAction } from "./actions";
import { docList, DOC_TYPES } from "@/lib/docs";

export const dynamic = "force-dynamic";
const m = (v: any) => Math.round(Number(v) || 0).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Invoices({ searchParams: f }: { searchParams: { q?: string; dt?: string; bin?: string; t?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Hóa đơn & Chứng từ")) return <NoAccess page="Hóa đơn & Chứng từ" />;
  if (!MOCK) await urgentRelease().catch(() => 0);   // như app cũ: mở trang -> mở xuất HĐ cho PO giao gấp đã có hàng NK
  const [{ check, aging, active }, wait] = await Promise.all([invoices(), waiting()]), t = ["pay", "inv", "docs"].includes(f.t ?? "") ? f.t! : "po", drive = MOCK || driveReady(), nMiss = check.filter((c) => c.miss).length, legacy = process.env.STREAMLIT_URL || "#";
  const docs = t === "docs" ? await docList(f.q, f.dt, !!f.bin) : [];
  const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), seePrice = can("see_price", u.role);
  const tab = (k: string, l: string) => <Link href={`/invoices?t=${k}`} className={`rounded-lg px-3 py-1.5 text-sm ${t === k ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{l}</Link>;
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2">{tab("po", `📋 Theo PO (${nMiss} thiếu)`)}{tab("inv", `🧾 Xuất HĐ (${wait.reduce((a, [, v]) => a + v.length, 0)})`)}{tab("pay", "💸 Thanh toán")}{tab("docs", "📁 Chứng từ")}{can("pay_supplier", u.role) && <Link href="/suppay" className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">🏦 Trả NCC</Link>}
        <a href={legacy} target="_blank" rel="noreferrer" className="ml-auto text-sm text-electric">App cũ ↗</a></div>
      {f.ok && <p className="text-sm text-emerald-400">✅ Đã lưu{f.ok !== "1" ? `: ${f.ok}` : "."}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {t === "docs" ? <>
        <form className="flex flex-wrap gap-2 text-sm"><input type="hidden" name="t" value="docs" /><input name="q" defaultValue={f.q} placeholder="Tìm số CT, PO, khách, tên file…" className={sm} />
          <select name="dt" defaultValue={f.dt} className={sm}><option value="">Mọi loại</option>{Object.keys(DOC_TYPES).map((k) => <option key={k}>{k}</option>)}</select>
          <label className="flex items-center gap-1 text-xs"><input type="checkbox" name="bin" value="1" defaultChecked={!!f.bin} />🗑 Thùng rác</label><button className="rounded-lg border border-white/15 px-3 py-1">Lọc</button></form>
        {drive ? <details className="glass p-3 text-sm"><summary className="cursor-pointer text-electric">➕ Thêm chứng từ</summary>
          <form action={docAction} className="mt-2 flex flex-wrap items-center gap-2"><select name="doc_type" className={sm}>{Object.keys(DOC_TYPES).map((k) => <option key={k}>{k}</option>)}</select>
            <input name="customer" required placeholder="Khách" className={sm} /><input name="po_no" required placeholder="Số PO (nhiều PO cách ;)" className={sm} /><input name="doc_no" placeholder="Số CT" className={sm} />
            <input name="day" type="date" defaultValue={today} className={sm} /><input name="note" placeholder="Ghi chú" className={sm} /><input name="files" type="file" required multiple className="text-xs" />
            <button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">💾 Lưu</button></form></details> : <p className="text-sm text-amber-300">⚠️ Chưa nối Google Drive – chỉ xem danh mục.</p>}
        <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">Ngày</th><th>Loại</th><th>Số CT</th><th>Khách</th><th>PO</th><th>File</th><th></th></tr></thead>
          <tbody>{docs.slice(0, 300).map((d) => <tr key={d.id} className="border-t border-white/5"><td className="px-3 py-1">{d.doc_date}</td><td>{d.doc_type}</td><td>{d.doc_no}</td><td>{d.customer}</td><td>{d.po_no}</td>
            <td>{d.file_id ? <a href={`/api/doc/${d.file_id}`} className="text-electric">⬇ {d.orig_name || d.file_name}</a> : d.orig_name || d.file_name}
              {d.folder_id && <a href={`https://drive.google.com/drive/folders/${d.folder_id}`} target="_blank" rel="noreferrer" title="Mở thư mục lưu trên Google Drive" className="ml-2 text-xs text-sub hover:text-electric">📁 Thư mục</a>}</td>
            <td><form action={docAction}><input type="hidden" name="trash" value={d.id} />{f.bin && <input type="hidden" name="restore" value="1" />}<button className="text-xs text-sub">{f.bin ? "↩️ Khôi phục" : "🗑"}</button></form></td></tr>)}</tbody></table>
          {!docs.length && <p className="p-3 text-sm text-sub">Không có chứng từ.</p>}</div>
      </> : t === "inv" ? (!drive ? <p className="glass p-3 text-sm text-amber-300">⚠️ Chưa nối Google Drive – cần thêm GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / GOOGLE_REFRESH_TOKEN trên Vercel. Tạm xuất HĐ ở app cũ.</p>
        : wait.length ? wait.map(([cus, ps]) => <form key={cus} action={invAction} className="glass space-y-2 p-3 text-sm">
          <b>{cus}</b> <span className="text-xs text-sub">· {ps.length} PO chờ xuất HĐ – tick PO gộp chung 1 hoá đơn</span>
          <div className="flex flex-wrap gap-3">{ps.map((p) => <label key={p.id} className="flex items-center gap-1"><input type="checkbox" name="id" value={p.id} defaultChecked={!rushLocked(p)} disabled={rushLocked(p)} />{p.po_no}{rushLocked(p) && <span className="text-xs text-amber-300">🔒 giao gấp, chờ NK</span>}{seePrice ? <span className="text-xs text-sub">({m(p.amount)})</span> : null}</label>)}</div>
          <div className="flex flex-wrap items-center gap-2"><input name="no" required placeholder="Số HĐ" className={sm} /><input name="day" type="date" required defaultValue={today} max={today} className={sm} />
            <input name="files" type="file" required multiple className="text-xs" /><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">🧾 Xuất HĐ</button></div>
        </form>) : <p className="text-sm text-sub">👏 Không có đơn chờ xuất hoá đơn.</p>)
      : t === "po" ? <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">PO</th><th>Khách</th><th>Ngày giao</th><th>Thanh toán</th><th>Số HĐ</th><th>🚚 BB</th><th>🧾 HĐ</th><th>Khác</th><th>Còn thiếu</th></tr></thead>
        <tbody>{check.map((c, i) => <tr key={i} className="border-t border-white/5"><td className="px-3 py-1.5"><Link href={`/po?po=${encodeURIComponent(c.po)}`} className="text-electric">{c.po}</Link></td><td>{c.cus}</td><td>{c.delivered}</td><td>{c.status}</td><td>{c.inv}</td>
          <td>{c.bb}</td><td>{c.hd}</td><td>{c.other}</td><td className={c.miss ? "text-amber-300" : "text-emerald-400"}>{c.miss || "✅ Đủ"}</td></tr>)}</tbody></table></div>
      : <>
        {seePrice && aging.length > 0 && <div className="glass overflow-x-auto"><div className="p-3 font-semibold">📊 Tuổi nợ phải thu</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">Khách</th>{BUCKET_NAMES.map((b) => <th key={b} className="text-right">{b}</th>)}<th className="px-3 text-right">Tổng nợ</th></tr></thead>
          <tbody>{aging.map((r) => <tr key={r.cus} className="border-t border-white/5"><td className="px-3 py-1">{r.cus}</td>{BUCKET_NAMES.map((b, i) => <td key={b} className={`text-right ${i && r[b] ? "text-rose-400" : ""}`}>{r[b] ? m(r[b]) : ""}</td>)}<td className="px-3 text-right font-semibold">{m(r.total)}</td></tr>)}</tbody></table></div>}
        {active.length ? active.map((p) => <form key={p.id} action={paidAction} className="glass flex flex-wrap items-center gap-2 p-3 text-sm">
          <input type="hidden" name="id" value={p.id} />
          <div className="min-w-[14rem] flex-1"><b>{p.po_no}</b> · {p.partner}<div className="text-xs text-sub">{p.invoice_no ? `HĐ ${p.invoice_no} · hạn ${p.eta_payment} · ` : "🧾 Chờ xuất hoá đơn · "}{seePrice ? `${m(p.amount)} VND · ` : ""}<span className="text-amber-300">{p.eta_payment ? badge(p.eta_payment) : ""}</span></div></div>
          {p.invoice_no ? <><label className="text-xs text-sub">Ngày nhận tiền <input name="day" type="date" defaultValue={today} max={today} className={sm} /></label><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">✅ Đã nhận tiền</button></> : <Link href="/invoices?t=inv" className="text-xs text-electric">🧾 Xuất HĐ</Link>}
        </form>) : <p className="text-sm text-sub">👏 Không còn đơn nào chưa thu tiền.</p>}
      </>}
    </div>
  );
}
