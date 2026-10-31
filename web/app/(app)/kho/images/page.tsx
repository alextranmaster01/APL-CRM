import { getUser } from "@/lib/auth";
import { can, canPage } from "@/lib/roles";
import { findImages } from "@/lib/khoTools";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { toolAction } from "../tools/actions";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

// Kho › ⋯ › 🖼 Tự tìm ảnh hàng tiêu chuẩn (render_auto_images): tìm ảnh đúng mã → xem trước → bỏ tick ảnh sai → lưu Google Drive.
export default async function KhoImages({ searchParams: f }: { searchParams: { n?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng") || !can("see_cost", u.role)) return <NoAccess page="Kho hàng · Tự tìm ảnh" />;
  const want = Math.min(Math.max(Number(f.n) || 0, 0), 200);
  let R: Awaited<ReturnType<typeof findImages>> | null = null, fail = "";
  try { R = await findImages(want); } catch (e: any) { fail = e?.message ?? String(e); }
  const hits = R?.hits.filter((h) => h.hit) ?? [], sugs = R?.hits.filter((h) => !h.hit && h.sug?.length) ?? [], miss = R?.hits.filter((h) => !h.hit) ?? [];
  const hv = (x: any, pn: string) => JSON.stringify({ urls: [x.img, ...(x.alts ?? [])], page: x.page ?? "", pn });
  return (<div className="space-y-[1vw]">
    <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · tự tìm ảnh <a href="/kho" className="ml-2 text-base font-normal text-sub">← về Kho</a></h1>
    {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{(f.err || fail) && <p className="text-sm text-rose-400">{f.err || fail}</p>}
    {R && <section className="glass space-y-2 p-4">
      <p className="text-sm text-sub">Hàng tiêu chuẩn chưa có ảnh: <b className="text-white">{R.todo}</b> · hàng khác chưa có ảnh: {R.other} (tự upload ảnh). Chỉ nhận ảnh khi MÃ HÀNG khớp nguyên vẹn với tiêu đề / trang nguồn; ảnh lưu ở Google Drive, bảng chỉ giữ link. {R.prov === "free" ? "Tìm MIỄN PHÍ (~2 giây/mặt hàng, mỗi lần tối đa ~45 giây)." : `Đang dùng API ${R.prov}.`}</p>
      {R.todo > 0 && <form className="flex flex-wrap items-end gap-2"><label className="text-xs text-sub">Số mặt hàng mỗi lần<input name="n" type="number" min={1} max={200} defaultValue={want || Math.min(15, R.todo)} className={`${inputCls} block w-28`} /></label><button className="rounded-lg bg-cyan/20 px-3 py-1.5 text-sm text-cyan">🔎 Tìm ảnh</button></form>}
      {R.err && <p className="text-sm text-rose-400">Lỗi tìm ảnh (đã tìm xong {R.hits.length} mặt hàng – bấm lại để tìm tiếp): {R.err}</p>}
      {want > 0 && miss.length > 0 && <p className="text-xs text-sub">Không tìm được ảnh khớp đúng mã ({miss.length}): {miss.slice(0, 15).map((h) => h.row?.specs || h.row?.item_name).join("; ")}{miss.length > 15 ? " …" : ""}</p>}
    </section>}
    {(hits.length > 0 || sugs.length > 0) && <form action={toolAction} className="space-y-3"><input type="hidden" name="op" value="img" />
      {hits.length > 0 && <section className="glass p-4"><div className="mb-2 font-mono text-xs uppercase text-sub">Tìm thấy {hits.length} ảnh khớp mã – bỏ tick ảnh sai rồi lưu</div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{hits.map((h) => <label key={h.id} className="space-y-1 text-sm"><img src={h.hit.img} alt="" className="h-40 w-full rounded-lg bg-white object-contain" />
          <div><input type="checkbox" name="pick" value={h.id} defaultChecked /> <b>{h.hit.pn}</b><input type="hidden" name={`h_${h.id}`} value={hv(h.hit, h.hit.pn)} /></div>
          <div className="truncate text-xs text-sub" title={h.hit.title}>{h.row?.item_name} · {h.row?.specs}</div>{h.hit.page && <a href={h.hit.page} target="_blank" rel="noreferrer" className="text-xs text-cyan">nguồn</a>}</label>)}</div></section>}
      {sugs.length > 0 && <section className="glass space-y-3 p-4"><div className="font-mono text-xs uppercase text-sub">Gợi ý – chưa chắc ({sugs.length} mặt hàng): tiêu đề trang không có mã. Nhìn ảnh, đúng thì tick</div>
        {sugs.map((h) => <div key={h.id}><div className="mb-1 text-sm"><b>{String(h.row?.item_name ?? "").slice(0, 80)}</b> · {String(h.row?.specs ?? "").slice(0, 80)}</div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{h.sug.slice(0, 4).map((x: any, k: number) => <label key={k} className="space-y-1 text-sm"><img src={x.img} alt="" className="h-32 w-full rounded-lg bg-white object-contain" />
            <div><input type="radio" name={`s_${h.id}`} value={k} /> Đúng hàng này</div></label>)}</div></div>)}
        <p className="text-xs text-sub">Gợi ý đã chọn được lưu cùng lúc với ảnh khớp mã.</p></section>}
      {sugs.map((h) => h.sug.slice(0, 4).map((x: any, k: number) => <input key={`${h.id}${k}`} type="hidden" name={`sv_${h.id}_${k}`} value={hv({ ...x, alts: [] }, "")} />))}
      <button className="rounded-lg bg-electric/70 px-4 py-2 text-sm text-ink">💾 Lưu ảnh đã chọn vào Google Drive</button></form>}
  </div>);
}
