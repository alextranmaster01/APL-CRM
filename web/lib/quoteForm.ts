// Báo giá theo form QUOTE-<pháp nhân> (Master data > Template), điền bằng fill_entity_quote của app cũ (web/api/quote_form.py).
// Dùng chung cho: 📊 Xuất Excel và tờ Xem / In (fmt "html") -> 1 định nghĩa form duy nhất.
import "server-only";
import { fetchAll } from "./db";
import { download } from "./drive";
import { pyPost } from "./py";
import { calcLine } from "./quoteCalc";
import type { loadQuote } from "./quoteSave";

type Q = NonNullable<Awaited<ReturnType<typeof loadQuote>>>;
export async function quoteForm(q: Q, preparedBy: string, fmt: "xlsx" | "html" = "xlsx") {
  const ent = q.entity || "APL", tpls = (await fetchAll("crm_templates")).reverse();
  const t = tpls.find((r) => String(r.template_name ?? "").trim().toUpperCase() === `QUOTE-${ent}` && r.file_id) ?? tpls.find((r) => /AAA-QUOTATION/i.test(String(r.template_name)) && r.file_id);
  if (!t) throw new Error(`Chưa có template QUOTE-${ent} – vào Master data > Template để upload.`);
  const cu = (await fetchAll("crm_customers")).find((c) => String(c.short_name ?? "").trim() === q.customer) ?? {};
  const tpl = Buffer.from(await (await download(String(t.file_id))).arrayBuffer()).toString("base64");
  return pyPost("quote_form", { template: tpl, entity: ent, fmt, info: { quote_no: q.quoteNo, date: q.iso, valid_days: 30, prepared_by: preparedBy, warranty: q.warranty,
      leadtime: q.lines.find((l) => l.leadtime)?.leadtime ?? "",
      customer: { short: q.customer, name: cu.eng_name ?? q.customer, name_vn: cu.vn_name ?? "", address: cu.address_1 ?? "", address2: cu.address_2 ?? "", contact: cu.contact_person ?? "", phone: cu.phone ?? "" } },
    lines: q.lines.map((l) => { const c = calcLine(l, q.params); return { name: l.name, code: l.code, specs: l.specs, qty: c.qty, unit: l.unit, price: c.unit, leadtime: l.leadtime, category: l.category, note: "" }; }) });
}
