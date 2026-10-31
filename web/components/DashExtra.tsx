import Link from "next/link";
import { loadTargets, targetProgress, winRate } from "@/lib/dash2";
import { parseDate } from "@/lib/dashboard";
import { dashAction } from "@/app/(app)/dash/actions";

const m = (v: number) => Math.round(v).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";
const Kpi = ({ l, v, sub }: { l: string; v: string; sub?: string }) => <div className="glass p-4"><div className="text-sm text-sub">{l}</div><div className="font-display text-2xl font-extrabold">{v}</div>{sub && <div className="text-xs text-sub">{sub}</div>}</div>;
const Bar = ({ p, t }: { p: number; t: string }) => <div><div className="mb-1 text-xs text-sub">{t}</div><div className="h-2 rounded-full bg-white/10"><div className="h-2 rounded-full bg-gradient-to-r from-electric to-cyan" style={{ width: `${Math.min(p, 100)}%` }} /></div></div>;
const BY: Record<string, ["customer" | "category" | "created_by", string]> = { kh: ["customer", "Khách hàng"], lh: ["category", "Loại hàng"], ng: ["created_by", "Người báo giá"] };

/** Phần Dashboard Streamlit còn thiếu trên web: 01 Mục tiêu doanh số · 🏢 Doanh số Kho theo pháp nhân & khách · 05 Tỷ lệ trúng báo giá (+ dọn lượt trùng). */
export default async function DashExtra({ allRev, khoList, wr = "kh", tg }: { allRev: any[]; khoList: any[]; wr?: string; tg?: string }) {
  const today = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Ho_Chi_Minh" })), year = today.getFullYear();
  const [targets, W] = await Promise.all([loadTargets(year), winRate((BY[wr] ?? BY.kh)[0])]);
  const p = targets && Object.keys(targets).length ? targetProgress(targets, allRev.map((r) => [parseDate(r.order_date), Number(r.total_price) || 0]), year, today) : null;
  const ent = new Map<string, number>(), ek = new Map<string, number>();
  for (const r of khoList) { ent.set(r.entity, (ent.get(r.entity) ?? 0) + (Number(r.total_price) || 0)); const k = `${r.entity}\u0000${r.customer}`; ek.set(k, (ek.get(k) ?? 0) + (Number(r.total_price) || 0)); }
  const tot = W.rows.reduce((a, r) => ({ bao: a.bao + r.bao, win: a.win + r.win, lost: a.lost + r.lost }), { bao: 0, win: 0, lost: 0 }), done = tot.win + tot.lost;
  return (<div id="extra" className="space-y-[1vw]">
    <section className="glass space-y-3 p-5">
      <div className="flex flex-wrap items-center gap-3"><div><div className="font-mono text-xs uppercase text-sub">01 · Mục tiêu doanh số {year}</div><div className="text-lg font-semibold">Đạt bao nhiêu % tháng &amp; năm</div><div className="text-xs text-sub">Tính theo PO khách (ngày đặt hàng)</div></div>
        <Link href={tg ? "/#extra" : "/?tg=1#extra"} className="ml-auto rounded-lg border border-white/15 px-3 py-1.5 text-sm">🎯 Đặt mục tiêu</Link></div>
      {tg && <form action={dashAction} className="space-y-2 rounded-xl border border-white/10 p-3"><input type="hidden" name="op" value="target" />
        <div className="flex flex-wrap items-end gap-2"><label className="text-xs text-sub">Năm<input name="year" type="number" defaultValue={year} className={`${sm} block w-24`} /></label>
          <label className="text-xs text-sub">Mục tiêu CẢ NĂM (VND)<input name="annual" defaultValue={targets?.[0] ? m(targets[0]) : ""} placeholder="vd 12 tỷ / 12000000000" className={`${sm} block w-56`} /></label></div>
        <div className="grid grid-cols-3 gap-2 md:grid-cols-6">{Array.from({ length: 12 }, (_, i) => <label key={i} className="text-xs text-sub">T{i + 1} đặt riêng<input name={`m${i + 1}`} defaultValue={targets?.[i + 1] ? m(targets[i + 1]) : ""} placeholder="trống = chia đều" className={`${sm} block w-full`} /></label>)}</div>
        <button className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">💾 Lưu mục tiêu</button></form>}
      {targets === null ? <p className="text-sm text-sub">Chưa bật mục tiêu doanh số: chạy lại SUPABASE_MIGRATION.sql (tạo bảng crm_sales_targets).</p>
        : !p ? <p className="text-sm text-sub">Chưa đặt mục tiêu doanh số năm {year} – bấm 🎯 Đặt mục tiêu (chỉ cần nhập số cả năm, app tự chia 12 tháng).</p>
        : <><div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Kpi l={`Tháng ${p.month}/${year} – đã đạt`} v={m(p.mA)} sub={`${p.pctMonth.toFixed(1)}% của ${m(p.mT)}`} />
            <Kpi l={`Tháng ${p.month} – còn thiếu`} v={m(p.remM)} sub={p.remM <= 0 ? "✅ Đã đạt mục tiêu tháng" : `đúng tiến độ đến hôm nay: ${m(p.mPace)}`} />
            <Kpi l={`Năm ${year} – đã đạt`} v={m(p.ytd)} sub={`${p.pctYear.toFixed(1)}% của ${m(p.annual)}`} />
            <Kpi l={`Năm ${year} – còn thiếu`} v={m(p.remY)} sub={p.remY <= 0 ? "✅ Đã đạt mục tiêu năm" : `cần ~${m(p.need)}/tháng × ${p.left} tháng`} /></div>
          <div className="grid gap-3 md:grid-cols-2"><Bar p={p.pctMonth} t={`Tháng ${p.month}: ${p.pctMonth.toFixed(1)}%`} /><Bar p={p.pctYear} t={`Năm ${year}: ${p.pctYear.toFixed(1)}%`} /></div>
          {p.remY > 0 && p.left > 0 && <p className="text-xs text-sub">{p.diff >= 0 ? `📈 Đang NHANH hơn tiến độ ${m(p.diff)}` : `📉 Đang CHẬM hơn tiến độ ${m(-p.diff)}`} (đúng tiến độ thì đến hôm nay phải đạt {m(p.pace)}).</p>}
          <details><summary className="cursor-pointer text-sm">📊 Doanh số từng tháng so với mục tiêu</summary><table className="mt-2 w-full text-sm"><thead className="text-left text-sub"><tr><th>Tháng</th><th className="text-right">Đã đạt</th><th className="text-right">Mục tiêu</th><th className="text-right">%</th></tr></thead>
            <tbody>{p.rows.map((r) => <tr key={r.m} className="border-t border-white/5"><td>T{String(r.m).padStart(2, "0")}</td><td className="text-right">{m(r.a)}</td><td className="text-right">{m(r.t)}</td><td className="text-right">{r.p.toFixed(1)}%</td></tr>)}</tbody></table></details></>}
    </section>
    {khoList.length > 0 && <details className="glass p-5"><summary className="cursor-pointer font-semibold">🏢 Doanh số từ Kho theo pháp nhân &amp; khách ({khoList.length} dòng)</summary>
      <p className="mt-1 text-xs text-sub">Luật (PO không qua quy trình báo giá): mã HEV không IMV CODE → HANSOL · HEV + IMV CODE → IMARKET · DRT chia đều các công ty Dreamtech trong Master data · &apos;OLP-DRT&apos;, &apos;CSG-DRT&apos;, &apos;NEXGA-AJAX&apos; = pháp nhân + khách; khách nhiều xưởng → chia đều.</p>
      <div className="mt-2 grid gap-4 md:grid-cols-[1fr_2fr]"><table className="text-sm"><thead className="text-left text-sub"><tr><th>Pháp nhân</th><th className="text-right">Doanh số</th></tr></thead><tbody>{[...ent.entries()].sort().map(([e, v]) => <tr key={e} className="border-t border-white/5"><td>{e}</td><td className="text-right">{m(v)}</td></tr>)}</tbody></table>
        <table className="text-sm"><thead className="text-left text-sub"><tr><th>Pháp nhân</th><th>Khách hàng</th><th className="text-right">Doanh số</th></tr></thead><tbody>{[...ek.entries()].map(([k, v]) => [...k.split("\u0000"), v] as [string, string, number]).sort((a, b) => a[0].localeCompare(b[0]) || b[2] - a[2]).map(([e, c, v]) => <tr key={e + c} className="border-t border-white/5"><td>{e}</td><td>{c}</td><td className="text-right">{m(v)}</td></tr>)}</tbody></table></div></details>}
    <section className="glass space-y-3 p-5">
      <div className="flex flex-wrap items-center gap-3"><div><div className="font-mono text-xs uppercase text-sub">05 · Tỷ lệ trúng báo giá</div><div className="text-lg font-semibold">Báo giá → PO</div></div>
        <div className="ml-auto flex gap-1">{Object.entries(BY).map(([k, [, l]]) => <Link key={k} href={`/?wr=${k}#extra`} className={`rounded-full px-3 py-1 text-sm ${k === wr ? "bg-electric/40" : "border border-white/10 text-sub"}`}>{l}</Link>)}</div></div>
      <details><summary className="cursor-pointer text-sm">🧹 Dọn lượt trùng tỷ lệ trúng ({W.dups.length})</summary>
        <p className="text-xs text-sub">Cùng khách, báo giá, PO, mặt hàng, số lượng và giá trị chỉ tính một lượt. Loại khỏi thống kê giữ nguyên lịch sử báo giá, PO và doanh số.</p>
        {W.dups.length ? <form action={dashAction} className="mt-2"><input type="hidden" name="op" value="excl" /><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th></th><th>ID</th><th>Khách</th><th>Báo giá</th><th>PO</th><th>Mã hàng</th><th className="text-right">Giá trị</th><th>Giữ ID</th></tr></thead>
          <tbody>{W.dups.map((r) => { const id = r.winrate_row_id ?? r.id; return <tr key={id} className="border-t border-white/5"><td><input type="checkbox" name="wid" value={id} defaultChecked /></td><td>{id}</td><td>{r.customer}</td><td>{r.quote_no}</td><td>{r._po}</td><td>{r.item_code}</td><td className="text-right">{m(Number(r.total_price_vnd) || 0)}</td><td>{r._kept}</td></tr>; })}</tbody></table>
          <button className="mt-2 rounded-lg bg-rose-500/70 px-3 py-1.5 text-sm">🗑 Loại lượt trùng</button></form> : <p className="text-sm text-sub">Không có lượt trùng cần dọn.</p>}
        {W.excl.length > 0 && <form action={dashAction} className="mt-2 flex flex-wrap items-center gap-2 text-sm"><input type="hidden" name="op" value="restore" /><span className="text-sub">Khôi phục lượt đã loại:</span>
          {W.excl.map((r) => { const id = r.winrate_row_id ?? r.id; return <label key={id} className="flex items-center gap-1"><input type="checkbox" name="wid" value={id} />{id}</label>; })}<button className="rounded-lg border border-white/15 px-2 py-1">↩ Khôi phục lượt thống kê</button></form>}</details>
      {W.rows.length ? <><div className="grid grid-cols-2 gap-3 md:grid-cols-4"><Kpi l="Item đã báo" v={tot.bao.toLocaleString("vi-VN")} /><Kpi l="Trúng" v={tot.win.toLocaleString("vi-VN")} /><Kpi l="Trượt" v={tot.lost.toLocaleString("vi-VN")} /><Kpi l="Tỷ lệ trúng" v={done ? `${((tot.win / done) * 100).toFixed(1)}%` : "–"} /></div>
        <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th>{(BY[wr] ?? BY.kh)[1]}</th><th className="text-right">Báo</th><th className="text-right">Trúng</th><th className="text-right">Trượt</th><th className="text-right">Chờ PO</th><th className="text-right">Giá trị trúng</th><th>Tỷ lệ trúng</th></tr></thead>
          <tbody>{W.rows.slice(0, 50).map((r) => <tr key={r.g} className="border-t border-white/5"><td>{r.g}</td><td className="text-right">{r.bao}</td><td className="text-right">{r.win}</td><td className="text-right">{r.lost}</td><td className="text-right">{r.wait}</td><td className="text-right">{m(r.val)}</td>
            <td className="w-40">{r.rate == null ? "" : <Bar p={r.rate} t={`${r.rate.toFixed(1)}%`} />}</td></tr>)}</tbody></table></div>
        {W.lost.length > 0 && <p className="text-xs text-sub">Lý do trượt: {W.lost.map(([k, v]) => `${k} ${v}`).join(" · ")}</p>}</> : <p className="text-sm text-sub">Chưa có báo giá nào.</p>}
    </section>
  </div>);
}
