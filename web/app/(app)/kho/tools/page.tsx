import { getUser } from "@/lib/auth";
import { can, canPage } from "@/lib/roles";
import { imgCounts } from "@/lib/khoTools";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { toolAction } from "./actions";

export const dynamic = "force-dynamic";
const btn = "rounded-lg bg-rose-500/20 px-3 py-1.5 text-sm text-rose-300", n = (v: number) => v.toLocaleString("vi-VN");
const Pw = () => <input name="pw" type="password" required placeholder="Nhập mật khẩu của bạn để xác nhận" className={`${inputCls} w-64`} />;

// Kho › ⋯ Công cụ › Quản trị · thao tác hàng loạt (Giám đốc / Admin) – như Streamlit.
export default async function KhoTools({ searchParams: f }: { searchParams: { ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng") || !can("danger", u.role)) return <NoAccess page="Kho hàng · Công cụ" />;
  const c = await imgCounts();
  return (<div className="space-y-[1vw]">
    <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · công cụ <a href="/kho" className="ml-2 text-base font-normal text-sub">← về Kho</a></h1>
    {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
    <div className="grid gap-3 lg:grid-cols-2">
      <section className="glass space-y-2 p-4"><b>🏷 Import mã nội bộ</b>
        <p className="text-xs text-sub">File Excel có cột <b>Code</b> + 1 trong: <b>id</b> (từ file sao lưu mã) / <b>HEV CODE</b> / <b>Name + Specs</b>. Mã tối đa 25 ký tự (MISA); 1 mã chỉ cho 1 sản phẩm – trùng sản phẩm khác sẽ bị bỏ qua.</p>
        <form action={toolAction} className="flex flex-wrap items-center gap-2"><input type="hidden" name="op" value="codeimp" /><input type="file" name="file" accept=".xlsx,.xls" required className="text-sm" /><button className="rounded-lg bg-cyan/20 px-3 py-1.5 text-sm text-cyan">💾 Gán mã</button></form></section>
      <section className="glass space-y-2 p-4"><b>♊ Dọn dòng trùng</b>
        {!c.dups ? <p className="text-sm text-emerald-400">Kho không có dòng trùng.</p> : <>
          <p className="text-sm text-amber-300">Bỏ <b>{n(c.dups)} dòng trùng</b> (giữ dòng có Code nội bộ / ảnh; ô trống của dòng giữ được điền từ dòng bị bỏ). Tải file sao lưu trước – khôi phục được bằng Import kho.</p>
          <a href="/api/kho-xlsx?t=dup" className="inline-block rounded-lg border border-white/15 px-3 py-1 text-sm">⬇️ Tải sao lưu dòng trùng</a>
          <form action={toolAction} className="flex flex-wrap gap-2"><input type="hidden" name="op" value="dedup" /><Pw /><button className={btn}>♊ Dọn {n(c.dups)} dòng trùng</button></form></>}</section>
      <section className="glass space-y-2 p-4"><b>🧹 Xoá toàn bộ mã nội bộ</b>
        <p className="text-sm text-amber-300">Xoá trắng Code (nội bộ) ở <b>{n(c.codes)} dòng</b> (giữ cột, các thông tin khác không đổi). Tải file sao lưu trước – khôi phục được bằng cách import lại.</p>
        <a href="/api/kho-xlsx?t=codes" className="inline-block rounded-lg border border-white/15 px-3 py-1 text-sm">⬇️ Tải sao lưu mã nội bộ</a>
        <form action={toolAction} className="flex flex-wrap gap-2"><input type="hidden" name="op" value="codereset" /><Pw /><button disabled={!c.codes} className={btn}>🧹 Xoá mã nội bộ</button></form></section>
      <section className="glass space-y-2 p-4"><b>🗑 Xoá toàn bộ ảnh để tìm lại</b>
        <form action={toolAction} className="space-y-2"><input type="hidden" name="op" value="imgreset" />
          <label className="block text-sm"><input type="radio" name="scope" value="auto" defaultChecked /> Chỉ ảnh app TỰ TÌM trên mạng ({n(c.auto)} dòng)</label>
          <label className="block text-sm"><input type="radio" name="scope" value="all" /> TẤT CẢ ảnh, kể cả ảnh upload tay / ảnh trong file Excel ({n(c.all)} dòng)</label>
          <p className="text-xs text-amber-300">Xoá link ảnh trong app + cho file ảnh trên Google Drive vào <b>Thùng rác</b> (khôi phục được trong 30 ngày). Sau đó tìm lại ở 🖼 Tự tìm ảnh.</p>
          <div className="flex flex-wrap gap-2"><Pw /><button className={btn}>🗑 Xoá ảnh</button></div></form></section>
    </div>
  </div>);
}
