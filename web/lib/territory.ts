import "server-only";
import { fetchAll, Row } from "./db";
import { parseDate } from "./dashboard";

// Port area_breakdown / detect_province / customer_province / distance_km / region_of của Streamlit (Dashboard › 03 Khu vực & loại hàng).
export const PROVINCES: Record<string, [number, number, string[]]> = {
  "Hà Nội": [21.03, 105.85, ["ha noi", "hanoi"]],
  "TP Hồ Chí Minh": [10.78, 106.70, ["ho chi minh", "hcm", "hcmc", "sai gon", "saigon"]],
  "Hải Phòng": [20.86, 106.68, ["hai phong", "haiphong"]],
  "Đà Nẵng": [16.05, 108.20, ["da nang", "danang"]],
  "Cần Thơ": [10.03, 105.78, ["can tho"]],
  "Bắc Ninh": [21.18, 106.07, ["bac ninh"]],
  "Bắc Giang": [21.27, 106.19, ["bac giang"]],
  "Hải Dương": [20.94, 106.33, ["hai duong"]],
  "Hưng Yên": [20.65, 106.05, ["hung yen"]],
  "Vĩnh Phúc": [21.31, 105.60, ["vinh phuc"]],
  "Thái Nguyên": [21.59, 105.85, ["thai nguyen"]],
  "Phú Thọ": [21.32, 105.40, ["phu tho"]],
  "Hà Nam": [20.54, 105.92, ["ha nam"]],
  "Nam Định": [20.42, 106.17, ["nam dinh"]],
  "Thái Bình": [20.45, 106.34, ["thai binh"]],
  "Ninh Bình": [20.25, 105.97, ["ninh binh"]],
  "Quảng Ninh": [20.95, 107.08, ["quang ninh"]],
  "Lạng Sơn": [21.85, 106.76, ["lang son"]],
  "Bắc Kạn": [22.15, 105.83, ["bac kan", "bac can"]],
  "Cao Bằng": [22.67, 106.26, ["cao bang"]],
  "Hà Giang": [22.82, 104.98, ["ha giang"]],
  "Tuyên Quang": [21.82, 105.21, ["tuyen quang"]],
  "Lào Cai": [22.48, 103.97, ["lao cai"]],
  "Yên Bái": [21.72, 104.90, ["yen bai"]],
  "Hòa Bình": [20.82, 105.34, ["hoa binh"]],
  "Sơn La": [21.33, 103.91, ["son la"]],
  "Điện Biên": [21.39, 103.02, ["dien bien"]],
  "Lai Châu": [22.40, 103.46, ["lai chau"]],
  "Thanh Hóa": [19.81, 105.78, ["thanh hoa"]],
  "Nghệ An": [18.68, 105.68, ["nghe an"]],
  "Hà Tĩnh": [18.34, 105.91, ["ha tinh"]],
  "Quảng Bình": [17.47, 106.62, ["quang binh"]],
  "Quảng Trị": [16.82, 107.10, ["quang tri"]],
  "Thừa Thiên Huế": [16.46, 107.59, ["thua thien hue", "hue"]],
  "Quảng Nam": [15.57, 108.47, ["quang nam"]],
  "Quảng Ngãi": [15.12, 108.80, ["quang ngai"]],
  "Bình Định": [13.78, 109.22, ["binh dinh"]],
  "Phú Yên": [13.09, 109.31, ["phu yen"]],
  "Khánh Hòa": [12.24, 109.19, ["khanh hoa", "nha trang"]],
  "Ninh Thuận": [11.57, 108.99, ["ninh thuan"]],
  "Bình Thuận": [10.93, 108.10, ["binh thuan"]],
  "Kon Tum": [14.35, 108.00, ["kon tum"]],
  "Gia Lai": [13.98, 108.00, ["gia lai"]],
  "Đắk Lắk": [12.67, 108.04, ["dak lak", "daklak"]],
  "Đắk Nông": [12.00, 107.69, ["dak nong"]],
  "Lâm Đồng": [11.94, 108.44, ["lam dong"]],
  "Bình Phước": [11.54, 106.89, ["binh phuoc"]],
  "Bình Dương": [10.98, 106.65, ["binh duong"]],
  "Đồng Nai": [10.95, 106.82, ["dong nai"]],
  "Tây Ninh": [11.31, 106.10, ["tay ninh"]],
  "Bà Rịa - Vũng Tàu": [10.35, 107.08, ["ba ria vung tau", "ba ria", "vung tau", "brvt"]],
  "Long An": [10.54, 106.41, ["long an"]],
  "Tiền Giang": [10.36, 106.36, ["tien giang"]],
  "Bến Tre": [10.24, 106.38, ["ben tre"]],
  "Trà Vinh": [9.93, 106.34, ["tra vinh"]],
  "Vĩnh Long": [10.25, 105.97, ["vinh long"]],
  "Đồng Tháp": [10.46, 105.63, ["dong thap"]],
  "An Giang": [10.39, 105.44, ["an giang"]],
  "Kiên Giang": [10.01, 105.08, ["kien giang"]],
  "Hậu Giang": [9.78, 105.47, ["hau giang"]],
  "Sóc Trăng": [9.60, 105.97, ["soc trang"]],
  "Bạc Liêu": [9.29, 105.72, ["bac lieu"]],
  "Cà Mau": [9.18, 105.15, ["ca mau"]],
};
const SOUTH = new Set(["TP Hồ Chí Minh", "Bình Dương", "Đồng Nai", "Bà Rịa - Vũng Tàu", "Tây Ninh", "Bình Phước", "Long An", "Tiền Giang", "Bến Tre", "Trà Vinh", "Vĩnh Long", "Đồng Tháp", "An Giang", "Kiên Giang", "Hậu Giang", "Sóc Trăng", "Bạc Liêu", "Cà Mau", "Cần Thơ"]);
const s = (v: any) => (v == null ? "" : String(v).trim()), n = (v: any) => Number(String(v ?? "").replace(/,/g, "")) || 0;
const words = (v: any) => " " + (s(v).toLowerCase().replace(/đ/g, "d").normalize("NFD").replace(/[\u0300-\u036f]/g, "").match(/[a-z0-9]+/g) ?? []).join(" ") + " ";
export function detectProvince(...texts: any[]) {
  for (const t of texts) { const w = words(t); let best: [number, number, string] = [-1, 0, ""];
    for (const [name, [, , al]] of Object.entries(PROVINCES)) for (const a of al) { const i = w.lastIndexOf(` ${a} `); if (i >= 0 && (i + a.length > best[0] || (i + a.length === best[0] && a.length > best[1]))) best = [i + a.length, a.length, name]; }
    if (best[2]) return best[2]; }
  return "";
}
export function customerProvince(c: Row) {
  const p = s(c.province); if (p) return PROVINCES[p] ? p : detectProvince(p) || p;
  const texts = [c.address_1, c.address_2, c.destination, c.vn_name, c.eng_name], d = detectProvince(...texts);
  if (!d && / (philippines|korea|china|japan|taiwan|thailand|malaysia|singapore|indonesia|india|usa|germany|hong kong) /.test(texts.map(words).join(" "))) return "Nước ngoài";
  return d;
}
export function distanceKm(p1: string, p2: string) {
  if (!PROVINCES[p1] || !PROVINCES[p2]) return null; const r = (x: number) => (x * Math.PI) / 180, [a1, o1] = PROVINCES[p1], [a2, o2] = PROVINCES[p2];
  const h = Math.sin(r(a2 - a1) / 2) ** 2 + Math.cos(r(a1)) * Math.cos(r(a2)) * Math.sin(r(o2 - o1) / 2) ** 2;
  return Math.round(2 * 6371 * Math.asin(Math.sqrt(h)) * 1.3);
}
export const regionOf = (p: string) => (!PROVINCES[p] ? "Không rõ" : SOUTH.has(p) ? "Miền Nam" : PROVINCES[p][0] >= 19.5 ? "Miền Bắc" : "Miền Trung");
export const REGIONS = ["Miền Bắc", "Miền Trung", "Miền Nam", "Toàn quốc"];
export type Prov = { province: string; region: string; amount: number; share: number; customers: number; lines: number; km: number | null; minutes: number | null; top_cat: string; lat: number | null; lon: number | null };
export function areaBreakdown(rows: { customer: any; amount: any; category: any }[], customers: Row[], office = "Hà Nội") {
  const provOf = new Map(customers.map((c) => [s(c.short_name).toLowerCase(), customerProvince(c) || "Không rõ"]));
  const P = new Map<string, { amount: number; lines: number; cs: Set<string>; cats: Map<string, number> }>(), C = new Map<string, number>(), PC = new Map<string, number>();
  for (const r of rows) {
    const amt = n(r.amount); if (!amt) continue; const cust = s(r.customer), p = provOf.get(cust.toLowerCase()) ?? "Không rõ", cat = s(r.category) || "Chưa phân loại";
    const d = P.get(p) ?? { amount: 0, lines: 0, cs: new Set(), cats: new Map() }; P.set(p, d);
    d.amount += amt; d.lines++; d.cs.add(cust.toLowerCase()); d.cats.set(cat, (d.cats.get(cat) ?? 0) + amt);
    C.set(cat, (C.get(cat) ?? 0) + amt); PC.set(`${p}\u0000${cat}`, (PC.get(`${p}\u0000${cat}`) ?? 0) + amt);
  }
  const total = [...C.values()].reduce((a, b) => a + b, 0) || 1;
  const prov: Prov[] = [...P.entries()].sort((a, b) => b[1].amount - a[1].amount).map(([p, d]) => { const km = distanceKm(office, p);
    return { province: p, region: regionOf(p), amount: d.amount, share: (d.amount / total) * 100, customers: d.cs.size, lines: d.lines, km, minutes: km == null ? null : Math.round((km / 45) * 60),
      top_cat: [...d.cats.entries()].sort((a, b) => b[1] - a[1])[0][0], lat: PROVINCES[p]?.[0] ?? null, lon: PROVINCES[p]?.[1] ?? null }; });
  const cats = [...C.entries()].sort((a, b) => b[1] - a[1]).map(([category, amount]) => ({ category, amount, share: (amount / total) * 100 }));
  const pc = [...PC.entries()].map(([k, amount]) => { const [province, category] = k.split("\u0000"); return { province, category, amount }; });
  return { prov, cats, pc };
}
/** basis po = Doanh số PO (allRev), bg = Giá trị báo giá (crm_quotations_log, bỏ giá cũ IMP-). inP lọc theo kỳ của Dashboard. */
export async function territory(allRev: Row[], basis: string, office: string, inP: (d: Date | null) => boolean) {
  const [custs, ql] = await Promise.all([fetchAll("crm_customers").catch(() => [] as Row[]), basis === "bg" ? fetchAll("crm_quotations_log").catch(() => [] as Row[]) : Promise.resolve([] as Row[])]);
  const rows = basis === "bg" ? ql.filter((r) => !s(r.history_id).startsWith("IMP-") && inP(parseDate(r.date))).map((r) => ({ customer: r.customer, amount: r.total_price_vnd, category: r.category }))
    : allRev.filter((r) => inP(parseDate(r.order_date))).map((r) => ({ customer: r.customer, amount: r.total_price, category: r.category }));
  return areaBreakdown(rows, custs, PROVINCES[office] ? office : "Hà Nội");
}
