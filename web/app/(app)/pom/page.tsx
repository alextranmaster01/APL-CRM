import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { pomData } from "@/lib/pom";
import { poRegister, NCC_STATE_OPTS, SOURCES, STAGES, type F } from "@/lib/poReg";
import NoAccess from "@/components/NoAccess";
import PoNew from "@/components/PoNew";
import { fetchAll } from "@/lib/db";
import { inputCls } from "@/components/Filter";
import { pomAction } from "./actions";

export const dynamic = "force-dynamic";
type SP = Record<string, string | string[] | undefined>;
const btn = "rounded-lg px-3 py-1.5 text-sm", sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";
const MODES = ["PO khách", "PO NCC", "Lưu trữ"];
const arr = (v: SP[string]) => (v == null ? [] : Array.isArray(v) ? v : [v]).filter(Boolean) as string[];
const one = (v: SP[string]) => (Array.isArray(v) ? v[0] : v) ?? "";
const vnd = (n: number) => Math.round(n).toLocaleString("vi-VN");
const dmy = (d: Date | null) => (d ? d.toLocaleDateString("en-GB") : "");
const dayDmy = (n: number | null) => (n == null ? "" : new Date(n * 864e5).toLocaleDateString("en-GB", { timeZone: "UTC" }));
const cell = (v: any) => (typeof v === "number" ? v.toLocaleString("vi-VN") : String(v ?? ""));

function Table({ rows, cols }: { rows: any[]; cols?: string[] }) {
  const c = cols ?? [...new Set(rows.flatMap((r) => Object.keys(r)))].filter((k) => !k.startsWith("_"));
  return <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="text-left text-sub"><tr>{c.map((k) => <th key={k} className="whitespace-nowrap py-1.5 pr-3">{k}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={i} className="border-t border-white/5">{c.map((k) => <td key={k} className="py-1.5 pr-3">{cell(r[k])}</td>)}</tr>)}</tbody></table></div>;
}

export default async function Pom({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Quản lý PO")) return <NoAccess page="Quản lý PO" />;
  const mode = MODES.includes(one(f.m)) ? one(f.m) : "PO khách", sel = one(f.sel), panel = one(f.p);
  const fl: F = { kw: one(f.q).trim(), cust: one(f.c), year: one(f.y), mon: one(f.mo), src: f.fs ? arr(f.src) : ["PO đã lưu"], sales: arr(f.sl), stages: arr(f.stg), alerts: arr(f.al), ncc: arr(f.nc) };
  // Giữ bộ lọc khi bấm dòng / đổi panel
  const base = new URLSearchParams(); base.set("m", mode);
  for (const [k, v] of Object.entries(f)) if (!["m", "sel", "p", "ok", "err", "c2"].includes(k)) for (const x of arr(v)) base.append(k, x);
  const href = (o: Record<string, string>) => { const p = new URLSearchParams(base); for (const [k, v] of Object.entries(o)) v ? p.set(k, v) : p.delete(k); return `/pom?${p}`; };
  const back = href({ sel, p: "" });
  const msg = <>{f.ok && <p className="text-sm text-emerald-400">✅ {one(f.ok)}</p>}{f.err && <p className="text-sm text-rose-400">{one(f.err)}</p>}</>;
  const tabs = <div className="flex flex-wrap gap-2">{MODES.map((m) => <Link key={m} href={`/pom?m=${encodeURIComponent(m)}`} className={`rounded-full border px-4 py-1.5 text-sm ${m === mode ? "border-cyan/60 bg-electric/30 font-semibold" : "border-white/10 text-sub hover:bg-electric/10"}`}>{m}</Link>)}<Link href="/pom/history" className="rounded-full border border-white/10 px-4 py-1.5 text-sm text-sub hover:bg-electric/10">Lịch sử PO</Link></div>;
  const head = <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Quản lý PO</h1>;

  if (mode === "Lưu trữ") {
    const c = one(f.c2), { custs, nums, arch } = await pomData(c);
    return (
      <div className="space-y-[1vw]">{head}{msg}{tabs}
        <p className="text-sm text-sub">Bản đã xóa được tách khỏi danh sách và tổng tiền. Khôi phục cần mật khẩu.</p>
        <form className="glass flex gap-2 p-4"><input type="hidden" name="m" value="Lưu trữ" /><select name="c2" defaultValue={c} className={inputCls}><option value="">— Khách hàng —</option>{custs.map((x) => <option key={x}>{x}</option>)}</select><button className={`${btn} bg-cyan/20 text-cyan`}>Xem PO</button></form>
        {c && <form action={pomAction} className="glass space-y-3 p-4"><input type="hidden" name="c" value={c} /><input type="hidden" name="back" value={`/pom?m=${encodeURIComponent("Lưu trữ")}&c2=${encodeURIComponent(c)}`} />
          <div className="flex flex-wrap gap-3 text-sm">{nums.map((n) => <label key={n} className="flex items-center gap-1"><input type="checkbox" name="n" value={n} />{n}<Link href={`/pom?ec=${encodeURIComponent(c)}&en=${encodeURIComponent(n)}`} title="📥 Mở PO để sửa toàn bộ" className="text-cyan">📥</Link></label>)}{!nums.length && <span className="text-sub">Khách này chưa có PO.</span>}</div>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="ok" value="1" />Xác nhận xoá PO đã chọn cùng tracking, NCC, chi phí (lưu bản khôi phục)</label>
          <div className="flex gap-2"><input type="password" name="pw" placeholder="Mật khẩu của bạn" required className={inputCls} /><button className={`${btn} bg-rose-500/20 text-rose-300`}>🗑 Xoá PO đã chọn</button></div></form>}
        {arch.length > 0 && <form action={pomAction} className="glass flex flex-wrap gap-2 p-4"><input type="hidden" name="op" value="restore" /><input type="hidden" name="back" value={`/pom?m=${encodeURIComponent("Lưu trữ")}`} />
          <b className="w-full text-sm">↩ Khôi phục PO đã xoá</b><select name="aid" className={inputCls}>{arch.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}</select>
          <input type="password" name="pw" placeholder="Mật khẩu" required className={inputCls} /><button className={`${btn} bg-cyan/20 text-cyan`}>Khôi phục</button></form>}
      </div>);
  }

  const { visible, ncc, opts, detail, nccPick, nccList } = await poRegister(mode, fl, sel);
  const custNames = [...new Set((await fetchAll("crm_customers").catch(() => [])).map((r) => String(r.short_name ?? "").trim()).filter(Boolean))].sort();
  const chosen = detail?.g;
  const ck = (name: string, list: string[], cur: string[]) => <div className="flex flex-wrap gap-x-4 gap-y-1">{list.map((x) => <label key={x} className="flex items-center gap-1"><input type="checkbox" name={name} value={x} defaultChecked={cur.includes(x)} />{x}</label>)}</div>;
  const yearNow = new Date().getFullYear();
  return (
    <div className="space-y-[1vw]">{head}{msg}
      <PoNew customers={custNames} edit={one(f.ec) && one(f.en) ? { customer: one(f.ec), number: one(f.en) } : null} />
      <form className="glass flex flex-wrap items-center gap-2 p-3"><input type="hidden" name="m" value={mode} /><input type="hidden" name="fs" value="1" />
        <input name="q" defaultValue={fl.kw} placeholder="Tra cứu số PO, khách, NCC, mã hàng, specs, HEV code…" className={`${inputCls} min-w-[260px] flex-1`} />
        <select name="c" defaultValue={fl.cust} className={inputCls}><option value="">Khách: Tất cả</option>{opts.custs.map((x) => <option key={x}>{x}</option>)}</select>
        <select name="y" defaultValue={fl.year} className={inputCls}><option value="">Năm: Tất cả</option>{Array.from({ length: yearNow - 2019 }, (_, i) => String(yearNow - i)).map((y) => <option key={y}>{y}</option>)}</select>
        <select name="mo" defaultValue={fl.mon} className={inputCls}><option value="">Tháng: Tất cả</option>{Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, "0")).map((m) => <option key={m}>{m}</option>)}</select>
        <details className="relative"><summary className={`${inputCls} cursor-pointer list-none`}>⏷ Lọc danh sách PO</summary>
          <div className="glass absolute right-0 z-20 mt-2 w-[min(560px,90vw)] space-y-3 p-4 text-sm">
            {mode === "PO khách" && <div><b>Nguồn PO</b>{ck("src", SOURCES, fl.src)}</div>}
            <div><b>Sale hiện phụ trách</b>{ck("sl", opts.sales, fl.sales)}</div>
            {mode === "PO khách" ? <div><b>Tình trạng xử lý</b>{ck("stg", STAGES, fl.stages)}<p className="text-xs text-sub">Open = chưa đặt/nhận/giao gì · Ongoing = đang đặt NCC / nhận / giao / thu tiền · Closed = giao đủ + thu đủ</p></div>
              : <div><b>Trạng thái PO NCC</b>{ck("nc", NCC_STATE_OPTS, fl.ncc)}</div>}
            <div><b>Việc cần xử lý</b>{ck("al", opts.alerts, fl.alerts)}</div>
            <p className="text-xs text-sub">Bỏ chọn nguồn để xem tất cả nguồn.</p>
            <Link href={`/pom?m=${encodeURIComponent(mode)}`} className="text-cyan">Xóa bộ lọc PO</Link>
          </div></details>
        <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">Lọc</button>
      </form>
      {tabs}
      <div className="glass p-4">
        {mode === "PO khách" ? <>
          <p className="mb-2 text-sm text-sub">{visible.length} PO · Tổng giá trị theo bộ lọc: {vnd(visible.reduce((a, g) => a + g.value, 0))} VND · Bấm số PO để xem chi tiết.</p>
          {visible.length ? <div className="max-h-[430px] overflow-auto"><table className="w-full text-sm"><thead className="sticky top-0 bg-midnight text-left text-sub"><tr>{["Số PO", "Khách hàng", "Ngày PO", "Sale", "Số dòng", "Giá trị PO (VND)", "Đặt NCC", "Nhận từ NCC", "Giao khách", "Thanh toán", "Hạn giao gần nhất", "Cảnh báo", "Nguồn"].map((k) => <th key={k} className="whitespace-nowrap py-1.5 pr-3">{k}</th>)}</tr></thead>
            <tbody>{visible.map((g) => <tr key={g.key} className={`border-t border-white/5 ${sel === g.key ? "bg-electric/15" : ""}`}>
              <td className="py-1.5 pr-3"><Link href={href({ sel: sel === g.key ? "" : g.key, p: "" })} className="whitespace-nowrap font-mono text-cyan hover:underline">{g.number}</Link></td><td className="pr-3">{g.customer}</td><td className="whitespace-nowrap pr-3">{dmy(g.date)}</td><td className="whitespace-nowrap pr-3">{g.sales || "Chưa gán sale"}</td><td className="pr-3">{g.rows.length}</td>
              <td className="pr-3 text-right">{vnd(g.value)}</td><td className="pr-3">{g.placing}</td><td className="pr-3">{g.receiving}</td><td className="pr-3">{g.delivery}</td><td className="pr-3">{g.payment}</td><td className="pr-3">{dayDmy(g.deadline)}</td><td className="pr-3 text-warn"><div className="flex min-w-[190px] flex-col items-start gap-1">{g.alerts.join(" · ")}{g.alerts.includes("Chưa xác nhận đặt NCC") && <Link href={href({ sel: g.key, p: "supplier" })} className="rounded-lg border border-amber-400/30 bg-amber-400/10 px-2 py-1 text-xs font-semibold text-amber-200 hover:bg-amber-400/20">Xác nhận đặt NCC →</Link>}{g.alerts.includes("Chưa tạo PO NCC") && <Link href={href({ sel: g.key, p: "supplier" })} className="rounded-lg border border-cyan/30 bg-electric/20 px-2 py-1 text-xs text-cyan">Xem cách tạo PO NCC →</Link>}</div></td><td>{g.source}</td></tr>)}</tbody></table></div>
            : <p className="text-sub">Không có PO phù hợp bộ lọc.</p>}
        </> : <>
          <p className="mb-2 text-sm text-sub">{ncc.length} PO NCC · Tiền mua VND/RMB tách riêng; không cộng vào doanh số PO khách.</p>
          {ncc.length ? <div className="max-h-[430px] overflow-auto"><table className="w-full text-sm"><thead className="sticky top-0 bg-midnight text-left text-sub"><tr>{["PO NCC", "Nhà cung cấp", "PO khách", "Khách hàng", "Số dòng", "Giá mua (VND)", "Giá mua (RMB)", "Đặt hàng", "Trạng thái nhận"].map((k) => <th key={k} className="whitespace-nowrap py-1.5 pr-3">{k}</th>)}</tr></thead>
            <tbody>{ncc.map((r) => <tr key={r._sel} className={`border-t border-white/5 ${sel === r._sel ? "bg-electric/15" : ""}`}>
              <td className="py-1.5 pr-3"><Link href={href({ sel: sel === r._sel ? "" : r._sel, p: "" })} className="font-mono text-cyan hover:underline">{r["PO NCC"]}</Link></td>
              {["Nhà cung cấp", "PO khách", "Khách hàng", "Số dòng", "Giá mua (VND)", "Giá mua (RMB)", "Đặt hàng", "Trạng thái nhận"].map((k) => <td key={k} className="pr-3">{cell(r[k])}</td>)}</tr>)}</tbody></table></div>
            : <p className="text-sub">Không có PO phù hợp bộ lọc.</p>}
        </>}
      </div>

      {/* Thao tác đặt ngay trên chi tiết PO để không cần cuộn xuống cuối trang */}
      <div className="flex flex-wrap gap-2">
        {chosen && <Link href={href({ sel, p: "", ec: chosen.customer, en: chosen.number })} className={`${btn} bg-electric/20 text-cyan ${chosen.source !== "PO đã lưu" ? "pointer-events-none opacity-40" : ""}`}>📥 Mở sửa PO</Link>}
        {chosen && <Link href={`/tracking?q=${encodeURIComponent(chosen.number)}`} className={`${btn} bg-electric/20 text-cyan`}>📦 Tracking</Link>}
        <Link href={href({ sel, p: panel === "supplier" ? "" : "supplier" })} className={`${btn} ${panel === "supplier" ? "bg-electric/40" : "bg-electric/20"} text-cyan ${chosen && !chosen.suppliers.length ? "pointer-events-none opacity-40" : ""}`}>🏭 PO NCC · xác nhận đã đặt hàng</Link>
        <Link href={href({ sel, p: panel === "rename" ? "" : "rename" })} className={`${btn} ${panel === "rename" ? "bg-electric/40" : "bg-electric/20"} text-cyan ${chosen && chosen.source !== "PO đã lưu" ? "pointer-events-none opacity-40" : ""}`}>✏️ Cập nhật số PO khách</Link>
        <Link href={chosen && chosen.source === "PO đã lưu" ? `/pom?m=${encodeURIComponent("Lưu trữ")}&c2=${encodeURIComponent(chosen.customer)}` : `/pom?m=${encodeURIComponent("Lưu trữ")}`} className={`${btn} bg-electric/20 text-cyan ${chosen && chosen.source !== "PO đã lưu" ? "pointer-events-none opacity-40" : ""}`}>🗂 Sửa / xóa PO đã lưu</Link>
      </div>

      {chosen && <div className="glass space-y-3 p-4">
        <b>PO {chosen.number} · {chosen.customer}</b>
        {chosen.alerts.length > 0 && <p className="text-sm text-warn">Cần xử lý: {chosen.alerts.join(" · ")}</p>}
        {chosen.rows.length > 0 && <Table rows={chosen.rows} cols={["item_code", "item_name", "specs", "qty", "unit_price", "total_price", "eta"]} />}
        {detail.linked.length > 0 && <><b className="block pt-2 text-sm">PO NCC liên kết · matching đặt / nhận / thiếu</b><Table rows={detail.matching} />
          <details><summary className="cursor-pointer text-sm">Chi tiết từng dòng PO NCC</summary><Table rows={detail.linked} cols={["po_number", "supplier", "item_code", "item_name", "qty", "qty_received", "eta"]} /></details></>}
        <details><summary className="cursor-pointer text-sm">📎 File PO và chứng từ</summary><div className="mt-2 flex flex-wrap gap-2 text-sm">
          {detail.files.map((x: any, i: number) => <a key={i} href={x.url} target="_blank" rel="noreferrer" className={`${btn} bg-electric/20 text-cyan`}>{x.name}</a>)}
          {detail.docs.map((d: any, i: number) => <span key={`d${i}`} className="flex items-center gap-2"><span className="text-sub">{d.label}</span>{d.url && <a href={d.url} target="_blank" rel="noreferrer" className={`${btn} bg-electric/20 text-cyan`}>{d.name}</a>}</span>)}
          {!detail.files.length && !detail.docs.some((d: any) => d.url) && <span className="text-sub">Chưa có liên kết file khả dụng. Xem thêm tại Hóa đơn & Chứng từ.</span>}</div></details>
      </div>}
      {detail?.raw && <div className="glass p-4"><Table rows={detail.raw} /></div>}

      {panel === "supplier" && <div className="glass space-y-2 p-4 text-sm">
        {!nccList.length ? <p className="text-sub">Chưa có PO NCC. Tải PO khách rồi bấm Đặt hàng NCC để tạo.</p> : <>
          <form className="flex flex-wrap gap-2">{[...base].map(([k, v], i) => k !== "sel" && <input key={i} type="hidden" name={k} value={v} />)}<input type="hidden" name="p" value="supplier" />
            <select name="sel" defaultValue={nccPick ? `${sel.split("\u0003")[0]}\u0003${nccPick.po}` : ""} className={sm}>
              {!nccPick && <option value="">— Chọn PO NCC —</option>}
              {nccList.map((p) => <option key={p} value={`${sel.split("\u0003")[0]}\u0003${p}`}>{p}</option>)}</select><button className={`${btn} bg-cyan/20 text-cyan`}>Xem</button></form>
          {nccPick && <div className="space-y-2">
            {nccPick.tr?.ordered_at ? <p className="text-emerald-400">Đã đặt hàng: {nccPick.tr.ordered_at} · {nccPick.tr.ordered_by ?? ""}</p>
              : <form action={pomAction}><input type="hidden" name="op" value="confirm" /><input type="hidden" name="po" value={nccPick.po} /><input type="hidden" name="back" value={href({ sel, p: "supplier" })} />
                <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">✅ Xác nhận đã đặt hàng với NCC ({nccPick.po})</button></form>}
            {nccPick.file ? <div className="flex flex-wrap items-center gap-2"><span className="text-sub">{nccPick.file.stored_path}</span>
              {nccPick.file.file_link && <a href={nccPick.file.file_link} target="_blank" rel="noreferrer" className={`${btn} bg-electric/20 text-cyan`}>📂 Mở file PO NCC</a>}
              {nccPick.file.folder_link && <a href={nccPick.file.folder_link} target="_blank" rel="noreferrer" className={`${btn} bg-electric/20 text-cyan`}>📁 Mở thư mục PO NCC</a>}</div>
              : <p className="text-sub">PO cũ chưa có liên kết lưu bền vững. Tạo/xuất lại PO NCC để lưu file và đường dẫn.</p>}
          </div>}</>}
      </div>}

      {panel === "rename" && <form action={pomAction} className="glass flex flex-wrap items-center gap-2 p-4 text-sm"><input type="hidden" name="op" value="rename" /><input type="hidden" name="back" value={back} />
        {chosen ? <><input type="hidden" name="c" value={chosen.customer} /><input type="hidden" name="old" value={chosen.number} /><b className="w-full">PO khách: {chosen.customer} · {chosen.number}</b></>
          : <p className="w-full text-sub">Bấm chọn 1 PO khách trong bảng trước.</p>}
        <input name="new" placeholder="Số PO final" required className={inputCls} /><input type="password" name="pw" placeholder="Mật khẩu xác nhận" required className={inputCls} />
        <label className="flex items-center gap-2"><input type="checkbox" name="ok" value="1" />Xác nhận đổi số PO và đồng bộ toàn bộ liên kết</label>
        <button disabled={!chosen} className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold disabled:opacity-40">Lưu số PO final</button>
        <p className="w-full text-xs text-sub">Đổi số đồng thời ở PO khách, liên kết NCC, Tracking, chi phí và chứng từ. File đã lưu giữ nguyên liên kết.</p></form>}
    </div>
  );
}
