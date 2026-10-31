import { getUser } from "@/lib/auth";
import { fetchAll } from "@/lib/db";
import { download } from "@/lib/drive";

export const dynamic = "force-dynamic";
// Tải chứng từ qua server (Drive private, không lộ token).
export async function GET(_: Request, { params }: { params: { id: string } }) {
  if (!getUser()) return new Response("Unauthorized", { status: 401 });
  const d = (await fetchAll("crm_documents")).find((r) => String(r.file_id) === params.id);
  if (!d) return new Response("Not found", { status: 404 });
  const view = `https://drive.google.com/file/d/${encodeURIComponent(params.id)}/view`;
  let r: Response;
  try { r = await download(params.id); } catch (e) { console.error("doc download", e); return Response.redirect(view, 302); }   // lỗi Drive -> mở thẳng trên Drive
  const buf = await r.arrayBuffer();
  return new Response(buf, { headers: { "Content-Type": r.headers.get("content-type") ?? "application/octet-stream", "Content-Disposition": `attachment; filename*=UTF-8''${encodeURIComponent(String(d.file_name || "file"))}` } });
}
