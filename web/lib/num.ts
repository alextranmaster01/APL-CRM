// parse_number / to_float của Streamlit: '500.000' = 500 nghìn, '1.234.567,5', '12,5', '1,000', '500k', '1,5tr', '2 tỷ', '(5,000)' = -5000.
const SUF: Record<string, number> = { k: 1e3, "nghìn": 1e3, "ngàn": 1e3, tr: 1e6, "triệu": 1e6, trieu: 1e6, "tỷ": 1e9, ty: 1e9 };
export function toFloat(val: any, def = 0): number {
  if (val == null) return def;
  if (typeof val === "boolean") return +val;
  if (typeof val === "number") return Number.isFinite(val) ? val : def;
  const s = String(val).trim().toLowerCase();
  if (!s || ["nan", "none", "null", "-", "n/a"].includes(s)) return def;
  const m = s.match(/([-(]?)\s*(\d[\d.,\s]*\d|\d)\s*(k|nghìn|ngàn|tr|triệu|trieu|tỷ|ty)?(?![a-zà-ỹ])/);
  if (!m) return def;
  const neg = m[1] === "-" || m[1] === "(", suf = m[3] ?? "";
  let ns = m[2].replace(/\s/g, "");
  if (ns.includes(".") && ns.includes(",")) { const dec = ns.lastIndexOf(".") > ns.lastIndexOf(",") ? "." : ","; ns = ns.split(dec === "." ? "," : ".").join("").replace(",", "."); }
  else if (ns.includes(",")) ns = /^[1-9]\d{0,2}(,\d{3})+$/.test(ns) ? ns.replace(/,/g, "") : ns.replace(/,/g, ".");
  else if (ns.includes(".") && /^[1-9]\d{0,2}(\.\d{3})+$/.test(ns)) ns = ns.replace(/\./g, "");
  let f = Number(ns);
  if (!Number.isFinite(f)) { const k = ns.split(".").length - 2; let t = ns; for (let i = 0; i < k; i++) t = t.replace(".", ""); f = Number(t); if (!Number.isFinite(f)) return def; }
  f *= SUF[suf] ?? 1;
  return neg ? -f : f;
}

export const normKey = (v: any) => String(v ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase().replace(/[^a-z0-9]/g, "");
