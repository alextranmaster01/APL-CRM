import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { invoices, BUCKET_NAMES, waiting, rushLocked, urgentWait, INVOICE_WAIT, PAID } from "@/lib/invoices";
import { driveReady } from "@/lib/drive";
import { MOCK } from "@/lib/db";
import { urgentRelease } from "@/lib/customs";
import { badge, parseDate } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { paidAction, invAction, docAction, payAction } from "./actions";
import { docList, DOC_TYPES, DOC_ENTITIES } from "@/lib/docs";

export const dynamic = "force-dynamic";
const m = (v: any) => Math.round(Number(v) || 0).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";
const iso = (v: any) => { const d = parseDate(v); return d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` : ""; };
type SP = { q?: string; dt?: string; bin?: string; t?: string; miss?: string; en?: string; y?: string; ed?: string; ok?: string; err?: string };

export default async function Invoices({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Hóa đơn & Chứng từ")) return <NoAccess page="Hóa đơn & Chứng từ" />;
  if (!MOCK) await urgentRelease().catch(() => 0);   // như app cũ: mở trang -> mở xuất HĐ cho PO giao gấp đã có hàng NK
  const t = f.t === "docs" ? "docs" : ["pay", "inv"].includes(f.t ?? "") ? "pay" : "po", drive = MOCK || driveReady();
  const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), seePrice = can("see_price", u.role);
  const msg = <>{f.ok && <p className="text-sm text-emerald-400">✅ Đã lưu{f.ok !== "1" ? `: ${f.ok}` : "."}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}</>;

  if (t === "docs") {
    const docs = (await docList(f.q, f.dt, !!f.bin)).filter((d) => (!f.en || d.entity === f.en) && (!f.y || String(d.doc_date ?? "").endsWith(f.y)));
    const years = [...new Set(docs.map((d) => String(d.doc_date ?? "").slice(-4)).filter((y) => /^\d{4}$/.test(y)))].sort().reverse();
    return (<div className="space-y-[1vw]">{msg}
      <form className="flex flex-wrap gap-2 text-sm"><input type="hidden" name="t" value="docs" /><input name="q" defaultValue={f.q} placeholder="Tìm số CT, PO, khách, tên file…" className={sm} />
        <select name="dt" defaultValue={f.dt} className={sm}><option value="">Mọi loại</option>{Object.keys(DOC_TYPES).map((k) => <option key={k}>{k}</option>)}</select>
        <select name="en" defaultValue={f.en} className={sm}><option value="">Mọi pháp nhân</option>{DOC_ENTITIES.map((k) => <option key={k}>{k}</option>)}</select>
        <select name="y" defaultValue={f.y} className={sm}><option value="">Mọi năm</option>{years.map((k) => <option key={k}>{k}</option>)}</select>
        <label className="flex items-center gap-1"><input type="checkbox" name="bin" value="1" defaultChecked={!!f.bin} />🗑 Thùng rác</label><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">Lọc</button></form>
      {drive ? <details className="glass p-4"><summary className="cursor-pointer font-semibold">📤 Thêm chứng từ</summary>
        <form action={docAction} className="mt-3 flex flex-wrap gap-2"><select name="doc_type" className={sm}>{Object.keys(DOC_TYPES).map((k) => <option key={k}>{k}</option>)}</select>
          <input name="doc_no" placeholder="Số chứng từ / số hoá đơn" className={sm} /><input name="day" type="date" required defaultValue={today} className={sm} />
          <select name="entity" className={sm}><option value="">Pháp nhân * (tự theo PO)</option>{DOC_ENTITIES.map((k) => <option key={k}>{k}</option>)}</select>
          <input name="customer" required placeholder="Khách hàng *" className={sm} /><input name="po_no" required placeholder="PO (nhiều PO cách ;)" className={sm} />
          <input name="amount" type="number" step="any" placeholder="Số tiền (VND)" className={sm} /><input name="note" placeholder="Ghi chú" className={sm} /><input name="files" type="file" required multiple />
          <button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">💾 Lưu chứng từ</button></form></details> : <p className="text-sm text-amber-300">⚠️ Chưa nối Google Drive – chỉ xem danh mục.</p>}
      <div className="glass overflow-x-auto p-4"><div className="mb-2 text-sm text-sub">{docs.length} chứng từ</div><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Ngày</th><th>Loại</th><th>Số CT</th><th>Pháp nhân</th><th>Khách</th><th>PO</th>{seePrice && <th className="text-right">Số tiền</th>}<th>File</th><th></th></tr></thead>
        <tbody>{docs.slice(0, 300).map((d) => <tr key={d.id} className="border-t border-white/5 align-top"><td className="py-1.5 pr-3">{d.doc_date}</td><td>{d.doc_type}</td><td>{d.doc_no}</td><td>{d.entity}</td><td>{d.customer}</td><td>{d.po_no}</td>{seePrice && <td className="text-right">{d.amount ? m(d.amount) : ""}</td>}
          <td>{d.file_id ? <a href={`/api/doc/${d.file_id}`} className="text-electric">⬇ {d.orig_name || d.file_name}</a> : d.orig_name || d.file_name}
            {d.folder_id && <a href={`https://drive.google.com/drive/folders/${d.folder_id}`} target="_blank" rel="noreferrer" title="Mở thư mục lưu trên Google Drive" className="ml-2 text-sub">📁</a>}
            {String(f.ed) === String(d.id) && <form action={docAction} className="mt-2 flex flex-wrap gap-1"><input type="hidden" name="edit" value={d.id} />
              <input name="doc_no" defaultValue={d.doc_no} placeholder="Số CT" className={sm} /><input name="doc_date" type="date" defaultValue={iso(d.doc_date)} className={sm} />
              <select name="entity" defaultValue={d.entity} className={sm}><option value=""></option>{DOC_ENTITIES.map((k) => <option key={k}>{k}</option>)}</select>
              <input name="customer" defaultValue={d.customer} className={sm} /><input name="po_no" defaultValue={d.po_no} className={sm} /><input name="amount" type="number" step="any" defaultValue={d.amount ?? ""} className={sm} />
              <input name="note" defaultValue={d.note} placeholder="Ghi chú" className={sm} /><button className="rounded-lg bg-electric/70 px-2 py-1 text-xs text-ink">💾 Lưu sửa thông tin</button></form>}</td>
          <td className="whitespace-nowrap">{!f.bin && <Link href={`/invoices?t=docs&ed=${d.id}`} title="Sửa thông tin" className="mr-2">✏️</Link>}<form action={docAction} className="inline"><input type="hidden" name="trash" value={d.id} />{f.bin && <input type="hidden" name="restore" value="1" />}<button className="text-xs text-sub">{f.bin ? "♻️ Khôi phục" : "🗑"}</button></form></td></tr>)}</tbody></table>
        {!docs.length && <p className="text-sm text-sub">Không có chứng từ.</p>}</div>
      {f.bin && <p className="text-xs text-sub">Xoá hẳn khỏi Drive và sao lưu ZIP theo năm vẫn làm ở app cũ (phải tải ZIP trước khi xoá).</p>}
    </div>);
  }

  const [{ check, aging, active }, wait, urg] = await Promise.all([invoices(), waiting(), urgentWait()]);
  if (t === "po") {
    const rows = check.filter((c) => (!f.miss || c.miss) && (!f.q || `${c.po} ${c.cus} ${c.inv}`.toLowerCase().includes(f.q.toLowerCase())));
    return (<div className="space-y-[1vw]">{msg}
      <form className="flex flex-wrap items-center gap-2 text-sm"><input name="q" defaultValue={f.q} placeholder="Tìm PO, khách, số HĐ…" className={sm} />
        <label className="flex items-center gap-1"><input type="checkbox" name="miss" value="1" defaultChecked={!!f.miss} />Chỉ PO còn thiếu</label><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">Lọc</button>
        <span className="text-sub">{check.filter((c) => c.miss).length} PO còn thiếu chứng từ</span></form>
      <div className="glass overflow-x-auto p-4"><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">PO</th><th>Khách</th><th>Ngày giao</th><th>Thanh toán</th><th>Số HĐ</th><th>🚚 BB</th><th>🧾 HĐ</th><th>Khác</th><th>Còn thiếu</th></tr></thead>
        <tbody>{rows.map((c, i) => <tr key={i} className="border-t border-white/5"><td className="py-1.5 pr-3"><Link href={`/po?q=${encodeURIComponent(c.po)}`} className="text-electric">{c.po}</Link></td><td>{c.cus}</td><td>{c.delivered}</td><td>{c.status}</td><td>{c.inv}</td>
          <td>{c.bb}</td><td>{c.hd}</td><td>{c.other}</td><td className={c.miss ? "text-amber-300" : "text-emerald-400"}>{c.miss || "✅ Đủ"}</td></tr>)}</tbody></table></div></div>);
  }

  const q = (f.q ?? "").toUpperCase(), act = active.filter((p) => !q || String(p.po_no ?? "").toUpperCase().includes(q));
  return (<div className="space-y-[1vw]">{msg}
    {seePrice && aging.length > 0 && <details open className="glass overflow-x-auto p-4"><summary className="cursor-pointer font-semibold">📊 Tuổi nợ phải thu – {m(aging.reduce((a, r) => a + r.total, 0))} VND</summary><table className="mt-2 w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Khách</th>{BUCKET_NAMES.map((b) => <th key={b} className="pr-3 text-right">{b}</th>)}<th className="text-right">Tổng nợ</th></tr></thead>
      <tbody>{aging.map((r) => <tr key={r.cus} className="border-t border-white/5"><td className="py-1.5 pr-3">{r.cus}</td>{BUCKET_NAMES.map((b, i) => <td key={b} className={`pr-3 text-right ${i ? "text-amber-300" : ""}`}>{r[b] ? m(r[b]) : ""}</td>)}<td className="text-right font-semibold">{m(r.total)}</td></tr>)}</tbody></table></details>}
    {urg.length > 0 && <details open className="glass p-4"><summary className="cursor-pointer font-semibold">⚡ Giao gấp – chờ hàng NK về để bù HĐ ({urg.length} PO)</summary>
      <p className="mt-1 text-xs text-sub">Đã giao trước cho khách. Hàng NCC về đủ (Tracking &apos;Hàng đã về kho&apos; hoặc lưu tờ khai nhập) → tự chuyển xuống Xuất hoá đơn.</p>
      <form action={payAction}><input type="hidden" name="op" value="urgent" /><table className="mt-2 w-full text-sm"><thead className="text-left text-sub"><tr><th></th><th>PO</th><th>Khách</th><th>Ngày giao</th>{seePrice && <th className="text-right">Giá trị (VND)</th>}<th>Hàng NCC về</th><th className="text-right">Chờ (ngày)</th></tr></thead>
        <tbody>{urg.map((r) => <tr key={r.id} className="border-t border-white/5"><td><input type="checkbox" name="uid" value={r.id} /></td><td className="font-mono">{r.po}</td><td>{r.cus}</td><td>{r.day}</td>{seePrice && <td className="text-right">{m(r.amount)}</td>}<td>{r.ncc}</td><td className="text-right">{r.wait ?? ""}</td></tr>)}</tbody></table>
        <div className="mt-2 flex items-center gap-2 text-sm"><span className="text-sub">Hàng đã về nhưng chưa cập nhật? Tick PO rồi bấm</span><button className="rounded-lg bg-emerald-600/80 px-3 py-1.5">✅ Mở xuất HĐ</button></div></form></details>}
    <div className="glass p-4"><div className="font-semibold">🧾 Xuất hoá đơn cuối tháng – {wait.reduce((a, [, v]) => a + v.length, 0)} đơn đã giao chờ hoá đơn · {wait.length} khách</div>
      {!drive ? <p className="mt-2 text-sm text-amber-300">⚠️ Chưa nối Google Drive – cần GOOGLE_* trên Vercel. Tạm xuất HĐ ở app cũ.</p>
        : wait.length ? wait.map(([cus, ps]) => <form key={cus} action={invAction} className="mt-3 border-t border-white/10 pt-3">
          <b>{cus}</b> <span className="text-sm text-sub">· {ps.length} PO chờ xuất HĐ – tick PO gộp chung 1 hoá đơn</span>
          <div className="mt-2 flex flex-wrap gap-3">{ps.map((p) => <label key={p.id} className="flex items-center gap-1 text-sm"><input type="checkbox" name="id" value={p.id} defaultChecked={!rushLocked(p)} disabled={rushLocked(p)} />{p.po_no}{rushLocked(p) && <span className="text-xs text-amber-300">🔒 giao gấp, chờ NK</span>}{seePrice ? <span className="text-xs text-sub">({m(p.amount)})</span> : null}</label>)}</div>
          <div className="mt-2 flex flex-wrap gap-2"><input name="no" required placeholder="Số hoá đơn" className={sm} /><input name="day" type="date" required defaultValue={today} max={today} className={sm} />
            <input name="files" type="file" required multiple title="📎 File hoá đơn * (PDF / XML)" /><button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">🧾 Xuất HĐ</button></div>
        </form>) : <p className="mt-2 text-sm text-sub">👏 Không có đơn chờ xuất hoá đơn.</p>}</div>
    <div className="font-semibold text-sub">CẬP NHẬT THANH TOÁN</div>
    <form className="flex gap-2 text-sm"><input type="hidden" name="t" value="pay" /><input name="q" defaultValue={f.q} placeholder="Tìm số PO…" className={sm} /><button className="rounded-lg bg-electric/70 px-3 py-1 text-ink">Lọc</button></form>
    {act.length ? act.map((p) => <div key={p.id} className="glass p-3 text-sm">
      <div className="flex flex-wrap items-center gap-3"><b className="font-mono">{p.po_no}</b><span>{p.partner}</span>
        <span className="text-sub">{p.invoice_no ? `HĐ ${p.invoice_no} · hạn ${p.eta_payment}` : "🧾 Chờ xuất hoá đơn"}{seePrice ? ` · ${m(p.amount)} VND` : ""}</span><span className="text-amber-300">{p.eta_payment ? badge(p.eta_payment) : ""}</span>
        {p.invoice_no && <form action={paidAction} className="ml-auto flex items-center gap-2"><input type="hidden" name="id" value={p.id} /><input name="day" type="date" defaultValue={today} max={today} className={sm} /><button className="rounded-lg bg-emerald-600/80 px-3 py-1">✅ Đã nhận tiền</button></form>}</div>
      <details className="mt-2"><summary className="cursor-pointer text-electric">✏️ Cập nhật</summary>
        <form action={payAction} className="mt-2 flex flex-wrap items-end gap-2"><input type="hidden" name="id" value={p.id} />
          <label className="text-xs text-sub">Số Hóa Đơn<input name="inv" defaultValue={p.invoice_no ?? ""} className={`${sm} block`} /></label>
          <label className="text-xs text-sub">Ngày xuất hóa đơn<input name="inv_day" type="date" defaultValue={iso(p.invoice_date) || today} className={`${sm} block`} /></label>
          <label className="text-xs text-sub">Trạng thái<select name="st" defaultValue={p.payment_status} className={`${sm} block`}>{[INVOICE_WAIT, "Đợi thanh toán", PAID].map((o) => <option key={o}>{o}</option>)}</select></label>
          <label className="text-xs text-sub">Ngày nhận thanh toán thực tế<input name="paid_day" type="date" defaultValue={iso(p.payment_date) || today} max={today} className={`${sm} block`} /></label>
          <label className="text-xs text-sub">📎 File hoá đơn (PDF / XML) – bắt buộc khi ghi số HĐ mới<input name="files" type="file" multiple className="block" /></label>
          <button name="op" value="save" className="rounded-lg bg-electric/70 px-3 py-1.5 text-ink">💾 LƯU &amp; CẬP NHẬT</button>
          <span className="flex items-center gap-1"><input type="password" name="pw" placeholder="Mật khẩu (để xóa)" className={sm} /><button name="op" value="del" formNoValidate className="rounded-lg bg-rose-500/70 px-2 py-1 text-xs">🗑 Xóa dòng này</button></span>
        </form></details></div>) : <p className="text-sm text-emerald-400">👏 Tuyệt vời! Không còn đơn nào nợ tiền/chưa xử lý.</p>}
  </div>);
}
