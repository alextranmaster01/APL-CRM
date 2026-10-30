"use client";
import { usePathname } from "next/navigation";
import Link from "next/link";

// Thứ tự + nhóm giống NAV_ORDER / NAV_GROUPS của Streamlit. href = trang đã chuyển sang React; còn lại mở app cũ.
const NAV: { g: string; items: [string, string, string?][] }[] = [
  { g: "Tổng quan", items: [["Việc hôm nay", "sun", "/today"], ["Dashboard", "chart", "/"], ["Báo cáo quản trị", "chart_up"]] },
  { g: "Bán hàng", items: [["Báo giá", "memo"], ["Quản lý PO", "cart"], ["Hồ sơ PO", "memo", "/po"], ["Dự án", "target"]] },
  { g: "Hàng về & giao", items: [["Tracking", "truck"], ["Invoice(HQ)", "passport"], ["Giao nhận & sửa chữa", "wrench"]] },
  { g: "Tài chính", items: [["Hóa đơn & Chứng từ", "card"]] },
  { g: "Dữ liệu", items: [["Kho hàng", "package"], ["Master data", "dividers"]] },
  { g: "Quản trị", items: [["Issue", "bug"], ["Người dùng", "people"]] },
];

export default function Sidebar({ legacy }: { legacy: string }) {
  const path = usePathname();
  return (
    <aside className="fixed inset-y-0 left-0 z-20 hidden w-[15.3vw] min-w-[220px] max-w-[320px] flex-col border-r border-white/10 bg-gradient-to-b from-navy to-midnight/95 px-4 py-6 shadow-[10px_0_34px_-14px_rgba(0,0,0,.7)] lg:flex">
      <div className="mb-6 flex items-center gap-3 px-2">
        <span className="grid h-11 w-11 place-items-center rounded-xl border border-cyan/40 bg-gradient-to-br from-electric/50 via-royal/20 to-cyan/30 shadow-[0_0_22px_rgba(47,155,255,.35),inset_0_1px_0_rgba(255,255,255,.35)]">
          <svg width="24" height="24" viewBox="0 0 28 28" fill="none" stroke="#BDEBFF" strokeWidth="1.6"><rect x="7" y="7" width="14" height="14" rx="2" /><rect x="11" y="11" width="6" height="6" /><path d="M10 3v4M14 3v4M18 3v4M10 21v4M14 21v4M18 21v4M3 10h4M3 14h4M3 18h4M21 10h4M21 14h4M21 18h4" /></svg>
        </span>
        <span className="font-display text-2xl font-extrabold">APL <span className="bg-gradient-to-r from-electric to-cyan bg-clip-text text-transparent">CRM</span></span>
      </div>
      <nav className="flex-1 space-y-4 overflow-y-auto">
        {NAV.map(({ g, items }) => (
          <div key={g}>
            <div className="px-3 pb-1 font-mono text-[10.5px] uppercase tracking-[1.2px] text-sub/60">{g}</div>
            {items.map(([name, ico, href]) => {
              const on = !!href && (href === "/" ? path === "/" : path.startsWith(href));
              const cls = `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] transition ${on
                ? "border border-cyan/50 bg-gradient-to-b from-electric to-royal font-semibold shadow-[0_8px_22px_-6px_rgba(20,121,255,.85),0_0_18px_rgba(88,213,255,.25),inset_0_1px_0_rgba(255,255,255,.35)]"
                : "text-sub hover:translate-x-0.5 hover:bg-electric/10"}`;
              const body = <><img src={`/3d/${ico}.png`} alt="" className="h-7 w-7 drop-shadow-[0_3px_3px_rgba(0,0,0,.45)] transition group-hover:scale-110" />{name}{!href && <span className="ml-auto text-[10px] text-sub/50">↗</span>}</>;
              return href ? <Link key={name} href={href} className={cls}>{body}</Link>
                          : <a key={name} href={legacy} target="_blank" rel="noreferrer" title="Mở ở app hiện tại" className={cls}>{body}</a>;
            })}
          </div>
        ))}
      </nav>
    </aside>
  );
}
