import { getUser } from "@/lib/auth";
import { canPage, can } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import NoAccess from "@/components/NoAccess";
import QuoteEditor from "@/components/QuoteEditor";

export const dynamic = "force-dynamic";

export default async function NewQuote() {
  const u = getUser()!;
  if (!canPage(u.role, "Báo giá")) return <NoAccess page="Báo giá" />;
  const [custs, items] = await Promise.all([fetchAll("crm_customers").catch(() => []), fetchAll("crm_purchases").catch(() => [])]);
  const customers = [...new Set(custs.map((c) => String(c.short_name ?? "").trim()).filter(Boolean))].sort();
  const rate = Number(items.filter((r) => Number(r.exchange_rate) > 0).at(-1)?.exchange_rate) || 0;   // tỷ giá dòng Kho mới nhất
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Làm báo giá</h1>
      <QuoteEditor customers={customers} defaultRate={rate} seeCost={can("see_cost", u.role)} />
    </div>
  );
}
