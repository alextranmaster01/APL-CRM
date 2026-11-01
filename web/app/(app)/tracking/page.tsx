import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, customerMatch, myCustomers, normRole } from "@/lib/roles";
import { trackBoard, receiveLookup, statusOps, CARRIERS } from "@/lib/track";
import { trackVi } from "@/lib/lists";
import { fmtDate, parseDate, ORDER_WAIT } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { trackAction } from "./actions";

export const dynamic = "force-dynamic";
type SP = { q?: string; t?: string; all?: string; h?: string; po?: string; rcv?: string; ok?: string; err?: string };
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm", btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
const iso = (v: any) => { const d = parseDate(v); return d ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` : ""; };
const COLS: [string, string][] = [["due", "HẠN GIAO"], ["po_no", "Số PO"], ["order_type", "Loại"], ["partner", "Đối tác"], ["stVi", "Trạng thái"], ["eta", "ETA"], ["money", "Tiền"], ["awb", "Bill"], ["last_update", "Cập nhật"]];

export default async function Tracking({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Tracking")) return <NoAccess page="Tracking" />;
  const sales = normRole(u.role) === "Sales", mine = sales && !f.all ? await myCustomers(u.username) : [];
  const { active, hist, payHist } = await trackBoard(), today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
  const q = (f.q ?? "").toLowerCase();
  const pick = (rs: any[]) => rs.filter((r) => (!f.t || r.order_type === f.t) && (!mine.length || r.order_type === "NCC" || mine.some((c) => customerMatch(c, r.partner)))
    && (!q || `${r.po_no} ${r.partner} ${r.stVi} ${r.awb ?? ""}`.toLowerCase().includes(q)));
  const msg = <>{f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}</>;
  const filter = (h?: boolean) => <FilterBar>{h && <input type="hidden" name="h" value="1" />}<input name="q" defaultValue={f.q} placeholder="Số PO, đối tác, bill…" className={`${inputCls} min-w-[220px] flex-1`} />
    <select name="t" defaultValue={f.t ?? ""} className={inputCls}><option value="">KH + NCC</option><option>KH</option><option>NCC</option></select>
    {sales && <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="all" value="1" defaultChecked={!!f.all} />Mọi khách</label>}</FilterBar>;
  const table = (rs: any[], open: boolean) => <div className="glass overflow-x-auto p-4"><div className="mb-2 text-sm text-sub">{rs.length} dòng</div>
    <table className="w-full text-sm"><thead className="text-left text-sub"><tr>{COLS.map(([, l]) => <th key={l} className="py-1.5 pr-3">{l}</th>)}<th>Bằng chứng</th></tr></thead>
      <tbody>{rs.map((r, i) => <tr key={i} className={`border-t border-white/5 ${f.po === r.po_no ? "bg-electric/10" : ""}`}>{COLS.map(([k]) => <td key={k} className="py-1.5 pr-3">
        {k === "po_no" ? (open ? <Link href={`/tracking?po=${encodeURIComponent(r.po_no)}`} className="font-mono text-cyan hover:underline">{r.po_no}</Link> : <span className="font-mono">{r.po_no}</span>) : k === "eta" ? fmtDate(r.eta) : String(r[k] ?? "")}</td>)}
        <td>{String(r.proof_folder ?? "").startsWith("http") && <a href={r.proof_folder} target="_blank" rel="noreferrer" className="text-cyan">📂</a>}</td></tr>)}</tbody></table></div>;

  if (f.h) return (
    <div className="space-y-[1vw]">{msg}
      <h2 className="font-semibold text-sub">ĐƠN HÀNG ĐÃ HOÀN TẤT</h2>{filter(true)}{hist.length ? table(pick(hist), false) : <p className="text-sm text-sub">Chưa có đơn hàng tracking trong lịch sử.</p>}
      {hist.length > 0 && <details className="glass p-4"><summary className="cursor-pointer text-sm">🗑 Xóa tracking cũ…</summary>
        <form action={trackAction} className="mt-2 flex flex-wrap gap-2"><input type="hidden" name="op" value="del" /><input type="hidden" name="back" value="/tracking?h=1" />
          <select name="po" className={sm}>{[...new Set(hist.map((r) => r.po_no))].map((p) => <option key={p}>{p}</option>)}</select>
          <input type="password" name="pw" required placeholder="Nhập mật khẩu của bạn để xác nhận" className={sm} /><button className="rounded-lg bg-rose-500/70 px-3 py-1.5 text-sm">Xác nhận xóa Tracking</button></form></details>}
      <h2 className="font-semibold text-sub">THANH TOÁN ĐÃ HOÀN TẤT</h2>
      {payHist.length ? <div className="glass overflow-x-auto p-4"><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Số PO</th><th>Khách</th><th>Số HĐ</th><th>Ngày HĐ</th><th>Hạn TT</th><th>Ngày nhận tiền</th><th>Trạng thái</th></tr></thead>
        <tbody>{payHist.map((p) => <tr key={p.id} className="border-t border-white/5"><td className="py-1.5 pr-3 font-mono">{p.po_no}</td><td>{p.partner}</td><td>{p.invoice_no}</td><td>{p.invoice_date}</td><td>{p.eta_payment}</td><td>{p.payment_date}</td><td>{p.payment_status}</td></tr>)}</tbody></table>
        <details className="mt-3"><summary className="cursor-pointer text-sm">⋯ Sửa / xóa thanh toán…</summary><p className="text-xs text-sub">Chỉ dùng khi cần khôi phục lại trạng thái 'Chưa thanh toán' hoặc xóa vĩnh viễn.</p>
          <form action={trackAction} className="mt-2 flex flex-wrap gap-2"><input type="hidden" name="back" value="/tracking?h=1" />
            <select name="po" className={sm}>{[...new Set(payHist.map((p) => p.po_no))].map((p) => <option key={p}>{p}</option>)}</select>
            <button name="op" value="pay_revert" className={btn}>Quay lại &apos;Đợi thanh toán&apos;</button>
            <input type="password" name="pw" placeholder="Mật khẩu của bạn" className={sm} /><button name="op" value="pay_del" className="rounded-lg bg-rose-500/70 px-3 py-1.5 text-sm">Xóa vĩnh viễn Payment</button></form></details></div>
        : <p className="text-sm text-sub">Chưa có đơn hàng nào đã hoàn tất thanh toán.</p>}
    </div>);

  // Smart Order Control: read-only indicators; no AI, no writes, no new database tables.
  const priority = active.map((r) => {
    const raw = String(r.eta ?? "").trim();
    const deadline = parseDate(raw);
    const dayMs = 86400000;
    const days = deadline ? Math.ceil((deadline.getTime() - Date.now()) / dayMs) : null;
    const type = String(r.order_type ?? "").toUpperCase();
    const st = String(r.status ?? "");
    const noAwb = type === "NCC" && ["Shipping"].includes(st) && !String(r.awb ?? "").trim();
    const needsOrder = type === "NCC" && (!String(r.ordered_at ?? "").trim()) && ["", "Waiting", ORDER_WAIT].includes(st);
    const level = days === null ? "unknown" : days < 0 ? "critical" : days <= 3 ? "warning" : "normal";
    const issue = needsOrder ? "Chưa xác nhận đặt NCC" : noAwb ? "Đang vận chuyển, thiếu AWB" : level === "critical" ? "Quá hạn" : level === "warning" ? "Sắp đến hạn" : level === "unknown" ? "Thiếu/không rõ hạn giao" : "";
    return { r, days, level, issue, type };
  });
  const alerts = priority.filter((x) => x.issue);
  const critical = priority.filter((x) => x.level === "critical").length;
  const warning = priority.filter((x) => x.level === "warning").length;
  const khCount = priority.filter((x) => x.type === "KH").length;
  const nccCount = priority.filter((x) => x.type === "NCC").length;
  const overview = <section className="glass space-y-3 p-4" aria-label="Trung tâm kiểm soát PO">
    <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="font-semibold text-lg">Trung tâm kiểm soát PO</h2><p className="text-xs text-sub">Cảnh báo tự tính từ Tracking, không dùng AI API · Chỉ đọc</p></div><span className="rounded-full border border-cyan/30 px-3 py-1 text-xs text-cyan">KH: {khCount} · NCC: {nccCount}</span></div>
    <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
      {[["Cần xem xét", alerts.length, "text-amber-300"], ["Quá hạn", critical, "text-rose-300"], ["Sắp đến hạn ≤ 3 ngày", warning, "text-amber-300"], ["Đang theo dõi", active.length, "text-cyan"]].map(([label, value, color]) => <div key={String(label)} className="rounded-xl border border-white/10 bg-white/5 p-3"><div className="text-xs text-sub">{label}</div><b className={`text-2xl ${color}`}>{value}</b></div>)}
    </div>
    <details open={alerts.length > 0} className="rounded-xl border border-white/10 p-3"><summary className="cursor-pointer font-medium">Việc cần kiểm tra ({alerts.length})</summary>
      <div className="mt-3 space-y-2">{alerts.length === 0 ? <p className="text-sm text-sub">Chưa tìm thấy cảnh báo theo quy tắc cơ bản. Không thay thế kiểm tra nghiệp vụ.</p> : alerts.sort((a,b)=> (a.days ?? 999999) - (b.days ?? 999999)).slice(0,30).map((x,i)=><div key={String(x.r.po_no)+"-"+i} className="flex flex-wrap justify-between gap-2 border-b border-white/10 py-2 text-sm"><div><span className={`mr-2 rounded px-2 py-0.5 text-xs ${x.type === "KH" ? "bg-cyan/20 text-cyan" : "bg-violet-500/20 text-violet-200"}`}>{x.type}</span><b>{x.r.po_no}</b> · {x.r.partner}<div className="text-amber-300">{x.issue}{x.days !== null ? ` · ${x.days < 0 ? "Trễ" : "Còn"} ${Math.abs(x.days)} ngày` : ""}</div></div><Link className="self-center text-cyan underline" href={`/tracking?po=${encodeURIComponent(String(x.r.po_no))}`}>Xem PO</Link></div>)}</div>
      {alerts.length > 30 && <p className="mt-2 text-xs text-sub">Đang hiển thị 30/{alerts.length} cảnh báo ưu tiên.</p>}
    </details>
    <p className="text-xs text-sub">Lưu ý: Thiếu PO mua, QC, hóa đơn, hàng mượn cần đối chiếu dữ liệu chi tiết trước khi kết luận. Trạng thái thiếu dữ liệu không được xem là hoàn thành.</p>
  </section>;

  const L = f.rcv ? await receiveLookup(f.rcv) : null;
  const cur = f.po ? active.find((r) => r.po_no === f.po) : undefined, ot = cur ? String(cur.order_type ?? "") : "";
  const stNow = cur ? (ot === "NCC" && ["", "Waiting"].includes(String(cur.status ?? "")) ? ORDER_WAIT : ot !== "NCC" ? (cur.status === "Delivered" ? "Delivered" : "Waiting") : String(cur.status || "Ordered")) : "";
  return (
    <div className="space-y-[1vw]">{msg}
      <form className="glass flex flex-wrap items-center gap-2 p-4"><b className="text-sm">📦 Nhận hàng:</b>
        <input name="rcv" defaultValue={f.rcv} placeholder="gõ số PO NCC ghi trên kiện / packing list (VD: SKM482-K7M3X-1-3)" className={`${inputCls} min-w-[320px] flex-1`} /><button className={btn}>Tìm</button></form>
      {L && (L.managed ? <p className="glass p-3 text-sm text-cyan">PO này đã được chia kiện. Cập nhật nhận từng item trong tab 🚛 Kiện hàng để giữ đúng số lượng.</p>
        : !L.items.length && !L.trk ? <p className="glass p-3 text-sm text-rose-400">❌ Không có PO NCC {L.pn} trong hệ thống (kiểm tra lại từng ký tự).</p>
        : <form action={trackAction} className="glass space-y-2 p-4"><input type="hidden" name="pn" value={L.pn} /><input type="hidden" name="back" value={`/tracking?rcv=${encodeURIComponent(L.pn)}`} />
          <p className="text-sm text-emerald-300">PO NCC <b>{L.pn}</b> · NCC <b>{L.items[0]?.supplier || L.trk?.partner}</b> · PO khách <b>{L.items[0]?.customer_po}</b> · Khách <b>{L.items[0]?.customer}</b> · Trạng thái <b>{L.trk ? trackVi(String(L.trk.status ?? ""), "NCC") : ""}</b>{L.trk?.awb ? ` · Bill ${L.trk.awb} (${L.trk.carrier ?? ""})` : ""}</p>
          {L.items.length > 0 && <table className="w-full text-sm"><thead className="text-left text-sub"><tr><th>Mã</th><th>Tên</th><th>Specs</th><th className="text-right">SL đặt</th><th className="text-right">SL đã nhận (tổng)</th></tr></thead>
            <tbody>{L.items.map((r) => <tr key={r.id} className="border-t border-white/5"><td>{r.item_code}</td><td>{r.item_name}</td><td className="max-w-[30ch] text-sub">{r.specs}</td><td className="text-right">{r.qty}</td>
              <td className="text-right"><input name={`q_${r.id}`} type="number" min={0} step="any" defaultValue={r.qty_received ?? ""} className={`${sm} w-24 text-right`} /></td></tr>)}</tbody></table>}
          <div className="flex flex-wrap gap-2">{L.items.length > 0 && <button name="op" value="rcv" className={btn}>💾 Lưu SL nhận (nhận thiếu / nhiều đợt)</button>}
            {L.trk && !["Arrived", "Delivered"].includes(String(L.trk.status ?? "")) && <button name="op" value="rcv_all" className="rounded-lg bg-emerald-600/80 px-3 py-1.5 text-sm">📦 Xác nhận hàng ĐÃ VỀ KHO (đủ hết)</button>}</div></form>)}
      <details className="glass p-4"><summary className="cursor-pointer text-sm font-semibold">🚚 Bill / vận đơn NCC (AWB)</summary>
        <form action={trackAction} className="mt-2 flex flex-wrap gap-2"><input type="hidden" name="op" value="bill" />
          <input name="pn" required list="ncc_open" placeholder="Số PO NCC" className={sm} /><datalist id="ncc_open">{active.filter((r) => r.order_type === "NCC").map((r) => <option key={r.po_no} value={r.po_no} />)}</datalist>
          <input name="awb" required placeholder="Số bill / AWB" className={sm} /><select name="carrier" className={sm}>{CARRIERS.map((c) => <option key={c}>{c}</option>)}</select>
          <button className={btn}>💾 Gán bill vào PO NCC</button></form><p className="mt-1 text-xs text-sub">Đọc bill từ ảnh/PDF và bill tự gán từ email DHL vẫn chạy ở app cũ.</p></details>
      {cur && <form action={trackAction} className="glass space-y-2 p-4"><input type="hidden" name="po" value={cur.po_no} /><input type="hidden" name="back" value={`/tracking?po=${encodeURIComponent(cur.po_no)}`} />
        <div className="flex flex-wrap items-center gap-3"><span className="text-xs uppercase text-sub">Cập nhật đơn hàng</span><b className="font-mono">{cur.po_no}</b>
          <span className="text-sm text-sub">{cur.partner} · Loại <b>{ot}</b> · Hạn giao <b>{cur.due}</b> · Tiền {cur.money}</span><Link href="/tracking" className="ml-auto text-sm text-sub">Đóng ✕</Link></div>
        {ot === "NCC" && stNow === ORDER_WAIT && <div className="flex items-center gap-3 text-sm text-amber-300">⏳ PO này CHƯA xác nhận đã đặt hàng với NCC. Đặt hàng xong bấm nút →
          <button name="op" value="ordered" formNoValidate className="rounded-lg bg-emerald-600/80 px-3 py-1.5 text-ink">✅ Đã đặt hàng với NCC</button></div>}
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-xs text-sub">Trạng thái<select name="st" defaultValue={stNow} className={`${sm} block`}>{statusOps(ot).map((o) => <option key={o} value={o}>{trackVi(o, ot)}</option>)}</select></label>
          <label className="text-xs text-sub">ETA (hạn giao)<input type="date" name="eta" defaultValue={iso(cur.eta) || today} className={`${sm} block`} /></label>
          <label className="text-xs text-sub">Ngày nhận / giao thực tế<input type="date" name="day" defaultValue={iso(ot === "NCC" ? cur.received_on : cur.delivered_on) || today} max={today} className={`${sm} block`} /></label>
          <label className="text-xs text-sub">📎 Bằng chứng giao hàng (ảnh, biên bản PDF / Word, phiếu xuất kho… file bất kỳ)<input type="file" name="files" multiple className="block text-sm" /></label>
          {ot === "KH" && <label className="flex items-center gap-1 text-sm"><input type="checkbox" name="qc" value="1" /> Vẫn giao (đã kiểm QC)</label>}
          {String(cur.proof_folder ?? "").startsWith("http") && <a href={cur.proof_folder} target="_blank" rel="noreferrer" className="text-sm text-cyan">📂 Bằng chứng đã lưu</a>}
          <button name="op" value="status" className={btn}>💾 LƯU TRẠNG THÁI</button></div>
        <details><summary className="cursor-pointer text-sm text-rose-300">🗑 Xóa đơn này</summary><div className="mt-2 flex gap-2"><input type="password" name="pw" placeholder="Nhập mật khẩu của bạn để xác nhận" className={sm} />
          <button name="op" value="del" formNoValidate className="rounded-lg bg-rose-500/70 px-3 py-1.5 text-sm">Xác nhận xóa</button></div></details></form>}
      {overview}
      {filter()}
      {active.length ? table(pick(active), true) : <p className="glass p-4 text-emerald-400">🎉 Tất cả đơn hàng đã hoàn tất (Đã qua Lịch Sử).</p>}
      <p className="text-xs text-sub">Bấm số PO để cập nhật trạng thái / ETA / bằng chứng. Đơn KH đã giao + đã thu tiền, đơn NCC đã về + có ảnh → tự chuyển sang Lịch sử.</p>
    </div>
  );
}
