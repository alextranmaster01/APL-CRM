import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import { decls } from "@/lib/customs";
import NoAccess from "@/components/NoAccess";
import { declAction } from "./actions";
import Shipments from "../shipments/page";

export const dynamic = "force-dynamic";
const m = (v: any) => Math.round(Number(v) || 0).toLocaleString("vi-VN"), sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";

export default async function Customs({ searchParams: f }: { searchParams: { ok?: string; err?: string; id?: string; pos?: string | string[] } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Invoice(HQ)")) return <NoAccess page="Tờ khai HQ" />;
  const [rows, sup, cus] = await Promise.all([decls(), fetchAll("db_supplier_orders"), fetchAll("db_customer_orders")]);
  if (rows === null) return <p className="glass p-3 text-sm text-amber-300">Chưa có bảng crm_customs_decl – chạy sql/CUSTOMS_DECL.sql trên Supabase rồi tải lại trang.</p>;
  const now = new Date(Date.now() + 7 * 36e5), ym = now.toISOString().slice(0, 7), mo = rows.filter((r) => r.kind === "IMP" && String(r.reg_date ?? "").slice(0, 7) === ym), sum = (k: string) => mo.reduce((a, r) => a + (Number(r[k]) || 0), 0);
  const opts = (rs: any[]) => [...new Set(rs.map((o) => String(o.po_number ?? "")).filter(Boolean))].sort();
  const tile = (l: string, v: number) => <div className="glass p-3"><div className="text-xs text-sub">{l}</div><div className="text-xl font-semibold">{m(v)}</div></div>;
  return (
    <div className="space-y-[1vw]">
      <Shipments searchParams={{ id: f.id, pos: f.pos }} /><hr className="border-white/10" />
      <h2 className="font-semibold">📑 Tờ khai hải quan (ECUS)</h2>
      <div className="grid gap-3 sm:grid-cols-3">{tile(`Thuế NK T${now.getUTCMonth() + 1}`, sum("import_tax"))}{tile(`VAT nhập T${now.getUTCMonth() + 1}`, sum("vat"))}{tile(`Cước + phí T${now.getUTCMonth() + 1}`, sum("freight_vnd"))}</div>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <form action={declAction} className="glass space-y-2 p-4 text-sm">
        <b>📑 Lưu tờ khai ECUS</b><p className="text-xs text-sub">File Excel xuất từ ECUS (ToKhaiHQ7N nhập / ToKhaiHQ7X xuất). Web tự đọc thuế NK, VAT, trị giá; cước chia theo kg ước tính (theo trị giá từng dòng). Lưu lại cùng số tờ khai = ghi đè.</p>
        <input type="file" name="files" required accept=".xls,.xlsx" className="block text-xs" />
        <label className="block text-xs text-sub">Gắn PO NCC (tờ khai nhập) hoặc PO khách (tờ khai xuất) – giữ Ctrl để chọn nhiều
          <select name="pos" multiple size={6} className={`${sm} mt-1 block w-full max-w-md`}><optgroup label="PO NCC">{opts(sup).map((p) => <option key={"s" + p} value={p}>{p}</option>)}</optgroup><optgroup label="PO khách">{opts(cus).map((p) => <option key={"c" + p} value={p}>{p}</option>)}</optgroup></select></label>
        <label className="block text-xs text-sub">Tổng cước + phí lô hàng (VND)<input name="freight" type="number" min="0" step="1000" defaultValue={0} className={`${sm} ml-2 w-40`} /></label>
        <button className="rounded-lg bg-electric/70 px-4 py-1.5 text-ink">💾 Đọc &amp; lưu tờ khai</button>
      </form>
      {rows.length > 0 && <div className="glass overflow-x-auto"><div className="p-3 font-semibold">📜 Tờ khai đã lưu ({rows.length})</div><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th className="px-3">Ngày</th><th>Số TK</th><th>Loại</th><th>PO</th><th>Đối tác</th><th className="text-right">Trị giá tính thuế</th><th className="text-right">Thuế NK</th><th className="text-right">VAT</th><th className="px-3 text-right">Cước + phí</th></tr></thead>
        <tbody>{[...rows].sort((a, b) => String(b.reg_date ?? "").localeCompare(String(a.reg_date ?? ""))).map((r) => <tr key={r.decl_no} className="border-t border-white/5"><td className="px-3 py-1">{String(r.reg_date ?? "").slice(0, 10)}</td><td>{r.decl_no}</td><td>{r.type_code}</td><td>{r.supplier_pos || r.customer_pos}</td><td>{r.kind === "IMP" ? r.exporter : r.importer}</td>
          <td className="text-right">{m(r.customs_value_vnd)}</td><td className="text-right">{m(r.import_tax)}</td><td className="text-right">{m(r.vat)}</td><td className="px-3 text-right">{m(r.freight_vnd)}</td></tr>)}</tbody></table></div>}
    </div>
  );
}
