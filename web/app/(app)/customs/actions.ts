"use server";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { canPage } from "@/lib/roles";
import { saveDecl } from "@/lib/customs";
import { filesFrom } from "@/lib/docs";
import { pyPost } from "@/lib/py";

// Chỉ đọc file để nhập phân bổ từng dòng; không ghi DB.
export async function previewDeclAction(fd: FormData) {
  const u = getUser();
  if (!u || !canPage(u.role, "Invoice(HQ)")) return { error: "Không có quyền.", lines: [] };
  try {
    const [f] = await filesFrom(fd); if (!f) throw new Error("Chọn file tờ khai ECUS (.xls / .xlsx).");
    const { lines } = await (await pyPost("ecus", { file: f.data.toString("base64"), preview: true })).json();
    return { error: "", lines: lines.map((l: any) => ({ line_no: l.line_no, description: l.description, qty: l.qty, customs_value_vnd: l.customs_value_vnd })) };
  } catch (e: any) { return { error: e?.message ?? String(e), lines: [] }; }
}

export async function declAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "", msg = "";
  try { if (!canPage(u.role, "Invoice(HQ)")) throw new Error("Không có quyền.");
    const [f] = await filesFrom(fd); if (!f) throw new Error("Chọn file tờ khai ECUS (.xls / .xlsx).");
    msg = await saveDecl(u, f, fd.getAll("pos").map(String).filter(Boolean), Number(fd.get("freight") || 0),
      String(fd.get("method") || "kg"), fd.getAll("manual_values").map(String), String(fd.get("manual_unit") || "amount")); }
  catch (e: any) { err = e?.message ?? String(e); }
  redirect(`/shipments?${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(msg)}`}`);
}
