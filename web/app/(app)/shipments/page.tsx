import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { shipments, PHASES, STATUS, CARRIERS, PROVIDERS } from "@/lib/shipments";
import NoAccess from "@/components/NoAccess";
import CustomsDecl from "@/components/CustomsDecl";
import { createAction, updateAction } from "./actions";

export const dynamic = "force-dynamic";
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm", btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
const today = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);

export default async function Shipments({ searchParams: f }: { searchParams: { id?: string; pos?: string | string[]; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking") && !canPage(u.role, "Invoice(HQ)")) return <NoAccess page="Kiện hàng" />;
  const pos = ([] as string[]).concat(f.pos ?? []), { list, poOpts, candidates, P, detail, declDefault } = await shipments(f.id ? Number(f.id) : undefined, pos), t = today();
  return (
    <div className="space-y-[1vw]">
      {f.ok && <p className="text-sm text-emerald-400">{f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <details className="glass p-3" open={pos.length > 0}><summary className="cursor-pointer font-semibold">＋ Tạo kiện từ PO NCC</summary>
        <form className="mt-2 flex flex-wrap gap-2"><select name="pos" multiple defaultValue={pos} className={`${sm} h-28 min-w-[16rem]`}>{poOpts.map((p) => <option key={p}>{p}</option>)}</select><button className={btn}>Lấy item</button></form>
        {candidates.length > 0 && <form action={createAction} className="mt-3 space-y-2">
          <table className="w-full text-sm"><thead><tr className="text-left text-sub"><th>PO NCC</th><th>PO khách</th><th>Mã</th><th>Tên</th><th>Logo</th><th>Khai báo</th><th className="text-right">Còn chưa chia</th><th className="text-right">SL trong kiện</th></tr></thead>
            <tbody>{candidates.map((o) => <tr key={o.id} className="border-t border-white/5"><td>{o.po_number}<input type="hidden" name="oid" value={o.id} /></td><td>{o.customer_po}</td><td>{o.item_code}</td><td>{o.item_name}</td><td>{o.has_logo}</td><td>{o.customs_method}</td><td className="text-right">{o.avail}</td>
              <td className="text-right"><input name={`q_${o.id}`} type="number" min={0} max={o.avail} step="any" defaultValue={o.avail} className={`${sm} w-24`} /></td></tr>)}</tbody></table>
          <div className="flex flex-wrap items-center gap-2">
            <select name="carrier" className={sm}>{CARRIERS.map((c) => <option key={c}>{c}</option>)}</select><input name="carrier_other" placeholder="Kênh khác (nếu có)" className={sm} />
            <input name="bill" placeholder="Mã kiện / Bill *" className={sm} /><label className="text-xs text-sub">Ngày gửi <input name="day" type="date" defaultValue={t} max={t} className={sm} /></label>
            <label className="text-xs text-sub">Dự kiến nhận <input name="eta" type="date" className={sm} /></label>
            <label className="text-sm"><input type="checkbox" name="confirm" value="1" /> Đã kiểm tra đúng item, số lượng</label><button className={btn}>💾 Tạo kiện</button></div>
        </form>}
      </details>
      {P && <form action={updateAction} className="glass space-y-2 p-4">
        <input type="hidden" name="id" value={P.id} /><input type="hidden" name="version" value={P.version} />
        <div className="flex items-baseline gap-2"><b className="text-lg">{P.bill_no}</b><span className="text-sm text-sub">{P.carrier} · {STATUS[P.status] ?? P.status}</span><Link href="?" className="ml-auto text-sm text-sub">Đóng ✕</Link></div>
        <table className="w-full text-sm"><thead><tr className="text-left text-sub"><th>Nhận</th><th>PO khách</th><th>PO NCC</th><th>Mã</th><th>Tên</th><th>Logo</th><th>Khai báo</th><th className="text-right">SL</th><th className="text-right">Đã nhận</th><th className="text-right">Tổng nhận sau cập nhật</th></tr></thead>
          <tbody>{detail.map((l) => <tr key={l.id} className="border-t border-white/5"><td><input type="hidden" name="lid" value={l.id} /><input type="hidden" name={`w_${l.id}`} value={l.received_qty ?? 0} /><input type="hidden" name={`f_${l.id}`} value={l.qty} /><input type="checkbox" name={`r_${l.id}`} value="1" /></td>
            <td>{l.o.customer_po}</td><td>{l.o.po_number}</td><td>{l.o.item_code}</td><td>{l.o.item_name}</td><td>{l.o.has_logo}</td><td>{l.o.customs_method}</td><td className="text-right">{l.qty}</td><td className="text-right">{l.received_qty ?? 0}</td>
            <td className="text-right"><input name={`t_${l.id}`} type="number" step="any" min={0} max={l.qty} placeholder={String(l.qty)} className={`${sm} w-24`} /></td></tr>)}</tbody></table>
        <p className="text-xs text-sub">Tick item để nhận đủ; nhận một phần thì nhập tổng SL đã nhận. Không tick thì giữ pending.</p>
        <div className="flex flex-wrap items-center gap-2">
          <label className="text-sm"><input type="checkbox" name="all" value="1" /> Nhận đủ tất cả</label>
          <select name="phase" defaultValue={P.phase in PHASES ? P.phase : "In transit"} className={sm}>{Object.entries(PHASES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
          <label className="text-xs text-sub">Ngày nhận <input name="received_on" type="date" defaultValue={t} max={t} className={sm} /></label>
          <input name="provider" list="prov" defaultValue={P.customs_provider || declDefault} placeholder="Đơn vị khai báo" className={sm} /><datalist id="prov">{PROVIDERS.map((p) => <option key={p} value={p} />)}</datalist>
          <input name="invoice" defaultValue={P.invoice_no ?? ""} placeholder="Số hóa đơn HQ" className={sm} />
          <label className="text-xs text-sub">Ngày HĐ <input name="invoice_date" type="date" defaultValue={String(P.invoice_date ?? "").slice(0, 10)} className={sm} /></label>
          <input name="note" defaultValue={P.note ?? ""} placeholder="Ghi chú" className={`${sm} flex-1`} />
          <label className="text-sm"><input type="checkbox" name="confirm" value="1" /> Xác nhận đúng</label><button className={btn}>💾 Lưu</button></div>
      </form>}
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">Mã kiện / Bill</th><th>Kênh</th><th>PO khách</th><th>Khách</th><th>PO NCC</th><th>Logo</th><th>Khai báo</th><th>Gửi</th><th>Dự kiến</th><th>Tiến độ</th><th>HĐ HQ</th></tr></thead>
        <tbody>{list.map((p) => <tr key={p.id} className="border-t border-white/5"><td className="px-3 py-1.5"><Link href={`?id=${p.id}`} className="text-electric">{p.bill_no}</Link></td><td>{p.carrier}</td><td>{p.cpo}</td><td>{p.cust}</td><td>{p.npo}</td><td>{p.logo}</td><td>{p.decl}</td>
          <td>{p.dispatched_on}</td><td>{p.eta}</td><td>{STATUS[p.status] ?? p.status}</td><td>{p.invoice_no}</td></tr>)}</tbody></table>{!list.length && <p className="p-3 text-sm text-sub">Chưa có kiện hàng.</p>}</div>
      <CustomsDecl />
    </div>
  );
}
