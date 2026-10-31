import "server-only";
// Google Drive qua OAuth refresh token (giống get_drive_service của Streamlit). Env: GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / GOOGLE_REFRESH_TOKEN / GOOGLE_ROOT_FOLDER_ID.
const ROOT = () => process.env.GOOGLE_ROOT_FOLDER_ID || "1R25mnCtDNzeLTBa2uSBruD0XXf1Zqn9M";
export const driveReady = () => !!(process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET && process.env.GOOGLE_REFRESH_TOKEN);
let tok: { v: string; exp: number } | null = null;
async function token() {
  if (tok && tok.exp > Date.now() + 60e3) return tok.v;
  if (!driveReady()) throw new Error("Web chưa nối Google Drive (thiếu GOOGLE_CLIENT_ID / SECRET / REFRESH_TOKEN trên Vercel).");
  const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({ client_id: process.env.GOOGLE_CLIENT_ID!, client_secret: process.env.GOOGLE_CLIENT_SECRET!, refresh_token: process.env.GOOGLE_REFRESH_TOKEN!, grant_type: "refresh_token" }) });
  const j = await r.json(); if (!r.ok) throw new Error(`Drive: ${j.error_description || j.error || r.status}`);
  tok = { v: j.access_token, exp: Date.now() + (j.expires_in ?? 3600) * 1000 }; return tok.v;
}
async function api(path: string, init: RequestInit = {}) {
  const r = await fetch(`https://www.googleapis.com${path}`, { ...init, headers: { Authorization: `Bearer ${await token()}`, ...(init.headers ?? {}) } });
  const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(`Drive: ${j.error?.message || r.status}`); return j;
}
const q = (s: string) => s.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
export const safeName = (s: any) => String(s ?? "").replace(/[\\/:*?"<>|]+/g, "-").trim().replace(/^[ .]+|[ .]+$/g, "") || "NO";

/** Tạo/tìm thư mục theo đường dẫn (get_or_create_folder_hierarchy). public=false cho chứng từ. */
export async function folder(path: string[], isPublic = false) {
  let parent = ROOT();
  for (const name of path) {
    const f = await api(`/drive/v3/files?fields=files(id)&q=${encodeURIComponent(`'${parent}' in parents and name='${q(name)}' and mimeType='application/vnd.google-apps.folder' and trashed=false`)}`);
    if (f.files?.length) { parent = f.files[0].id; continue; }
    parent = (await api("/drive/v3/files?fields=id", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, mimeType: "application/vnd.google-apps.folder", parents: [parent] }) })).id;
    if (isPublic) await api(`/drive/v3/files/${parent}/permissions`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ role: "reader", type: "anyone" }) }).catch(() => {});
  }
  return parent;
}

/** Tải 1 file mới (drive_upload_private). Trả { id, folderId }. */
export async function upload(data: Buffer, path: string[], name: string, mime = "application/octet-stream") {
  const folderId = await folder(path), b = "apl" + Date.now();
  const body = Buffer.concat([Buffer.from(`--${b}\r\nContent-Type: application/json\r\n\r\n${JSON.stringify({ name, parents: [folderId] })}\r\n--${b}\r\nContent-Type: ${mime}\r\n\r\n`), data, Buffer.from(`\r\n--${b}--`)]);
  const j = await api("/upload/drive/v3/files?uploadType=multipart&fields=id", { method: "POST", headers: { "Content-Type": `multipart/related; boundary=${b}` }, body });
  return { id: j.id as string, folderId };
}

/** Tải file về (cho nút tải chứng từ). */
export async function download(id: string) {
  const r = await fetch(`https://www.googleapis.com/drive/v3/files/${id}?alt=media`, { headers: { Authorization: `Bearer ${await token()}` } });
  if (!r.ok) throw new Error(`Drive: ${r.status}`); return r;
}

/** Ảnh sản phẩm: cho ai có link xem được + link thumbnail như upload_to_drive_simple. */
export async function shareLink(id: string) {
  await api(`/drive/v3/files/${id}/permissions`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ role: "reader", type: "anyone" }) }).catch(() => {});
  return `https://drive.google.com/thumbnail?id=${id}&sz=w1000`;
}
/** Cho file vào Thùng rác (khôi phục được 30 ngày) – trash_drive_files. */
export async function trash(id: string) {
  await api(`/drive/v3/files/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ trashed: true }) });
}
