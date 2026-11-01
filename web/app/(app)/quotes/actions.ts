"use server";
import { getUser } from "@/lib/auth";
import { archiveQuotes, restoreQuote } from "@/lib/quoteArchive";
import { revalidatePath } from "next/cache";

export async function archiveAction(values: { selected: {customer:string;no:string}[];password:string;reason:string }) {
  const u = getUser(); if (!u) return {ok:false,message:"Phiên đăng nhập đã hết hạn."};
  try { const n = await archiveQuotes(u,values.selected,values.password,values.reason); revalidatePath("/quotes"); return {ok:true,message:`Đã đưa ${n} báo giá vào Thùng rác.`}; }
  catch(e:unknown) {return {ok:false,message:e instanceof Error ? e.message : "Không thể xóa."};}
}
export async function restoreAction(values: { customer:string;no:string;password:string }) {
  const u=getUser(); if(!u) return {ok:false,message:"Phiên đăng nhập đã hết hạn."};
  try {await restoreQuote(u,values,values.password);revalidatePath("/quotes");return {ok:true,message:`Đã khôi phục ${values.no}.`};}
  catch(e:unknown) {return {ok:false,message:e instanceof Error?e.message:"Không thể khôi phục."};}
}
