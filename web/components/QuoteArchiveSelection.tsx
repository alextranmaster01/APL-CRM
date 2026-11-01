"use client";
import { useCallback, useEffect, useState, useTransition } from "react";
import { archiveAction } from "@/app/(app)/quotes/actions";
import Link from "next/link";

type Item = {customer:string;no:string;d:string;n:number;total:number;label:string};
const key = (x:Item) => JSON.stringify([x.customer,x.no]);
export default function QuoteArchiveSelection({rows}:{rows:Item[]}) {
  const [picked,setPicked]=useState<string[]>([]),[password,setPassword]=useState(""),[reason,setReason]=useState(""),[msg,setMsg]=useState(""),[confirm,setConfirm]=useState(false),[pending,start]=useTransition();
  const clear=useCallback(()=>{setPicked([]);setPassword("");setReason("");setConfirm(false);setMsg("");},[]);
  useEffect(()=>{const onKey=(e:KeyboardEvent)=>{if(e.key==="Escape")clear();};window.addEventListener("keydown",onKey);return()=>window.removeEventListener("keydown",onKey);},[clear]);
  const chosen=rows.filter((x)=>picked.includes(key(x)));
  const checkbox=(x:Item)=><input type="checkbox" aria-label={`Chọn báo giá ${x.no} của ${x.customer}`} checked={picked.includes(key(x))} onChange={(e)=>{setConfirm(false);setPassword("");setPicked((p)=>e.target.checked?[...p,key(x)]:p.filter((k)=>k!==key(x)));}}/>;
  const submit=()=>{if(!confirm){setConfirm(true);return;}start(async()=>{const result=await archiveAction({selected:chosen,password,reason});setMsg(result.message);setPassword("");if(result.ok){clear();window.location.reload();}});};
  return <div className="space-y-2">
    <div className="flex items-center gap-3 text-xs text-sub"><label className="flex items-center gap-2"><input type="checkbox" aria-label="Chọn toàn bộ báo giá đang hiển thị" checked={rows.length>0&&picked.length===rows.length} onChange={(e)=>{setPicked(e.target.checked?rows.map(key):[]);setConfirm(false);setPassword("");}}/>Chọn tất cả ({rows.length} mục đang hiển thị)</label><span>Esc: bỏ chọn và đóng xóa</span></div>
    <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-sub"><th>Chọn</th><th>Ngày</th><th>Khách</th><th>Số BG</th><th className="text-right">Dòng</th><th className="text-right">Tổng VND</th><th>Kết quả</th><th>Thao tác</th></tr></thead><tbody>{rows.map((x)=><tr key={key(x)} className="border-t border-white/10"><td className="py-2">{checkbox(x)}</td><td>{x.d}</td><td>{x.customer}</td><td className="font-mono">{x.no}</td><td className="text-right">{x.n}</td><td className="text-right">{x.total.toLocaleString("vi-VN")}</td><td>{x.label}</td><td className="whitespace-nowrap"><Link className="text-cyan" href={`/quotes/view?no=${encodeURIComponent(x.no)}&c=${encodeURIComponent(x.customer)}`}>Xem</Link></td></tr>)}</tbody></table></div>
    {picked.length>0&&<div className="rounded-xl border border-rose-400/30 bg-rose-500/10 p-3 space-y-2"><div className="font-semibold text-rose-200">🗑 Xóa mềm {picked.length} báo giá (giữ nguyên dữ liệu gốc)</div><p className="text-xs text-sub">Chỉ Giám đốc hoặc tài khoản có quyền xóa. Báo giá đã có kết quả hoặc PO sẽ bị chặn. Bỏ tick hoặc nhấn Esc để đóng.</p><div className="flex flex-wrap gap-2"><input className="rounded border border-white/20 bg-navy p-2" placeholder="Lý do xóa (bắt buộc)" value={reason} onChange={(e)=>setReason(e.target.value)}/><input type="password" autoComplete="current-password" className="rounded border border-white/20 bg-navy p-2" placeholder="Mật khẩu tài khoản" value={password} onChange={(e)=>setPassword(e.target.value)}/><button type="button" disabled={pending||!password||!reason.trim()} onClick={submit} className="rounded bg-rose-700 px-3 py-2 disabled:opacity-40">{confirm?"Xác nhận đưa vào Thùng rác":"🗑 Xóa đã chọn"}</button><button type="button" onClick={clear} className="rounded border border-white/20 px-3 py-2">Hủy / Esc</button></div>{confirm&&<p className="text-xs text-amber-200">Xác nhận lại: {picked.length} báo giá sẽ bị ẩn khỏi lịch sử. Nhấn lần nữa để thực hiện.</p>}</div>}
    {msg&&<p role="alert" className="text-sm text-amber-200">{msg}</p>}
  </div>;
}
