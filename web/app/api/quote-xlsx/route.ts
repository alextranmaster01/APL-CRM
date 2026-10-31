import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import { download } from "@/lib/drive";
import { pyPost } from "@/lib/py";
import { calcLine } from "@/lib/quoteCalc";
import { loadQuote } from "@/lib/quoteSave";

export const dynamic = "force-dynamic";
export const maxDuration = 60;
// Xuất Excel báo giá theo form pháp nhân (QUOTE-APL/CSG/OLP/NEXGA trong Master data > Template).
export async function GET(req: Request) {
  const u = getUser(); if (!u || !canPage(u.role, "Báo giá")) return new Response("Không có quyền", { status: 403 });
  const p = new URL(req.url).searchParams, q = await loadQuote(p.get("no") ?? "", p.get("c") ?? "");
  if (!q) return new Response("Không tìm thấy báo giá", { status: 404 });
  const ent = q.entity || "APL", tpls = (await fetchAll("crm_templates")).reverse();
  const t = tpls.find((r) => String(r.template_name ?? "").trim().toUpperCase() === `QUOTE-${ent}` && r.file_id) ?? tpls.find((r) => /AAA-QUOTATION/i.test(String(r.template_name)) && r.file_id);
  if (!t) return new Response(`Chưa có template QUOTE-${ent} – vào Master data > Template để upload.`, { status: 400 });
  const cu = (await fetchAll("crm_customers")).find((c) => String(c.short_name ?? "").trim() === q.customer) ?? {};
  try {
    const tpl = Buffer.from(await (await download(String(t.file_id))).arrayBuffer()).toString("base64");
    const r = await pyPost("quote_form", { template: tpl, entity: ent, info: { quote_no: q.quoteNo, valid_days: 30, prepared_by: u.full_name,
      customer: { short: q.customer, name: cu.eng_name ?? q.customer, name_vn: cu.vn_name ?? "", address: cu.address_1 ?? "", address2: cu.address_2 ?? "", contact: cu.contact_person ?? "", phone: cu.phone ?? "" } },
      lines: q.lines.map((l) => { const c = calcLine(l, q.params); return { name: l.name, code: l.code, specs: l.specs, qty: c.qty, unit: l.unit, price: c.unit, leadtime: l.leadtime, category: l.category, note: "" }; }) });
    return new Response(await r.arrayBuffer(), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="${encodeURIComponent(q.quoteNo)}.xlsx"` } });
  } catch (e: any) { return new Response(e?.message ?? String(e), { status: 500 }); }
}
