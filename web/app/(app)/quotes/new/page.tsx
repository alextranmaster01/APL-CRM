import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import NoAccess from "@/components/NoAccess";
import QuoteEditor from "@/components/QuoteEditor";
import { loadQuote } from "@/lib/quoteSave";
import { projectQuote } from "@/lib/projectQuote";
import { DEFAULT_PARAMS } from "@/lib/quoteCalc";
import { stockQuote } from "@/lib/stockQuote";

export const dynamic = "force-dynamic";

export default async function NewQuote({ searchParams: f }: { searchParams: { open?: string; c?: string; prj?: string; stockpo?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Báo giá")) return <NoAccess page="Báo giá" />;
  const [custs, items] = await Promise.all([fetchAll("crm_customers").catch(() => []), fetchAll("crm_purchases").catch(() => [])]);
  const customers = [...new Set(custs.map((c) => String(c.short_name ?? "").trim()).filter(Boolean))].sort();
  const pq = !f.open && f.prj ? await projectQuote(f.prj) : null;   // 📤 Tạo báo giá từ dự án
  const sq = !f.open && !pq && f.stockpo ? await stockQuote(f.c ?? "", f.stockpo).catch(() => null) : null;
  const init = f.open ? await loadQuote(f.open, f.c ?? "") : pq ? { customer: pq.customer, quoteNo: "", entity: "", warranty: "", params: DEFAULT_PARAMS, lines: pq.lines, project: { code: pq.code, name: pq.name, ids: pq.ids } } : sq;
  const suppliers = [...new Set(items.map((r) => String(r.supplier_name ?? "").trim()).filter(Boolean))].sort();   // gợi ý NCC từ Kho
  const rate = Number(items.filter((r) => Number(r.exchange_rate) > 0).at(-1)?.exchange_rate) || 0;   // tỷ giá dòng Kho mới nhất
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">{pq ? `Báo giá dự án ${pq.code}` : sq ? `Báo giá từ PO kho ${sq.stock.po}` : init ? `Sửa báo giá ${init.quoteNo}` : f.prj && !f.open ? `Không tìm thấy dự án ${f.prj}` : f.open ? `Không tìm thấy báo giá ${f.open}` : "Làm báo giá"}</h1>
      {f.stockpo && !sq && !f.open && !pq && <p className="text-rose-400">Không tìm thấy PO kho khớp khách hoặc chưa có mã nội bộ. Chưa đưa dữ liệu vào báo giá.</p>}
      <QuoteEditor customers={customers} suppliers={suppliers} codes={Object.fromEntries(custs.map((c) => [String(c.short_name ?? "").trim(), String(c.cust_code ?? "").trim()]))} defaultRate={rate} seeCost={can("see_cost", u.role)} init={init} key={f.open ?? (f.prj ? "prj-" + f.prj : f.stockpo ? "stock-" + f.c + "-" + f.stockpo : "new")} />
    </div>
  );
}
