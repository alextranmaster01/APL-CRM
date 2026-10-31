import { territory, PROVINCES, REGIONS, regionOf } from "@/lib/territory";

// Dashboard › 03 Khu vực & loại hàng (render_territory của Streamlit): bản đồ tỉnh (vòng tròn = giá trị, đường đứt = khoảng cách từ VP), theo loại hàng, tỉnh × loại (top 8), bảng theo tỉnh.
const short = (v: number) => { for (const [d, u] of [[1e9, "tỷ"], [1e6, "tr"], [1e3, "k"]] as const) if (Math.abs(v) >= d) return `${(v / d).toFixed(1).replace(/\.0$/, "").replace(".", ",")} ${u}`; return Math.round(v).toLocaleString("vi-VN"); };
const COL = ["#22d3ee", "#5B8CFF", "#f59e0b", "#B58CFF", "#7FE3D6", "#94a3b8", "#3A4756", "#f472b6"];
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Territory({ allRev, inP, sp }: { allRev: any[]; inP: (d: Date | null) => boolean; sp: Record<string, string | undefined> }) {
  const basis = sp.tb === "bg" ? "bg" : "po", provs = Object.keys(PROVINCES);
  const office = PROVINCES[sp.off ?? ""] ? sp.off! : PROVINCES[process.env.OFFICE_PROVINCE ?? ""] ? process.env.OFFICE_PROVINCE! : "Hà Nội";
  const region = REGIONS.includes(sp.rg ?? "") ? sp.rg! : REGIONS.includes(regionOf(office)) ? regionOf(office) : "Toàn quốc";
  const { prov, cats, pc } = await territory(allRev, basis, office, inP);
  const label = basis === "po" ? "Doanh số PO" : "Giá trị báo giá", total = prov.reduce((a, p) => a + p.amount, 0);
  const keep = Object.entries(sp).filter(([k, v]) => v && ["p", "kho", "wr"].includes(k));
  const catCol = new Map(cats.map((c, i) => [c.category, c.category === "Chưa phân loại" ? "#3A4756" : COL[i % COL.length]]));
  const on = prov.filter((p) => p.lat != null && (region === "Toàn quốc" || p.region === region));
  const [oLat, oLon] = PROVINCES[office], lats = [...on.map((p) => p.lat!), oLat], lons = [...on.map((p) => p.lon!), oLon];
  const py = Math.max(0.25, (Math.max(...lats) - Math.min(...lats)) * 0.15), px = Math.max(0.35, (Math.max(...lons) - Math.min(...lons)) * 0.25);
  const x0 = Math.min(...lons) - px, x1 = Math.max(...lons) + px * 1.8, y0 = Math.min(...lats) - py, y1 = Math.max(...lats) + py, W = 600, H = 430;
  const X = (v: number) => ((v - x0) / (x1 - x0)) * W, Y = (v: number) => H - ((v - y0) / (y1 - y0)) * H, maxA = Math.max(...on.map((p) => p.amount), 1);
  const top = prov.slice(0, 8).map((p) => p.province), maxC = Math.max(...cats.map((c) => c.amount), 1);
  return (<section className="glass space-y-3 p-5">
    <form className="flex flex-wrap items-end gap-3">{keep.map(([k, v]) => <input key={k} type="hidden" name={k} value={v} />)}
      <div className="mr-auto"><div className="font-mono text-xs uppercase text-sub">03 · Khu vực &amp; loại hàng</div><div className="text-lg font-semibold">Doanh số theo tỉnh &amp; loại hàng</div><div className="text-xs text-sub">Machine · Spare part · Service · Solution…</div></div>
      <label className="text-xs text-sub">Đo theo<select name="tb" defaultValue={basis} className={`${sm} block`}><option value="po">Doanh số PO</option><option value="bg">Giá trị báo giá</option></select></label>
      <label className="text-xs text-sub">Văn phòng<select name="off" defaultValue={office} className={`${sm} block`}>{provs.map((p) => <option key={p}>{p}</option>)}</select></label>
      <label className="text-xs text-sub">Vùng bản đồ<select name="rg" defaultValue={region} className={`${sm} block`}>{REGIONS.map((r) => <option key={r}>{r}</option>)}</select></label>
      <button className="rounded-lg bg-cyan/20 px-3 py-1.5 text-sm text-cyan">Xem</button></form>
    {!prov.length ? <p className="text-sm text-sub">Chưa có {basis === "po" ? "PO khách" : "báo giá"} nào trong kỳ để phân tích theo tỉnh / loại hàng.</p> : <>
      <div className="grid gap-4 lg:grid-cols-5">
        <div className="lg:col-span-3">{!on.length ? <p className="text-sm text-sub">Không có doanh số ở {region}.</p> : <>
          <svg viewBox={`0 0 ${W} ${H}`} className="w-full">
            {on.map((p) => <line key={`l${p.province}`} x1={X(p.lon!)} y1={Y(p.lat!)} x2={X(oLon)} y2={Y(oLat)} stroke="#2A3A49" strokeDasharray="3 5" strokeWidth={1.2} />)}
            {on.map((p) => { const r = 8 + 24 * Math.sqrt(p.amount / maxA); return <g key={p.province}><circle cx={X(p.lon!)} cy={Y(p.lat!)} r={r} fill="#22d3ee" fillOpacity={0.18} stroke="#22d3ee" strokeWidth={1.5}><title>{`${p.province}: ${p.amount.toLocaleString("vi-VN")} · ${p.customers} KH${p.km ? ` · ${p.km} km` : ""} · ${p.top_cat}`}</title></circle>
              <circle cx={X(p.lon!)} cy={Y(p.lat!)} r={3.5} fill="#22d3ee" /><text x={X(p.lon!) + r + 6} y={Y(p.lat!) - 4} fontSize={12.5} fontWeight={600} fill="currentColor">{p.province}</text>
              <text x={X(p.lon!) + r + 6} y={Y(p.lat!) + 10} fontSize={11} fill="#94a3b8">{`${short(p.amount)} · ${p.customers} KH${p.km ? ` · ${p.km} km` : ""}`}</text></g>; })}
            <circle cx={X(oLon)} cy={Y(oLat)} r={7} fill="currentColor" /><text x={X(oLon)} y={Y(oLat) + 22} fontSize={12} fontWeight={600} textAnchor="middle" fill="currentColor">{office} · VP</text>
          </svg>
          <p className="text-xs text-sub">{label} · {region} · {short(on.reduce((a, p) => a + p.amount, 0))} / tổng {short(total)} · khoảng cách = đường bộ ước tính từ {office}</p></>}</div>
        <div className="space-y-4 lg:col-span-2">
          <div><div className="mb-2 font-mono text-xs uppercase text-sub">Theo loại hàng</div>
            {cats.map((c) => <div key={c.category} className="mb-1.5 grid grid-cols-[9rem_1fr] items-center gap-2 text-sm"><span className="truncate">{c.category}</span>
              <div className="flex items-center gap-2"><div className="h-4 rounded" style={{ width: `${(c.amount / maxC) * 70}%`, background: catCol.get(c.category) }} /><span className="whitespace-nowrap font-mono text-xs text-sub">{short(c.amount)} · {c.share.toFixed(0)}%</span></div></div>)}
            {cats.some((c) => c.category === "Chưa phân loại") && <p className="text-xs text-sub">“Chưa phân loại” = PO/báo giá cũ chưa có loại hàng – từ giờ chọn loại ở cột 'Loại hàng' khi làm báo giá / PO.</p>}</div>
          <div><div className="mb-2 font-mono text-xs uppercase text-sub">Tỉnh × loại hàng (top 8)</div>
            {top.map((t) => { const row = pc.filter((x) => x.province === t), sum = row.reduce((a, x) => a + x.amount, 0) || 1;
              return <div key={t} className="mb-1.5 grid grid-cols-[9rem_1fr] items-center gap-2 text-sm"><span className="truncate">{t}</span><div className="flex h-3.5 overflow-hidden rounded">{row.map((x) => <div key={x.category} title={`${x.category}: ${x.amount.toLocaleString("vi-VN")}`} style={{ width: `${(x.amount / sum) * 100}%`, background: catCol.get(x.category) }} />)}</div></div>; })}
            <div className="mt-2 flex flex-wrap gap-3 text-xs text-sub">{cats.map((c) => <span key={c.category}><span className="mr-1 inline-block h-2 w-2 rounded-full" style={{ background: catCol.get(c.category) }} />{c.category}</span>)}</div></div>
        </div>
      </div>
      <details><summary className="cursor-pointer text-sm">📋 Bảng doanh số theo tỉnh ({prov.length} tỉnh)</summary>
        <table className="mt-2 w-full text-sm"><thead className="text-left text-sub"><tr><th>Tỉnh</th><th>Vùng</th><th className="text-right">Số khách</th><th className="text-right">Số dòng</th><th className="text-right">Giá trị (VND)</th><th className="text-right">%</th><th className="text-right">Km từ VP</th><th className="text-right">~Thời gian</th><th className="pl-3">Loại chính</th></tr></thead>
          <tbody>{prov.map((p) => <tr key={p.province} className="border-t border-white/5"><td>{p.province}</td><td>{p.region}</td><td className="text-right">{p.customers}</td><td className="text-right">{p.lines}</td><td className="text-right">{Math.round(p.amount).toLocaleString("vi-VN")}</td><td className="text-right">{p.share.toFixed(1)}%</td>
            <td className="text-right">{p.km ?? ""}</td><td className="text-right">{p.minutes == null ? "" : `${Math.floor(p.minutes / 60)}h${String(p.minutes % 60).padStart(2, "0")}`}</td><td className="pl-3">{p.top_cat}</td></tr>)}</tbody></table></details></>}
  </section>);
}
