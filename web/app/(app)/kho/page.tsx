import PoSearchSelect from "@/components/PoSearchSelect";
import CustomerSearchSelect from "@/components/CustomerSearchSelect";
import { getUser } from "@/lib/auth";
import { fetchAll } from "@/lib/db";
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
type SP = { q?: string; ok?: string; err?: string; edit?: string; cols?: string; all?: string; pair?: string };

export default async function Kho({ searchParams: f }: { searchParams: SP }) {
  const u = getUser()!;
  if (!canPage(u.role, "Kho hàng")) return <NoAccess page="Kho hàng" />;
  const { rows, hit, total, pairs, pairSearch, pairSamples, cost, price } = await khoTable(f, u.role), danger = can("danger", u.role);
  const missingPairs = pairs.filter(x => !x.split("\t")[0]);
  const knownCustomers = [...new Set((await fetchAll("crm_customers")).map(r => String(r.short_name ?? "").trim()).filter(Boolean))].sort();
  const edit = f.edit ? rows.find((r) => Number(r.id) === Number(f.edit)) : undefined;
  const qs = (o: Partial<SP>) => { const p = new URLSearchParams(); const m = { q: f.q, cols: f.cols, all: f.all, pair: f.pair, ...o }; for (const [k, v] of Object.entries(m)) if (v) p.set(k, v); return `/kho?${p}`; };
  const back = new URLSearchParams(Object.entries({ q: f.q, cols: f.cols, all: f.all }).filter(([, v]) => v) as [string, string][]).toString();
  const cols = KHO_COLS.filter(([k]) => (f.cols === "full" || KHO_FIT.includes(k)) && (price || !KHO_PRICE.includes(k)) && (cost || !KHO_COST.includes(k)));
  const tg = (on: boolean) => `rounded-lg px-3 py-1.5 text-sm ${on ? "bg-cyan/25 text-cyan" : "bg-white/5 text-sub"}`;
  return (
    <div className="space-y-[1vw]">
      <h1 className="pt-2 font-display text-[clamp(26px,2.2vw,48px)] font-extrabold tracking-tight">Kho hàng · giá mua <span className="text-base font-normal text-sub">{total.toLocaleString("vi-VN")} mặt hàng</span></h1>
      {f.ok && <p className="text-sm text-emerald-400">✅ {f.ok}</p>}{f.err && <p className="text-sm text-rose-400">{f.err}</p>}
      {cost && <div className="flex flex-wrap items-start gap-2">
        <details className="glass p-3" open={!!(f.pair && !f.pair.split("\t")[0])}>
          <summary className="cursor-pointer text-sm">👤 Bổ sung Customer cho PO đang trống ({missingPairs.length} PO)</summary>
          <p className="mt-2 text-xs text-amber-300">Chỉ bổ sung Customer cho item cùng PO chưa có khách. Không gán theo Supplier và không sửa Customer đã có; nếu có xung đột PO/Tracking/Hóa đơn, hệ thống dừng.</p>
          {missingPairs.length && knownCustomers.length ? <form action={khoAction} className="mt-2 flex flex-wrap items-center gap-2">
            <input type="hidden" name="op" value="assign_customer" /><input type="hidden" name="back" value={back} />
            <PoSearchSelect name="missing_pair" pairs={missingPairs} searchIndex={pairSearch} samples={pairSamples} initial={f.pair} className={inputCls} />
            <CustomerSearchSelect name="customer" customers={knownCustomers} className={inputCls} />
            <input name="pw" type="password" required placeholder="Mật khẩu xác nhận" className={`${inputCls} w-40`} />
            <label className="text-sm"><input type="checkbox" name="confirm" value="1" required /> Xác nhận gán cả PO</label>
            <button className={btn}>Gán khách hàng cho PO</button>
          </form> : <p className="mt-2 text-xs text-sub">Không có PO thiếu Customer hoặc chưa có danh mục khách hàng.</p>}
        </details>
        <details className="glass p-3" open={!!edit || !!f.pair}><summary className="cursor-pointer text-sm">✏️ Đổi số PO đồng bộ · áp dụng tất cả item</summary>
          {pairs.some(x => !!x.split("\t")[0]) ? <form action={khoAction} className="mt-2 flex flex-wrap items-center gap-2"><input type="hidden" name="op" value="rename" /><input type="hidden" name="back" value={back} />
            <PoSearchSelect name="pair" pairs={pairs.filter(x => !!x.split("\t")[0])} searchIndex={pairSearch} samples={pairSamples} initial={f.pair || (edit ? `${String(edit.customer ?? "").trim()}\t${String(edit.po_no ?? "").trim()}` : undefined)} className={inputCls} />
            <input name="new" required placeholder="Số PO mới" className={`${inputCls} w-36`} /><input name="pw" type="password" required placeholder="Mật khẩu xác nhận" className={`${inputCls} w-40`} />
            <label className="text-sm"><input type="checkbox" name="confirm" value="1" /> Xác nhận đồng bộ số PO</label><button className={btn}>Lưu số PO đồng bộ</button>
            <p className="w-full text-xs text-sub">Chỉ đổi đồng bộ các item Kho thuộc PO chưa có liên kết. Nếu đã phát sinh PO khách, NCC, Tracking, thanh toán hoặc chứng từ, hệ thống khóa để tránh sửa lệch; phải điều chỉnh ở nghiệp vụ gốc.</p></form>
          : <p className="mt-2 text-xs text-sub">Chưa có PO khách liên kết với kho.</p>}</details>
        <details className="glass p-3" open={!!f.pair}><summary className="cursor-pointer text-sm">📤 Tạo báo giá từ PO trong Kho</summary>
          {pairs.some(x => !!x.split("\t")[0]) ? <form action="/quotes/new" method="get" className="mt-2 flex flex-wrap items-center gap-2">
            <PoSearchSelect name="kpo" pairs={pairs.filter(x => !!x.split("\t")[0])} searchIndex={pairSearch} samples={pairSamples} initial={f.pair || (edit ? `${String(edit.customer ?? "").trim()}\t${String(edit.po_no ?? "").trim()}` : undefined)} className={inputCls} />
            <select name="kmode" className={inputCls}><option value="po">Lấy giá bán đang có trong PO</option><option value="history">Ưu tiên giá báo gần nhất khớp item, nếu thiếu lấy giá PO</option></select>
            <button className={btn}>Tạo bản nháp báo giá →</button>
            <p className="w-full text-xs text-sub">Không sửa dữ liệu Kho, không tự ghi lịch sử. Kiểm tra giá, số lượng và thông số trên form Báo giá trước khi lưu.</p>
          </form> : <p className="mt-2 text-xs text-sub">Chưa có PO trong Kho.</p>}
        </details>
        <details className="glass p-3"><summary className="cursor-pointer text-sm">⋯ Công cụ</summary>
          <div className="mt-2 grid gap-3 md:grid-cols-2">
            <form action={khoAction} className="flex flex-wrap items-center gap-2"><input type="hidden" name="op" value="import" />
              <b className="w-full text-sm">📥 Import kho từ Excel</b><input type="file" name="file" accept=".xlsx,.xls" required className="text-sm" />
              <input name="rate" placeholder="Tỷ giá RMB" className={`${inputCls} w-28`} />
              <select name="mode" className={inputCls}><option value="new">Chỉ import dòng mới</option><option value="overwrite">Bổ sung thông tin trống (giữ giá/ghi chú đã nhập)</option></select><button className={btn}>Import</button></form>
            <div className="flex flex-col gap-2"><a href="/api/kho-xlsx" className={btn}>⬇️ Xuất kho ra Excel</a>
              <a href="/master?k=sku&sugg=1" className={btn} title="Gợi ý / gắn mã MISA cho bảng giá mua (Master data › Mã hàng)">🔗 Gắn SKU (MISA)</a>
              <a href="/kho/images" className={btn}>🖼 Tự tìm ảnh hàng tiêu chuẩn</a>
              {danger && <a href="/kho/tools" className="rounded-lg bg-rose-500/15 px-3 py-1.5 text-sm text-rose-300">Quản trị: mã nội bộ · dọn trùng · xoá ảnh…</a>}</div>
          </div></details>
        <details className="glass p-3" open={!!edit}><summary className="cursor-pointer text-sm">{edit ? `✏️ Sửa dòng #${edit.id}` : "➕ Thêm dòng"}</summary>
          <form action={khoAction} className="mt-2 flex flex-wrap gap-2"><input type="hidden" name="op" value="save" /><input type="hidden" name="id" value={edit?.id ?? 0} /><input type="hidden" name="back" value={back} />
            {EF.map(([k, l]) => edit && (k === "customer" || k === "po_no") ? <div key={`${edit.id}${k}`} className="flex flex-col text-xs text-sub"><span>{l} (chỉ xem)</span><span className="rounded border border-white/10 px-2 py-2 text-white/80">{String(edit[k] ?? "—")}</span></div> : <input key={`${edit?.id}${k}`} name={k} placeholder={l} defaultValue={edit ? String(edit[k] ?? "") : ""} className={`${inputCls} w-32`} />)}<label className="text-xs text-sub">🖼 Ảnh <input type="file" name="img" accept="image/*" className="text-xs" /></label>{edit && <p className="w-full text-xs text-amber-300">Số PO bị khóa ở form item để tránh lệch dữ liệu. Muốn đổi toàn bộ PO: mở “Đổi số PO đồng bộ” phía trên; muốn tái dùng mọi item: mở “Tạo báo giá từ PO”.</p>}<button className={btn}>Lưu</button>{edit && <a href={qs({})} className="self-center text-sm text-sub">huỷ</a>}</form></details>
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
                  : NUM.has(k) ? n2(r[k]) : k === "po_date" ? fmtDate(r[k]) : String(r[k] ?? "")}
                {k === "qty" && r._n > 1 && <div className="text-xs text-sub">×{r._n} lần</div>}
                {k === "item_name" && r._hidden > 0 && <div className="text-xs text-sub">· ẩn {r._hidden} giá</div>}</td>)}
              {cost && <td className="whitespace-nowrap pl-2">{(!r._n || r._n === 1) && <><a href={qs({ edit: String(r.id) })} title="Sửa tên, specs, giá của item">✏️</a>{String(r.po_no ?? "").trim() && !String(r.customer ?? "").trim() && <a className="ml-2 text-amber-300" href={qs({ edit: undefined, pair: `\t${String(r.po_no).trim()}` })} title="Bổ sung Customer cho toàn bộ PO">👤 Khách</a>}{String(r.customer ?? "").trim() && String(r.po_no ?? "").trim() && <><a className="ml-2 text-cyan" href={qs({ edit: undefined, pair: `${String(r.customer).trim()}\t${String(r.po_no).trim()}` })} title="Đổi số PO của toàn bộ item cùng PO">🔁 PO</a><a className="ml-2 text-emerald-300" href={`/quotes/new?kpo=${encodeURIComponent(`${String(r.customer).trim()}\t${String(r.po_no).trim()}`)}&kmode=history`} title="Tạo báo giá từ toàn bộ item của PO này">📄 BG</a></>}<form action={khoAction} className="inline"><input type="hidden" name="op" value="del" /><input type="hidden" name="id" value={r.id} /><input type="hidden" name="back" value={back} /><button title="Xoá" className="ml-2">🗑</button></form></>}</td>}
            </tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
