import { xRows, XTAB, XKey, ENTITIES } from "@/lib/master2";
import { can } from "@/lib/roles";
import { FilterBar, inputCls } from "@/components/Filter";
import { xAction } from "./actions";

const btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
export default async function Extra({ k, q, role }: { k: XKey; q?: string; role: string }) {
  const p = XTAB[k].perm; if (p && !can(p, role)) return <p className="glass p-4 text-sm">🔒 Vai trò của bạn không được xem tab này.</p>;
  const { cols, rows, total } = await xRows(k, q);
  return (<>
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
