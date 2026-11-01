"use client";
import { useCallback, useEffect, useState, useTransition } from "react";
import { archiveAction } from "@/app/(app)/quotes/actions";
import Link from "next/link";

type Item = { customer: string; no: string; d: string; n: number; total: number; label: string; result: string };
const key = (x: Item) => JSON.stringify([x.customer, x.no]);
const TONE: Record<string,string> = { "Trúng":"bg-ok/80 text-midnight", "Trượt":"bg-bad/80", "Trúng một phần":"bg-warn/80 text-midnight", "Chờ phản hồi":"bg-white/10" };
export default function QuoteArchiveSelection({ rows, allowDelete, showPrice }: { rows: Item[]; allowDelete: boolean; showPrice: boolean }) {
  const [picked, setPicked] = useState<string[]>([]);
  const [password, setPassword] = useState("");
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");
  const [confirm, setConfirm] = useState(false);
  const [pending, start] = useTransition();
  const clear = useCallback(() => { setPicked([]); setPassword(""); setReason(""); setConfirm(false); setMsg(""); }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") clear(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [clear]);
  const chosen = rows.filter((r) => picked.includes(key(r)));
  const choose = (x: Item, checked: boolean) => {
    setConfirm(false); setPassword(""); setMsg("");
    setPicked((prev) => checked ? [...new Set([...prev, key(x)])] : prev.filter((k) => k !== key(x)));
  };
  const submit = () => {
    if (!chosen.length || chosen.length > 100 || pending) return;
    if (!confirm) { setConfirm(true); return; }
    start(async () => {
      try {
        const result = await archiveAction({ selected: chosen.map(({ customer, no }) => ({ customer, no })), password, reason });
        if (result.ok) { clear(); window.location.reload(); }
        else { setMsg(result.message); setConfirm(false); setPassword(""); }
      } catch { setMsg("Không thể kết nối máy chủ. Chưa xác nhận xóa thành công."); setConfirm(false); setPassword(""); }
    });
  };
  return <div className="space-y-3">
    {allowDelete && <div className="flex flex-wrap items-center gap-3 text-xs text-sub">
      <label className="flex items-center gap-2">
        <input type="checkbox" aria-label="Chọn tối đa 100 báo giá đang hiển thị"
          checked={rows.length > 0 && rows.length <= 100 && picked.length === rows.length}
          onChange={(e) => { setPicked(e.target.checked ? rows.slice(0, 100).map(key) : []); setConfirm(false); setPassword(""); setMsg(""); }} />
        Chọn tối đa 100 báo giá ({picked.length} đã chọn)
      </label>
      <span>Chỉ báo giá chưa liên kết PO/kết quả mới được xóa mềm · Esc để hủy chọn</span>
    </div>}
    <div className="overflow-x-auto"><table className="w-full text-sm">
      <thead className="text-left text-sub"><tr>
        {allowDelete && <th className="pr-3">Chọn</th>}
        <th className="py-1.5 pr-3">Ngày</th><th className="pr-3">Khách</th><th className="pr-3">Số BG</th>
        <th className="pr-3 text-right">Số dòng</th>{showPrice && <th className="pr-3 text-right">Tổng (VND)</th>}
        <th className="pr-3">Kết quả</th><th>Thao tác</th>
      </tr></thead>
      <tbody>{rows.map((x) => <tr key={key(x)} className="border-t border-white/5">
        {allowDelete && <td className="py-1.5 pr-3"><input type="checkbox" aria-label={`Chọn báo giá ${x.no} của ${x.customer}`}
          checked={picked.includes(key(x))} disabled={!picked.includes(key(x)) && picked.length >= 100}
          onChange={(e) => choose(x, e.target.checked)} /></td>}
        <td className="py-1.5 pr-3 whitespace-nowrap">{x.d}</td>
        <td className="pr-3">{x.customer}</td>
        <td className="pr-3 font-mono"><Link className="text-cyan hover:underline" href={`/quotes/view?no=${encodeURIComponent(x.no)}&c=${encodeURIComponent(x.customer)}`}>{x.no}</Link></td>
        <td className="pr-3 text-right">{x.n}</td>
        {showPrice && <td className="pr-3 text-right">{x.total.toLocaleString("vi-VN")}</td>}
        <td className="pr-3"><span className={`pill ${TONE[x.result] ?? "bg-white/10"}`}>{x.label}</span></td>
        <td className="whitespace-nowrap">
          <Link className="mr-3 text-cyan hover:underline" href={`/quotes/view?no=${encodeURIComponent(x.no)}&c=${encodeURIComponent(x.customer)}`}>👁 Xem / in</Link>
          <Link className="text-cyan hover:underline" href={`/quotes/new?open=${encodeURIComponent(x.no)}&c=${encodeURIComponent(x.customer)}`}>✏️ Sửa</Link>
        </td>
      </tr>)}</tbody>
    </table></div>
    {allowDelete && chosen.length > 0 && <div className="space-y-2 rounded-xl border border-rose-400/30 p-3">
      <div className="font-semibold text-rose-300">🗑 Xóa mềm {chosen.length} báo giá</div>
      <p className="text-xs text-sub">Cần mật khẩu và lý do. Server chặn báo giá có kết quả hoặc đã liên kết PO. Thao tác không xóa dữ liệu gốc.</p>
      <div className="flex flex-wrap gap-2">
        <input className="rounded border border-white/20 bg-navy p-2" placeholder="Lý do xóa (bắt buộc)" value={reason}
          onChange={(e) => { setReason(e.target.value); setConfirm(false); }} />
        <input type="password" autoComplete="current-password" className="rounded border border-white/20 bg-navy p-2"
          placeholder="Mật khẩu tài khoản" value={password} onChange={(e) => { setPassword(e.target.value); setConfirm(false); }} />
        <button type="button" disabled={pending || !password || !reason.trim()} onClick={submit}
          className="rounded bg-rose-700 px-3 py-2 disabled:opacity-40">{confirm ? "Xác nhận đưa vào Thùng rác" : "🗑 Xóa đã chọn"}</button>
        <button type="button" className="rounded border border-white/20 px-3 py-2" onClick={clear}>Hủy / Esc</button>
      </div>
      {confirm && <p className="text-xs text-amber-200">Xác nhận lại: {chosen.length} báo giá sẽ bị ẩn khỏi lịch sử. Nhấn lần nữa để thực hiện.</p>}
    </div>}
    {msg && <p role="alert" className="text-sm text-amber-200">{msg}</p>}
  </div>;
}
