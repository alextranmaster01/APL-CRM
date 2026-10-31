"use client";
import { useEffect, useMemo, useState, useTransition } from "react";
import { calcLine, DEFAULT_PARAMS, emptyLine, entityQuoteNo, ENTITIES, Line, Params, applyTarget } from "@/lib/quoteCalc";
import { parsePaste } from "@/lib/pasteRows";
import { saveQuoteAction, suggestNoAction, lookupKho, linkCustAction } from "@/app/(app)/quotes/new/actions";

const n0 = (v: number) => Math.round(v).toLocaleString("vi-VN");
const inp = "w-full rounded-lg border border-white/10 bg-midnight/60 px-2 py-1.5 outline-none focus:border-cyan";
const DRAFT = "apl_quote_draft";
const WARRANTY_OPTS = ["N/A", "03 tháng", "06 tháng", "12 tháng", "24 tháng"], WARRANTY_DEFAULT = "12 tháng", OTHER = "Khác (tự điền)…";
const COLS: [keyof Line, string, string][] = [["code", "Mã hàng", "w-36"], ["code2", "Mã nội bộ KH", "w-32"], ["name", "Tên hàng", "w-40"], ["specs", "Specs", "w-52"], ["qty", "SL", "w-16"],
  ["rmb", "Mua RMB", "w-24"], ["buyVnd", "Mua VND", "w-28"], ["ap", "AP VND", "w-28"], ["price", "Giá bán VND", "w-28"], ["supplier", "NCC", "w-28"], ["leadtime", "Leadtime", "w-24"]];

type Init = { customer: string; quoteNo: string; entity: string; warranty: string; params: Params; lines: Line[]; service?: boolean } | null;
export default function QuoteEditor({ customers, defaultRate, seeCost, init }: { customers: string[]; defaultRate: number; seeCost: boolean; init: Init }) {
  const [customer, setCustomer] = useState(""), [entity, setEntity] = useState(""), [quoteNo, setQuoteNo] = useState(""), [warranty, setWarranty] = useState(WARRANTY_DEFAULT);
  const [params, setParams] = useState<Params>({ ...DEFAULT_PARAMS, rate: defaultRate });
  const [lines, setLines] = useState<Line[]>([emptyLine()]);
  const [service, setService] = useState(false), [target, setTarget] = useState("15"), [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null), [pending, start] = useTransition();
  const [paste, setPaste] = useState<string | null>(null);
  const [look, setLook] = useState<{ i: number; rows: any[] } | null>(null);
  const [ver, setVer] = useState(0), [wOther, setWOther] = useState(false);   // bảo hành "Khác" -> ô tự điền   // đổi khi nạp báo giá cũ / nháp -> ô cấu hình hiện đúng số đã lưu

  // Nháp tự lưu trong trình duyệt (mất mạng / tải lại trang không mất bảng)
  useEffect(() => { if (init) { setCustomer(init.customer); setEntity(init.entity); setQuoteNo(init.quoteNo); setWarranty(init.warranty || WARRANTY_DEFAULT); setService(!!init.service);
    setParams({ ...DEFAULT_PARAMS, ...init.params, rate: init.params.rate || defaultRate }); setLines(init.lines.length ? init.lines : [emptyLine()]); setVer((v) => v + 1); return; }
    try { const d = JSON.parse(localStorage.getItem(DRAFT) || "null"); if (d?.lines?.length) { setCustomer(d.customer ?? ""); setEntity(d.entity ?? ""); setQuoteNo(d.quoteNo ?? ""); setWarranty(d.warranty || WARRANTY_DEFAULT); setService(!!d.service); setParams({ ...DEFAULT_PARAMS, ...d.params }); setLines(d.lines); setVer((v) => v + 1); } } catch {} }, [init, defaultRate]);
  useEffect(() => { try { localStorage.setItem(DRAFT, JSON.stringify({ customer, entity, quoteNo, warranty, service, params, lines })); } catch {} }, [customer, entity, quoteNo, warranty, service, params, lines]);

  const calc = useMemo(() => lines.map((l) => calcLine(l, params)), [lines, params]);
  const tot = calc.reduce((a, c) => ({ total: a.total + c.total, profit: a.profit + c.profit, cost: a.cost + c.btotal }), { total: 0, profit: 0, cost: 0 });
  const summary = ([["rate", "Tỷ giá", ""], ["tax", "Thuế NK", "%"], ["vat", "VAT", "%"], ["end", "End user", "%"], ["buy", "Buyer", "%"], ["pay", "Payback", "%"], ["mgmt", "Quản lý", "%"], ["trans", "Vận chuyển", ""]] as [keyof Params, string, string][])
    .filter(([k]) => params[k]).map(([k, l, u]) => `${l} ${params[k].toLocaleString("vi-VN")}${u}`).join(" · ");
  const set = (i: number, k: keyof Line, v: string) => setLines((ls) => ls.map((l, j) => (j === i ? { ...l, [k]: v } : l)));
  const P = (k: keyof Params, v: string) => setParams((p) => ({ ...p, [k]: Number(v.replace(/[^\d.]/g, "")) || 0 }));
  const applyMargin = () => { let fail = 0;
    setLines(lines.map((l) => { if (!(l.code || l.name || l.specs)) return l; const r = applyTarget(l, params, Number(target) || 0); if (!r) { fail++; return l; }
      return { ...l, ap: String(r.ap), ...(r.price != null ? { price: String(r.price) } : {}) }; }));
    setMsg(fail ? { ok: false, t: `${fail} dòng không đạt được % mục tiêu (thiếu giá vốn hoặc giá bán quá thấp).` } : { ok: true, t: `Đã tính giá theo LN ${target}% (dòng có giá bán: giữ giá, tính AP).` }); };
  const save = () => start(async () => {
    setMsg(null);
    const typed = quoteNo.trim() || (await suggestNoAction());   // để trống -> tự sinh số BGyymmdd-NN
    const no = entity ? entityQuoteNo(entity, typed) : typed;
    const r = await saveQuoteAction({ customer, quoteNo: no, entity, warranty, params, service, lines: service ? lines.map((l) => ({ ...l, category: l.category || "Service" })) : lines });
    if (!r.ok) return setMsg({ ok: false, t: (r as any).msg });
    const x = r as any; setQuoteNo(x.no);
    setMsg({ ok: true, t: x.status === "same" ? `Báo giá ${x.no} không đổi so với bản mới nhất – không lưu thêm.` : x.status === "rev" ? `Đã lưu bản sửa đổi ${x.no} (${x.n} dòng).` : `Đã lưu báo giá ${x.no} (${x.n} dòng).` });
  });
  // Chọn khách / thêm dòng -> tự điền mã nội bộ KH + NCC từ Kho của khách (chỉ ô trống)
  const link = (ls: Line[], cust = customer) => { if (!customers.includes(cust) || !ls.some((l) => l.code || l.code2)) return;
    start(async () => { const r = await linkCustAction(ls, cust); if (r.n) { setLines((cur) => (cur.length === r.lines.length ? r.lines.map((l, i) => ({ ...cur[i], code: cur[i].code || l.code, code2: cur[i].code2 || l.code2, supplier: cur[i].supplier || l.supplier })) : cur));
      setMsg({ ok: true, t: `Đã tự điền mã nội bộ KH / NCC cho ${r.n} dòng (từ Kho của ${cust}).` }); } }); };
  const lookup = (i: number) => start(async () => setLook({ i, rows: await lookupKho([lines[i].code, lines[i].name, lines[i].specs].filter(Boolean).join(" ").slice(0, 60)) }));
  const pick = (i: number, k: any) => { setLines((ls) => ls.map((l, j) => (j === i ? { ...l, code: l.code || k.code, name: l.name || k.name, specs: l.specs || k.specs, supplier: k.sup,
    rmb: k.rmb ? String(k.rmb) : l.rmb, buyVnd: !k.rmb && k.vnd ? String(k.vnd) : l.buyVnd, rate: k.rmb && k.vnd ? String(Math.round(k.vnd / k.rmb)) : l.rate } : l))); setLook(null); };

  return (
    <div className="space-y-[1vw]">
      <div className="flex gap-2">{["🆕 Hàng mới", "🔧 Sửa chữa & Dịch vụ"].map((t, i) => <button key={t} type="button" onClick={() => setService(!!i)}
        className={`rounded-lg px-3 py-1.5 text-sm ${service === !!i ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{t}</button>)}
        {service && <span className="self-center text-xs text-sub">Thêm từng hạng mục (nhân công, vật tư, dịch vụ…) và tự nhập giá vốn VND.</span>}</div>
      <div className="glass grid gap-3 p-4 md:grid-cols-5">
        <label className="text-sm text-sub">Khách hàng *<input list="custs" value={customer} onChange={(e) => { setCustomer(e.target.value); link(lines, e.target.value); }} className={`${inp} mt-1 text-ink`} /><datalist id="custs">{customers.map((c) => <option key={c} value={c} />)}</datalist></label>
        <label className="text-sm text-sub">Pháp nhân<select value={entity} onChange={(e) => setEntity(e.target.value)} className={`${inp} mt-1 text-ink`}><option value="">(không)</option>{ENTITIES.map((e) => <option key={e}>{e}</option>)}</select></label>
        <label className="text-sm text-sub md:col-span-2">Số báo giá<input value={quoteNo} onChange={(e) => setQuoteNo(e.target.value)} placeholder="Để trống = tự sinh số khi lưu" className={`${inp} mt-1 text-ink`} />
          {entity && quoteNo && <span className="text-xs">Sẽ lưu: {entityQuoteNo(entity, quoteNo)}</span>}</label>
        <label className="text-sm text-sub">Bảo hành<select value={wOther || !WARRANTY_OPTS.includes(warranty) ? OTHER : warranty} onChange={(e) => { const v = e.target.value, o = v === OTHER; setWOther(o); setWarranty(o ? "" : v); }} className={`${inp} mt-1 text-ink`}>{[...WARRANTY_OPTS, OTHER].map((w) => <option key={w}>{w}</option>)}</select>
          {(wOther || !WARRANTY_OPTS.includes(warranty)) && <input autoFocus value={warranty} onChange={(e) => setWarranty(e.target.value)} placeholder="Nhập nội dung bảo hành" className={`${inp} mt-1 text-ink`} />}</label>
      </div>
      <details className="glass p-4">
        <summary className="cursor-pointer font-semibold">⚙️ Cấu hình chi phí <span className="ml-2 text-sm font-normal text-sub">{summary || "chưa đặt (bấm để mở)"}</span></summary>
        <div key={ver} className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-5 xl:grid-cols-10">
          {([["end", "End user %"], ["buy", "Buyer %"], ["pay", "Payback %"], ["mgmt", "Quản lý %"], ["tax", "Thuế NK %"], ["vat", "VAT chi phí %"], ["trans", "Vận chuyển/dòng"], ["rate", "Tỷ giá RMB"], ["round_step", "Làm tròn giá"]] as [keyof Params, string][]).map(([k, l]) => (
            <label key={k} className="text-xs text-sub">{l}{k === "vat" ? <select value={params.vat} onChange={(e) => P("vat", e.target.value)} className={`${inp} mt-1 text-ink`}>{[0, 8, 10].map((v) => <option key={v} value={v}>{v}%</option>)}</select>
              : k === "round_step" ? <select value={params.round_step} onChange={(e) => P("round_step", e.target.value)} className={`${inp} mt-1 text-ink`}>{[0, 100, 1000, 10000].map((v) => <option key={v} value={v}>{v ? `lên ${v.toLocaleString("vi-VN")}` : "không"}</option>)}</select>
              : <input defaultValue={params[k] || ""} onChange={(e) => P(k, e.target.value)} className={`${inp} mt-1 text-ink`} />}</label>))}
          <label className="text-xs text-sub">% lãi mục tiêu<div className="mt-1 flex gap-1"><input value={target} onChange={(e) => setTarget(e.target.value)} className={`${inp} text-ink`} /><button type="button" onClick={applyMargin} className="rounded-lg bg-electric/70 px-2 text-ink" title="Dòng có giá bán: giữ giá, tính AP. Chưa có giá: AP = giá bán tính từ giá vốn">Áp</button></div></label>
        </div>
      </details>
      <div className="glass overflow-x-auto p-3">
        <table className="text-sm">
          <thead className="text-left text-sub"><tr><th className="px-1">#</th>{COLS.map(([k, l, w]) => (seeCost || !["rmb", "buyVnd"].includes(k)) && <th key={k} className={`px-1 ${w}`}>{l}</th>)}
            <th className="px-1 text-right">Thành tiền</th>{seeCost && <><th className="px-1 text-right">Lãi</th><th className="px-1 text-right">%</th></>}<th className="px-1">Cảnh báo</th><th></th></tr></thead>
          <tbody>{lines.map((l, i) => { const c = calc[i]; return (
            <tr key={i} className="border-t border-white/5 align-top">
              <td className="px-1 py-1.5 text-sub">{i + 1}</td>
              {COLS.map(([k, , w]) => (seeCost || !["rmb", "buyVnd"].includes(k)) && <td key={k} className={`px-1 py-1 ${w}`}><input value={l[k] ?? ""} onChange={(e) => set(i, k, e.target.value)} className={inp}
                placeholder={k === "buyVnd" && c.rmb > 0 ? n0(c.buy) : undefined} /></td>)}
              <td className="px-1 py-2 text-right">{n0(c.total)}</td>
              {seeCost && <><td className={`px-1 py-2 text-right ${c.profit < 0 ? "text-bad" : "text-ok"}`}>{n0(c.profit)}</td><td className="px-1 py-2 text-right">{c.pct.toFixed(1)}</td></>}
              <td className="max-w-[16ch] px-1 py-2 text-xs text-warn">{c.warn.join(" · ")}</td>
              <td className="whitespace-nowrap px-1 py-1">
                {seeCost && <button type="button" title="Tra giá mua trong Kho" onClick={() => lookup(i)} className="px-1">🔎</button>}
                <button type="button" title="Xóa dòng" onClick={() => setLines((ls) => (ls.length > 1 ? ls.filter((_, j) => j !== i) : [emptyLine()]))} className="px-1 text-bad">✕</button></td>
            </tr>); })}</tbody>
        </table>
        {look && <div className="mt-2 rounded-xl border border-cyan/40 p-2 text-sm"><div className="mb-1 flex"><b>Kho cho dòng {look.i + 1}</b><button onClick={() => setLook(null)} className="ml-auto text-sub">Đóng</button></div>
          {look.rows.length ? look.rows.map((k, j) => <button key={j} onClick={() => pick(look.i, k)} className="flex w-full gap-3 rounded px-2 py-1 text-left hover:bg-white/5">
            <span className="font-mono">{k.code}</span><span className="truncate text-sub">{k.name} {k.specs}</span><span className="ml-auto whitespace-nowrap">{k.sup} · {k.rmb ? `${k.rmb} RMB` : `${n0(k.vnd)} VND`} · {k.d}</span></button>)
            : <div className="text-sub">Không thấy trong Kho.</div>}</div>}
        <div className="mt-2 flex gap-2"><button type="button" onClick={() => setLines((ls) => [...ls, emptyLine()])} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">＋ Thêm dòng</button>
          <button type="button" onClick={() => setPaste(paste == null ? "" : null)} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">📋 Dán từ Excel / RFQ</button>
          <label className="cursor-pointer rounded-lg border border-white/15 px-3 py-1.5 text-sm">📂 Nhập file .xlsx<input type="file" accept=".xlsx,.xls,.csv" hidden onChange={async (e) => {
            const f = e.target.files?.[0]; e.target.value = ""; if (!f) return; const X = await import("xlsx");
            const wb = X.read(await f.arrayBuffer()); const add = parsePaste(X.utils.sheet_to_csv(wb.Sheets[wb.SheetNames[0]], { FS: "\t", blankrows: false }));
            if (!add.length) return setMsg({ ok: false, t: "File không có dòng hợp lệ." });
            const nl = [...lines.filter((l) => l.code || l.name || l.specs), ...add]; setLines(nl); setMsg({ ok: true, t: `Đã nhập ${add.length} dòng từ ${f.name}.` }); link(nl); }} /></label></div>
        {paste != null && <div className="mt-2 space-y-2 rounded-xl border border-cyan/40 p-3 text-sm">
          <div className="text-sub">Copy các ô trong Excel (có hoặc không dòng tiêu đề) rồi dán vào đây. Không có tiêu đề thì thứ tự cột: Mã | Tên | Specs | SL | ĐVT.</div>
          <textarea value={paste} onChange={(e) => setPaste(e.target.value)} rows={6} className={`${inp} font-mono text-xs`} />
          <button type="button" onClick={() => { const add = parsePaste(paste); if (!add.length) return setMsg({ ok: false, t: "Không đọc được dòng nào." });
            const nl = [...lines.filter((l) => l.code || l.name || l.specs), ...add]; setLines(nl); setPaste(null); setMsg({ ok: true, t: `Đã thêm ${add.length} dòng.` }); link(nl); }}
            className="rounded-lg bg-electric/70 px-3 py-1.5">Thêm vào bảng</button></div>}
      </div>
      <div className="glass flex flex-wrap items-center gap-6 p-4">
        <div><div className="text-xs text-sub">Tổng giá bán</div><div className="font-display text-2xl font-extrabold">{n0(tot.total)} ₫</div></div>
        {seeCost && <><div><div className="text-xs text-sub">Lãi</div><div className={`font-display text-2xl font-extrabold ${tot.profit < 0 ? "text-bad" : "text-ok"}`}>{n0(tot.profit)} ₫</div></div>
          <div><div className="text-xs text-sub">% lãi</div><div className="font-display text-2xl font-extrabold">{tot.total ? ((tot.profit / tot.total) * 100).toFixed(1) : "0"}%</div></div></>}
        <div className="ml-auto flex gap-2">
          <button type="button" onClick={() => { if (confirm("Xóa bảng đang làm?")) { setLines([emptyLine()]); setQuoteNo(""); setCustomer(""); setEntity(""); setWarranty(WARRANTY_DEFAULT); setWOther(false); setService(false); setMsg(null); } }} className="rounded-xl border border-white/15 px-4 py-2">↺ Làm mới</button>
          <button type="button" disabled={pending} onClick={save} className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-50">{pending ? "Đang lưu…" : "💾 Lưu lịch sử"}</button></div>
        {msg && <div className={`w-full ${msg.ok ? "text-ok" : "text-bad"}`}>{msg.ok ? "✅ " : "⚠️ "}{msg.t}{msg.ok && /lưu|không đổi/.test(msg.t) && <a href={`/quotes/view?no=${encodeURIComponent(quoteNo)}&c=${encodeURIComponent(customer)}`} className="ml-3 text-cyan underline">👁 Xem / in PDF</a>}</div>}
        <p className="w-full text-xs text-sub">Bản in theo mẫu riêng từng pháp nhân (Excel/PDF đóng dấu) vẫn dùng app hiện tại; báo giá lưu ở đây mở được bên đó.</p>
      </div>
    </div>
  );
}
