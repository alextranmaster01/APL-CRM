import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { bbghForm, BBGH_COLS, BInfo, BLine } from "@/lib/bbgh";
import { ENTITIES } from "@/lib/master2";
import NoAccess from "@/components/NoAccess";
import PrintButton from "@/components/PrintButton";
import { bbghAction } from "./actions";

export const dynamic = "force-dynamic";
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm w-full";
const L = ({ t, children }: { t: string; children: React.ReactNode }) => <label className="block text-xs text-sub">{t}<div className="mt-0.5">{children}</div></label>;

function Print({ info, lines, fileId }: { info: BInfo; lines: BLine[]; fileId: string }) {
  const d = info.date.split("-").reverse().join("/"), row = (k: string, v: string) => <tr><td className="w-40 py-0.5 font-bold">{k}</td><td>{v}</td></tr>;
  return (<div className="space-y-3">
    <div className="print:hidden flex flex-wrap gap-2"><PrintButton />{fileId && <a href={`/api/doc/${fileId}`} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">📊 Tải {info.no}.xlsx</a>}
      <Link href="/invoices/bbgh" className="rounded-lg border border-white/15 px-3 py-1.5 text-sm text-sub">＋ Tạo biên bản khác</Link><span className="text-sm text-emerald-400">✅ Đã tạo {info.no} và lưu vào kho chứng từ (bản in chưa ký).</span></div>
    <div id="quote-sheet" className="mx-auto max-w-[800px] bg-white p-10 text-[13px] text-black">
      <div className="text-center font-bold">CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM</div><div className="text-center font-bold">Độc lập – Tự do – Hạnh phúc</div>
      <div className="mt-5 text-center text-xl font-bold">BIÊN BẢN GIAO HÀNG</div>
      <div className="text-center">Số: {info.no}    Ngày: {d}{info.po ? `    Theo PO: ${info.po}` : ""}</div>
      <div className="mt-4 font-bold">BÊN GIAO (BÊN A)</div><table><tbody>{row("Công ty", info.seller || info.entity)}{row("Địa chỉ", info.seller_addr)}</tbody></table>
      <div className="mt-3 font-bold">BÊN NHẬN (BÊN B)</div><table><tbody>{row("Công ty", info.customer)}{row("Địa chỉ", info.cust_addr)}{row("Người nhận", info.receiver)}{row("Điện thoại", info.phone)}{row("Địa điểm giao", info.place)}</tbody></table>
      <p className="mt-3">Hai bên cùng xác nhận Bên A đã giao, Bên B đã nhận đủ số hàng dưới đây, đúng chủng loại, số lượng và tình trạng tốt:</p>
      <table className="mt-1 w-full border-collapse"><thead><tr>{["STT", ...BBGH_COLS].map((h) => <th key={h} className="border border-gray-500 bg-gray-100 px-1">{h}</th>)}</tr></thead>
        <tbody>{lines.map((l, i) => <tr key={i}><td className="border border-gray-500 text-center">{i + 1}</td>{BBGH_COLS.map((c) => <td key={c} className={`border border-gray-500 px-1 ${c === "SL" || c === "ĐVT" ? "text-center" : ""}`}>{String(l[c] ?? "")}</td>)}</tr>)}
          <tr><td colSpan={4} /><td className="border border-gray-500 font-bold">Tổng SL</td><td className="border border-gray-500 text-center font-bold">{lines.reduce((a, l) => a + (Number(l.SL) || 0), 0)}</td><td /></tr></tbody></table>
      {info.note && <p className="mt-3">Ghi chú: {info.note}</p>}
      <p className="mt-3">Biên bản lập thành 02 bản, mỗi bên giữ 01 bản, có giá trị như nhau.</p>
      <div className="mt-4 grid grid-cols-2 pb-24 text-center"><div><b>ĐẠI DIỆN BÊN GIAO</b><div className="text-xs italic">(Ký, ghi rõ họ tên)</div></div><div><b>ĐẠI DIỆN BÊN NHẬN</b><div className="text-xs italic">(Ký, ghi rõ họ tên)</div></div></div>
    </div></div>);
}

export default async function Bbgh({ searchParams: f }: { searchParams: { mode?: string; po?: string; cus?: string; print?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Hóa đơn & Chứng từ")) return <NoAccess page="Hóa đơn & Chứng từ" />;
  if (f.print) { const p = JSON.parse(Buffer.from(f.print, "base64url").toString()); return <Print {...p} />; }
  const mode = ["cus", "new"].includes(f.mode ?? "") ? f.mode! : "po", F = await bbghForm(mode === "po" ? f.po ?? "" : "", mode === "cus" ? f.cus ?? "" : "");
  const lines: BLine[] = [...F.lines, ...Array.from({ length: Math.max(3, 8 - F.lines.length) }, () => ({ "Mã hàng": "", "Tên hàng": "", "Quy cách": "", ĐVT: "", SL: "", "Ghi chú": "" }))];
  const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), cr: any = F.cr;
  return (<div className="space-y-3">
    <p className="text-sm text-sub">Tạo biên bản để IN cho khách ký (lưu kho loại &apos;Biên bản giao hàng (bản in)&apos;). Giao xong: chụp / scan bản đã ký, nộp ở Tracking › Đếm ngược › 🚚 Chốt giao (PO) hoặc 📁 Chứng từ › Thêm (chưa có PO) với loại &apos;Biên bản giao hàng&apos;.</p>
    {f.err && <p className="text-sm text-rose-400">{f.err}</p>}
    <form className="glass flex flex-wrap items-end gap-3 p-4"><div className="flex gap-3 text-sm">{[["po", "Theo PO"], ["cus", "Khách cũ – chưa có PO"], ["new", "Khách mới"]].map(([k, l]) => <label key={k} className="flex items-center gap-1"><input type="radio" name="mode" value={k} defaultChecked={mode === k} />{l}</label>)}</div>
      {mode === "po" && <L t="PO (chưa giao lên trước)"><input name="po" list="bb_pos" defaultValue={f.po} className={sm} /><datalist id="bb_pos">{F.all.map((p) => <option key={p} value={p}>{F.open.includes(p) ? "" : "đã giao / không có trong đếm ngược"}</option>)}</datalist></L>}
      {mode === "cus" && <L t="Khách hàng"><select name="cus" defaultValue={f.cus} className={sm}><option value=""></option>{F.custs.map((c) => <option key={c}>{c}</option>)}</select></L>}
      <button className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">Nạp</button>{mode === "po" && f.po && <span className="text-sm text-sub">Khách của PO: <b>{F.cus || "chưa rõ"}</b></span>}</form>
    <form action={bbghAction} className="glass space-y-3 p-4"><input type="hidden" name="mode" value={mode} /><input type="hidden" name="po" value={f.po ?? ""} /><input type="hidden" name="cus" value={F.cus} /><input type="hidden" name="n" value={lines.length} />
      {mode === "new" && <div className="grid gap-3 md:grid-cols-3"><L t="Tên viết tắt *"><input name="new_short" className={sm} /></L><L t="Tên công ty *"><input name="new_name" className={sm} /></L><L t="Địa chỉ"><input name="new_addr" className={sm} /></L>
        <label className="flex items-center gap-1 text-sm"><input type="checkbox" name="new_save" value="1" defaultChecked />Thêm khách này vào Master data › Khách hàng</label></div>}
      <div className="grid gap-3 md:grid-cols-3"><L t="Pháp nhân giao *"><select name="entity" defaultValue={F.ent} className={sm}><option value=""></option>{ENTITIES.map((e) => <option key={e}>{e}</option>)}</select></L>
        <L t="Ngày giao"><input type="date" name="date" defaultValue={today} className={sm} /></L><L t="Người nhận"><input name="receiver" defaultValue={cr.contact_person ?? ""} className={sm} /></L>
        <L t="Tên công ty bên giao"><input name="seller" placeholder="(trống = tên pháp nhân)" className={sm} /></L><L t="Địa chỉ bên giao"><input name="seller_addr" className={sm} /></L><L t="Địa điểm giao"><input name="place" defaultValue={cr.address_1 ?? ""} className={sm} /></L>
        <L t="Điện thoại người nhận"><input name="phone" defaultValue={cr.phone ?? ""} className={sm} /></L><div className="md:col-span-2"><L t="Ghi chú (tình trạng hàng, giao 1 phần…)"><input name="note" className={sm} /></L></div></div>
      <table className="w-full text-sm"><thead className="text-left text-sub"><tr>{BBGH_COLS.map((c) => <th key={c} className="pr-2">{c}</th>)}</tr></thead>
        <tbody>{lines.map((l, i) => <tr key={i}>{BBGH_COLS.map((c, j) => <td key={c} className="pr-2 py-0.5"><input name={`b${j}_${i}`} defaultValue={String(l[c] ?? "")} type={c === "SL" ? "number" : "text"} step="any" className={sm} /></td>)}</tr>)}</tbody></table>
      <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">🚚 Tạo biên bản giao hàng</button></form>
  </div>);
}
