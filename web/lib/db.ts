import "server-only";
import { createClient, SupabaseClient } from "@supabase/supabase-js";
import { mockRows } from "./mock";

// Khóa Supabase chỉ đọc ở máy chủ (server component / server action) – không bao giờ gửi ra trình duyệt.
let _sb: SupabaseClient | null = null;
// Nhận cả tên biến do Vercel–Supabase Integration tự tạo
const SB_KEY = () => process.env.SUPABASE_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.SUPABASE_SECRET_KEY;
const sb = () => (_sb ??= createClient(process.env.SUPABASE_URL!, SB_KEY()!, { auth: { persistSession: false } }));
export const writeDb = sb;
export const MOCK = process.env.MOCK === "1";

export type Row = Record<string, any>;

/** Đọc hết bảng (Supabase trả tối đa 1000 dòng/lần) – giống fetch_all_rows bên Streamlit. */
export async function fetchAll(table: string, cols = "*"): Promise<Row[]> {
  if (MOCK) return mockRows(table);
  const out: Row[] = [];
  if (table === "crm_quotations_log") {
    // Include the cursor even when a caller requests only selected columns.
    const includeCursor = cols !== "*" && !cols.split(",").map((col) => col.trim()).includes("winrate_row_id");
    const selected = includeCursor ? `${cols},winrate_row_id` : cols;
    let cursor: number | undefined;
    for (;;) {
      let page = sb().from(table).select(selected).order("winrate_row_id").limit(1000);
      if (cursor !== undefined) page = page.gt("winrate_row_id", cursor);
      const { data, error } = await page;
      if (error || !data) throw new Error(`${table}: ${error?.message ?? "Không nhận được dữ liệu."}`);
      const rows = data as unknown as Row[];
      if (rows.length === 0) return out;
      cursor = rows[rows.length - 1].winrate_row_id;
      if (includeCursor) {
        for (const { winrate_row_id, ...row } of rows) out.push(row);
      } else {
        out.push(...rows);
      }
    }
  }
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
