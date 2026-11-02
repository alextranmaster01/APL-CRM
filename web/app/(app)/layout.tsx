import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { logout } from "../login/actions";
import Sidebar from "@/components/Sidebar";
import { SUBTABS, menuPages } from "@/lib/nav";
import SubTabs from "@/components/SubTabs";
import { Suspense } from "react";
import { can, canPage } from "@/lib/roles";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const u = getUser();
  if (!u) redirect("/login");
  const legacy = process.env.STREAMLIT_URL || "#";
  return (
    <>
      <Sidebar legacy={legacy} pages={menuPages((n) => canPage(u.role, n))} />
      <div className="min-w-0 lg:pl-[248px]">
        <header className="erp-header print:hidden sticky top-0 z-10 flex flex-wrap items-center gap-3 py-3 pl-[68px] pr-3 sm:pr-4 lg:px-6">
          <a href={legacy} target="_blank" rel="noreferrer" className="glass lift flex shrink-0 items-center gap-2 !rounded-full px-3 py-2 text-xs text-sub sm:px-4 sm:text-sm">↗ Mở app hiện tại (đầy đủ chức năng)</a>
          <form action="/search" className="glass order-3 flex w-full min-w-0 items-center gap-2 !rounded-full px-4 py-1.5 sm:order-none sm:w-auto sm:flex-1 sm:max-w-[520px]"><span className="text-sub">🔍</span><input name="q" placeholder="Tìm PO, khách, báo giá, mã hàng…" className="w-full bg-transparent py-1 outline-none placeholder:text-sub/70" /></form>
          <div className="ml-auto flex min-w-0 items-center gap-2 sm:gap-3">
            <a href={legacy} target="_blank" rel="noreferrer" className="glass lift grid h-11 w-11 place-items-center !rounded-full" title="Thông báo"><img src="/3d/envelope.png" alt="" className="h-6 w-6" /></a>
            <div className="glass flex min-w-0 items-center gap-2 !rounded-full py-1.5 pl-1.5 pr-3 sm:gap-3 sm:pr-4">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-electric to-royal font-bold">{u.full_name.split(" ").pop()?.[0]}</span>
              <div className="leading-tight"><div className="text-sm font-semibold">{u.full_name}</div><div className="text-xs text-sub">{u.role}</div></div>
              <form action={logout}><button className="ml-2 text-xs text-sub hover:text-ink">Đăng xuất</button></form>
            </div>
          </div>
        </header>
        <main className="min-w-0 px-3 pb-8 pt-3 sm:px-4 lg:px-6"><Suspense><SubTabs groups={Object.values(SUBTABS).map((t) => t.filter(([, , p]) => (p === "pay_supplier" ? can(p, u.role) : canPage(u.role, p))).map(([l, h]) => [l, h] as [string, string]))} /></Suspense>{children}</main>
      </div>
    </>
  );
}
