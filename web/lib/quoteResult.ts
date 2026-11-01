/** Kết quả cả báo giá (quote_result Streamlit): ✅ Trúng / 🟡 Trúng a/b / ❌ Trượt / ⏳ Chờ phản hồi. */
export function quoteResult(keys: string[], status: (k: string) => string) {
  const ks = [...new Set(keys)], st = ks.map(status), w = st.filter((x) => x === "won").length, l = st.filter((x) => x === "lost").length;
  if (!ks.length || (!w && !l)) return "⏳ Chờ phản hồi";
  if (w === ks.length) return "✅ Trúng";
  if (w) return `🟡 Trúng ${w}/${ks.length}`;
  return l === ks.length ? "❌ Trượt" : `❌ Trượt ${l}/${ks.length}`;
}
/** Nhóm kết quả để lọc / tô màu: Trúng · Trúng một phần · Trượt · Chờ phản hồi. */
export const resultCat = (label: string) => label.startsWith("✅") ? "Trúng" : label.startsWith("🟡") ? "Trúng một phần" : label.startsWith("❌") ? "Trượt" : "Chờ phản hồi";
