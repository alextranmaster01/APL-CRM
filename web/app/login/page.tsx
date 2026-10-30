"use client";
import { useFormState } from "react-dom";
import { login } from "./actions";

export default function LoginPage() {
  const [err, act] = useFormState(login, null);
  return (
    <main className="grid min-h-screen place-items-center p-4">
      <form action={act} className="glass w-full max-w-sm space-y-4 p-8">
        <div className="flex items-center gap-3">
          <img src="/3d/chart.png" alt="" className="ico3d h-12 w-12" />
          <h1 className="font-display text-2xl font-extrabold">APL <span className="bg-gradient-to-r from-electric to-cyan bg-clip-text text-transparent">CRM</span></h1>
        </div>
        <p className="text-sm text-sub">Đăng nhập bằng tài khoản CRM hiện có.</p>
        <input name="username" placeholder="Tên đăng nhập" autoComplete="username" className="w-full rounded-xl border border-white/15 bg-navy/60 px-4 py-2.5 outline-none focus:border-electric focus:ring-4 focus:ring-electric/20" />
        <input name="password" type="password" placeholder="Mật khẩu" autoComplete="current-password" className="w-full rounded-xl border border-white/15 bg-navy/60 px-4 py-2.5 outline-none focus:border-electric focus:ring-4 focus:ring-electric/20" />
        {err && <p className="text-sm text-bad">{err}</p>}
        <button className="w-full rounded-xl bg-gradient-to-b from-electric to-royal py-2.5 font-semibold shadow-[0_8px_20px_-6px_rgba(20,121,255,.8),inset_0_1px_0_rgba(255,255,255,.35)] hover:-translate-y-0.5 transition">Đăng nhập</button>
      </form>
    </main>
  );
}
