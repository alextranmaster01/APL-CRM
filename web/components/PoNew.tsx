"use client";
import { useEffect, useMemo, useRef, useState, useTransition } from "react";
import { calcLine, DEFAULT_PARAMS, pctStr, type Line } from "@/lib/quoteCalc";
import type { PoLine } from "@/lib/poSave";
import { toFloat } from "@/lib/num";
import { CUSTOMS_PROVIDERS, LOGO_OPTS, missingLogoDecl } from "@/lib/poLogo";
import { poDefaultsAction, poLoadAction, poOpenAction, poSaveAction, poSaveBatchAction, type Cfg, type Money, type PoBatch, type PoRow } from "@/app/(app)/pom/newActions";

// ☰ Nhập PO mới – giống Streamlit: Số PO (tạo số tạm) · Khách · Ngày PO · Upload PO · ⚙️ Cấu hình chi phí · 🚀 Tải PO & Load Lịch Sử
// -> bảng PO (cột như cols_show) -> Ghi đè · ✅ XÁC NHẬN PO · 💰 Chỉ lưu doanh số · 🏭 Đặt hàng NCC.
const CATS = ["Machine", "Spare part", "Service", "Solution", "Consumable", "Khác"];
const inp = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1.5 outline-none focus:border-cyan";
const v0 = (n: number) => Math.round(n).toLocaleString("vi-VN"), r2 = (n: number) => n.toLocaleString("vi-VN", { maximumFractionDigits: 2 });
type R = PoRow & Money & { tick: boolean; manual?: string[] };
const f = (v: any) => toFloat(v);   // parse_number như Streamlit: '1.200.000' = 1,2 triệu, '12,5' = 12.5
const MK: Record<string, keyof Money> = { endV: "mEnd", buyerV: "mBuyer", taxV: "mTax", vatV: "mVat", mgmtV: "mMgmt", payV: "mPay" };
/** po_line_calc (Streamlit #138): dòng có cấu hình báo giá -> tính đúng công thức Báo giá (quote_calculate): công thức AP/Unit của dòng báo giá,
 *  % End user/Buyer/Quản lý/Payback (cả % riêng dòng), Thuế NK %, VAT %, round_step; tiền chi phí gõ tay (manual) giữ nguyên. */
function calcAuto(r: R) {
  const F = r.forms ?? {}, b = f(r.buy), rm = f(r.rmb), rt = f(r.rate);
  const buyF = F["Buying price(VND)"] || (b > 0 && Math.abs(b - rm * rt) > 0.5 ? `=${b}` : "");   // giá mua VND gõ tay / từ báo giá: giữ nguyên
  const l: Line = { code: r.code, name: r.name, specs: r.specs, unit: "", supplier: r.supplier, leadtime: r.leadtime, category: r.category, qty: String(r.qty ?? ""),
    rmb: String(r.rmb ?? ""), rate: String(r.rate ?? ""), buyVnd: buyF || String(r.buy ?? ""), ap: F["AP price(VND)"] || String(r.ap ?? ""), price: F["Unit price(VND)"] || String(r.price ?? ""),
    tax: String(r.tax), vatPct: String(r.vat), end: String(r.end), buyer: String(r.buyer), mgmt: String(r.mgmt), pay: String(r.pay), ship: String(f(r.mTrans)) };
  const c = calcLine(l, { ...DEFAULT_PARAMS, round_step: F["Unit price(VND)"] ? f(r.round_step) : 0 }), man = new Set(r.manual ?? []);
  const m = Object.fromEntries(Object.entries(MK).map(([k, mk]) => [k, man.has(mk) ? f(r[mk]) : (c as any)[k]])) as { endV: number; buyerV: number; taxV: number; vatV: number; mgmtV: number; payV: number };
  const profit = c.total - (c.btotal + c.gap + m.endV + m.buyerV + m.taxV + m.vatV + c.ship + m.mgmtV) + m.payV;
  return { qty: c.qty, rmb: c.rmb, rate: c.rate, buy: c.buy, btotal: c.btotal, ap: c.ap, aptotal: c.aptotal, unit: c.unit, total: c.total, gap: c.gap, ...m, ship: c.ship, profit, pct: c.total ? (profit / c.total) * 100 : 0 };
}
/** po_quote_check: so dòng PO (đã tính) với dòng lịch sử báo giá -> "✅ Khớp báo giá" hoặc số lệch cụ thể. */
const sd = (x: number) => (x >= 0 ? "+" : "-") + Math.round(Math.abs(x)).toLocaleString("en-US"), fn = (x: number) => (Number.isInteger(x) ? x.toLocaleString("en-US") : String(+x.toFixed(2)));
function quoteCheck(r: R, v: ReturnType<typeof calc>) {
  if (!r.quote_no) return "";
  const u = f(r.quote_price), ap = f(r.bg_ap), q = f(r.bg_qty), d: string[] = [];
  if (u > 0 && Math.abs(v.unit - u) > 0.5) d.push(`Unit ${sd(v.unit - u)}`);
  if (ap > 0 && Math.abs(v.ap - ap) > 0.5) d.push(`AP ${sd(v.ap - ap)}`);
  if (u > 0 && Math.abs(v.total - u * v.qty) > 0.5) d.push(`Total ${sd(v.total - u * v.qty)}`);
  if (q > 0 && Math.abs(v.qty - q) > 1e-6) d.push(`SL PO ${fn(v.qty)} / BG ${fn(q)}`);
  return d.length ? `⚠️ Lệch ${d.join(", ")} – kiểm tra lại` : "✅ Khớp báo giá";
}
/** recalculate_po_logic_final (Streamlit): dòng cũ (không có cấu hình báo giá) – chi phí là TIỀN từng dòng; Payback = 0 khi GAP ≤ 0. */
function calc(r: R) {
  if (r.auto) return calcAuto(r);
  const qty = f(r.qty), rmb = f(r.rmb), rate = f(r.rate); let buy = f(r.buy);
  if (buy === 0 && rmb > 0 && rate > 0) buy = Math.round(rmb * rate);
  const btotal = Math.round(buy * qty), ap = f(r.ap), aptotal = Math.round(ap * qty), unit = f(r.price), total = Math.round(unit * qty), gap = total - aptotal;
  const payV = gap <= 0 ? 0 : f(r.mPay), [endV, buyerV, taxV, vatV, mgmtV, ship] = [r.mEnd, r.mBuyer, r.mTax, r.mVat, r.mMgmt, r.mTrans].map(f);
  const profit = Math.round(total - (btotal + gap + endV + buyerV + taxV + vatV + ship + mgmtV) + payV);
  return { qty, rmb, rate, buy, btotal, ap, aptotal, unit, total, gap, endV, buyerV, taxV, vatV, mgmtV, ship, payV, profit, pct: total ? (profit / total) * 100 : 0 };
}
/** Lúc Tải PO: % (theo báo giá / cấu hình) -> tiền, như vòng load của Streamlit. */
function money(x: PoRow & Partial<Money>): R {
  if (x.mEnd != null) return { ...(x as R), tick: false };
  if (x.auto) return { ...x, tick: false, manual: [], mEnd: 0, mBuyer: 0, mTax: 0, mVat: 0, mMgmt: 0, mTrans: x.trans, mPay: 0 };
  const c = calc({ ...x, mEnd: 0, mBuyer: 0, mTax: 0, mVat: 0, mMgmt: 0, mTrans: 0, mPay: 0, tick: false } as R), rd = Math.round;
  return { ...x, tick: false, mEnd: rd(c.aptotal * x.end / 100), mBuyer: rd(c.total * x.buyer / 100), mTax: rd(c.btotal * x.tax / 100), mVat: rd(c.btotal * x.vat / 100),
    mMgmt: rd(c.total * x.mgmt / 100), mTrans: x.trans, mPay: c.gap > 0 ? rd(c.gap * x.pay / 100) : 0 };
}
/** Lưu qua confirmPo (calcLine %): đổi tiền -> % để ra đúng số tiền đang thấy. */
const pc = (v: number, base: number) => (base ? String((v / base) * 100) : "0");
const toLine = (r: R): PoLine => { const c = calc(r), rateOk = c.rmb > 0 && c.rate > 0 && Math.round(c.rmb * c.rate) === c.buy;
  return { code: r.code, name: r.name, specs: r.specs, replacement: r.replacement, unit: "", supplier: r.supplier, leadtime: r.leadtime, category: r.category, qty: String(c.qty), logo: r.logo ?? "", customs: r.customs ?? "",
    rmb: rateOk ? String(c.rmb) : "", rate: rateOk ? String(c.rate) : "", buyVnd: String(c.buy), ap: String(c.ap), price: String(c.unit),
    tax: pc(c.taxV, c.btotal), vatPct: pc(c.vatV, c.btotal), end: pc(c.endV, c.aptotal), buyer: pc(c.buyerV, c.total), mgmt: pc(c.mgmtV, c.total), pay: c.gap > 0 ? pc(c.payV, c.gap) : "0", ship: String(c.ship) }; };
const CFG: [keyof Cfg, string][] = [["tax", "Thuế NK (%)"], ["end", "End User (%)"], ["buy", "Buyer (%)"], ["vat", "VAT chi phí (%)"], ["mgmt", "Mgmt Fee (%)"], ["pay", "Payback (%)"]];

export default function PoNew({ customers, edit }: { customers: string[]; edit?: { customer: string; number: string } | null }) {
  const [poNo, setPoNo] = useState(""), [cust, setCust] = useState(""), [poDate, setPoDate] = useState(new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10));
  const [cfg, setCfg] = useState<Cfg>({ tax: 0, end: 0, buy: 0, vat: 0, mgmt: 0, pay: 0 }), [rows, setRows] = useState<R[]>([]);
  const [batch, setBatch] = useState<PoBatch>([]), [batchSaved, setBatchSaved] = useState(false);
  const [showReplacement, setShowReplacement] = useState(false);
  const [msgs, setMsgs] = useState<string[]>([]), [res, setRes] = useState<{ ok?: string; warn?: string; err?: string }>({}), [over, setOver] = useState(false);
  const [busy, start] = useTransition(), fileRef = useRef<HTMLInputElement>(null), [open, setOpen] = useState(false);
  const [editId, setEditId] = useState<string>("");   // _po_edit_identity: đang sửa PO đã lưu
  const cs = useMemo(() => rows.map(calc), [rows]);
  const sum = (g: (c: ReturnType<typeof calc>) => number) => cs.reduce((a, c) => a + g(c), 0);
  useEffect(() => { if (!edit) return; start(async () => {
    setBatch([]); setBatchSaved(false);
    const r = await poOpenAction(edit.customer, edit.number); if (r.err) return setRes({ err: r.err });
    setPoNo(r.poNo ?? ""); setCust(r.customer ?? ""); if (r.poDate) setPoDate(r.poDate); setMsgs(r.msgs ?? []); setRows((r.rows ?? []).map(money)); setEditId(r.poNo ?? ""); setOver(true); setRes({});
  }); }, [edit?.customer, edit?.number]);
  const set = (i: number, k: keyof R, v: any) => setRows((rs) => rs.map((r, j) => {
    if (j !== i) return r;
    const n: R = { ...r, [k]: v };
    if (r.auto && (k === "ap" || k === "price")) { const F = { ...(r.forms ?? {}) }; delete F[k === "ap" ? "AP price(VND)" : "Unit price(VND)"]; n.forms = F; }   // gõ tay AP/Unit -> bỏ công thức cột đó
    if (r.auto && Object.values(MK).includes(k as keyof Money)) n.manual = [...new Set([...(r.manual ?? []), String(k)])];   // gõ tay tiền chi phí -> giữ số
    return n; }));

  const pickCust = (c: string) => { setCust(c); start(async () => setCfg(await poDefaultsAction(c))); };
  const load = () => start(async () => {
    setBatch([]); setBatchSaved(false);
    const fd = new FormData(); for (const f of Array.from(fileRef.current?.files ?? [])) fd.append("files", f);
    fd.set("customer", cust); fd.set("poDate", poDate); fd.set("params", JSON.stringify(cfg));
    const r = await poLoadAction(fd); setRes(r.err ? { err: r.err } : {});
    if (r.err) return;
    if (r.batch?.length) {
      setBatch(r.batch); setRows([]); setEditId(""); setOver(false); setOpen(false);
      return;
    }
    setMsgs(r.msgs ?? []); setRows((r.rows ?? []).map(money)); setEditId("");
    if (r.po_no) setPoNo(r.po_no); if (r.po_date) setPoDate(r.po_date);
    if (r.customer && r.customer !== cust) { setCust(r.customer); setCfg(await poDefaultsAction(r.customer)); }
    if (r.rows?.length) setOpen(false);
  });
  const save = (kind: "all" | "sales" | "ncc") => start(async () => {
    if (!poNo.trim()) return setRes({ err: "Thiếu số PO Khách Hàng!" });
    if (!cust) return setRes({ err: "Chưa chọn Khách hàng!" });
    const mLd = kind === "sales" ? [] : missingLogoDecl(rows);   // Chỉ lưu doanh số (PO cũ) không bắt
    if (mLd.length) return setRes({ err: `Dòng ${mLd.join(", ")} chưa ghi Logo / Khai báo. Chọn ở cột Logo, Khai báo hoặc ô 'áp cho cả PO'.` });
    if (editId && poNo.trim() !== editId) return setRes({ err: "Đang sửa PO đã lưu. Dùng Cập nhật số PO khách (mật khẩu + xác nhận) để đổi số đồng bộ; không tạo bản PO trùng." });
    const fd = new FormData(); fd.set("kind", kind);
    fd.set("payload", JSON.stringify({ poNo: poNo.trim(), customer: cust, poDate, overwrite: over, params: {}, lines: rows.map(toLine), srcQuotes: rows.map((r) => r.src_quote) }));
    for (const f of Array.from(fileRef.current?.files ?? [])) fd.append("files", f);
    setRes(await poSaveAction(fd));
  });
  const tmp = () => setPoNo(`TAM-${new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10).replace(/-/g, "")}-${Math.random().toString(16).slice(2, 8).toUpperCase()}`);
  const ticked = rows.some((r) => r.tick);
  const badAp = cs.map((c, i) => (c.ap > c.unit && c.unit > 0 ? i + 1 : 0)).filter(Boolean);
  // Dòng tính theo công thức: ô AP/Unit có công thức và ô tiền chi phí chưa gõ tay hiện số đã tính (gõ vào là thành số tay)
  const shown = (i: number, k: keyof R) => { const r = rows[i], c = cs[i] as any, F = r.forms ?? {};
    if (!r.auto) return String(r[k] ?? "");
    if (k === "ap" && F["AP price(VND)"]) return String(Math.round(c.ap));
    if (k === "price" && F["Unit price(VND)"]) return String(Math.round(c.unit));
    const ck = Object.keys(MK).find((x) => MK[x] === k);
    return ck && !(r.manual ?? []).includes(String(k)) ? String(Math.round(c[ck])) : String(r[k] ?? ""); };
  const num = (i: number, k: keyof R, w = "w-24") => <input value={shown(i, k)} onChange={(e) => set(i, k, e.target.value)} className={`${inp} ${w} text-right`} />;
  const txt = (i: number, k: keyof R, w = "w-32") => <input value={String(rows[i][k] ?? "")} onChange={(e) => set(i, k, e.target.value)} className={`${inp} ${w}`} />;
  const H = ["✅", "No", "Cảnh báo", "Item code", ...(showReplacement ? ["Tên quy đổi"] : []), "Item name", "SPECS", "Loại hàng", "Logo", "Khai báo", "Q'ty", "Exchange rate", "Buying price(RMB)", "Total buying price(rmb)", "Buying price(VND)", "Total buying price(VND)",
    "AP price(VND)", "AP total price(VND)", "Unit price(VND)", "Báo giá nguồn", "Giá báo giá(VND)", "Total báo giá(VND)", "Chênh PO-BG(VND)", "Đối chiếu BG", "Total price(VND)", "GAP",
    "End User (Tiền)", "Buyer (Tiền)", "Thuế NK", "VAT", "Quản lý (Tiền)", "Vận chuyển", "Payback(%)", "Profit(VND)", "Profit(%)", "Supplier", "Leadtime"];
  const tp = sum((c) => c.total), tprof = sum((c) => c.profit);

  return (
    <div className="space-y-3">
      <div className="glass p-3">
        <button type="button" onClick={() => setOpen(!open)} className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">☰ {[poNo, cust].filter(Boolean).join(" · ") || "Nhập PO mới"}</button>
        {open && <div className="mt-3 space-y-3 text-sm">
          <div className="grid gap-3 md:grid-cols-3">
            <label className="space-y-1"><span className="text-sub">Số PO</span><input value={poNo} onChange={(e) => setPoNo(e.target.value)} className={`${inp} w-full`} />
              <button type="button" onClick={tmp} className="text-xs text-cyan">Chưa có PO final · tạo số tạm</button></label>
            <label className="space-y-1"><span className="text-sub">Khách Hàng</span><select value={cust} onChange={(e) => pickCust(e.target.value)} className={`${inp} w-full`}><option value="" />{customers.map((c) => <option key={c}>{c}</option>)}</select></label>
            <label className="space-y-1"><span className="text-sub">Ngày PO</span><input type="date" value={poDate} onChange={(e) => setPoDate(e.target.value)} className={`${inp} w-full`} /></label>
          </div>
          <label className="block space-y-1"><span className="text-sub">Upload PO (Excel, CSV, PDF, Word, Ảnh / file đính kèm)</span><input ref={fileRef} type="file" multiple className="block w-full text-sm" /></label>
          <p className="text-xs text-sub">Multi PO (Excel/CSV): điền Số PO trên mỗi dòng hàng. Các dòng cùng khách hàng và số PO sẽ vào cùng một đơn.</p>
          <details><summary className="cursor-pointer">⚙️ Cấu hình chi phí mặc định (bấm để sửa)</summary>
            <p className="my-1 text-xs text-sub">Tự nạp theo khách: {cust || "mặc định"}. Dòng đã báo giá dùng đúng cấu hình của báo giá đó.</p>
            <div className="grid grid-cols-3 gap-2 md:grid-cols-6">{CFG.map(([k, l]) => <label key={k} className="space-y-1"><span className="text-xs text-sub">{l}</span>
              <input type="number" step="1" value={cfg[k]} onChange={(e) => setCfg({ ...cfg, [k]: Number(e.target.value) || 0 })} className={`${inp} w-full`} /></label>)}</div></details>
          <p className="text-xs text-sub">⚙️ Đang dùng ({cust || "mặc định"}): Thuế NK <b>{cfg.tax}%</b> · End user <b>{cfg.end}%</b> · Buyer <b>{cfg.buy}%</b> · VAT <b>{cfg.vat}%</b> · Quản lý <b>{cfg.mgmt}%</b> · Payback <b>{cfg.pay}%</b></p>
          <button type="button" disabled={busy} onClick={load} className="w-full rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-50">{busy ? "Đang đọc file…" : "🚀 Tải PO & Load Lịch Sử"}</button>
        </div>}
      </div>
      {res.err && <p className="text-sm text-rose-400">{res.err}</p>}
      {batchSaved && <div className="space-y-1 text-sm">
        <p className="text-emerald-400">{res.ok}</p>
        {res.warn && <p className="text-warn">{res.warn}</p>}
      </div>}
      {batch.length > 0 && <section className="glass space-y-3 p-4">
        <h2 className="font-semibold">Multi PO · {batch.length} PO · {batch.reduce((n, g) => n + g.items.length, 0)} dòng hàng</h2>
        <div className="max-h-[460px] overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-midnight text-sub"><tr>
              {["Số PO", "Khách hàng", "Ngày PO", "Mã hàng", "Tên hàng", "Số lượng", "Đơn giá"].map((label) => <th scope="col" className="px-2 py-1.5" key={label}>{label}</th>)}
            </tr></thead>
            <tbody>{batch.flatMap((g, group) => g.items.map((item, i) => <tr className="border-t border-white/10" key={`${group}-${i}`}>
              {[g.poNo, g.customer, g.poDate.split("-").reverse().join("/"), item.code, item.name, item.qty, item.price].map((value, j) =>
                <td className="px-2 py-1.5" key={j}>{value}</td>)}
            </tr>))}</tbody>
          </table>
        </div>
        <p className="text-xs text-sub">Các PO đã tồn tại sẽ được bỏ qua.</p>
        <div className="flex flex-wrap gap-2 text-sm">
          <button type="button" disabled={busy} className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-50"
            onClick={() => start(async () => {
              const result = await poSaveBatchAction(batch);
              setRes(result);
              if (!result.err) { setBatch([]); setBatchSaved(true); }
            })}>Lưu PO mới vào doanh số</button>
          <button type="button" disabled={busy} onClick={() => { setBatch([]); setRes({}); }} className="rounded-xl bg-white/10 px-4 py-2">Đóng bản xem trước Multi PO</button>
        </div>
      </section>}
      {rows.length > 0 && <div className="glass space-y-3 p-4">
        {msgs.map((m, i) => <p key={i} className={`text-sm ${m.startsWith("🔎") ? "text-cyan" : "text-warn"}`}>{m}</p>)}
        {badAp.length > 0 && <p className="text-sm text-rose-400">🔴 Dòng {badAp.join(", ")}: AP price &gt; Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.</p>}
        <div className="flex gap-2 text-sm">
          <label className="flex items-center gap-2 text-sub" title="Tắt để ẩn cột. Mã đã nhập vẫn được dùng khi xuất PO NCC.">
            <input type="checkbox" role="switch" checked={showReplacement} onChange={(e) => setShowReplacement(e.target.checked)} />
            Tên quy đổi {showReplacement ? "ON" : "OFF"}
          </label>
          <button type="button" disabled={!ticked} onClick={() => setRows(rows.filter((r) => !r.tick))} className="rounded-lg bg-rose-500/20 px-3 py-1.5 text-rose-300 disabled:opacity-40">🗑 Xóa dòng đã tick</button>
          <button type="button" disabled={!ticked} onClick={() => setRows([...rows.map((r) => ({ ...r, tick: false })), ...rows.filter((r) => r.tick).map((r) => ({ ...r, tick: false }))])} className="rounded-lg bg-electric/20 px-3 py-1.5 text-cyan disabled:opacity-40">📋 Nhân bản dòng đã tick</button>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-sm">{(["logo", "customs"] as const).map((k) => <label key={k} className="flex items-center gap-1 text-sub">{k === "logo" ? "Logo" : "Khai báo"} – áp cho cả PO
          <select value="" onChange={(e) => { const v = e.target.value; if (v) setRows(rows.map((r) => ({ ...r, [k]: v }))); }} className={inp}><option value="">Chọn…</option>{(k === "logo" ? LOGO_OPTS : CUSTOMS_PROVIDERS).map((x) => <option key={x}>{x}</option>)}</select></label>)}
          {missingLogoDecl(rows).length > 0 && <span className="text-warn">⚠️ {missingLogoDecl(rows).length} dòng chưa ghi Logo / Khai báo</span>}</div>
        <div className="max-h-[560px] overflow-auto"><table className="text-sm"><thead className="sticky top-0 z-10 bg-midnight text-left text-sub"><tr>{H.map((h) => <th key={h} className="whitespace-nowrap px-1 py-1.5">{h}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => { const c = cs[i]; return <tr key={i} className="border-t border-white/5 align-top">
            <td className="px-1"><input type="checkbox" checked={r.tick} onChange={(e) => set(i, "tick", e.target.checked)} /></td><td className="px-1">{i + 1}</td>
            <td className="min-w-[220px] px-1 text-xs text-warn">{r.warn}</td><td className="px-1">{txt(i, "code")}</td>
            {showReplacement && <td className="px-1"><input aria-label={`Tên quy đổi dòng ${i + 1}`} placeholder="Part number thay thế" value={r.replacement ?? ""} onChange={(e) => set(i, "replacement", e.target.value)} className={`${inp} w-40`} /></td>}
           <td className="px-1">{txt(i, "name", "w-44")}</td><td className="px-1">{txt(i, "specs", "w-44")}</td>
            <td className="px-1"><select value={r.category} onChange={(e) => set(i, "category", e.target.value)} className={inp}><option value="" />{CATS.map((x) => <option key={x}>{x}</option>)}</select></td>
            {(["logo", "customs"] as const).map((k) => <td key={k} className="px-1"><select value={r[k] ?? ""} onChange={(e) => set(i, k, e.target.value)} className={`${inp} ${r[k] ? "" : "border-warn/60"}`}><option value="" />{(k === "logo" ? LOGO_OPTS : CUSTOMS_PROVIDERS).map((x) => <option key={x}>{x}</option>)}</select></td>)}
            <td className="px-1">{num(i, "qty", "w-16")}</td><td className="px-1">{num(i, "rate", "w-20")}</td><td className="px-1">{num(i, "rmb")}</td><td className="px-1 text-right">{r2(c.rmb * c.qty)}</td>
            <td className="px-1">{num(i, "buy", "w-28")}</td><td className="px-1 text-right">{v0(c.btotal)}</td><td className="px-1">{num(i, "ap", "w-28")}</td><td className="px-1 text-right">{v0(c.aptotal)}</td>
            <td className="px-1">{num(i, "price", "w-28")}</td><td className="px-1">{r.quote_no}</td><td className="px-1 text-right">{r.quote_price ? v0(r.quote_price) : ""}</td><td className="px-1 text-right">{r.quote_total != null ? v0(r.quote_total) : ""}</td>
            <td className="px-1 text-right">{r.quote_no && r.quote_price ? v0(c.unit - r.quote_price) : ""}</td><td className={`min-w-[200px] px-1 text-xs ${quoteCheck(r, c).startsWith("✅") ? "text-emerald-400" : "text-warn"}`}>{quoteCheck(r, c)}</td><td className="px-1 text-right">{v0(c.total)}</td><td className="px-1 text-right">{v0(c.gap)}</td>
            <td className="px-1">{num(i, "mEnd")}</td><td className="px-1">{num(i, "mBuyer")}</td><td className="px-1">{num(i, "mTax")}</td><td className="px-1">{num(i, "mVat")}</td>
            <td className="px-1">{num(i, "mMgmt")}</td><td className="px-1">{num(i, "mTrans")}</td><td className="px-1">{num(i, "mPay")}</td><td className="px-1 text-right">{v0(c.profit)}</td>
            <td className="px-1 text-right">{pctStr(c.pct)}</td><td className="px-1">{txt(i, "supplier", "w-28")}</td><td className="px-1">{txt(i, "leadtime", "w-24")}</td></tr>; })}
            <tr className="border-t-2 border-white/20 font-semibold"><td /><td className="px-1">TOTAL</td><td colSpan={showReplacement ? 8 : 7} /><td className="px-1 text-right">{r2(sum((c) => c.qty))}</td><td />
              <td className="px-1 text-right">{r2(sum((c) => c.rmb))}</td><td className="px-1 text-right">{r2(sum((c) => c.rmb * c.qty))}</td><td className="px-1 text-right">{v0(sum((c) => c.buy))}</td>
              <td className="px-1 text-right">{v0(sum((c) => c.btotal))}</td><td className="px-1 text-right">{v0(sum((c) => c.ap))}</td><td className="px-1 text-right">{v0(sum((c) => c.aptotal))}</td>
              <td className="px-1 text-right">{v0(sum((c) => c.unit))}</td><td /><td /><td className="px-1 text-right">{v0(rows.reduce((a, r) => a + (r.quote_total ?? 0), 0))}</td><td /><td /><td className="px-1 text-right">{v0(tp)}</td><td className="px-1 text-right">{v0(sum((c) => c.gap))}</td>
              <td className="px-1 text-right">{v0(sum((c) => c.endV))}</td><td className="px-1 text-right">{v0(sum((c) => c.buyerV))}</td><td className="px-1 text-right">{v0(sum((c) => c.taxV))}</td>
              <td className="px-1 text-right">{v0(sum((c) => c.vatV))}</td><td /><td className="px-1 text-right">{v0(sum((c) => c.ship))}</td><td className="px-1 text-right">{v0(sum((c) => c.payV))}</td>
              <td className="px-1 text-right">{v0(tprof)}</td><td className="px-1 text-right">{tp > 0 ? ((tprof / tp) * 100).toFixed(1) : 0}%</td><td colSpan={2} /></tr></tbody></table></div>
        <div className="space-y-2 border-t border-white/10 pt-3">
          <b className="text-sm">XÁC NHẬN · Lưu PO</b>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <label className="flex items-center gap-2"><input type="checkbox" checked={over} onChange={(e) => setOver(e.target.checked)} />Ghi đè nếu PO đã tồn tại</label>
            <button type="button" disabled={busy} onClick={() => save("all")} title="Lưu PO khách + tách PO NCC + chi phí + tracking" className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-50">✅ XÁC NHẬN PO (Lưu tất cả)</button>
            <button type="button" disabled={busy} onClick={() => save("sales")} title="Chỉ lưu PO khách vào doanh số theo Ngày PO. Không tạo PO NCC, chi phí, tracking." className="rounded-xl bg-electric/20 px-4 py-2 text-cyan disabled:opacity-50">💰 Chỉ lưu doanh số (không đặt NCC)</button>
            <button type="button" disabled={busy} onClick={() => save("ncc")} title="Chỉ tách & đặt PO cho từng NCC + lưu chi phí. Không lưu PO khách vào doanh số." className="rounded-xl bg-electric/20 px-4 py-2 text-cyan disabled:opacity-50">🏭 Đặt hàng NCC (link sang chi phí)</button>
          </div>
          {res.ok && <p className="text-sm text-emerald-400">{res.ok}</p>}{res.warn && <p className="text-sm text-warn">{res.warn}</p>}
        </div>
      </div>}
    </div>
  );
}
