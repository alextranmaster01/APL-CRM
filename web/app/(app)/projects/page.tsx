import Link from "next/link";
import { getUser } from "@/lib/auth";
import { canPage, normRole } from "@/lib/roles";
import { projects, projectDetail, PRJ_STAGES, PRJ_TYPES, TASK_STATUS, ITEM_COLS, TASK_COLS, COST_COLS } from "@/lib/projects";
import NoAccess from "@/components/NoAccess";
import { inputCls } from "@/components/Filter";
import { projectAction } from "./actions";

export const dynamic = "force-dynamic";
const today = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
const sm = "rounded-lg border border-white/10 bg-midnight/60 px-2 py-1 text-sm w-full", btn = "rounded-lg bg-electric/70 px-3 py-1.5 text-sm text-ink";
const UNITS = ["EA", "PCS", "SET", "PACK", "BOX", "ROLL", "PAIR", "LOT", "M", "KG", "L", "SHEET", "CARTON", "UNIT"];
const LBL: Record<string, string> = { item_code: "Mã / P/N", description: "Mô tả hạng mục", specs: "Specs", qty: "SL ước tính", unit: "ĐVT", supplier_asked: "NCC đã hỏi", est_price: "Giá vốn ước tính (VND)", note: "Ghi chú",
  task_name: "Công việc", assignee: "Người làm", start_date: "Bắt đầu", end_date: "Hạn", progress_pct: "Tiến độ %", status: "Trạng thái", cost_type: "Loại chi phí", amount_vnd: "Số tiền (VND)", ref_po: "PO / chứng từ" };
const m = (v: number) => Math.round(v).toLocaleString("vi-VN"), d10 = (v: any) => String(v ?? "").slice(0, 10);

function Grid({ op, code, cols, rows, people, extra, ro = [] }: { op: string; code: string; cols: string[]; rows: any[]; people: string[]; extra?: React.ReactNode; ro?: string[] }) {
  const all = [...rows, ...Array.from({ length: 3 }, () => ({}))];
  const cell = (c: string, r: any, i: number) => {
    const v = c === "progress_pct" ? String(r[c] ?? "").replace("%", "") : ["start_date", "end_date"].includes(c) ? d10(r[c]) : r[c] ?? "";
    if (c === "unit") return <select name={`${c}_${i}`} defaultValue={v} className={sm}><option value=""></option>{UNITS.map((x) => <option key={x}>{x}</option>)}</select>;
    if (c === "status" && op === "tasks") return <select name={`${c}_${i}`} defaultValue={v || "To-do"} className={sm}>{TASK_STATUS.map((x) => <option key={x}>{x}</option>)}</select>;
    if (c === "assignee") return <select name={`${c}_${i}`} defaultValue={v} className={sm}><option value=""></option>{[...new Set([...people, v].filter(Boolean))].map((x) => <option key={x}>{x}</option>)}</select>;
    const type = ["qty", "est_price", "amount_vnd", "progress_pct"].includes(c) ? "number" : ["start_date", "end_date"].includes(c) ? "date" : "text";
    return <input name={`${c}_${i}`} type={type} step="any" defaultValue={v} className={sm} />;
  };
  return <form action={projectAction} className="space-y-2"><input type="hidden" name="code" value={code} /><input type="hidden" name="op" value={op} /><input type="hidden" name="tab" value={op} /><input type="hidden" name="n" value={all.length} />
    {extra}<div className="overflow-x-auto"><table className="w-full text-sm"><thead className="text-left text-sub"><tr>{cols.map((c) => <th key={c} className="pr-2">{LBL[c] ?? c}</th>)}{ro.map((c) => <th key={c} className="pr-2">{c === "status" ? "Trạng thái" : c === "quote_no" ? "Số BG" : "Ảnh"}</th>)}<th>Xoá</th></tr></thead>
      <tbody>{all.map((r, i) => <tr key={i}><td className="hidden"><input type="hidden" name={`id_${i}`} value={r.id ?? ""} /></td>{cols.map((c) => <td key={c} className="py-0.5 pr-2">{cell(c, r, i)}</td>)}
        {ro.map((c) => <td key={c} className="pr-2 text-sub">{c === "status" ? (r.id ? (r.status === "quoted" ? "Đã báo giá" : "Nháp") : "") : c === "image_link" ? (String(r[c] ?? "").startsWith("http") ? <a href={r[c]} target="_blank" rel="noreferrer">🖼</a> : "") : r[c]}</td>)}
        <td>{r.id && <input type="checkbox" name={`del_${i}`} value="1" />}</td></tr>)}</tbody></table></div>
    <button className={btn}>💾 Lưu {op === "items" ? "hạng mục" : op === "tasks" ? "công việc" : "chi phí"}</button></form>;
}

export default async function Projects({ searchParams: f }: { searchParams: { all?: string; p?: string; q?: string; tab?: string; ok?: string; err?: string } }) {
  const u = getUser()!;
  if (!canPage(u.role, "Dự án")) return <NoAccess page="Dự án" />;
  const { view: v0, P, logs } = await projects(!!f.all, f.p), t = today(), gd = normRole(u.role) === "Giám đốc", danger = gd || normRole(u.role) === "Admin";
  const q = (f.q ?? "").toLowerCase(), view = v0.filter((p) => !q || ["project_code", "project_name", "customer_name", "next_action", "owner", "ptype"].map((c) => p[c] ?? "").join(" ").toLowerCase().includes(q));
  const D = await projectDetail(P?.project_code ?? "__"), tab = f.tab || "info";
  const late = v0.filter((p) => p.next_due && String(p.next_due) < t && !String(p.stage).startsWith("Đóng")).length;
  const tabs: [string, string][] = [["info", "📋 Tổng quan"], ["log", "📝 Nhật ký"], ["items", "🧩 Hạng mục nháp"], ["tasks", "⏳ Thực hiện"], ...(gd ? [["costs", "💸 Chi phí"] as [string, string]] : [])];
  const bud = Number(P?.budget_vnd) || 0, tot = D.costs.reduce((a, x) => a + (Number(x.amount_vnd) || 0), 0), toQ = D.items.filter((x) => x.status !== "quoted").length;
  return (
    <div className="space-y-[1vw]">
      {f.ok && <p className="text-sm text-emerald-400">✅ Đã lưu.</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      <div className="flex flex-wrap items-center gap-2 text-sm"><span className="pill border border-amber-300/50 text-amber-300">Đang mở: {v0.filter((p) => !String(p.stage).startsWith("Đóng")).length}</span>
        <span className={`pill border ${late ? "border-rose-400/60 text-rose-400" : "border-emerald-400/50 text-emerald-400"}`}>Bước tiếp theo QUÁ HẠN: {late}</span>
        <form className="ml-auto flex gap-2">{f.all && <input type="hidden" name="all" value="1" />}<input name="q" defaultValue={f.q} placeholder="Tìm mã, tên, khách, bước tiếp theo…" className={inputCls} /></form>
        <Link href={f.all ? "/projects" : "/projects?all=1"} className="text-electric">{f.all ? "Chỉ dự án đang chạy" : "Hiện dự án đã đóng"}</Link></div>
      <details className="glass p-4"><summary className="cursor-pointer font-semibold">➕ Dự án mới</summary>
        <form action={projectAction} className="mt-3 grid gap-2 md:grid-cols-4">
          <input name="project_name" required placeholder="Tên dự án *" className={sm} /><input name="project_code" placeholder="Mã dự án (trống = tự sinh)" className={sm} />
          <input name="customer_name" list="prj_cus" placeholder="Khách hàng" className={sm} /><datalist id="prj_cus">{D.custs.map((c) => <option key={c} value={c} />)}</datalist>
          <select name="ptype" defaultValue="Hàng mới" className={sm}>{PRJ_TYPES.map((x) => <option key={x}>{x}</option>)}</select>
          <select name="stage" className={sm}>{PRJ_STAGES.slice(0, 7).map((x) => <option key={x}>{x}</option>)}</select>
          <select name="owner" defaultValue={u.full_name} className={sm}><option value=""></option>{D.people.map((x) => <option key={x}>{x}</option>)}</select>
          <input name="next_action" placeholder="Bước tiếp theo" className={sm} /><input name="next_due" type="date" className={sm} />
          <label className="flex items-center gap-1 text-sm"><input type="checkbox" name="watch" value="1" />📌 Cả team theo dõi</label>
          <button className={btn}>💾 Tạo dự án</button></form></details>
      <div className="glass overflow-x-auto p-4"><table className="w-full text-sm"><thead className="text-left text-sub"><tr><th className="py-1.5 pr-3">Mã</th><th>Dự án</th><th>Khách</th><th>Loại</th><th>Giai đoạn</th><th>Bước tiếp theo</th><th>Hạn</th><th>PIC</th><th>📌</th></tr></thead>
        <tbody>{view.map((p) => <tr key={p.project_code} className={`border-t border-white/5 ${P?.project_code === p.project_code ? "bg-electric/10" : ""}`}>
          <td className="py-1.5 pr-3 font-mono text-xs">{p.project_code}</td><td><Link href={`/projects?p=${encodeURIComponent(p.project_code)}${f.all ? "&all=1" : ""}`} className="text-electric">{p.project_name}</Link></td>
          <td>{p.customer_name}</td><td>{p.ptype}</td><td>{p.stage}</td><td>{p.next_action}</td>
          <td className={p.next_due && p.next_due < t && !p.stage.startsWith("Đóng") ? "text-rose-400" : ""}>{d10(p.next_due)}</td><td>{p.owner}</td><td>{[true, "true", 1].includes(p.watch) ? "📌" : ""}</td></tr>)}</tbody></table>
        {!view.length && <p className="text-sm text-sub">Chưa có dự án nào.</p>}</div>
      {P && <div className="glass space-y-3 p-4">
        <div className="flex flex-wrap items-baseline gap-2"><b className="text-lg">{P.project_name}</b><span className="text-sm text-sub">({P.project_code} · {P.stage})</span>
          {String(P.project_docs ?? "").startsWith("http") && <a href={P.project_docs} target="_blank" rel="noreferrer" className="text-sm text-electric">📂 Thư mục tài liệu (Drive)</a>}
          {P.quote_refs && <span className="text-xs text-sub">🧾 Báo giá: {P.quote_refs}</span>}{P.po_refs && <span className="text-xs text-sub">📦 PO: {P.po_refs}</span>}<Link href="/projects" className="ml-auto text-sm text-sub">Đóng ✕</Link></div>
        <div className="flex flex-wrap gap-2">{tabs.map(([k, l]) => <Link key={k} href={`/projects?p=${encodeURIComponent(P.project_code)}&tab=${k}${f.all ? "&all=1" : ""}`} className={`rounded-full border px-3 py-1 text-sm ${tab === k ? "border-cyan/60 bg-electric/30" : "border-white/10 text-sub"}`}>{l}</Link>)}</div>
        {tab === "info" && <><form action={projectAction} className="grid gap-2 md:grid-cols-3"><input type="hidden" name="code" value={P.project_code} /><input type="hidden" name="op" value="edit" />
          <label className="text-xs text-sub md:col-span-2">Tên dự án<input name="project_name" defaultValue={P.project_name} className={sm} /></label>
          <label className="text-xs text-sub">Khách hàng<input name="customer_name" list="prj_cus" defaultValue={P.customer_name ?? ""} className={sm} /></label>
          <label className="text-xs text-sub">Loại<select name="ptype" defaultValue={P.ptype} className={sm}>{PRJ_TYPES.map((x) => <option key={x}>{x}</option>)}</select></label>
          <label className="text-xs text-sub">Giai đoạn<select name="stage" defaultValue={P.stage} className={sm}>{PRJ_STAGES.map((x) => <option key={x}>{x}</option>)}</select></label>
          <label className="text-xs text-sub">Phụ trách<select name="owner" defaultValue={P.owner ?? ""} className={sm}><option value=""></option>{[...new Set([...D.people, P.owner].filter(Boolean))].map((x) => <option key={x}>{x}</option>)}</select></label>
          <label className="text-xs text-sub md:col-span-2">Bước tiếp theo<input name="next_action" defaultValue={P.next_action ?? ""} className={sm} /></label>
          <label className="text-xs text-sub">Hạn<input name="next_due" type="date" defaultValue={d10(P.next_due)} className={sm} /></label>
          <label className="text-xs text-sub md:col-span-3">Kết quả / lý do đóng (khi Thắng / Thua / Hoãn)<input name="close_note" defaultValue={P.close_note ?? ""} className={sm} /></label>
          <label className="flex items-center gap-1 text-sm"><input type="checkbox" name="watch" value="1" defaultChecked={[true, "true", 1].includes(P.watch)} />📌 Cả team theo dõi</label>
          <button className={btn}>💾 Lưu</button></form>
          <p className="text-xs text-sub">Đổi ảnh dự án / thêm tài liệu lên Drive vẫn làm ở app cũ.</p>
          {danger && <details><summary className="cursor-pointer text-sm text-rose-300">🗑 Xoá dự án</summary><form action={projectAction} className="mt-2 flex flex-wrap items-center gap-2"><input type="hidden" name="code" value={P.project_code} /><input type="hidden" name="op" value="del" />
            <span className="text-xs text-amber-300">Xoá VĨNH VIỄN dự án + nhật ký + hạng mục + task + chi phí. Thường chỉ cần chuyển giai đoạn sang Đóng.</span>
            <input type="password" name="pw" required placeholder="Mật khẩu của bạn" className={`${sm} w-48`} /><button className="rounded-lg bg-rose-500/70 px-3 py-1.5 text-sm">Xoá vĩnh viễn</button></form></details>}</>}
        {tab === "log" && <><form action={projectAction} className="flex flex-wrap gap-2"><input type="hidden" name="code" value={P.project_code} /><input type="hidden" name="old_stage" value={P.stage} /><input type="hidden" name="stage" value={P.stage} /><input type="hidden" name="tab" value="log" />
          <input name="note" placeholder="Hôm nay làm gì / khách phản hồi gì?" className={`${inputCls} min-w-[260px] flex-1`} />
          <input name="next_action" placeholder="Bước tiếp theo (để trống = giữ nguyên)" className={inputCls} /><input name="next_due" type="date" className={inputCls} />
          <button className={btn}>➕ Ghi nhật ký</button></form>
          <ul className="space-y-1 text-sm">{logs.map((l, i) => <li key={i} className={l.kind === "system" ? "italic text-sub" : ""}><b className="not-italic text-sub">{String(l.ts).slice(8, 10)}/{String(l.ts).slice(5, 7)} {String(l.ts).slice(11, 16)} · {l.username}</b> — {l.note}
            {String(l.files ?? "").startsWith("http") && <a href={l.files} target="_blank" rel="noreferrer" className="ml-1 text-electric">📎 file</a>}</li>)}{!logs.length && <li className="text-sub">Chưa có nhật ký.</li>}</ul></>}
        {tab === "items" && <><p className="text-xs text-sub">Hạng mục chưa đủ data để báo giá: ghi dần mô tả, SL ước tính, NCC đã hỏi, giá ước tính. Đủ data → 📤 Tạo báo giá.</p>
          <Grid op="items" code={P.project_code} cols={ITEM_COLS} rows={D.items} people={D.people} ro={["status", "quote_no", "image_link"]} />
          {toQ > 0 && <Link href={`/quotes/new?prj=${encodeURIComponent(P.project_code)}`} className="inline-block rounded-lg border border-white/15 px-3 py-1.5 text-sm">📤 Tạo báo giá ({toQ} dòng)</Link>}</>}
        {tab === "tasks" && <Grid op="tasks" code={P.project_code} cols={TASK_COLS} rows={D.tasks} people={D.people} />}
        {tab === "costs" && gd && <><div className="flex flex-wrap gap-6 text-sm"><span>Giá trị / ngân sách: <b>{m(bud)}</b></span><span>Chi phí thực tế: <b>{m(tot)}</b></span><span>Lãi dự kiến: <b className={bud - tot < 0 ? "text-rose-400" : "text-emerald-400"}>{m(bud - tot)}</b>{bud ? ` (${((bud - tot) / bud * 100).toFixed(1)}%)` : ""}</span></div>
          <Grid op="costs" code={P.project_code} cols={COST_COLS} rows={D.costs} people={D.people} extra={<label className="text-xs text-sub">Giá trị / ngân sách dự án (VND)<input name="budget" type="number" step="1000000" min={0} defaultValue={bud} className={`${sm} w-56`} /></label>} /></>}
      </div>}
    </div>
  );
}
