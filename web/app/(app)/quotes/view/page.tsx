import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import { calcLine } from "@/lib/quoteCalc";
import { itemKey, loadQuote, outcomesFor, LOST_REASONS } from "@/lib/quoteSave";
import NoAccess from "@/components/NoAccess";
import PrintButton from "@/components/PrintButton";
import { resultAction } from "./actions";
import { CUSTOMS_PROVIDERS, LOGO_OPTS } from "@/lib/poLogo";
import { quoteForm } from "@/lib/quoteForm";
import { ENTITY_INFO } from "@/lib/quoteCalc";

export const dynamic = "force-dynamic";
const n0 = (v: number) => Math.round(v).toLocaleString("vi-VN");

export default async function ViewQuote({ searchParams: f }: { searchParams: { no?: string; c?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Báo giá")) return <NoAccess page="Báo giá" />;
  const q = f.no ? await loadQuote(f.no, f.c ?? "") : null;
  if (!q) return <div className="glass mt-6 p-6 text-sub">Không tìm thấy báo giá. <Link href="/quotes" className="text-cyan">← Lịch sử báo giá</Link></div>;
  const [custs, outs] = await Promise.all([fetchAll("crm_customers").catch(() => []), outcomesFor(q.quoteNo, q.customer)]);
  const cu = custs.find((c) => String(c.short_name ?? "").trim() === q.customer);
  const rows = q.lines.map((l) => ({ l, c: calcLine(l, q.params), o: outs[itemKey(l.code, l.name, l.specs)] }));
  const total = rows.reduce((a, r) => a + r.c.total, 0), today = new Date().toLocaleDateString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
  // Tờ báo giá = đúng form Excel của pháp nhân (Master data > Template), cùng bộ điền với 📊 Xuất Excel
  let form = "", formErr = "";
  try { form = await (await quoteForm(q, u.full_name, "html")).text(); } catch (e: any) { formErr = e?.message ?? String(e); }
  const enc = (v: string) => encodeURIComponent(v), po = canPage(u.role, "Quản lý PO");
  return (
    <div className="space-y-[1vw]">
      <div className="flex flex-wrap items-center gap-2 print:hidden">
        <Link href="/quotes" className="text-sm text-sub hover:text-ink">← Lịch sử báo giá</Link>
        <Link href={`/quotes/new?open=${enc(q.quoteNo)}&c=${enc(q.customer)}`} className="ml-auto rounded-xl border border-white/15 px-4 py-2 text-sm">✏️ Sửa</Link>
        <a href={`/api/quote-xlsx?no=${enc(q.quoteNo)}&c=${enc(q.customer)}`} className="rounded-xl border border-white/15 px-4 py-2 text-sm">📊 Xuất Excel (form pháp nhân)</a>
        <PrintButton />
      </div>
      {f.ok && <div className="glass p-3 text-ok print:hidden">✅ {f.ok}</div>}
      {f.err && <div className="glass p-3 text-bad print:hidden">⚠️ {f.err}</div>}
      {/* Bản gửi khách: nền trắng, không có giá vốn / lãi */}
      {form ? <article id="quote-sheet" className="overflow-x-auto rounded-2xl bg-white p-6 font-[Arial] text-[13px] text-black shadow-xl print:overflow-visible print:rounded-none print:p-0 print:shadow-none" dangerouslySetInnerHTML={{ __html: form }} />
      : <>{formErr && <div className="glass p-3 text-sm text-warn print:hidden">⚠️ Chưa tạo được tờ theo form pháp nhân ({formErr}). Đang hiện bản tạm.</div>}
      <article id="quote-sheet" className="rounded-2xl bg-white p-8 text-[13px] text-slate-900 shadow-xl print:rounded-none print:p-0 print:shadow-none">
        <header className="flex items-start justify-between border-b-2 border-slate-800 pb-3">
          {(() => { const e = ENTITY_INFO[q.entity || "APL"] ?? ENTITY_INFO.APL; return <div className="max-w-[60%]"><div className="text-lg font-extrabold">{e.name}</div><div className="text-slate-600">{e.addr}</div><div className="text-slate-600">{e.contact}</div></div>; })()}
          <div className="text-right"><div className="text-2xl font-extrabold tracking-wide">BÁO GIÁ / QUOTATION</div><div>Số: <b>{q.quoteNo}</b></div><div>Ngày: {q.date || today}</div></div>
        </header>
        <section className="my-4 grid grid-cols-2 gap-4">
          <div><div className="text-slate-500">Kính gửi / To</div><div className="font-semibold">{cu?.eng_name || cu?.vn_name || q.customer}</div>{cu?.address && <div>{cu.address}</div>}</div>
          <div className="text-right"><div className="text-slate-500">Người lập / Prepared by</div><div className="font-semibold">{u.full_name}</div></div>
        </section>
        <table className="w-full border-collapse">
          <thead><tr className="bg-slate-800 text-white">{["No", "Mã hàng / Code", "Tên hàng / Description", "Specs", "ĐVT", "SL", "Đơn giá (VND)", "Thành tiền (VND)", "Leadtime"].map((h) => <th key={h} className="border border-slate-700 px-2 py-1.5 text-left">{h}</th>)}</tr></thead>
          <tbody>{rows.map(({ l, c }, i) => <tr key={i} className="align-top odd:bg-slate-50">
            <td className="border px-2 py-1">{i + 1}</td><td className="border px-2 py-1 font-mono">{l.code}</td><td className="border px-2 py-1">{l.name}</td><td className="border px-2 py-1">{l.specs}</td>
            <td className="border px-2 py-1">{l.unit}</td><td className="border px-2 py-1 text-right">{c.qty.toLocaleString("vi-VN")}</td><td className="border px-2 py-1 text-right">{n0(c.unit)}</td>
            <td className="border px-2 py-1 text-right">{n0(c.total)}</td><td className="border px-2 py-1">{l.leadtime}</td></tr>)}</tbody>
          <tfoot><tr className="font-bold"><td colSpan={7} className="border px-2 py-1.5 text-right">Tổng cộng (chưa VAT) / Total (excl. VAT)</td><td className="border px-2 py-1.5 text-right">{n0(total)}</td><td className="border" /></tr></tfoot>
        </table>
        <ul className="mt-4 list-disc pl-5 text-slate-700">
          <li>Giá chưa bao gồm thuế VAT. / Prices exclude VAT.</li>
          {q.warranty && <li>Bảo hành / Warranty: {q.warranty}</li>}
          <li>Hiệu lực báo giá: 30 ngày. / Validity: 30 days.</li>
        </ul>
      </article></>}
      <form key={`${f.ok ?? ""}${f.err ?? ""}`} action={resultAction} className="glass space-y-3 p-4 print:hidden">
        <div className="font-semibold">Kết quả báo giá <span className="text-sm font-normal text-sub">– tick item khách đặt / trượt</span></div>
        <input type="hidden" name="no" value={q.quoteNo} /><input type="hidden" name="c" value={q.customer} />
        <div className="space-y-1 text-sm">{rows.map(({ l, o }, i) => <label key={i} className="flex items-center gap-2">
          <input type="checkbox" name="it" value={i} defaultChecked={!o?.status} />
          <span className="font-mono">{l.code}</span><span className="text-sub">{l.name}</span>
          <span className={`ml-auto text-xs ${o?.status === "won" ? "text-ok" : o?.status === "lost" ? "text-bad" : "text-sub"}`}>{o?.status === "won" ? `✅ Trúng · PO ${o.po_no}` : o?.status === "lost" ? `❌ Trượt · ${o.reason}${o.note ? ` · ${o.note}` : ""}` : "⏳ Chưa có PO"}</span></label>)}</div>
        <div className="flex flex-wrap items-end gap-2 text-sm">
          <label className="text-sub">Số PO khách<input name="po" className="mt-1 block rounded-lg border border-white/10 bg-midnight/60 px-3 py-1.5 text-ink" /></label>
          {po && <><input name="files" type="file" multiple title="File PO khách (tuỳ chọn) → kho chứng từ" className="w-48 text-xs" />
            {([["logo", "Logo", LOGO_OPTS], ["customs", "Khai báo", CUSTOMS_PROVIDERS]] as const).map(([n, l, o]) => <label key={n} className="text-sub">{l}
              <select name={n} className="mt-1 block rounded-lg border border-white/10 bg-midnight/60 px-2 py-1.5 text-ink"><option value="" />{o.map((x) => <option key={x}>{x}</option>)}</select></label>)}
            <label className="text-sub"><input type="checkbox" name="sales" value="1" /> Chỉ lưu doanh số (không đặt NCC)</label></>}
          <button name="kind" value="won" className="rounded-lg bg-ok/80 px-4 py-1.5 font-semibold text-midnight">✅ Trúng PO</button>
        </div>
        <div className="flex flex-wrap items-end gap-2 text-sm">
          <label className="text-sub">Lý do trượt<select name="reason" className="mt-1 block rounded-lg border border-white/10 bg-midnight/60 px-3 py-1.5 text-ink">{LOST_REASONS.map((r) => <option key={r}>{r}</option>)}</select></label>
          <label className="text-sub">Ghi chú<input name="note" className="mt-1 block rounded-lg border border-white/10 bg-midnight/60 px-3 py-1.5 text-ink" /></label>
          <button name="kind" value="lost" className="rounded-lg bg-bad/80 px-4 py-1.5 font-semibold">❌ Trượt</button>
        </div>
        <p className="text-xs text-sub">{po ? "Trúng PO = lưu PO khách + tách PO từng NCC + chi phí + tracking + đánh dấu TRÚNG cho item đã tick." : "Trúng PO = đánh dấu TRÚNG cho item đã tick."} Sửa SL/giá thì bấm ✏️ Sửa trước.</p>
      </form>
    </div>
  );
}
