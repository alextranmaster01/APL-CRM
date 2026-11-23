import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import NoAccess from "@/components/NoAccess";
import QuoteEditor from "@/components/QuoteEditor";
import { loadQuote } from "@/lib/quoteSave";
import { projectQuote } from "@/lib/projectQuote";
import { DEFAULT_PARAMS } from "@/lib/quoteCalc";
import { quoteDraftFromKho } from "@/lib/khoQuote";

export const dynamic = "force-dynamic";

export default async function NewQuote({ searchParams: f }: { searchParams: { open?: string; c?: string; prj?: string; kpo?: string; kmode?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Báo giá")) return <NoAccess page="Báo giá" />;
  const [custs, items] = await Promise.all([fetchAll("crm_customers").catch(() => []), fetchAll("crm_purchases").catch(() => [])]);
  const customers = [...new Set(custs.map((c) => String(c.short_name ?? "").trim()).filter(Boolean))].sort();
  const pq = !f.open && f.prj ? await projectQuote(f.prj) : null;   // 📤 Tạo báo giá từ dự án
  const fromKho = !f.open && !f.prj && f.kpo ? await quoteDraftFromKho(u, f.kpo, f.kmode === "history" ? "history" : "po") : null;
  const init = fromKho ?? (f.open ? await loadQuote(f.open, f.c ?? "") : pq ? { customer: pq.customer, quoteNo: "", entity: "", warranty: "", params: DEFAULT_PARAMS, lines: pq.lines, project: { code: pq.code, name: pq.name, ids: pq.ids } } : null);
  const suppliers = [...new Set(items.map((r) => String(r.supplier_name ?? "").trim()).filter(Boolean))].sort();   // gợi ý NCC từ Kho
  const rate = Number(items.filter((r) => Number(r.exchange_rate) > 0).at(-1)?.exchange_rate) || 0;   // tỷ giá dòng Kho mới nhất
  const draftScope = JSON.stringify([u.username, f.open, f.c, f.kpo, f.kmode, f.prj]);
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">{fromKho ? `Tạo báo giá từ Kho · PO ${fromKho.sourcePo}` : pq ? `Báo giá dự án ${pq.code}` : init ? `Sửa báo giá ${init.quoteNo}` : f.prj && !f.open ? `Không tìm thấy dự án ${f.prj}` : f.open ? `Không tìm thấy báo giá ${f.open}` : "Làm báo giá"}</h1>
      {fromKho && <p className="rounded-lg border border-cyan/30 p-3 text-sm">Nguồn PO <b>{fromKho.sourcePo}</b> · {fromKho.lines.length} dòng · {fromKho.sourceMode === "history" ? `${fromKho.matched} dòng khớp lịch sử` : "Dùng giá bán từ PO"}. Đây chỉ là bản nháp, chưa ghi Kho hoặc Lịch sử báo giá. Có thể sửa SL, specs, giá và mọi thông tin trước khi bấm Lưu.</p>}
      <QuoteEditor customers={customers} suppliers={suppliers} codes={Object.fromEntries(custs.map((c) => [String(c.short_name ?? "").trim(), String(c.cust_code ?? "").trim()]))} defaultRate={rate} seeCost={can("see_cost", u.role)} init={init} draftScope={draftScope} key={draftScope} />
    </div>
  );
}
