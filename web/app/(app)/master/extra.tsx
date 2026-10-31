import { xRows, XTAB, XKey, ENTITIES } from "@/lib/master2";
import { can } from "@/lib/roles";
import { FilterBar, inputCls } from "@/components/Filter";
import { xAction, mdAction } from "./actions";
import { fetchAll } from "@/lib/db";

const btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
export default async function Extra({ k, q, role }: { k: XKey; q?: string; role: string }) {
  const p = XTAB[k].perm; if (p && !can(p, role)) return <p className="glass p-4 text-sm">🔒 Vai trò của bạn không được xem tab này.</p>;
  const { cols, rows, total } = await xRows(k, q);
  const up = (op: string, label: string, hint = "") => <form action={mdAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value={op} />
    <b className="w-full text-sm">{label}</b><input type="file" name="file" accept=".xlsx,.xlsm,.xls" required className="text-sm" /><button className={btn}>Nhập</button>{hint && <p className="w-full text-xs text-sub">{hint}</p>}</form>;
  const ns = k === "sku" ? rows.filter((r) => String(r.source ?? "") === "CRM" && String(r.misa_synced ?? "") !== "Y") : [];
  const als = k === "sku" ? await fetchAll("crm_item_aliases").catch(() => []) : [];
  return (<>
    {k === "misa" && <div className="grid gap-3 md:grid-cols-3">{up("kh", "🔄 Danh sách khách hàng (MISA)", "Nối theo MST / mã MISA, không xoá dữ liệu CRM.")}{up("ncc", "🔄 Danh sách nhà cung cấp (MISA)")}{up("stock", "📦 Tổng hợp tồn kho (MISA)", "Thêm mã hàng mới + lưu số tồn theo ngày.")}</div>}
    {k === "gia" && up("price", "📜 Nhập file lịch sử giá đã báo (Excel)", "Tự nhận cột giá + mã/tên, tự ghép khách theo tên. Nhập lại nhiều lần không trùng.")}
    {k === "sku" && <div className="grid gap-3 md:grid-cols-2">
      <form action={mdAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="sku" />
        <b className="w-full text-sm">➕ Tạo mã hàng mới (khi chưa có trong MISA)</b>
        <select name="type" className={inputCls}>{["Hàng hóa", "Dịch vụ", "Công cụ dụng cụ"].map((x) => <option key={x}>{x}</option>)}</select>
        <input name="name" placeholder="Tên hàng chuẩn *" required className={inputCls} /><input name="specs" placeholder="Specs / Model" className={inputCls} />
        <input name="unit" defaultValue="Cái" className={`${inputCls} w-20`} /><select name="vat" className={inputCls}><option>8</option><option>10</option><option>0</option></select>
        <label className="flex items-center gap-1 text-xs"><input type="checkbox" name="force" value="1" />Vẫn là hàng KHÁC</label><button className={btn}>Tạo mã</button></form>
      <form action={mdAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="alias" />
        <b className="w-full text-sm">🔗 Mã bí danh (HEV CODE, IMV CODE, mã NCC…)</b>
        <input name="sku" placeholder="Mã MISA (HH00196)" required className={`${inputCls} w-36`} /><select name="pt" className={inputCls}><option>KH</option><option>NCC</option></select>
        <input name="partner" placeholder="Khách / NCC" className={`${inputCls} w-32`} /><input name="ct" placeholder="Loại mã" className={`${inputCls} w-28`} /><input name="code" placeholder="Mã" required className={`${inputCls} w-32`} /><button className={btn}>Thêm</button>
        {als.length > 0 && <details className="w-full text-xs"><summary className="cursor-pointer text-sub">{als.length} mã bí danh</summary>{als.slice(0, 300).map((a: any) => <div key={a.id} className="flex gap-2 py-0.5"><span className="font-mono">{a.sku}</span><span>{a.partner_type} · {a.partner} · {a.code_type}</span><b>{a.alias_code}</b></div>)}</details>}</form>
      {ns.length > 0 && <form action={mdAction} className="glass flex flex-wrap items-center gap-2 p-4 md:col-span-2"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="sync" />
        <b className="w-full text-sm">{ns.length} mã tạo trong CRM, CHƯA có trong MISA</b>
        {ns.slice(0, 50).map((r) => <label key={r.id} className="flex items-center gap-1 text-xs"><input type="checkbox" name="id" value={r.id} />{r.sku}</label>)}
        <a href="/api/sku-misa" className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">📤 Xuất file cho kế toán</a><button className={btn}>✓ Đánh dấu đã có trong MISA</button></form>}
    </div>}
    {k === "tmpl" && <form action={xAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="tmpl" />
      <input type="file" name="file" accept=".xlsx" required className="text-sm" /><input name="name" defaultValue="AAA-QUOTATION" className={inputCls} /><button className={btn}>Lưu Template</button>
      <p className="w-full text-xs text-sub">Form pháp nhân: {ENTITIES.map((e) => "QUOTE-" + e).join(" · ")} (upload lại cùng tên = thay form).</p></form>}
    {k === "imp" && <form action={xAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="imp" />
      <input type="file" name="file" accept=".xlsx" required className="text-sm" /><input type="password" name="pw" placeholder="Mật khẩu (ghi đè toàn bộ)" required className={inputCls} /><button className={btn}>🚀 Cập nhật IMPORT DATA</button>
      <p className="w-full text-xs text-sub">10 cột theo thứ tự: No, Name Forwarder, Name Supplier, Name Customer, Qty, UoM, Price, Tax, HSCode, Info.</p></form>}
    <FilterBar><input type="hidden" name="k" value={k} /><input name="q" defaultValue={q} placeholder="Tìm…" className={inputCls} /></FilterBar>
    <form action={xAction} className="glass overflow-x-auto p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="tdel" />
      <div className="mb-2 text-sm text-sub">{rows.length.toLocaleString("vi-VN")} / {total.toLocaleString("vi-VN")} dòng{rows.length > 500 ? " · hiện 500" : ""}</div>
      <table className="w-full text-sm"><thead><tr className="text-left text-sub">{k === "tmpl" && <th />}{cols.map((c) => <th key={c} className="py-1.5 pr-3">{c}</th>)}</tr></thead>
        <tbody>{rows.slice(0, 500).map((r, i) => <tr key={r.id ?? i} className="border-t border-white/5 align-top">{k === "tmpl" && <td className="pr-2"><input type="checkbox" name="id" value={r.id} /></td>}{cols.map((c) => <td key={c} className="py-1 pr-3">{String(r[c] ?? "")}</td>)}</tr>)}</tbody></table>
      {k === "tmpl" && rows.length > 0 && <div className="mt-3 flex gap-2"><input type="password" name="pw" placeholder="Mật khẩu" className={inputCls} /><button className="rounded-lg bg-rose-500/20 px-3 py-1.5 text-sm text-rose-300">🗑 Xoá đã chọn</button></div>}
    </form></>);
}
