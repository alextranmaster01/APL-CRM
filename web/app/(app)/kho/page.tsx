import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { kho } from "@/lib/lists";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { khoAction } from "./actions";
const EF: [string, string][] = [["item_code", "Mã"], ["item_name", "Tên"], ["specs", "Specs"], ["supplier_name", "NCC"], ["customer", "Khách"], ["po_no", "PO"], ["qty", "SL"], ["buying_price_rmb", "Mua RMB"], ["buying_price_vnd", "Mua VND"], ["po_unit_price_vnd", "Bán VND"]];
const btn = "rounded-lg bg-cyan/20 px-3 py-1.5 text-sm text-cyan";

export const dynamic = "force-dynamic";
const n0 = (v: number) => (v ? v.toLocaleString("vi-VN") : "");

export default async function Kho({ searchParams: f }: { searchParams: { q?: string; ok?: string; err?: string; edit?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng")) return <NoAccess page="Kho hàng" />;
  const { rows, total, cost, price } = await kho(f, u.role);
  const edit = f.edit ? rows.find((r) => r.id === Number(f.edit)) : undefined;
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · tra giá mua</h1>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cost && <div className="grid gap-3 md:grid-cols-2">
        <form action={khoAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="op" value="import" />
          <b className="w-full text-sm">📥 Import file Kho (Excel)</b><input type="file" name="file" accept=".xlsx,.xls" required className="text-sm" />
          <input name="rate" placeholder="Tỷ giá RMB" className={`${inputCls} w-28`} />
          <select name="mode" className={inputCls}><option value="new">Bỏ qua dòng trùng</option><option value="overwrite">Ghi đè dòng trùng</option></select><button className={btn}>Import</button></form>
        <form action={khoAction} className="glass flex flex-wrap gap-2 p-4"><input type="hidden" name="op" value="save" /><input type="hidden" name="id" value={edit?.id ?? 0} />
          <b className="w-full text-sm">{edit ? `✏️ Sửa dòng #${edit.id}` : "➕ Thêm dòng"}{edit && <a href="/kho" className="ml-2 text-sub">huỷ</a>}</b>
          {EF.map(([k, l]) => <input key={`${edit?.id}${k}`} name={k} placeholder={l} defaultValue={edit ? String(edit.raw[k] ?? "") : ""} className={`${inputCls} w-32`} />)}<button className={btn}>Lưu</button></form>
      </div>}
      <FilterBar><input name="q" defaultValue={f.q} autoFocus placeholder="Mã, tên, specs, HEV, NCC… (nhiều từ = phải có đủ)" className={`${inputCls} min-w-[260px] flex-1`} /></FilterBar>
      <div className="glass overflow-x-auto p-4">
        <div className="mb-2 text-sm text-sub">{rows.length.toLocaleString("vi-VN")} / {total.toLocaleString("vi-VN")} dòng{rows.length > 300 ? " · hiện 300 dòng mới nhất" : ""}</div>
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr><th className="py-1.5 pr-2"></th><th className="pr-3">Mã / Tên</th><th className="pr-3">Specs</th><th className="pr-3">NCC</th><th className="pr-3">Khách · PO</th><th className="pr-3">Ngày</th><th className="pr-3 text-right">SL</th>
            {cost && <><th className="pr-3 text-right">Mua RMB</th><th className="pr-3 text-right">Mua VND</th></>}{price && <th className="text-right">Bán VND</th>}{cost && <th></th>}</tr></thead>
          <tbody>{rows.slice(0, 300).map((r, i) => (
            <tr key={i} className="border-t border-white/5 align-top">
              <td className="py-1.5 pr-2">{r.img ? <a href={r.img} target="_blank" rel="noreferrer" className="text-cyan">🖼</a> : null}</td>
              <td className="pr-3"><div className="font-mono">{r.code}</div><div className="text-sub">{r.name}</div>{r.hev && <div className="text-xs text-sub">HEV {r.hev}</div>}</td>
              <td className="max-w-[28ch] pr-3 text-sub">{r.specs}</td><td className="pr-3">{r.sup}</td>
              <td className="pr-3">{r.cust}<div className="font-mono text-xs text-sub">{r.po}</div></td><td className="pr-3">{r.d}</td><td className="pr-3 text-right">{n0(r.qty)}</td>
              {cost && <><td className="pr-3 text-right">{n0(r.rmb)}</td><td className="pr-3 text-right">{n0(r.vnd)}</td></>}{price && <td className="text-right">{n0(r.sell)}</td>}
              {cost && <td className="whitespace-nowrap pl-2"><a href={`/kho?edit=${r.id}`} title="Sửa">✏️</a><form action={khoAction} className="inline"><input type="hidden" name="op" value="del" /><input type="hidden" name="id" value={r.id} /><button title="Xoá" className="ml-2">🗑</button></form></td>}
            </tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
