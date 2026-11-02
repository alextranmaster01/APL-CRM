"use client";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import Link from "next/link";

import { NAV } from "@/lib/nav";

export default function Sidebar({ legacy, pages }: { legacy: string; pages: string[] }) {
  const path = usePathname();
  const [open, setOpen] = useState(false); // điện thoại/máy tính bảng: menu ☰ trượt ra, tự đóng khi chuyển trang
  useEffect(() => setOpen(false), [path]);
  return (<>
    <button onClick={() => setOpen(!open)} aria-label="Menu" aria-expanded={open} aria-controls="erp-side-navigation" className="print:hidden fixed left-3 top-3 z-30 grid h-11 w-11 place-items-center rounded-xl border border-ice/40 bg-navy/95 text-2xl text-ink shadow-[0_8px_24px_rgba(0,8,24,.5)] lg:hidden">{open ? "✕" : "☰"}</button>
    {open && <div onClick={() => setOpen(false)} className="fixed inset-0 z-10 bg-black/50 lg:hidden" />}
    <aside id="erp-side-navigation" className={`erp-sidebar print:hidden fixed inset-y-0 left-0 z-20 ${open ? "flex pt-16" : "hidden"} w-[248px] max-w-[85vw] flex-col px-4 py-6 lg:flex`}>
      <div className="mb-6 flex items-center gap-3 border-b border-ice/10 px-2 pb-5">
        <span className="grid h-11 w-11 place-items-center rounded-xl border border-cyan/40 bg-gradient-to-br from-electric/50 via-royal/20 to-cyan/30 shadow-[0_0_22px_rgba(47,155,255,.35),inset_0_1px_0_rgba(255,255,255,.35)]">
          <svg width="24" height="24" viewBox="0 0 28 28" fill="none" stroke="#BDEBFF" strokeWidth="1.6"><rect x="7" y="7" width="14" height="14" rx="2" /><rect x="11" y="11" width="6" height="6" /><path d="M10 3v4M14 3v4M18 3v4M10 21v4M14 21v4M18 21v4M3 10h4M3 14h4M3 18h4M21 10h4M21 14h4M21 18h4" /></svg>
        </span>
        <span className="font-display text-2xl font-extrabold">APL <span className="bg-gradient-to-r from-electric to-cyan bg-clip-text text-transparent">CRM</span></span>
      </div>
      <nav aria-label="Điều hướng ERP" className="min-h-0 flex-1 space-y-4 overflow-y-auto pb-6">
        {NAV.map(({ g, items: all }) => ({ g, items: all.filter(([n]) => pages.includes(n)) })).filter((x) => x.items.length).map(({ g, items }) => (
          <div key={g}>
            <div className="px-3 pb-1 font-mono text-[10.5px] uppercase tracking-[1.2px] text-sub/60">{g}</div>
            {items.map(([name, ico, href, sub]) => {
              const on = !!href && ((href === "/" ? path === "/" : path.startsWith(href)) || !!sub?.some((x) => path.startsWith(x)));
              const cls = `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] transition ${on
                ? "erp-nav-active font-semibold"
                : "erp-nav-idle hover:translate-x-0.5"}`;
              const body = <><img src={`/3d/${ico}.png`} alt="" className="ico3d h-7 w-7 shrink-0 transition group-hover:scale-110" />{name}{!href && <span className="ml-auto text-[10px] text-sub/50">↗</span>}</>;
              return href ? <Link key={name} href={href} className={cls}>{body}</Link>
                          : <a key={name} href={legacy} target="_blank" rel="noreferrer" title="Mở ở app hiện tại" className={cls}>{body}</a>;
            })}
          </div>
        ))}
      </nav>
    </aside>
  </>);
}
