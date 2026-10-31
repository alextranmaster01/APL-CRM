import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { loadQuote } from "@/lib/quoteSave";
import { quoteForm } from "@/lib/quoteForm";

export const dynamic = "force-dynamic";
export const maxDuration = 60;
// Xuất Excel báo giá theo form pháp nhân (QUOTE-APL/CSG/OLP/NEXGA trong Master data > Template).
export async function GET(req: Request) {
  const u = getUser(); if (!u || !canPage(u.role, "Báo giá")) return new Response("Không có quyền", { status: 403 });
  const p = new URL(req.url).searchParams, q = await loadQuote(p.get("no") ?? "", p.get("c") ?? "");
  if (!q) return new Response("Không tìm thấy báo giá", { status: 404 });
  try {
    const r = await quoteForm(q, u.full_name);
    return new Response(await r.arrayBuffer(), { headers: { "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "content-disposition": `attachment; filename="${encodeURIComponent(q.quoteNo)}.xlsx"` } });
  } catch (e: any) { return new Response(e?.message ?? String(e), { status: /template/.test(e?.message) ? 400 : 500 }); }
}
