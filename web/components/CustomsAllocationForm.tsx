"use client";
import { useRef, useState, type ReactNode } from "react";
import { useFormStatus } from "react-dom";
import { declAction, previewDeclAction } from "@/app/(app)/customs/actions";

const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm";
type Line = { line_no: number; description: string; qty: number; customs_value_vnd: number };
function Save({ disabled }: { disabled: boolean }) {
  const { pending } = useFormStatus();
  return <button disabled={disabled || pending} className="rounded-lg bg-electric/70 px-4 py-1.5 text-ink disabled:opacity-40">💾 Đọc &amp; lưu tờ khai</button>;
}

export default function CustomsAllocationForm({ children }: { children: ReactNode }) {
  const [method, setMethod] = useState("kg"), [unit, setUnit] = useState("amount");
  const [lines, setLines] = useState<Line[]>([]), [values, setValues] = useState<string[]>([]);
  const [error, setError] = useState(""), [loading, setLoading] = useState(false);
  const [freight, setFreight] = useState(0);
  const request = useRef(0);
  const sum = values.reduce((a, v) => a + Number(v), 0), target = unit === "percent" ? 100 : Math.round(freight);
  const delta = sum - target;
  const invalid = values.some((v) => !v.trim() || !Number.isFinite(Number(v)) || Number(v) < 0);
  const mismatch = Math.abs(delta) > 1e-8;
  async function readFile(form: HTMLFormElement) {
    const id = ++request.current;
    setLines([]); setValues([]); setError(""); setLoading(true);
    try {
      const result = await previewDeclAction(new FormData(form));
      if (id !== request.current) return;
      setError(result.error); setLines(result.lines); setValues(result.lines.map(() => "0"));
    } catch (e) { if (id === request.current) setError(String(e)); }
    finally { if (id === request.current) setLoading(false); }
  }
  return <form action={declAction} className="glass space-y-2 p-4 text-sm" onChange={(e) => {
    if ((e.target as HTMLInputElement).name === "files") void readFile(e.currentTarget);
    if ((e.target as HTMLInputElement).name === "freight") setFreight(Number((e.target as HTMLInputElement).value));
  }}>
    {children}
    <label className="block text-xs text-sub">Cách phân bổ cước/phí <select name="method" value={method} onChange={(e) => setMethod(e.target.value)} className={sm}>
      <option value="kg">Theo KG</option><option value="qty">Theo số lượng</option><option value="value">Theo giá trị</option><option value="manual">Tự nhập</option>
    </select></label>
    {method === "manual" && <>
      <label className="block text-xs text-sub">Đơn vị tự nhập <select name="manual_unit" value={unit} onChange={(e) => { setUnit(e.target.value); setValues(lines.map(() => "0")); }} className={sm}>
        <option value="amount">VND</option><option value="percent">%</option>
      </select></label>
      {loading && <p role="status">Đang đọc dòng hàng…</p>}
      {error && <p role="alert" className="text-rose-400">{error}</p>}
      {!loading && !lines.length && <p className="text-amber-300">Chọn file tờ khai để nhập phân bổ từng dòng.</p>}
      {lines.length > 0 && <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th>#</th><th>Mô tả</th><th>SL</th><th>Trị giá tính thuế</th><th>Tự nhập ({unit === "percent" ? "%" : "VND"})</th></tr></thead>
        <tbody>{lines.map((l, i) => <tr key={i}><td>{l.line_no}</td><td>{l.description}</td><td>{l.qty}</td><td>{l.customs_value_vnd.toLocaleString("vi-VN")}</td><td>
          <input aria-label={`Phân bổ dòng ${l.line_no}`} name="manual_values" type="number" required min="0" step="any" value={values[i]} className={`${sm} w-32`} onChange={(e) => setValues(values.map((v, j) => j === i ? e.target.value : v))} />
        </td></tr>)}</tbody></table></div>}
      <p className="text-xs text-sub">Tổng % phải bằng 100% hoặc tổng tiền phải bằng tổng chi phí. Máy chủ kiểm tra và báo số chênh lệch trước khi lưu.</p>
      {lines.length > 0 && (invalid || mismatch) && <p role="alert" className="text-rose-400">{invalid ? "Phân bổ từng dòng phải là số không âm." : `Tổng tự nhập lệch ${delta > 0 ? "+" : ""}${Number(delta.toFixed(8))} ${unit === "percent" ? "%" : "VND"} (yêu cầu ${target}).`}</p>}
    </>}
    <Save disabled={method === "manual" && (loading || !!error || !lines.length || invalid || mismatch)} />
  </form>;
}
