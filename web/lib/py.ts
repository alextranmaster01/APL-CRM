import "server-only";
import { createHash } from "crypto";

/** Gọi hàm Python trên Vercel (web/api/*.py – dùng lại đúng code app cũ). Khoá = sha256(GOOGLE_CLIENT_SECRET). */
export async function pyPost(path: string, body: unknown) {
  const host = process.env.VERCEL_PROJECT_PRODUCTION_URL; if (!host) throw new Error("Chức năng này chỉ chạy trên Vercel.");
  const r = await fetch(`https://${host}/api/py?f=${path}`, { method: "POST", headers: { "content-type": "application/json", "x-key": createHash("sha256").update(process.env.GOOGLE_CLIENT_SECRET ?? "").digest("hex") }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`Không xử lý được file (${r.status}): ${(await r.text()).slice(0, 200)}`);
  return r;
}
