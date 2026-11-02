import "server-only";
import { createClient, SupabaseClient } from "@supabase/supabase-js";
import { mockRows } from "./mock";

// Khóa Supabase chỉ đọc ở máy chủ (server component / server action) – không bao giờ gửi ra trình duyệt.
let _sb: SupabaseClient | null = null;
// Nhận cả tên biến do Vercel–Supabase Integration tự tạo
const SB_KEY = () => process.env.SUPABASE_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.SUPABASE_SECRET_KEY;
// Fail closed: Vercel previews must use ONLY the approved staging Supabase database.
const guardedUrl = () => {
  const raw = process.env.SUPABASE_URL;
  if (!raw) throw new Error("Thiếu SUPABASE_URL.");
  if (process.env.VERCEL_ENV === "preview") {
    let host = "";
    try { host = new URL(raw).hostname.toLowerCase(); } catch { throw new Error("SUPABASE_URL Preview không hợp lệ."); }
    if (host !== "qxmmqwrnbfibhvdimusl.supabase.co")
      throw new Error("Preview đang kết nối sai database: bắt buộc dùng APL-CRM-STAGING, không dùng production.");
  }
  return raw;
};
const sb = () => (_sb ??= createClient(guardedUrl(), SB_KEY()!, { auth: { persistSession: false } }));
export const writeDb = sb;
export const MOCK = process.env.MOCK === "1";

export type Row = Record<string, any>;

/** Đọc hết bảng (Supabase trả tối đa 1000 dòng/lần) – giống fetch_all_rows bên Streamlit. */
export async function fetchAll(table: string, cols = "*"): Promise<Row[]> {
  if (MOCK) return mockRows(table);
  const out: Row[] = [];
  for (let from = 0; ; from += 1000) {
    const { data, error } = await sb().from(table).select(cols).range(from, from + 999);
    if (error) throw new Error(`${table}: ${error.message}`);
    out.push(...(data ?? []));
    if (!data || data.length < 1000) return out;
  }
}

export async function findUser(username: string): Promise<Row | null> {
  if (MOCK) return mockRows("crm_users").find((u) => u.username === username) ?? null;
  if (!process.env.SUPABASE_URL || !SB_KEY()) throw new Error("Thiếu biến SUPABASE_URL / SUPABASE_KEY trên Vercel.");
  // Không phân biệt hoa/thường như Streamlit (escape % _ của ilike)
  const { data, error } = await sb().from("crm_users").select("*").ilike("username", username.replace(/[\\%_]/g, "\\$&")).limit(1);
  if (error) throw new Error(`Lỗi đọc crm_users: ${error.message}`);
  return data?.[0] ?? null;
}

export async function touchLogin(username: string) {
  if (MOCK) return;
  const ts = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
  await sb().from("crm_users").update({ last_login: ts }).eq("username", username);
}
