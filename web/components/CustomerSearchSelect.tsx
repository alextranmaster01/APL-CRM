"use client";
import { useMemo, useState } from "react";

type Props = { name: string; customers: string[]; className?: string };
const fold = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase().trim();

/** Searchable customer combobox. The server independently verifies the exact CRM customer before every write. */
export default function CustomerSearchSelect({ name, customers, className = "" }: Props) {
  const [value, setValue] = useState("");
  const [open, setOpen] = useState(false);
  const exact = useMemo(() => customers.find(c => fold(c) === fold(value)) ?? "", [customers, value]);
  const hits = useMemo(() => customers.filter(c => fold(c).includes(fold(value))).slice(0, 30), [customers, value]);
  return <div className="relative min-w-[220px] flex-1 max-w-md">
    <input type="hidden" name={name} value={exact} />
    <input className={`${className} w-full`} value={value} placeholder="Gõ tên hoặc mã khách hàng…" role="combobox" aria-expanded={open} aria-autocomplete="list" autoComplete="off"
      onFocus={() => setOpen(true)} onBlur={() => window.setTimeout(() => setOpen(false), 150)}
      onChange={e => { setValue(e.target.value); setOpen(true); }}
      onKeyDown={e => { if (e.key === "Escape") setOpen(false); if (e.key === "Enter" && open && !exact && hits.length) { e.preventDefault(); setValue(hits[0]); setOpen(false); } }} />
    {value && !exact && <p className="mt-1 text-xs text-amber-300">Chọn đúng khách hàng trong gợi ý. Không được tự tạo Customer mới tại đây.</p>}
    {exact && <p className="mt-1 text-xs text-emerald-300">✓ Đã chọn: {exact}</p>}
    {open && <div className="absolute z-50 mt-1 max-h-64 w-full overflow-y-auto rounded-xl border border-white/20 bg-[#24364a] shadow-2xl">
      {hits.length ? hits.map(c => <button key={c} type="button" onMouseDown={e => e.preventDefault()} onClick={() => { setValue(c); setOpen(false); }} className="block w-full px-3 py-2 text-left text-sm text-white hover:bg-sky-800">{c}</button>) : <div className="px-3 py-2 text-sm text-white/70">Không tìm thấy khách hàng trong CRM</div>}
    </div>}
  </div>;
}
