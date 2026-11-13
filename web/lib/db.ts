import "server-only";
import { createClient, SupabaseClient } from "@supabase/supabase-js";
import { mockRows } from "./mock";
import { cache } from "react";
import { AsyncLocalStorage } from "node:async_hooks";

// Khóa Supabase chỉ đọc ở máy chủ (server component / server action) – không bao giờ gửi ra trình duyệt.
let _sb: SupabaseClient | null = null;
// Nhận cả tên biến do Vercel–Supabase Integration tự tạo
const SB_KEY = () => process.env.SUPABASE_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.SUPABASE_SECRET_KEY;
const sb = () => (_sb ??= createClient(process.env.SUPABASE_URL!, SB_KEY()!, {
  auth: { persistSession: false },
  global: { fetch: async (input, init) => {
    const method = (init?.method ?? (input instanceof Request ? input.method : "GET")).toUpperCase();
    const writing = method !== "GET" && method !== "HEAD";
    if (writing) clearReadCache();
    try { return await fetch(input, { ...init, cache: "no-store" }); }
    finally { if (writing) clearReadCache(); }
  } },
}));
export const writeDb = sb;
export const MOCK = process.env.MOCK === "1";

export type Row = Record<string, any>;

// React bỏ Map sau mỗi request RSC; route/test có thể mở phạm vi riêng bằng withReadCache.
type ReadCache = Map<string, Promise<Row[]>>;
const rscReads = cache((): ReadCache => new Map());
const scopedReads = new AsyncLocalStorage<ReadCache>();
const reads = () => scopedReads.getStore() ?? rscReads();
const optimized = () => process.env.CRM_READ_OPTIMIZATIONS !== "0";
export function withReadCache<T>(fn: () => T): T {
  return scopedReads.getStore() ? fn() : scopedReads.run(new Map(), fn);
}
function clearReadCache() { reads().clear(); }
async function readCached(key: string, load: () => Promise<Row[]>): Promise<Row[]> {
  if (!optimized()) return load();
  const store = reads();
  let result = store.get(key);
  if (!result) {
    result = load(); store.set(key, result);
    // Lỗi không giữ lại; lần gọi sau vẫn thử đọc như cũ.
    const pending = result;
    void pending.catch(() => { if (store.get(key) === pending) store.delete(key); });
  }
  // sort/sửa dòng ở một hàm không làm thay đổi đầu vào của hàm khác.
  return structuredClone(await result);
}

/** Đọc hết bảng (Supabase trả tối đa 1000 dòng/lần) – giống fetch_all_rows bên Streamlit. */
export async function fetchAll(table: string, cols = "*"): Promise<Row[]> {
  return readCached(JSON.stringify(["all", table, cols]), () => readAll(table, cols));
}

async function readAll(table: string, cols: string): Promise<Row[]> {
  if (MOCK) return mockRows(table);
  const out: Row[] = [];
  for (let from = 0; ; from += 1000) {
    const { data, error } = await sb().from(table).select(cols).range(from, from + 999);
    if (error) throw new Error(`${table}: ${error.message}`);
    out.push(...(data ?? []));
    if (!data || data.length < 1000) return out;
  }
}

/** Chỉ dùng cho so khớp chính xác; PO/tên/trạng thái vẫn lọc ở phía gọi. */
export async function fetchWhere(table: string, col: string, val: string | number | boolean | null, cols = "*"): Promise<Row[]> {
  return readCached(JSON.stringify(["where", table, col, val, cols]), async () => {
    if (MOCK) {
      const rows = mockRows(table).filter((r) => val === null ? r[col] == null : r[col] === val);
      return cols === "*" ? rows : rows.map((r) => Object.fromEntries(cols.split(",").map((c) => c.trim()).map((c) => [c, r[c]])));
    }
    const out: Row[] = [];
    for (let from = 0; ; from += 1000) {
      const q = sb().from(table).select(cols);
      const { data, error } = await (val === null ? q.is(col, null) : q.eq(col, val)).range(from, from + 999);
      if (error) throw new Error(`${table}: ${error.message}`);
      out.push(...(data ?? []));
      if (!data || data.length < 1000) return out;
    }
  });
}

/** Giữ Number(r.id) như bản cũ, kể cả dữ liệu MOCK và ID ngoài miền số nguyên an toàn. */
export async function fetchOne(table: string, id: number): Promise<Row | null> {
  if (MOCK || !optimized() || !Number.isSafeInteger(id))
    return (await fetchAll(table)).find((r) => Number(r.id) === id) ?? null;
  return (await fetchWhere(table, "id", id))[0] ?? null;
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
