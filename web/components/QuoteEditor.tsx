"use client";
import { toFloat } from "@/lib/num";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, useTransition } from "react";
import { Calc, calcLine, evalOnLine, isFormula, resolveLine, DEFAULT_PARAMS, emptyLine, ENTITIES, Line, Params, applyTarget, roundPrice, pctStr } from "@/lib/quoteCalc";
import { headKey, isTotalRow, parsePaste, parseTSV } from "@/lib/pasteRows";
import { saveQuoteAction, suggestNoAction, lookupKho, linkCustAction, matchAction, newBuyAction, newBuySaveAction } from "@/app/(app)/quotes/new/actions";

type NumericParam = Exclude<keyof Params, "cit_on_sales">;
const n0 = (v: number) => Math.round(v).toLocaleString("vi-VN");
const inp = "w-full rounded-lg border border-white/10 bg-midnight/60 px-2 py-1.5 outline-none focus:border-cyan";
const DRAFT = "apl_quote_draft";
const FHELP = "Biến: BUY (giá vốn VND), RMB, RATE, AP, UNIT, QTY, TAX, VAT, END, BUYER, MGMT, PAY, SHIP. Vd BUY*1.1, AP*1.2";
const WARRANTY_OPTS = ["N/A", "03 tháng", "06 tháng", "12 tháng", "24 tháng"], WARRANTY_DEFAULT = "12 tháng", OTHER = "Khác (tự điền)…";
// Cột giống bảng báo giá Streamlit (QUOTE_SHEET_LABELS): mặc định cột chính, bật "Đủ cột" để xem đủ theo mẫu Profit.
type Col = { k: string; l: string; w: string; cost?: boolean; out?: (c: Calc) => string };
const pct = (c: Calc) => `${pctStr(c.pct)}`;
const COMPACT: Col[] = [{ k: "code", l: "Part number/ code", w: "w-36" }, { k: "name", l: "Tên hạng mục", w: "w-44" }, { k: "specs", l: "Specs", w: "w-52" }, { k: "qty", l: "Q'ty", w: "w-16" },
  { k: "rmb", l: "Giá mua (RMB)", w: "w-24", cost: true }, { k: "buyVnd", l: "Giá vốn (VND)", w: "w-28", cost: true }, { k: "ap", l: "AP", w: "w-28" }, { k: "price", l: "Giá bán", w: "w-28" }, { k: "supplier", l: "Nhà cung cấp", w: "w-36" }, { k: "total", l: "Thành tiền", w: "w-28", out: (c) => n0(c.total) },
  { k: "endV", l: "End user", w: "w-24", cost: true, out: (c) => n0(c.endV) }, { k: "buyerV", l: "Buyer", w: "w-24", cost: true, out: (c) => n0(c.buyerV) },
  { k: "taxV", l: "Thuế NK", w: "w-24", cost: true, out: (c) => n0(c.taxV) }, { k: "vatV", l: "VAT", w: "w-24", cost: true, out: (c) => n0(c.vatV) },
  { k: "ship", l: "Vận chuyển", w: "w-24", cost: true, out: (c) => n0(c.ship) }, { k: "mgmtV", l: "Quản lý", w: "w-24", cost: true, out: (c) => n0(c.mgmtV) },
  { k: "payV", l: "Payback", w: "w-24", cost: true, out: (c) => n0(c.payV) },
  { k: "profit", l: "Lãi", w: "w-28", cost: true, out: (c) => n0(c.profit) }, { k: "pct", l: "Lãi (%)", w: "w-20", cost: true, out: pct }];
const FULL: Col[] = [{ k: "code", l: "Part number/ code", w: "w-36" }, { k: "name", l: "Tên hạng mục", w: "w-44" }, { k: "specs", l: "Specs", w: "w-52" }, { k: "custCode", l: "Mã khách hàng", w: "w-24", out: () => "" }, { k: "category", l: "Loại hàng", w: "w-28" },
  { k: "qty", l: "Q'ty", w: "w-16" }, { k: "unit", l: "ĐVT", w: "w-16" }, { k: "rate", l: "Exchange rate", w: "w-24", cost: true }, { k: "rmb", l: "Buying price (RMB)", w: "w-24", cost: true },
  { k: "rmbT", l: "Total buying price (RMB)", w: "w-28", cost: true, out: (c) => (c.rmb * c.qty).toLocaleString("vi-VN") }, { k: "buyVnd", l: "Buying price (VND)", w: "w-28", cost: true },
  { k: "btotal", l: "Total buying price (VND)", w: "w-28", cost: true, out: (c) => n0(c.btotal) }, { k: "ap", l: "AP price (VND)", w: "w-28" }, { k: "aptotal", l: "AP total price (VND)", w: "w-28", out: (c) => n0(c.aptotal) },
  { k: "price", l: "Unit price (VND)", w: "w-28" }, { k: "total", l: "Total price (VND)", w: "w-28", out: (c) => n0(c.total) }, { k: "gap", l: "GAP", w: "w-24", cost: true, out: (c) => n0(c.gap) },
  { k: "endV", l: "End user (VND)", w: "w-24", cost: true, out: (c) => n0(c.endV) }, { k: "buyerV", l: "Buyer (VND)", w: "w-24", cost: true, out: (c) => n0(c.buyerV) },
  { k: "taxV", l: "Import tax (VND)", w: "w-24", cost: true, out: (c) => n0(c.taxV) }, { k: "vatV", l: "VAT (VND)", w: "w-24", cost: true, out: (c) => n0(c.vatV) },
  { k: "ship", l: "Transportation (VND)", w: "w-24", cost: true, out: (c) => n0(c.ship) }, { k: "mgmtV", l: "Management fee (VND)", w: "w-24", cost: true, out: (c) => n0(c.mgmtV) },
  { k: "payV", l: "Payback (VND)", w: "w-24", cost: true, out: (c) => n0(c.payV) }, { k: "profit", l: "Profit (VND)", w: "w-28", cost: true, out: (c) => n0(c.profit) },
  { k: "pct", l: "Profit (%)", w: "w-20", cost: true, out: pct }, { k: "supplier", l: "NCC", w: "w-28" }, { k: "leadtime", l: "Leadtime", w: "w-24" }];

type Init = { customer: string; quoteNo: string; entity: string; warranty: string; params: Params; lines: Line[]; service?: boolean; project?: { code: string; name: string; ids: unknown[] } } | null;
export default function QuoteEditor({ customers, suppliers = [], codes = {}, defaultRate, seeCost, init, draftScope }: { draftScope: string; customers: string[]; suppliers?: string[]; codes?: Record<string, string>; defaultRate: number; seeCost: boolean; init: Init }) {
  const [customer, setCustomer] = useState(""), [entity, setEntity] = useState(""), [quoteNo, setQuoteNo] = useState(""), [warranty, setWarranty] = useState(WARRANTY_DEFAULT);
  const [params, setParams] = useState<Params>({ ...DEFAULT_PARAMS, rate: defaultRate });
  const [lines, setLines] = useState<Line[]>([emptyLine()]);
  const [category, setCategory] = useState("Spare Part");
  const [service, setService] = useState(false), [target, setTarget] = useState("15"), [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null), [pending, start] = useTransition();
  const [paste, setPaste] = useState<string | null>(null);
  const [look, setLook] = useState<{ i: number; rows: any[] } | null>(null);
  const [cand, setCand] = useState<{ i: number; opts: { kind: string; k: any }[]; pick: number; old: any; useOld: boolean }[] | null>(null);
  const [nb, setNb] = useState<{ i: number; why: string; buy: number; rmb: number; rate: number; supplier: string; rec: any; on: boolean }[] | null>(null);
  const [foc, setFoc] = useState(""), [fAp, setFAp] = useState(""), [fUnit, setFUnit] = useState("");
  const [prj, setPrj] = useState<{ code: string; name: string; ids: unknown[] } | null>(null);
  const [full, setFull] = useState(false), [ver, setVer] = useState(0), [wOther, setWOther] = useState(false);   // bảo hành "Khác" -> ô tự điền   // đổi khi nạp báo giá cũ / nháp -> ô cấu hình hiện đúng số đã lưu

  const [draftReady, setDraftReady] = useState(false);
  const [draftError, setDraftError] = useState(false);
  const draftKey = `${DRAFT}:${draftScope}`;

  // Nháp tự lưu trong trình duyệt (mất mạng / tải lại trang không mất bảng)
  useEffect(() => {
    if (draftReady) return;
    let draft;
    try {
      const raw = localStorage.getItem(draftKey) ?? (!init ? localStorage.getItem(DRAFT) : null);
      draft = JSON.parse(raw ?? "null");
    } catch {
      setDraftError(true);
    }
    const data = draft ?? init;
    if (data) {
      setCustomer(data.customer ?? "");
      setEntity(data.entity ?? "");
      setQuoteNo(data.quoteNo ?? "");
      setWarranty(data.warranty ?? WARRANTY_DEFAULT);
      setWOther(!!data.wOther);
      setService(!!data.service);
      setCategory(data.category || data.lines?.find((line: Line) => line.category)?.category || (data.service ? "Service" : "Spare Part"));
      setParams({ ...DEFAULT_PARAMS, rate: defaultRate, ...data.params });
      setLines(data.lines?.length ? data.lines : [emptyLine()]);
      setPrj(data.project ?? null);
      setTarget(data.target ?? "15");
      setFAp(data.fAp ?? "");
      setFUnit(data.fUnit ?? "");
      setPaste(data.paste ?? null);
      setFull(!!data.full);
      setVer((v) => v + 1);
    }
    setDraftReady(true);
  }, [draftReady, draftKey, defaultRate, init]);

  useLayoutEffect(() => {
    if (!draftReady) return;
    try {
      localStorage.setItem(draftKey, JSON.stringify({
        customer, entity, quoteNo, warranty, wOther, service, category, params, lines,
        project: prj, target, fAp, fUnit, paste, full,
      }));
      if (!init) localStorage.removeItem(DRAFT);
      setDraftError(false);
    } catch {
      setDraftError(true);
    }
  }, [draftReady, draftKey, init, customer, entity, quoteNo, warranty, wOther, service, category, params, lines, prj, target, fAp, fUnit, paste, full]);

  const activeParams = useMemo(() => ({ ...params, cit_on_sales: service && !!params.cit_on_sales }), [params, service]);

  const calc = useMemo(() => lines.map((l) => calcLine(l, activeParams)), [lines, activeParams]);
  const tot = calc.reduce((a, c) => ({ total: a.total + c.total, profit: a.profit + c.profit, cost: a.cost + c.btotal }), { total: 0, profit: 0, cost: 0 });
  const summary = ([["rate", "Tỷ giá", ""], ["tax", "Thuế NK", "%"], ["vat", "VAT", "%"], ["end", "End user", "%"], ["buy", "Buyer", "%"], ["pay", "Payback", "%"], ["mgmt", "Quản lý", "%"], ["trans", "Vận chuyển", ""]] as [NumericParam, string, string][])
    .filter(([k]) => params[k]).map(([k, l, u]) => `${l} ${params[k].toLocaleString("vi-VN")}${u}`).join(" · ");
  const set = (i: number, k: keyof Line, v: string) => setLines((ls) => ls.map((l, j) => (j === i ? { ...l, [k]: v } : l)));
  // Apply cấu hình chi phí (như Streamlit): ghi % / vận chuyển / tỷ giá xuống TẤT CẢ dòng (đè giá trị riêng từng dòng) -> bảng tính lại ngay
  const applyCosts = () => { const v = (n: number) => String(n || 0);
    setLines((ls) => ls.map((l) => ({ ...l, category, end: v(params.end), buyer: v(params.buy), tax: v(params.tax), vatPct: v(params.vat), mgmt: v(params.mgmt), pay: v(params.pay), ship: v(params.trans),
      ...(params.rate > 0 && toFloat(l.rmb) > 0 ? { rate: String(params.rate) } : {}) })));
    setMsg({ ok: true, t: `Đã áp cấu hình chi phí cho ${lines.length} dòng${summary ? ` (${summary})` : ""}.` }); };
  const P = (k: NumericParam, v: string) => setParams((p) => ({ ...p, [k]: Number(v.replace(/[^\d.]/g, "")) || 0 }));
  // Apply AP / Apply Unit (giống Streamlit): công thức không tự tham chiếu -> giữ công thức trong ô (liên kết như Excel); tự tham chiếu -> ghi số
  // Ô có công thức (=BUY*1.2): đang sửa thì hiện công thức, Enter / rời ô thì hiện kết quả (như Excel)
  const showCell = (l: Line, rl: Line, i: number, k: string) => { const raw = (l as any)[k] ?? ""; if (foc === `${i}:${k}` || !isFormula(raw)) return raw;
    const v = Number((rl as any)[k]); return Number.isFinite(v) ? (Math.abs(v) >= 1000 ? Math.round(v).toLocaleString("vi-VN") : String(+v.toFixed(4))) : raw; };
  // Giá vốn VND tự tính = RMB × tỷ giá (dòng / Cấu hình) khi có giá mua RMB – khóa ô để không gõ đè
  const autoBuy = (l: Line, c: { rmb: number; rate: number }, k: string) => k === "buyVnd" && c.rmb > 0 && c.rate > 0 && !isFormula(l.buyVnd);
  // 🔗 Matching & tính giá tại bảng này (logic app cũ): khớp kho -> điền tên/specs/NCC còn trống; giá kho chỉ áp sau khi người dùng xác nhận
  const runMatch = () => { const act = lines.map((l, i) => ({ l, i })).filter(({ l }) => l.code || l.name || l.specs);
    if (!act.length) return setMsg({ ok: false, t: "Nhập ít nhất một hạng mục trong bảng." });
    start(async () => { const r = await matchAction(act.map((x) => x.l), params, customer, quoteNo); if (!r.ok) return setMsg({ ok: false, t: r.msg });
      const cs: NonNullable<typeof cand> = [], upd = new Map<number, Partial<Line>>(); let hits = 0;
      r.res.forEach((m, j) => { const i = act[j].i, src = act[j].l, l: Partial<Line> = { note: m.warning };
        if (m.match) { hits++; if (!src.name) l.name = m.match.item_name || ""; if (!src.specs) l.specs = m.match.specs || ""; if (!src.supplier) l.supplier = m.match.supplier_name || ""; }
        upd.set(i, l);
        const opts = [...(m.opts.length ? m.opts.map((k, n) => ({ kind: n === 0 ? "⚖️ Giá kho · 🆕 mới nhất" : "⚖️ Giá kho", k })) : m.match ? [{ kind: "✔️ Khớp kho", k: m.match }] : []),
          ...m.pn.map((o) => ({ kind: `❓ ${o.kind === "specs" ? "Cùng quy cách" : "Mã chính"} ${o.pn}${o.sub === "diff" ? " · ⚠️ khác loại" : o.sub === "same" ? " · ✅ cùng loại" : ""}`, k: o.row })),
          ...m.sims.map((o) => ({ kind: `🔎 Giống kho ${Math.round(o.score * 100)}%`, k: o.row }))];
        const def = m.opts.length || m.match ? 0 : m.pn.length && m.pn[0].kind === "exact" && m.pn[0].sub !== "diff" ? 0 : -1;
        const noPrice = !(Number(String(src.price).replace(/[^\d.]/g, "")) > 0);
        if (opts.length || (m.old && noPrice)) cs.push({ i, opts, pick: def, old: m.old, useOld: !!m.old && noPrice && def < 0 }); });
      setLines((ls) => ls.map((l, i) => (upd.has(i) ? { ...l, ...upd.get(i) } : l)));
      setCand(cs.length ? cs : null);
      setMsg({ ok: true, t: `Đã cập nhật tại bảng này: ${act.length} dòng, khớp kho ${hits}/${act.length}.${cs.length ? " Xác nhận data kho bên dưới." : ""}` }); }); };
  const applyCand = (use: boolean) => { if (!cand) return;
    const n = use ? cand.filter((c) => c.pick >= 0 && c.opts[c.pick]).length : 0;
    if (use) setLines((ls) => { const out = [...ls]; for (const c of cand) { const k = c.pick >= 0 ? c.opts[c.pick]?.k : null, l = { ...out[c.i] };
      if (k) { const rmb = Number(k.buying_price_rmb) || 0, rate = Number(k.exchange_rate) || 0, ok = rmb > 0 && rate > 0;
        Object.assign(l, { rmb: ok ? String(rmb) : "", rate: ok ? String(rate) : "", buyVnd: ok ? "" : String(Math.round(k.buy || 0)), supplier: k.supplier_name || l.supplier, leadtime: l.leadtime || k.leadtime || "2-4WKS",
          name: l.name || k.item_name || "", specs: l.specs || k.specs || "", note: `✔️ Data kho ${k.date ? k.date.split("-").reverse().join("/") : ""}${k.buy > 0 ? "" : " – chưa có giá mua"}` }); }
      if (c.useOld && c.old && !(Number(l.price) > 0)) { l.price = String(c.old.price); l.ap = String(c.old.ap > 0 && c.old.ap <= c.old.price ? c.old.ap : c.old.price); l.note = [l.note, `📜 Giá cũ ${c.old.date.split("-").reverse().join("/")} (${c.old.quote_no})`].filter(Boolean).join(" | "); }
      out[c.i] = l; } return out; });
    else setLines((ls) => ls.map((l, i) => (cand.some((c) => c.i === i) ? { ...l, note: "🆕 Hàng mới – bỏ qua data kho theo xác nhận" } : l)));
    setCand(null); setMsg({ ok: true, t: use ? `Đã lấy data kho cho ${n}/${cand.length} mặt hàng.` : "Giữ giá đang nhập, không dùng data kho." }); };
  // 💲 Lưu giá mua mới vào kho (giá cũ giữ làm lịch sử)
  const openNewBuy = () => { if (nb) return setNb(null); start(async () => { const r = await newBuyAction(lines.filter((l) => l.code || l.name || l.specs), params, customer);
    if (!r.ok) return setMsg({ ok: false, t: r.msg }); if (!r.rows.length) return setMsg({ ok: true, t: "Giá mua đã có trong kho – không có giá mới để lưu." }); setNb(r.rows.map((x) => ({ ...x, on: true }))); }); };
  const saveNewBuy = () => start(async () => { const r = await newBuySaveAction((nb ?? []).filter((x) => x.on).map((x) => ({ rec: x.rec, supplier: x.supplier })), quoteNo);
    if (!r.ok) return setMsg({ ok: false, t: r.msg }); setNb(null); setMsg({ ok: true, t: `💲 Đã thêm ${r.n} giá mua mới vào kho.` }); });
  const applyF = (k: "ap" | "price", f: string) => { const t = f.trim(); if (!t) return setMsg({ ok: false, t: `Chưa nhập công thức ${k === "ap" ? "AP" : "Unit"}.` });
    const fx = t.startsWith("=") ? t : "=" + t, self = new RegExp(`(?<![A-Z0-9_])${k === "ap" ? "AP" : "UNIT"}(?![A-Z0-9_])`, "i").test(fx.slice(1));
    let bad = 0, n = 0;
    setLines(lines.map((l) => { if (!(l.code || l.name || l.specs)) return l; const v = evalOnLine(l, params, fx); if (v === null) { bad++; return l; } n++;
      return { ...l, [k]: self ? String(k === "price" ? roundPrice(v, params.round_step) : v) : fx }; }));   // Streamlit: giữ đủ số lẻ, Unit làm tròn theo cấu hình
    setMsg(bad ? { ok: false, t: `Công thức ${k === "ap" ? "AP" : "giá bán"} không hợp lệ ở ${bad} dòng — giữ giá cũ.` } : { ok: true, t: `✨ Đã áp dụng công thức ${k === "ap" ? "AP" : "Unit Price"} cho ${n} dòng.` }); };
  const applyMargin = () => { let fail = 0;
    setLines(lines.map((l) => { if (!(l.code || l.name || l.specs)) return l; const r = applyTarget(l, activeParams, Number(target) || 0); if (!r) { fail++; return l; }
      return { ...resolveLine(l, params), ap: String(r.ap), ...(r.price != null ? { price: String(r.price) } : {}) }; }));   // Streamlit xóa công thức ô khi tính theo % LN
    setMsg(fail ? { ok: false, t: `${fail} dòng không đạt được % mục tiêu (thiếu giá vốn hoặc giá bán quá thấp).` } : { ok: true, t: `Đã tính giá theo LN ${target}% (dòng có giá bán: giữ giá, tính AP).` }); };
  const save = () => start(async () => {
    setMsg(null);
    if (!quoteNo.trim()) return setMsg({ ok: false, t: "Nhập số báo giá hoặc bấm Số tự động." });
    const r = await saveQuoteAction({ customer, custCode: codes[customer] ?? "", quoteNo, entity, warranty, params, service, lines: lines.map((l) => ({ ...l, category })), ...(prj ? { project: { code: prj.code, ids: prj.ids } } : {}) });
    if (!r.ok) return setMsg({ ok: false, t: (r as any).msg });
    const x = r as any; if (prj && x.status !== "same") setPrj(null);
    setMsg({ ok: true, t: (x.status === "same" ? `Báo giá ${x.no} không đổi so với bản đã lưu – không lưu thêm.` : `Đã lưu báo giá ${x.no} (${x.n} dòng).`) + (prj && x.status !== "same" ? ` Đã gắn vào dự án ${prj.code}.` : "") });
  });
  // Chọn khách / thêm dòng -> tự điền mã nội bộ KH + NCC từ Kho của khách (chỉ ô trống)
  const link = (ls: Line[], cust = customer) => { if (!customers.includes(cust) || !ls.some((l) => l.code || l.code2)) return;
    start(async () => { const r = await linkCustAction(ls, cust); if (r.n) { setLines((cur) => (cur.length === r.lines.length ? r.lines.map((l, i) => ({ ...cur[i], code: cur[i].code || l.code, code2: cur[i].code2 || l.code2, supplier: cur[i].supplier || l.supplier })) : cur));
      setMsg({ ok: true, t: `Đã tự điền mã nội bộ KH / NCC cho ${r.n} dòng (từ Kho của ${cust}).` }); } }); };
  const cols = (full ? FULL : COMPACT).filter((x) => seeCost || !x.cost), editKeys = cols.filter((x) => !x.out).map((x) => x.k);
  // Dán như Excel: vùng nhiều dòng × nhiều cột từ ô đang đứng -> điền xuống & sang phải theo đúng thứ tự cột đang hiện, thiếu dòng thì thêm.
  // Linh hoạt: có dòng tiêu đề -> ghép theo TÊN cột; cột đầu là STT 1,2,3… mà dán vào ô Part number -> bỏ cột STT; bỏ dòng Total/Tổng cộng.
  const pasteGrid = (e: React.ClipboardEvent<HTMLInputElement>, i: number, k: string) => { if (applyPaste(e.clipboardData.getData("text/plain"), i, k)) e.preventDefault(); };
  const applyPaste = (text: string, i: number, k: string, one = false) => {
    let grid = parseTSV(text); if (!grid.length || (!one && grid.length === 1 && grid[0].length === 1)) return false;
    grid = grid.filter((r) => !isTotalRow(r)); if (!grid.length) return true;
    const ok = new Set(editKeys), head = grid[0].map(headKey), byName = head.filter((h) => h && ok.has(h)).length >= 2;
    let keys: string[];
    if (byName) { keys = head.map((h) => (h && ok.has(h) ? h : "")); grid = grid.slice(1); }
    else { const all = cols.map((x) => (x.out ? "" : x.k)), c0 = all.indexOf(k);
      if (k === all[0] && grid[0].length > 1 && grid.every((r, j) => r[0] === String(Number(grid[0][0]) + j))) grid = grid.map((r) => r.slice(1));
      keys = all.slice(c0); }
    if (!grid.length) return true;
    const out = [...lines]; grid.forEach((row, r) => { const j = i + r; out[j] = { ...(out[j] ?? emptyLine()) };
      row.forEach((v, c) => { const key = keys[c]; if (key) (out[j] as any)[key] = v; }); });
    setLines(out); link(out);
    setMsg({ ok: true, t: `Đã dán ${grid.length} dòng × ${Math.max(...grid.map((r) => r.length))} cột${byName ? " (ghép theo tên cột)" : ""}.` }); return true; };
  // Chọn vùng như Excel: kéo chuột qua các ô / Shift+click / bấm tiêu đề cột (cả cột) / bấm số No (cả dòng) -> Ctrl+C chép, Ctrl+V dán, Delete xóa
  type Sel = { a: [number, number]; b: [number, number] };
  const [sel, setSel] = useState<Sel | null>(null), drag = useRef(false), tbl = useRef<HTMLTableElement>(null);
  const rng = sel && { r0: Math.min(sel.a[0], sel.b[0]), r1: Math.max(sel.a[0], sel.b[0]), c0: Math.min(sel.a[1], sel.b[1]), c1: Math.max(sel.a[1], sel.b[1]) };
  const multi = !!rng && (rng.r0 !== rng.r1 || rng.c0 !== rng.c1 || (sel as any).hard);
  const inSel = (i: number, ci: number) => multi && i >= rng!.r0 && i <= rng!.r1 && ci >= rng!.c0 && ci <= rng!.c1;
  const offInputs = () => { (document.activeElement as HTMLElement | null)?.blur?.(); window.getSelection()?.removeAllRanges(); };
  const cellTxt = (i: number, ci: number) => { const x = cols[ci], l = lines[i], c = calc[i]; if (!x || !l) return "";
    return x.k === "custCode" ? codes[customer] ?? "" : x.out ? x.out(c) : autoBuy(l, c, x.k) ? n0(c.buy) : String(showCell(l, resolveLine(l, params), i, x.k) ?? ""); };
  const cellEv = (i: number, ci: number) => ({
    onMouseDown: (e: React.MouseEvent) => { if (e.button) return; if (e.shiftKey && sel) { e.preventDefault(); offInputs(); setSel({ a: sel.a, b: [i, ci], hard: true } as Sel); return; }
      drag.current = true; setSel({ a: [i, ci], b: [i, ci] }); },
    onMouseEnter: () => { if (!drag.current || !sel) return; offInputs(); setSel({ a: sel.a, b: [i, ci] }); } });
  const colSel = (ci: number, shift: boolean) => { offInputs(); const last = Math.max(lines.length - 1, 0);
    setSel({ a: [0, shift && sel ? sel.a[1] : ci], b: [last, ci], hard: true } as Sel); };
  const rowSel = (i: number, shift: boolean) => { offInputs(); setSel({ a: [shift && sel ? sel.a[0] : i, 0], b: [i, cols.length - 1], hard: true } as Sel); };
  useEffect(() => {
    const up = () => { drag.current = false; };
    const down = (e: MouseEvent) => { if (!tbl.current?.contains(e.target as Node)) setSel(null); };
    const busy = () => { const a = document.activeElement as HTMLInputElement | null; return !!a && /INPUT|TEXTAREA|SELECT/.test(a.tagName) && !tbl.current?.contains(a); };
    const copy = (e: ClipboardEvent) => { if (!multi || !rng || busy() || (document.activeElement as HTMLElement)?.tagName === "INPUT") return;
      const t = Array.from({ length: rng.r1 - rng.r0 + 1 }, (_, r) => Array.from({ length: rng.c1 - rng.c0 + 1 }, (_, c) => { const v = cellTxt(rng.r0 + r, rng.c0 + c); return /[\t\n"]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; }).join("\t")).join("\r\n");
      e.clipboardData?.setData("text/plain", t); e.preventDefault(); setMsg({ ok: true, t: `Đã chép ${rng.r1 - rng.r0 + 1} dòng × ${rng.c1 - rng.c0 + 1} cột – dán (Ctrl+V) vào Excel hoặc ô bất kỳ.` }); };
    const paste = (e: ClipboardEvent) => { if (!multi || !rng || (document.activeElement as HTMLElement)?.tagName === "INPUT" || busy()) return;
      const all = cols.map((x) => x.k), k = all.slice(rng.c0).find((kk, j) => !cols[rng.c0 + j].out) ?? ""; if (!k) return;
      if (applyPaste(e.clipboardData?.getData("text/plain") ?? "", rng.r0, k, true)) e.preventDefault(); };
    const key = (e: KeyboardEvent) => { if (!multi || !rng || (document.activeElement as HTMLElement)?.tagName === "INPUT" || busy()) return;
      if (e.key === "Escape") setSel(null);
      if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); const ks = cols.slice(rng.c0, rng.c1 + 1).filter((x) => !x.out).map((x) => x.k);
        setLines((ls) => ls.map((l, i) => (i < rng.r0 || i > rng.r1 ? l : { ...l, ...Object.fromEntries(ks.map((kk) => [kk, kk === "qty" ? "1" : ""])) }))); } };
    window.addEventListener("mouseup", up); document.addEventListener("mousedown", down); document.addEventListener("copy", copy); document.addEventListener("paste", paste); document.addEventListener("keydown", key);
    return () => { window.removeEventListener("mouseup", up); document.removeEventListener("mousedown", down); document.removeEventListener("copy", copy); document.removeEventListener("paste", paste); document.removeEventListener("keydown", key); };
  });
  const lookup = (i: number) => start(async () => setLook({ i, rows: await lookupKho([lines[i].code, lines[i].name, lines[i].specs].filter(Boolean).join(" ").slice(0, 60)) }));
  const pick = (i: number, k: any) => { setLines((ls) => ls.map((l, j) => (j === i ? { ...l, code: l.code || k.code, name: l.name || k.name, specs: l.specs || k.specs, supplier: k.sup,
    rmb: k.rmb ? String(k.rmb) : l.rmb, buyVnd: !k.rmb && k.vnd ? String(k.vnd) : l.buyVnd, rate: k.rmb && k.vnd ? String(Math.round(k.vnd / k.rmb)) : l.rate } : l))); setLook(null); };

  if (!draftReady) return null;

  return (
    <div className="space-y-[1vw]">
      {draftError && <p role="alert" className="text-bad">Trình duyệt chưa lưu được bản nháp.</p>}
      <div className="flex gap-2">{["🆕 Hàng mới", "🔧 Sửa chữa & Dịch vụ"].map((t, i) => <button key={t} type="button" onClick={() => setService(!!i)}
        className={`rounded-lg px-3 py-1.5 text-sm ${service === !!i ? "bg-electric/70 text-ink" : "border border-white/15"}`}>{t}</button>)}
        {service && <span className="self-center text-xs text-sub">Thêm từng hạng mục (nhân công, vật tư, dịch vụ…) và tự nhập giá vốn VND.</span>}</div>
      {prj && <p className="rounded-lg border border-electric/40 px-3 py-2 text-sm">📁 Báo giá cho dự án <b>{prj.code}</b> · {prj.name} ({prj.ids.length} hạng mục nháp). Lưu xong sẽ gắn số BG vào dự án và đánh dấu hạng mục đã báo giá.</p>}
      <div className="glass grid gap-3 p-4 md:grid-cols-5">
        <label className="text-sm text-sub">Pháp nhân<select value={entity} onChange={(e) => setEntity(e.target.value)} className={`${inp} mt-1 text-ink`}><option value="">(không)</option>{ENTITIES.map((e) => <option key={e}>{e}</option>)}</select></label>
        <label className="text-sm text-sub">Chọn Khách Hàng *<input list="custs" value={customer} onChange={(e) => { setCustomer(e.target.value); link(lines, e.target.value); }} className={`${inp} mt-1 text-ink`} /><datalist id="custs">{customers.map((c) => <option key={c} value={c} />)}</datalist></label>
        <label className="text-sm text-sub">Mã khách hàng<input value={codes[customer] ?? ""} disabled title="Mã định danh trong Master data, tự cập nhật khi chọn khách hàng." className={`${inp} mt-1 text-ink opacity-70`} /></label>
        <div>
          <label className="text-sm text-sub">Số Báo Giá<input value={quoteNo} onChange={(e) => setQuoteNo(e.target.value)} className={`${inp} mt-1 text-ink`} /></label>
          <button type="button" disabled={pending} className="mt-1 text-xs text-cyan" onClick={() => start(async () => {
            try {
              const suggested = await suggestNoAction();
              setQuoteNo((current) => current === quoteNo ? suggested : current);
            } catch {
              setMsg({ ok: false, t: "Chưa tạo được số báo giá tự động. Thử lại khi có kết nối." });
            }
          })}>Số tự động</button>
        </div>
        <label className="text-sm text-sub">🛡 Bảo hành<select value={wOther || !WARRANTY_OPTS.includes(warranty) ? OTHER : warranty} onChange={(e) => { const v = e.target.value, o = v === OTHER; setWOther(o); setWarranty(o ? "" : v); }} className={`${inp} mt-1 text-ink`}>{[...WARRANTY_OPTS, OTHER].map((w) => <option key={w}>{w}</option>)}</select>
          {(wOther || !WARRANTY_OPTS.includes(warranty)) && <input autoFocus value={warranty} onChange={(e) => setWarranty(e.target.value)} placeholder="Nhập nội dung bảo hành" className={`${inp} mt-1 text-ink`} />}</label>
      </div>
      <details open className="glass p-4">
        <summary className="cursor-pointer font-semibold">⚙️ Cấu hình chi phí <span className="ml-2 text-sm font-normal text-sub">{summary || "chưa đặt (bấm để mở)"}</span></summary>
        <div key={ver} className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-5 xl:grid-cols-10">
          <label className="text-xs text-sub">Loại hàng<select value={category} onChange={(e) => setCategory(e.target.value)} className={`${inp} mt-1 text-ink`}>{["Spare Part", "Service", "Solution", "Other"].map((v) => <option key={v} value={v}>{v}</option>)}</select></label>
          {([["end", "End user %"], ["buy", "Buyer %"], ["pay", "Payback %"], ["mgmt", "Quản lý %"], ["tax", "Thuế NK %"], ["vat", "VAT chi phí %"], ["trans", "Vận chuyển/dòng"], ["rate", "Tỷ giá RMB"], ["round_step", "Làm tròn giá"]] as [NumericParam, string][]).map(([k, l]) => (
            <label key={k} className="text-xs text-sub">{l}{k === "vat" ? <select value={params.vat} onChange={(e) => P("vat", e.target.value)} className={`${inp} mt-1 text-ink`}>{[0, 8, 10].map((v) => <option key={v} value={v}>{v}%</option>)}</select>
              : k === "round_step" ? <select value={params.round_step} onChange={(e) => P("round_step", e.target.value)} className={`${inp} mt-1 text-ink`}>{[0, 100, 1000, 10000].map((v) => <option key={v} value={v}>{v ? `lên ${v.toLocaleString("vi-VN")}` : "không"}</option>)}</select>
              : <input defaultValue={params[k] || ""} onChange={(e) => P(k, e.target.value)} className={`${inp} mt-1 text-ink`} />}</label>))}
        </div>
        <button type="button" onClick={applyCosts} className="mt-3 rounded-lg bg-electric/70 px-4 py-1.5 text-sm font-semibold text-ink" title="Ghi cấu hình này xuống tất cả dòng và tính lại tiền End user, Buyer, thuế, VAT, vận chuyển, lãi">✅ Apply cấu hình chi phí</button>
      </details>
      <details className="glass p-4">
        <summary className="cursor-pointer font-semibold">🧮 Công thức giá <span className="ml-2 text-sm font-normal text-sub">AP / giá bán, tính giá theo % lãi mục tiêu – áp cho tất cả dòng</span></summary>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          <label className="text-xs text-sub">Công thức AP<div className="mt-1 flex gap-1"><input value={fAp} onChange={(e) => setFAp(e.target.value)} placeholder="vd BUY*1.1" title={FHELP} className={`${inp} text-ink`} /><button type="button" onClick={() => applyF("ap", fAp)} className="whitespace-nowrap rounded-lg bg-electric/70 px-3 text-ink">Apply AP</button></div></label>
          <label className="text-xs text-sub">Công thức giá bán (Unit)<div className="mt-1 flex gap-1"><input value={fUnit} onChange={(e) => setFUnit(e.target.value)} placeholder="vd AP*1.2" title={FHELP} className={`${inp} text-ink`} /><button type="button" onClick={() => applyF("price", fUnit)} className="whitespace-nowrap rounded-lg bg-electric/70 px-3 text-ink">Apply Unit</button></div></label>
          <label className="text-xs text-sub">🎯 % lãi mục tiêu<div className="mt-1 flex gap-1"><input value={target} onChange={(e) => setTarget(e.target.value)} className={`${inp} text-ink`} /><button type="button" onClick={applyMargin} className="whitespace-nowrap rounded-lg bg-electric/70 px-3 text-ink" title="Tự tính giá để lãi = % này. Dòng đã có giá bán: giữ giá bán, tính AP.">🎯 Tính giá theo % LN</button></div></label>
          {service && <label className="col-span-2 text-xs text-sub">Hóa đơn đầu vào
            <select value={params.cit_on_sales ? "missing" : "present"}
              onChange={(e) => setParams({ ...params, cit_on_sales: e.target.value === "missing" })} className={`${inp} mt-1 text-ink`}>
              <option value="present">Có hóa đơn đầu vào</option>
              <option value="missing">Không có hóa đơn đầu vào</option>
            </select>
          </label>}
          {activeParams.cit_on_sales && <label className="text-xs text-sub">Thuế thu nhập doanh nghiệp %
            <input type="number" min="0" step="any" value={params.cit} onChange={(e) => P("cit", e.target.value)} className={`${inp} mt-1 text-ink`} />
          </label>}
        </div>
      </details>
      <div className="glass overflow-x-auto p-3">
        <div className="mb-2 flex items-center gap-3 text-xs text-sub"><span>{lines.length} hạng mục · Nhập hoặc dán (Ctrl+V) cả cột / cả vùng từ Excel vào ô bất kỳ. Chép: kéo chuột chọn vùng hoặc bấm tiêu đề cột → Ctrl+C. Công thức: =BUY*1.2, =AP*1.25, =RMB*RATE.</span>
          <label className="ml-auto flex items-center gap-1 whitespace-nowrap"><input type="checkbox" checked={full} onChange={(e) => setFull(e.target.checked)} />Đủ cột</label></div>
        <datalist id="sups">{suppliers.map((v) => <option key={v} value={v} />)}</datalist>
        <table ref={tbl} className={`text-sm ${multi ? "select-none" : ""}`}>
          <thead className="text-left text-sub"><tr><th className="px-1">No</th>{cols.map((x, ci) => <th key={x.k} onMouseDown={(e) => { e.preventDefault(); colSel(ci, e.shiftKey); }} title="Bấm để chọn cả cột (Shift = nhiều cột), Ctrl+C để chép"
              className={`cursor-pointer select-none px-1 hover:text-ink ${x.w} ${x.out ? "text-right" : ""} ${multi && ci >= rng!.c0 && ci <= rng!.c1 ? "text-cyan" : ""}`}>{x.l}</th>)}
            {full && <th className="px-1">Cảnh báo</th>}<th></th></tr></thead>
          <tbody>{lines.map((l, i) => { const c = calc[i], rl = resolveLine(l, params); return (
            <tr key={i} className="border-t border-white/5 align-top">
              <td onMouseDown={(e) => { e.preventDefault(); rowSel(i, e.shiftKey); }} title="Bấm để chọn cả dòng" className="cursor-pointer select-none px-1 py-1.5 text-sub hover:text-ink">{i + 1}</td>
              {cols.map((x, ci) => { const hl = inSel(i, ci) ? "bg-electric/25" : ""; return x.k === "custCode" ? <td key={x.k} {...cellEv(i, ci)} className={`px-1 py-2 text-sub ${hl}`}>{codes[customer] ?? ""}</td> : x.out ? <td key={x.k} {...cellEv(i, ci)} className={`whitespace-nowrap px-1 py-2 text-right ${hl} ${x.k === "profit" || x.k === "pct" ? (c.profit < 0 ? "text-bad" : "text-ok") : ""}`}>{x.out(c)}</td>
                : <td key={x.k} {...cellEv(i, ci)} className={`px-1 py-1 ${x.w} ${hl}`}><input value={autoBuy(l, c, x.k) ? n0(c.buy) : showCell(l, rl, i, x.k)} readOnly={autoBuy(l, c, x.k)} data-cell={`${i}:${x.k}`} list={x.k === "supplier" ? "sups" : undefined} onFocus={() => setFoc(`${i}:${x.k}`)} onBlur={() => setFoc("")}
                  onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); const nx = document.querySelector<HTMLInputElement>(`[data-cell="${i + 1}:${x.k}"]`); nx ? nx.focus() : e.currentTarget.blur(); } }}
                  onChange={(e) => set(i, x.k as keyof Line, e.target.value)} onPaste={(e) => pasteGrid(e, i, x.k)} className={`${inp} ${isFormula((l as any)[x.k]) ? "text-cyan" : autoBuy(l, c, x.k) ? "opacity-70" : ""}`} title={autoBuy(l, c, x.k) ? "Tự tính = Giá mua (RMB) × tỷ giá" : isFormula((l as any)[x.k]) ? `Công thức: ${(l as any)[x.k]}` : undefined}
                  placeholder={x.k === "buyVnd" && c.rmb > 0 ? n0(c.buy) : undefined} /></td>; })}
              {full && <td className="max-w-[22ch] px-1 py-2 text-xs text-warn">{[l.note, ...c.warn].filter(Boolean).join(" · ")}</td>}
              <td className="whitespace-nowrap px-1 py-1">
                {seeCost && <button type="button" title="Tra giá mua trong Kho" onClick={() => lookup(i)} className="px-1">🔎</button>}
                <button type="button" title="Xóa dòng" onClick={() => setLines((ls) => (ls.length > 1 ? ls.filter((_, j) => j !== i) : [emptyLine()]))} className="px-1 text-bad">✕</button></td>
            </tr>); })}</tbody>
        </table>
        {cand && <div className="mt-3 space-y-2 rounded-xl border border-warn/50 p-3 text-sm">
          <div><b>⚖️ Xác nhận data kho cho {cand.length} mặt hàng.</b> <span className="text-sub">Chọn 1 dòng kho đúng cho mỗi mặt hàng (giá chỉ áp sau khi bạn đồng ý). Chọn "Hàng mới" nếu không phải hàng trong kho.</span></div>
          <div className="overflow-x-auto"><table className="w-full text-xs"><thead className="text-left text-sub"><tr><th className="pr-2">No</th><th className="pr-2">Hàng báo giá</th><th className="pr-2">Chọn</th><th className="pr-2">Loại</th><th className="pr-2">Hàng trong kho</th><th className="pr-2">NCC</th><th className="pr-2">Ngày giá</th>{seeCost && <><th className="pr-2 text-right">Giá mua (VND)</th><th className="pr-2 text-right">RMB</th></>}</tr></thead>
            <tbody>{cand.map((c, ci) => [...c.opts.map((o, j) => <tr key={`${ci}-${j}`} className={j === 0 ? "border-t border-white/10" : ""}>
              <td className="pr-2">{j === 0 ? c.i + 1 : ""}</td><td className="pr-2">{j === 0 ? [lines[c.i]?.code, lines[c.i]?.name, lines[c.i]?.specs].filter(Boolean).join(" · ") : ""}</td>
              <td className="pr-2"><input type="radio" name={`cand${ci}`} checked={c.pick === j} onChange={() => setCand((cs) => cs!.map((x, n) => (n === ci ? { ...x, pick: j } : x)))} /></td>
              <td className="pr-2">{o.kind}</td><td className="pr-2">{[o.k.item_code, o.k.item_name, o.k.specs].filter(Boolean).join(" · ")}</td><td className="pr-2">{o.k.supplier_name}</td>
              <td className="pr-2">{o.k.date ? o.k.date.split("-").reverse().join("/") : ""}</td>{seeCost && <><td className="pr-2 text-right">{o.k.buy > 0 ? n0(o.k.buy) : "chưa có"}</td><td className="pr-2 text-right">{Number(o.k.buying_price_rmb) > 0 ? o.k.buying_price_rmb : ""}</td></>}</tr>),
              <tr key={`${ci}-x`} className={c.opts.length ? "" : "border-t border-white/10"}><td className="pr-2">{c.opts.length ? "" : c.i + 1}</td><td className="pr-2">{c.opts.length ? "" : [lines[c.i]?.code, lines[c.i]?.name].filter(Boolean).join(" · ")}</td>
                <td className="pr-2">{c.opts.length > 0 && <input type="radio" name={`cand${ci}`} checked={c.pick < 0} onChange={() => setCand((cs) => cs!.map((x, n) => (n === ci ? { ...x, pick: -1 } : x)))} />}</td>
                <td className="pr-2" colSpan={6}>{c.opts.length > 0 && "🆕 Hàng mới (không dùng kho)"}{c.old && <label className="ml-4"><input type="checkbox" checked={c.useOld} onChange={(e) => setCand((cs) => cs!.map((x, n) => (n === ci ? { ...x, useOld: e.target.checked } : x)))} /> 📜 Dùng giá đã báo {n0(c.old.price)} ({c.old.date.split("-").reverse().join("/")} · BG {c.old.quote_no})</label>}</td></tr>])}</tbody></table></div>
          <div className="flex gap-2"><button type="button" onClick={() => applyCand(true)} className="rounded-lg bg-ok/80 px-3 py-1.5 font-semibold text-midnight">✅ Dùng data kho cho dòng đã chọn</button>
            <button type="button" onClick={() => applyCand(false)} className="rounded-lg border border-white/15 px-3 py-1.5">✖ Không dùng – giữ giá đang nhập</button></div></div>}
        {nb && <div className="mt-3 space-y-2 rounded-xl border border-cyan/40 p-3 text-sm">
          <div><b>💲 {nb.length} dòng có giá mua mới cần lưu</b> <span className="text-sub">– tick dòng muốn lưu (thêm giá mới ngày hôm nay, giá cũ giữ làm lịch sử). Điền NCC nếu còn trống.</span></div>
          <div className="overflow-x-auto"><table className="w-full text-xs"><thead className="text-left text-sub"><tr><th className="pr-2">Lưu</th><th className="pr-2">No</th><th className="pr-2">Hàng</th><th className="pr-2 text-right">Giá mua mới (VND)</th><th className="pr-2 text-right">Giá mua mới (RMB)</th><th className="pr-2 text-right">Tỷ giá</th><th className="pr-2">So với kho</th><th className="pr-2">NCC</th></tr></thead>
            <tbody>{nb.map((x, j) => <tr key={j} className="border-t border-white/5"><td className="pr-2"><input type="checkbox" checked={x.on} onChange={(e) => setNb((a) => a!.map((y, n) => (n === j ? { ...y, on: e.target.checked } : y)))} /></td>
              <td className="pr-2">{x.i + 1}</td><td className="pr-2">{[x.rec.item_code, x.rec.item_name, x.rec.specs].filter(Boolean).join(" · ")}</td><td className="pr-2 text-right">{n0(x.buy)}</td>
              <td className="pr-2 text-right">{x.rmb > 0 ? +x.rmb.toFixed(2) : ""}</td><td className="pr-2 text-right">{x.rate || ""}</td><td className="pr-2">{x.why}</td>
              <td className="pr-2"><input value={x.supplier} onChange={(e) => setNb((a) => a!.map((y, n) => (n === j ? { ...y, supplier: e.target.value } : y)))} className={`${inp} py-1`} /></td></tr>)}</tbody></table></div>
          <div className="flex gap-2"><button type="button" disabled={pending} onClick={saveNewBuy} className="rounded-lg bg-electric/70 px-3 py-1.5 font-semibold disabled:opacity-50">💾 Thêm giá mới vào kho</button>
            <button type="button" onClick={() => setNb(null)} className="rounded-lg border border-white/15 px-3 py-1.5">Không lưu giá mua vào kho</button></div></div>}
        {look && <div className="mt-2 rounded-xl border border-cyan/40 p-2 text-sm"><div className="mb-1 flex"><b>Kho cho dòng {look.i + 1}</b><button onClick={() => setLook(null)} className="ml-auto text-sub">Đóng</button></div>
          {look.rows.length ? look.rows.map((k, j) => <button key={j} onClick={() => pick(look.i, k)} className="flex w-full gap-3 rounded px-2 py-1 text-left hover:bg-white/5">
            <span className="font-mono">{k.code}</span><span className="truncate text-sub">{k.name} {k.specs}</span><span className="ml-auto whitespace-nowrap">{k.sup} · {k.rmb ? `${k.rmb} RMB` : `${n0(k.vnd)} VND`} · {k.d}</span></button>)
            : <div className="text-sub">Không thấy trong Kho.</div>}</div>}
        <div className="mt-2 flex flex-wrap gap-2"><button type="button" disabled={pending} onClick={runMatch} className="rounded-lg bg-gradient-to-b from-electric to-royal px-3 py-1.5 text-sm font-semibold disabled:opacity-50">🔗 Matching & tính giá tại bảng này</button>
          <button type="button" onClick={() => setLines((ls) => [...ls, emptyLine()])} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">＋ Thêm dòng</button>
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
        {seeCost && activeParams.cit_on_sales && <div><div className="text-xs text-sub">Thuế thu nhập doanh nghiệp</div><div className="font-display text-2xl font-extrabold">{n0(calc.reduce((sum, row) => sum + row.citV, 0))} ₫</div></div>}
        {seeCost && <><div><div className="text-xs text-sub">Lãi</div><div className={`font-display text-2xl font-extrabold ${tot.profit < 0 ? "text-bad" : "text-ok"}`}>{n0(tot.profit)} ₫</div></div>
          <div><div className="text-xs text-sub">% lãi</div><div className="font-display text-2xl font-extrabold">{tot.total ? ((tot.profit / tot.total) * 100).toFixed(1) : "0"}%</div></div></>}
        <div className="ml-auto flex gap-2">
          {seeCost && <button type="button" disabled={!customer || pending} onClick={openNewBuy} title="So giá mua trong bảng với kho: hàng mới / rẻ hơn / đắt hơn -> tick để thêm giá mới (ngày hôm nay) vào kho" className="rounded-xl border border-white/15 px-4 py-2 disabled:opacity-50">💲 Lưu giá mua mới vào kho</button>}
          <button type="button" onClick={() => { if (confirm("Xóa bảng đang làm?")) { setLines([emptyLine()]); setQuoteNo(""); setCustomer(""); setEntity(""); setWarranty(WARRANTY_DEFAULT); setWOther(false); setService(false); setMsg(null); } }} className="rounded-xl border border-white/15 px-4 py-2">↺ Làm mới</button>
          <button type="button" disabled={pending || calc.some((c) => c.bad)} title={calc.some((c) => c.bad) ? "Có ô công thức lỗi / thiếu tỷ giá – sửa trước khi lưu" : undefined} onClick={save} className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-50">{pending ? "Đang lưu…" : "💾 Lưu lịch sử"}</button></div>
        {msg && <div className={`w-full ${msg.ok ? "text-ok" : "text-bad"}`}>{msg.ok ? "✅ " : "⚠️ "}{msg.t}{msg.ok && /lưu|không đổi/.test(msg.t) && <a href={`/quotes/view?no=${encodeURIComponent(quoteNo)}&c=${encodeURIComponent(customer)}`} className="ml-3 text-cyan underline">👁 Xem / in PDF</a>}</div>}
        <p className="w-full text-xs text-sub">👁 Xem / in và 📊 Xuất Excel đều theo đúng form báo giá của pháp nhân đã chọn.</p>
      </div>
    </div>
  );
}
