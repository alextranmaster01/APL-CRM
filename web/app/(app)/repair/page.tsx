import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, can, normRole } from "@/lib/roles";
import { repairs, stage, warranty, newKey, METHODS } from "@/lib/repair";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { repairAction } from "./actions";

export const dynamic = "force-dynamic";
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm w-full", d10 = (v: any) => (v ? String(v).slice(0, 10) : "");
const fmt = (d: Date) => d.toLocaleDateString("vi-VN");

export default async function Repair({ searchParams: f }: { searchParams: { q?: string; k?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Giao nhận & sửa chữa")) return <NoAccess page="Giao nhận & sửa chữa" />;
  const { list, customers, suppliers } = await repairs(f.q), cost = can("see_cost", u.role), edit = ["Giám đốc", "Sales", "Admin"].includes(normRole(u.role));
  const open = f.k !== undefined, o: any = list.find((r) => r.job_key === f.k) ?? {}, key = o.job_key || newKey(), w = warranty(o);
  const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), imgs: any[] = typeof o.images === "string" ? JSON.parse(o.images || "[]") : o.images ?? [];
  const L = ({ t, children }: { t: string; children: React.ReactNode }) => <label className="block text-xs text-sub">{t}<div className="mt-0.5 text-ink">{children}</div></label>;
  const dt = (n: string, t: string, max = true) => <L t={t}><input type="date" name={n} defaultValue={d10(o[n])} max={max ? today : undefined} className={`${sm} [color-scheme:dark]`} /></L>;
  return (
    <div className="space-y-[1vw]">
      <FilterBar><input name="q" defaultValue={f.q} placeholder="Tìm phiếu / hàng / serial / khách / NCC" className={inputCls} /></FilterBar>
      {f.ok && <p className="text-sm text-emerald-400">✅ Đã lưu phiếu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <div className="flex gap-2">{edit && <Link href="/repair?k=" className="rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink">＋ Nhận hàng mới</Link>}</div>
      {open && <form key={key} action={repairAction} className="glass space-y-3 p-4">
        <input type="hidden" name="job_key" value={key} />
        <div className="flex flex-wrap items-baseline gap-2"><b>{o.job_key ? `Phiếu ${key}` : "Nhận hàng mới"}</b>{o.job_key && <span className="text-xs text-sub">{stage(o)}</span>}
          {w && <span className={`text-xs ${w.days >= 0 ? "text-emerald-400" : "text-amber-300"}`}>BH {fmt(w.start)} → {fmt(w.end)} · {w.days >= 0 ? `còn ${w.days} ngày` : `đã hết ${-w.days} ngày`}</span>}
          {o.expected_return_on && !o.returned_on && d10(o.expected_return_on) < today && <span className="text-xs text-amber-300">⚠️ Quá ngày dự kiến nhận về – kiểm tra với NCC</span>}</div>
        <div className="grid gap-2 sm:grid-cols-3"><L t="Tên hàng *"><input name="item_name" defaultValue={o.item_name} required className={sm} /></L><L t="Specs"><input name="specs" defaultValue={o.specs} className={sm} /></L><L t="Serial No"><input name="serial_no" defaultValue={o.serial_no} className={sm} /></L></div>
        <div className="grid gap-2 sm:grid-cols-4"><L t="Số lượng"><input name="qty" type="number" step="any" min="0.001" defaultValue={o.qty ?? 1} className={sm} /></L><L t="ĐVT"><input name="unit" defaultValue={o.unit || "EA"} className={sm} /></L>
          <L t="Khách hàng *"><select name="customer" defaultValue={o.customer ?? ""} className={sm}><option value=""></option>{[...new Set([...customers, o.customer].filter(Boolean))].map((c) => <option key={c}>{c}</option>)}</select></L>
          <L t="NCC sửa"><select name="supplier" defaultValue={o.supplier ?? ""} className={sm}><option value=""></option>{[...new Set([...suppliers, o.supplier].filter(Boolean))].map((c) => <option key={c}>{c}</option>)}</select></L></div>
        <div className="grid gap-2 sm:grid-cols-3"><L t="Ngày nhận từ khách *"><input type="date" name="received_on" defaultValue={d10(o.received_on) || today} max={today} className={`${sm} [color-scheme:dark]`} /></L>{dt("sent_on", "Ngày gửi đi sửa")}{dt("expected_return_on", "Ngày dự kiến nhận về", false)}</div>
        <div className="grid gap-2 sm:grid-cols-3">{dt("returned_on", "Ngày thực tế nhận về")}
          <L t="Kết quả sửa"><select name="result" defaultValue={o.repair_success == null ? "" : o.repair_success === true || o.repair_success === "true" ? "ok" : "fail"} className={sm}><option value="">Chưa có kết quả</option><option value="ok">Sửa thành công</option><option value="fail">Không sửa được</option></select></L>
          {cost ? <L t="Giá sửa (VND)"><input name="repair_cost" type="number" min="0" step="1000" defaultValue={o.repair_cost ?? 0} className={sm} /></L> : <span className="self-end text-xs text-sub">🔒 Giá sửa chỉ hiện với người xem được chi phí.</span>}</div>
        <div className="grid gap-2 sm:grid-cols-3"><label className="flex items-center gap-2 self-end text-sm"><input type="checkbox" name="warranty_required" value="1" defaultChecked={o.warranty_required === true || o.warranty_required === "true"} /> Có bảo hành</label>
          <L t="Bảo hành (tháng)"><input name="warranty_months" type="number" min="0" max="120" defaultValue={o.warranty_months ?? 0} className={sm} /></L>{dt("warranty_claim_on", "Ngày yêu cầu bảo hành")}</div>
        <div className="grid gap-2 sm:grid-cols-2">{dt("delivered_on", "Ngày gửi trả khách")}
          <L t="Cách trả khách"><select name="delivery_method" defaultValue={o.delivery_method ?? ""} className={sm}><option value=""></option>{METHODS.map((m) => <option key={m}>{m}</option>)}</select></L></div>
        <L t="Ghi chú"><textarea name="note" rows={2} defaultValue={o.note} className={sm} /></L>
        <L t="📷 Ảnh hàng (tối đa 4 ảnh mỗi lần)"><input type="file" name="photos" multiple accept="image/*" className="text-xs" /></L>
        {imgs.length > 0 && <div className="flex flex-wrap gap-2 text-xs">{imgs.map((i) => <a key={i.file_id} href={`https://drive.google.com/file/d/${i.file_id}/view`} target="_blank" rel="noreferrer" className="text-electric">🖼 {i.file_name}</a>)}</div>}
        {edit ? <button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">💾 Lưu phiếu</button> : <p className="text-xs text-sub">Tài khoản này chỉ xem; Sales/Admin/Giám đốc cập nhật phiếu.</p>}
      </form>}
      <div className="glass overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3 py-2">Phiếu</th><th>Hàng</th><th>Serial</th><th>SL</th><th>Khách</th><th>NCC</th><th>Nhận</th><th>Hẹn về</th><th>Trạng thái</th><th>Kết quả</th>{cost && <th className="text-right">Giá sửa</th>}<th className="px-3">BH</th></tr></thead>
        <tbody>{list.map((r) => { const wr = warranty(r); return <tr key={r.job_key} className="border-t border-white/5"><td className="px-3 py-1.5"><Link href={`/repair?k=${encodeURIComponent(r.job_key)}`} className="text-electric">{r.job_key}</Link></td><td>{r.item_name}</td><td>{r.serial_no}</td><td>{r.qty} {r.unit}</td><td>{r.customer}</td><td>{r.supplier}</td><td>{d10(r.received_on)}</td><td>{d10(r.expected_return_on)}</td><td>{stage(r)}</td>
          <td>{r.repair_success == null ? "Chưa có" : r.repair_success === true || r.repair_success === "true" ? "Thành công" : "Không sửa được"}</td>{cost && <td className="text-right">{Math.round(Number(r.repair_cost) || 0).toLocaleString("vi-VN")}</td>}<td className={`px-3 ${wr && wr.days < 0 ? "text-amber-300" : ""}`}>{wr ? `${fmt(wr.end)} (${wr.days})` : ""}</td></tr>; })}</tbody></table>
        {!list.length && <p className="p-3 text-sm text-sub">Chưa có phiếu phù hợp. Bấm ＋ Nhận hàng mới để bắt đầu.</p>}</div>
    </div>
  );
}
