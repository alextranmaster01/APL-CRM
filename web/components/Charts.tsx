"use client";
import { Bar, BarChart, CartesianGrid, Cell, Line, ComposedChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { fmtShort } from "@/lib/fmt";
const tip = { contentStyle: { background: "rgba(16,30,48,.95)", border: "1px solid rgba(189,235,255,.25)", borderRadius: 12, color: "#F6FAFF" }, cursor: { fill: "rgba(47,155,255,.08)" } };

export function TrendChart({ data }: { data: { label: string; value: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <ComposedChart data={data} margin={{ top: 10, right: 8, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#58D5FF" /><stop offset="1" stopColor="#1479FF" stopOpacity={0.35} /></linearGradient>
        </defs>
        <CartesianGrid stroke="rgba(189,235,255,.08)" vertical={false} />
        <XAxis dataKey="label" tick={{ fill: "#C3D2E2", fontSize: 12 }} axisLine={false} tickLine={false} />
        <YAxis tickFormatter={fmtShort} tick={{ fill: "#C3D2E2", fontSize: 11 }} axisLine={false} tickLine={false} width={48} />
        <Tooltip {...tip} formatter={(v: number) => v.toLocaleString("vi-VN") + " VND"} />
        <Bar dataKey="value" fill="url(#bar)" radius={[6, 6, 0, 0]} maxBarSize={34} />
        <Line dataKey="value" stroke="#BDEBFF" strokeWidth={2} dot={{ r: 3, fill: "#58D5FF" }} type="monotone" />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

const PIE = ["#2F9BFF", "#58D5FF", "#FFB547", "#26D991", "#F45D67", "#B58CFF"];
export function StatusDonut({ data, total }: { data: { name: string; value: number }[]; total: number }) {
  return (
    <div className="flex h-full items-center gap-4">
      <div className="relative h-full min-h-[160px] w-[45%] shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={data.length ? data : [{ name: "-", value: 1 }]} dataKey="value" innerRadius="62%" outerRadius="92%" paddingAngle={2} stroke="none">
              {(data.length ? data : [{}]).map((_, i) => <Cell key={i} fill={data.length ? PIE[i % PIE.length] : "#284466"} />)}
            </Pie>
            <Tooltip {...tip} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div><div className="font-display text-3xl font-extrabold">{total}</div><div className="text-xs text-sub">Tổng đơn</div></div>
        </div>
      </div>
      <ul className="min-w-0 flex-1 space-y-2 text-[13px]">
        {data.map((d, i) => (
          <li key={d.name} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: PIE[i % PIE.length], boxShadow: `0 0 8px ${PIE[i % PIE.length]}` }} />
            <span className="flex-1 truncate text-sub" title={d.name}>{d.name}</span><span className="tabular-nums">{d.value}</span>
            <span className="w-10 text-right tabular-nums text-sub">{total ? Math.round((d.value / total) * 100) : 0}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
