import Link from "next/link";
import { poList, poProfile } from "@/lib/today";
import { getUser } from "@/lib/auth";
import { canPage, myCustomers, normRole } from "@/lib/roles";
import NoAccess from "@/components/NoAccess";

export const dynamic = "force-dynamic";
// Bước còn thiếu -> trang xử lý (giống po_timeline: nút mở đúng trang)
const NEXT: Record<string, [string, string]> = { "Đặt NCC": ["/pom?q=", "Quản lý PO"], "Trả NCC": ["/suppay?q=", "Hóa đơn & Chứng từ"], "Nhận hàng": ["/tracking?q=", "Tracking"],
  "Giao khách": ["/delivery?q=", "Tracking"], "Biên bản": ["/invoices?t=docs&q=", "Hóa đơn & Chứng từ"], "Hóa đơn": ["/invoices?t=inv&q=", "Hóa đơn & Chứng từ"], "Thanh toán": ["/invoices?t=pay&q=", "Hóa đơn & Chứng từ"] };
const C = { done: "border-ok text-ok", doing: "border-warn text-warn", todo: "border-bad text-bad", na: "border-sub/50 text-sub" };
const I = { done: "✓", doing: "◐", todo: "○", na: "–" };

export default async function Po({ searchParams }: { searchParams: { q?: string; c?: string; all?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Hồ sơ PO")) return <NoAccess page="Hồ sơ PO" />;
  const q = (searchParams.q ?? "").trim(), mine = normRole(u.role) === "Sales" && !searchParams.all ? await myCustomers(u.username) : [];
  const list = await poList(mine);
  const p = q ? await poProfile(q, u, mine, searchParams.c ?? "") : null;
  const hits = q && !p ? list.filter((x) => (x.po + " " + x.customer).toLowerCase().includes(q.toLowerCase())).slice(0, 30) : [];
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Hồ sơ PO</h1>
      <form className="glass flex gap-2 p-3">
        <input name="q" defaultValue={q} list="pos" placeholder="Gõ số PO hoặc tên khách…" className="flex-1 rounded-xl border border-white/10 bg-midnight/60 px-4 py-2 outline-none focus:border-cyan" />
        <datalist id="pos">{list.slice(0, 500).map((x) => <option key={`${x.customer}:${x.po}`} value={x.po}>{x.customer}</option>)}</datalist>
        {normRole(u.role) === "Sales" && <label className="flex items-center gap-2 px-2 text-sm text-sub"><input type="checkbox" name="all" value="1" defaultChecked={!!searchParams.all} />Mọi khách</label>}
        <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 font-semibold">Xem</button>
      </form>
      {q && !p && (hits.length
        ? <div className="glass divide-y divide-white/5 p-2">{hits.map((x) => <a key={`${x.customer}:${x.po}`} href={`/po?q=${encodeURIComponent(x.po)}&c=${encodeURIComponent(x.customer)}`} className="flex gap-3 px-3 py-2 hover:text-cyan"><span className="font-mono">{x.po}</span><span className="text-sub">{x.customer}</span></a>)}</div>
        : <div className="glass p-4 text-sub">Không tìm thấy PO khách “{q}”.</div>)}
      {p && <>
        <div className="glass p-4"><div className="font-display text-xl font-bold">{p.po}</div><div className="text-sub">{p.customer} · Nguồn: {p.source === "Kho" ? "Kho (chưa xác minh PO khách)" : "PO khách"}</div>
         <div className="mt-2 text-xs text-cyan">Một hồ sơ — đầy đủ bước liên quan. Chọn nghiệp vụ ngay bên dưới.</div></div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-[repeat(auto-fit,minmax(0,1fr))]">
          {p.steps.map((s, i) => (
            <div key={s.name} className={`glass border-t-4 p-3 ${C[s.lv].split(" ")[0]}`}>
              <div className="text-xs text-sub">{i + 1}. {s.name}</div>
              <div className={`font-semibold ${C[s.lv].split(" ")[1]}`}>{I[s.lv]} {s.text}</div>
            </div>))}
        </div>
        {(() => { const n = p.steps.find((s) => s.lv === "todo" || s.lv === "doing"), h = n && NEXT[n.name];
          return n && h ? <Link href={h[0] + encodeURIComponent(p.po)} className="inline-block rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">➡️ Xử lý bước tiếp theo: {n.name} (mở {h[1]})</Link> : null; })()}
        <div className="glass space-y-3 p-4">
          <h2 className="font-semibold">🔗 Dữ liệu liên quan — bấm để mở đúng nơi</h2>
          <div className="flex flex-wrap gap-2 text-sm">
            <Link href={`/pom?q=${encodeURIComponent(p.po)}&c=${encodeURIComponent(p.customer)}`} className="rounded-lg bg-cyan/15 px-3 py-2 text-cyan">PO khách và NCC</Link>
            <Link href={`/tracking?q=${encodeURIComponent(p.po)}`} className="rounded-lg bg-cyan/15 px-3 py-2 text-cyan">Tracking / giao hàng</Link>
            <Link href={`/invoices?q=${encodeURIComponent(p.po)}`} className="rounded-lg bg-cyan/15 px-3 py-2 text-cyan">Hóa đơn và chứng từ</Link>
            <Link href={`/kho?q=${encodeURIComponent(p.po)}`} className="rounded-lg bg-cyan/15 px-3 py-2 text-cyan">Hàng trong kho</Link>
            <Link href={`/quotes/new?stockpo=${encodeURIComponent(p.po)}&c=${encodeURIComponent(p.customer)}`} className="rounded-lg bg-electric/25 px-3 py-2 font-semibold text-cyan">📄 Tạo báo giá từ toàn bộ PO kho</Link>
          </div>
          <p className="text-xs text-sub">Quan hệ chỉ xác nhận theo cả khách và PO. Hồ sơ thiếu khách không được tự gắn để tránh nhầm dữ liệu.</p>
          {!!p.quotes.length && <p className="text-sm">Báo giá nguồn: {p.quotes.map((n) => <span key={n} className="mr-2"><Link href={`/quotes?q=${encodeURIComponent(n)}`} className="text-cyan hover:underline">{n}</Link></span>)}</p>}
          {!!p.invoices.length && <p className="text-sm">Hóa đơn: {p.invoices.join(", ")}</p>}
          {!!p.payments.length && <details><summary className="cursor-pointer text-sm">Công nợ · {p.payments.length} đợt</summary>
            <ul className="mt-2 space-y-1 text-sm">{p.payments.map((x, i) => <li key={i}>{x.invoice || "Chưa có HĐ"} · {x.status || "Chưa cập nhật"} · hạn {x.due || "Chưa rõ"}</li>)}</ul></details>}
          {!!p.documents.length && <details><summary className="cursor-pointer text-sm">Chứng từ · {p.documents.length} hồ sơ</summary>
            <ul className="mt-2 space-y-1 text-sm">{p.documents.map((x, i) => <li key={i}>{x.type || "Chứng từ"} · {x.name || "Chưa có tên file"}</li>)}</ul></details>}
        </div>
        {p.ncc.length > 0 && <div className="glass p-4"><div className="mb-2 font-semibold">PO NCC</div>
          <table className="w-full text-sm"><tbody>{p.ncc.map((n) => <tr key={n.po} className="border-t border-white/5"><td className="py-1.5 font-mono">{n.po}</td><td>{n.who}</td><td className="text-sub">{n.status || "Chờ đặt hàng"}</td><td>ETA {n.eta}</td><td>{n.file && <a href={n.file} target="_blank" rel="noreferrer" className="text-electric">📂 File</a>}</td></tr>)}</tbody></table></div>}
      </>}
    </div>
  );
}
