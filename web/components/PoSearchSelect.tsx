"use client";

import { useEffect, useMemo, useRef, useState } from "react";

type Props = { name: string; pairs: string[]; searchIndex?: Record<string, string>; samples?: Record<string, string>; initial?: string; required?: boolean; className?: string };

const display = (v: string) => v.replace("\t", " · ");
const poPart = (v: string) => (v.split("\t")[1] || "").trim();
const norm = (v: string) => v.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("vi-VN").trim();

/** Search by customer, PO, or both. Only a selected existing pair is submitted. */
export default function PoSearchSelect({ name, pairs, searchIndex = {}, samples = {}, initial, required = true, className = "" }: Props) {
  const validInitial = initial && pairs.includes(initial) ? initial : "";
  const [chosen, setChosen] = useState(validInitial);
  const [query, setQuery] = useState(validInitial ? display(validInitial) : "");
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { const close = (event: PointerEvent) => { if (box.current && !box.current.contains(event.target as Node)) setOpen(false); }; document.addEventListener("pointerdown", close); return () => document.removeEventListener("pointerdown", close); }, []);
  useEffect(() => { const next = initial && pairs.includes(initial) ? initial : ""; setChosen(next); setQuery(next ? display(next) : ""); }, [initial, pairs]);
  const exactPo = useMemo(() => {
    const typed = norm(query);
    const candidates = pairs.filter(p => norm(poPart(p)) === typed || norm(display(p)) === typed);
    return candidates.length === 1 ? candidates[0] : "";
  }, [pairs, query]);
  const results = useMemo(() => {
    const terms = norm(query).split(/\s+/).filter(Boolean);
    return pairs.filter(p => terms.every(t => norm(`${display(p)} ${searchIndex[p] || ""}`).includes(t))).slice(0, 40);
  }, [pairs, query, searchIndex]);
  const select = (v: string) => { setChosen(v); setQuery(display(v)); setOpen(false); setHighlight(0); };
  const selected = chosen || exactPo;
  return <div ref={box} className="relative min-w-[260px] flex-1 max-w-xl">
    <input type="hidden" name={name} value={selected} />
    <input
      value={query}
      autoComplete="off"
      role="combobox"
      aria-label="Tìm khách hàng, PO, tên hàng, mã hàng hoặc Specs"
      aria-expanded={open}
      aria-autocomplete="list"
      aria-controls={`${name}-po-results`}
      placeholder="Gõ PO, tên hàng, mã hàng hoặc Specs…"
      className={`${className} w-full`}
      onFocus={() => setOpen(true)}
      onChange={e => { setQuery(e.target.value); setChosen(""); setOpen(true); setHighlight(0); }}
      onKeyDown={e => {
        if (e.key === "Escape") { setOpen(false); return; }
        if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setHighlight(h => Math.min(h + 1, results.length - 1)); }
        if (e.key === "ArrowUp") { e.preventDefault(); setHighlight(h => Math.max(0, h - 1)); }
        if (e.key === "Enter" && open) { e.preventDefault(); if (exactPo) select(exactPo); else if (results[highlight]) select(results[highlight]); }
      }}
    />
    {required && !selected && <p className="mt-1 text-xs text-amber-300">Hãy chọn một PO trong kết quả tìm kiếm trước khi lưu.</p>}
    {open && <div id={`${name}-po-results`} role="listbox" className="absolute z-50 mt-1 w-full max-h-64 overflow-y-auto rounded-xl border border-white/20 bg-[#24364a] shadow-2xl">
      {results.length ? results.map((p, i) => <button key={p} type="button" role="option" aria-selected={chosen === p} onMouseDown={e => e.preventDefault()} onClick={() => select(p)} className={`block w-full px-3 py-2 text-left text-sm text-white hover:bg-sky-700 ${highlight === i ? "bg-sky-800/80" : ""}`}><span className="block">{display(p)}</span>{samples[p] && <span className="block text-xs text-white/65 truncate">Ví dụ item: {samples[p]}</span>}</button>) : <div className="px-3 py-2 text-sm text-white/70">Không tìm thấy PO phù hợp</div>}
      {results.length === 40 && <div className="px-3 py-2 text-xs text-white/60">Đang hiện 40 kết quả đầu. Gõ thêm để lọc chính xác.</div>}
    </div>}
    {selected && <p className="mt-1 text-xs text-emerald-300">✓ Đã chọn: {display(selected)}</p>}
  </div>;
}
