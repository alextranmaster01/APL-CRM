// Ô lọc dạng form GET (server component, không cần JS).
export function FilterBar({ children }: { children: React.ReactNode }) {
  return <form className="glass flex flex-wrap items-center gap-2 p-3">{children}<button className="rounded-xl bg-gradient-to-b from-electric to-royal px-5 py-2 font-semibold">Lọc</button></form>;
}
export const inputCls = "rounded-xl border border-white/10 bg-midnight/60 px-4 py-2 outline-none focus:border-cyan";
export function Select({ name, value, opts, all }: { name: string; value?: string; opts: string[]; all: string }) {
  return <select name={name} defaultValue={value ?? ""} className={inputCls}><option value="">{all}</option>{opts.map((o) => <option key={o}>{o}</option>)}</select>;
}
