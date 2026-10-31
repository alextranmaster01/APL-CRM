"use client";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";

/** Thanh tab con của trang gộp (như st.tabs). tabs đã lọc quyền ở layout. */
export default function SubTabs({ groups }: { groups: [string, string][][] }) {
  const path = usePathname(), sp = useSearchParams(), t = sp.get("t"), cur = path + (sp.get("h") ? "?h=1" : t && t !== "po" ? `?t=${t === "inv" ? "pay" : t}` : "");
  const g = groups.find((t) => t.some(([, h]) => h === cur || h.split("?")[0] === path));
  if (!g || g.length < 2) return null;
  return (
    <div className="print:hidden mb-3 mt-1 flex flex-wrap gap-2">
      {g.map(([l, h]) => {
        const on = h === cur || (!h.includes("?") && h === path && !g.some(([, x]) => x === cur && x !== h));
        return <Link key={h} href={h} className={`rounded-full border px-4 py-1.5 text-sm ${on ? "border-cyan/60 bg-electric/30 font-semibold text-ink" : "border-white/10 text-sub hover:bg-electric/10"}`}>{l}</Link>;
      })}
    </div>
  );
}
