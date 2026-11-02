import { getUser } from "@/lib/auth";
import { can, canPage } from "@/lib/roles";
import { khoTable, KHO_COLS, KHO_FIT, KHO_PRICE, KHO_COST } from "@/lib/lists";
import { fmtDate } from "@/lib/today";
import NoAccess from "@/components/NoAccess";
import { FilterBar, inputCls } from "@/components/Filter";
import { khoAction } from "./actions";
const EF: [string, string][] = [["item_code", "Mã"], ["item_name", "Tên"], ["specs", "Specs"], ["supplier_name", "NCC"], ["customer", "Khách"], ["po_no", "PO"], ["qty", "SL"], ["buying_price_rmb", "Mua RMB"], ["buying_price_vnd", "Mua VND"], ["po_unit_price_vnd", "Bán VND"]];
const btn = "rounded-lg bg-cyan/20 px-3 py-1.5 text-sm text-cyan";

export const dynamic = "force-dynamic";

const NUM = new Set(["qty", "po_unit_price_vnd", "po_total_price_vnd", "buying_price_rmb", "exchange_rate", "total_buying_price_rmb", "buying_price_vnd", "total_buying_price_vnd"]);
const n2 = (v: any) => { const x = Number(v) || 0; return x ? x.toLocaleString("vi-VN", { maximumFractionDigits: 2 }) : ""; };
type SP = { q?: string; ok?: string; err?: string; edit?: string; cols?: string; all?: string };

export default async function Kho({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng")) return <NoAccess page="Kho hàng" />;
  const { rows, hit, total, pairs, cost, price } = await khoTable(f, u.role), danger = can("danger", u.role);
  const edit = f.edit ? rows.find((r) => Number(r.id) === Number(f.edit)) : undefined;
  const qs = (o: Partial<SP>) => { const p = new URLSearchParams(); const m = { q: f.q, cols: f.cols, all: f.all, ...o }; for (const [k, v] of Object.entries(m)) if (v) p.set(k, v); return `/kho?${p}`; };
  const back = new URLSearchParams(Object.entries({ q: f.q, cols: f.cols, all: f.all }).filter(([, v]) => v) as [string, string][]).toString();
  const cols = KHO_COLS.filter(([k]) => (f.cols === "full" || KHO_FIT.includes(k)) && (price || !KHO_PRICE.includes(k)) && (cost || !KHO_COST.includes(k)));
  const tg = (on: boolean) => `rounded-lg px-3 py-1.5 text-sm ${on ? "bg-cyan/25 text-cyan" : "bg-white/5 text-sub"}`;
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · giá mua <span className="text-base font-normal text-sub">{total.toLocaleString("vi-VN")} mặt hàng</span></h1>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cost && <div className="flex flex-wrap items-start gap-2">
        <details className="glass p-3"><summary className="cursor-pointer text-sm">✏️ Đổi số PO kho chưa liên kết</summary>
          {pairs.length ? <form action={khoAction} className="mt-2 flex flex-wrap items-center gap-2"><input type="hidden" name="op" value="rename" /><input type="hidden" name="back" value={back} />
            <select name="pair" className={inputCls} title="PO trong kho">{pairs.map((p) => <option key={p} value={p}>{p.replace("\t", " · ")}</option>)}</select>
            <input name="new" required placeholder="Số PO mới" className={`${inputCls} w-36`} /><input name="pw" type="password" required placeholder="Mật khẩu xác nhận" className={`${inputCls} w-40`} />
            <label className="text-sm"><input type="checkbox" name="confirm" value="1" /> Xác nhận chỉ đổi PO chưa liên kết</label><button className={btn}>Đổi PO kho an toàn</button>
            <p className="w-full text-xs text-sub">Đổi toàn bộ item có cùng PO trong kho khi chưa có liên kết chi phí, PO NCC, giao hàng hoặc chứng từ. Hệ thống sẽ khóa nếu đã liên kết.</p></form>
          : <p className="mt-2 text-xs text-sub">Chưa có PO khách liên kết với kho.</p>}</details>
        <details className="glass p-3"><summary className="cursor-pointer text-sm">⋯ Công cụ</summary>
          <div className="mt-2 grid gap-3 md:grid-cols-2">
            <form action={khoAction} className="flex flex-wrap items-center gap-2"><input type="hidden" name="op" value="import" />
              <b className="w-full text-sm">📥 Import kho từ Excel</b><input type="file" name="file" accept=".xlsx,.xls" required className="text-sm" />
              <input name="rate" placeholder="Tỷ giá RMB" className={`${inputCls} w-28`} />
              <select name="mode" className={inputCls}><option value="new">Chỉ import dòng mới</option><option value="overwrite">Ghi đè dòng trùng</option></select><button className={btn}>Import</button></form>
            <div className="flex flex-col gap-2"><a href="/api/kho-xlsx" className={btn}>⬇️ Xuất kho ra Excel</a>
              <a href="/master?k=sku&sugg=1" className={btn} title="Gợi ý / gắn mã MISA cho bảng giá mua (Master data › Mã hàng)">🔗 Gắn SKU (MISA)</a>
              <a href="/kho/images" className={btn}>🖼 Tự tìm ảnh hàng tiêu chuẩn</a>
              {danger && <a href="/kho/tools" className="rounded-lg bg-rose-500/15 px-3 py-1.5 text-sm text-rose-300">Quản trị: mã nội bộ · dọn trùng · xoá ảnh…</a>}</div>
          </div></details>
        <details className="glass p-3" open={!!edit}><summary className="cursor-pointer text-sm">{edit ? `✏️ Sửa dòng #${edit.id}` : "➕ Thêm dòng"}</summary>
          <form action={khoAction} className="mt-2 flex flex-wrap gap-2"><input type="hidden" name="op" value="save" /><input type="hidden" name="id" value={edit?.id ?? 0} /><input type="hidden" name="back" value={back} />
            {EF.map(([k, l]) => <input key={`${edit?.id}${k}`} name={k} placeholder={l} defaultValue={edit ? String(edit[k] ?? "") : ""} className={`${inputCls} w-32`} />)}<label className="text-xs text-sub">🖼 Ảnh <input type="file" name="img" accept="image/*" className="text-xs" /></label><button className={btn}>Lưu</button>{edit && <a href={qs({})} className="self-center text-sm text-sub">huỷ</a>}</form></details>
      </div>}
      <FilterBar>{f.cols && <input type="hidden" name="cols" value={f.cols} />}{f.all && <input type="hidden" name="all" value={f.all} />}
        <input name="q" defaultValue={f.q} autoFocus placeholder="Tìm theo tên, mã, quy cách… (nhiều từ = phải có đủ, không cần dấu)" className={`${inputCls} min-w-[260px] flex-1`} /></FilterBar>
      <div className="glass overflow-x-auto p-4">
        <div className="mb-2 flex flex-wrap items-center gap-2 text-sm text-sub">
          <a href={qs({ cols: undefined })} className={tg(f.cols !== "full")}>🖥 Vừa màn hình</a><a href={qs({ cols: "full" })} className={tg(f.cols === "full")}>Đủ cột</a>
          <a href={qs({ all: f.all ? undefined : "1" })} className={tg(!!f.all)}>📚 Xem toàn bộ lịch sử ({hit.toLocaleString("vi-VN")} dòng)</a>
          <span className="ml-auto">{f.all ? `${rows.length.toLocaleString("vi-VN")} dòng` : `Xem gọn: ${rows.length.toLocaleString("vi-VN")} dòng · gộp/ẩn ${(hit - rows.length).toLocaleString("vi-VN")}`}{rows.length > 500 ? " · hiện 500 dòng đầu" : ""}</span></div>
        <table className="w-full text-sm">
          <thead className="text-left text-sub"><tr>{cols.map(([k, l]) => <th key={k} className={`whitespace-nowrap py-1.5 pr-3 ${NUM.has(k) ? "text-right" : ""}`}>{l}</th>)}{cost && <th></th>}</tr></thead>
          <tbody>{rows.slice(0, 500).map((r, i) => (
            <tr key={i} className="border-t border-white/5 align-top">
              {cols.map(([k]) => <td key={k} className={`py-1.5 pr-3 ${NUM.has(k) ? "text-right" : ""} ${k === "specs" ? "min-w-[24ch] max-w-[36ch] text-sub" : k === "item_name" ? "min-w-[14ch]" : "whitespace-nowrap"}`}>
                {k === "image_path" ? (/^https?:/i.test(String(r[k] ?? "")) ? <a href={r[k]} target="_blank" rel="noreferrer" className="text-cyan">🖼</a> : null)
                  : NUM.has(k) ? n2(r[k]) : k === "po_date" ? fmtDate(r[k]) : k === "po_no" && r.customer && r.po_no ?
                   <a href={`/po?q=${encodeURIComponent(String(r.po_no))}&c=${encodeURIComponent(String(r.customer))}`} className="text-cyan hover:underline">🔗 {String(r.po_no)}</a>
                   : String(r[k] ?? "")}
                {k === "qty" && r._n > 1 && <div className="text-xs text-sub">×{r._n} lần</div>}
                {k === "item_name" && r._hidden > 0 && <div className="text-xs text-sub">· ẩn {r._hidden} giá</div>}</td>)}
              {cost && <td className="whitespace-nowrap pl-2">{r.customer && r.po_no && <a className="mr-2 text-cyan" title="Tạo báo giá từ tất cả item của PO kho" href={`/quotes/new?stockpo=${encodeURIComponent(String(r.po_no))}&c=${encodeURIComponent(String(r.customer))}`}>📄 BG</a>}{(!r._n || r._n === 1) && <><a href={qs({ edit: String(r.id) })} title="Sửa">✏️</a><form action={khoAction} className="inline"><input type="hidden" name="op" value="del" /><input type="hidden" name="id" value={r.id} /><input type="hidden" name="back" value={back} /><button title="Xoá" className="ml-2">🗑</button></form></>}</td>}
            </tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
