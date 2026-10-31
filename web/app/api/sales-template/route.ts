import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { fetchAll } from "@/lib/db";
import { assignments, salesOf } from "@/lib/mdMore";

export const dynamic = "force-dynamic";
export async function GET() {
  const u = getUser(); if (!u || !canPage(u.role, "Master data")) return new Response("Không có quyền", { status: 403 });
  const as = await assignments(), d = new Date(Date.now() + 7 * 36e5), iso = d.toISOString().slice(0, 10), vn = iso.split("-").reverse().join("/");
  const q = (v: any) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = ["Customer,Sales,Effective date", ...(await fetchAll("crm_customers")).filter((c) => String(c.short_name ?? "").trim()).map((c) => [c.short_name, salesOf(as, c.short_name, iso), vn].map(q).join(","))];
  return new Response("﻿" + lines.join("\n"), { headers: { "content-type": "text/csv; charset=utf-8", "content-disposition": 'attachment; filename="gan_sales_khach_hang.csv"' } });
}
