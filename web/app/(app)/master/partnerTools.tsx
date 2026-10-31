import { fetchAll } from "@/lib/db";
import { assignments, salesNames, salesOf } from "@/lib/mdMore";
import { inputCls } from "@/components/Filter";
import { ptAction } from "./actions";

const btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
// Công cụ dưới bảng KH/NCC: Cấp mã kín từ Excel + tải bảng mã; (KH) Gán Sales phụ trách: chọn tay / import / lịch sử.
export default async function PartnerTools({ k }: { k: "kh" | "ncc" }) {
  const kind = k === "kh" ? "KH" : "NCC", today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
  const codes = <form action={ptAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="codes" />
    <b className="w-full text-sm">🔐 Cấp mã kín từ Excel</b><input type="file" name="file" accept=".xlsx" required className="text-sm" />
    <label className="flex items-center gap-1 text-xs"><input type="checkbox" name="ow" value="1" />Đổi cả mục đang có mã khác</label>
    <label className="flex items-center gap-1 text-xs"><input type="checkbox" name="cr" value="1" defaultChecked />Tạo mới {kind === "KH" ? "khách" : "NCC"} chưa có</label><button className={btn}>Áp dụng mã</button>
    <a href={`/api/codes?kind=${kind}`} className="rounded-lg border border-white/15 px-3 py-1.5 text-sm">⬇️ Tải bảng mã kín</a>
    <p className="w-full text-xs text-sub">Cột: Mục CRM (nhiều tên cách dấu phẩy → chung mã + đuôi -1, -2), Tên công ty, Mã kín (đủ {kind === "KH" ? "CHE482" : "SKM305"} hoặc chỉ {kind === "KH" ? "CHE" : "SKM"}### để app tự cấp 3 số). File lỗi thì không ghi gì.</p></form>;
  if (k === "ncc") return codes;
  const [names, as, custs] = await Promise.all([salesNames(), assignments(), fetchAll("crm_customers")]);
  const shorts = [...new Set(custs.map((c) => String(c.short_name ?? "").trim()))].filter(Boolean).sort();
  const hist = [...as].sort((a, b) => String(b.from_date ?? "").localeCompare(String(a.from_date ?? ""))).slice(0, 200);
  return (<>{codes}
    <form action={ptAction} className="glass flex flex-wrap items-end gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="assign" />
      <b className="w-full text-sm">👤 Gán Sales phụ trách</b>
      <select name="cust" multiple size={6} className={`${inputCls} min-w-[220px]`}>{shorts.map((c) => <option key={c} value={c}>{c} · {names[salesOf(as, c, today)] ?? "chưa gán"}</option>)}</select>
      <select name="who" className={inputCls}>{Object.entries(names).map(([u, n]) => <option key={u} value={u}>{n} ({u})</option>)}</select>
      <input type="date" name="eff" defaultValue={today} className={inputCls} /><button className={btn}>✅ Gán</button>
      <p className="w-full text-xs text-sub">Giữ Ctrl/Cmd để chọn nhiều khách. Đổi Sales = ghi thêm giai đoạn mới, giữ lịch sử.</p></form>
    <form action={ptAction} className="glass flex flex-wrap items-center gap-2 p-4"><input type="hidden" name="k" value={k} /><input type="hidden" name="op" value="aimp" />
      <b className="w-full text-sm">📥 Import gán Sales hàng loạt (Excel / CSV)</b><input type="file" name="file" accept=".xlsx,.xls,.csv" required className="text-sm" />
      <input type="date" name="eff" defaultValue={today} title="Ngày áp dụng nếu file để trống" className={inputCls} /><button className={btn}>Lưu</button><a href="/api/sales-template" className="text-sm text-cyan">📄 File mẫu</a>
      <p className="w-full text-xs text-sub">Cột Customer (tên viết tắt / mã khách), Sales (username hoặc họ tên), Effective date (tuỳ chọn). Để trống Sales = bỏ qua khách đó.</p></form>
    {hist.length > 0 && <details className="glass p-4 text-sm"><summary className="cursor-pointer">Lịch sử phụ trách ({as.length})</summary>
      <table className="mt-2 w-full"><thead className="text-left text-sub"><tr><th className="pr-3">Khách</th><th className="pr-3">Sales</th><th className="pr-3">Từ ngày</th><th className="pr-3">Đến ngày</th><th>Người đổi</th></tr></thead>
        <tbody>{hist.map((a: any) => <tr key={a.id} className="border-t border-white/5"><td className="pr-3">{a.customer}</td><td className="pr-3">{names[a.sales_user] ?? a.sales_user}</td><td className="pr-3">{String(a.from_date ?? "").slice(0, 10)}</td><td className="pr-3">{String(a.to_date ?? "").slice(0, 10) || "nay"}</td><td>{a.changed_by}</td></tr>)}</tbody></table></details>}
  </>);
}
