"use server";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { getUser } from "@/lib/auth";
import { saveShipment } from "@/lib/shipments";
import { toFloat } from "@/lib/num";

const g = (fd: FormData, k: string) => String(fd.get(k) ?? "").trim();
const base = () => (headers().get("referer") ?? "").includes("/customs") ? "/customs" : "/shipments";
const back = (q: string, err: string, ok: string) => redirect(`${base()}?${q}${err ? `err=${encodeURIComponent(err)}` : `ok=${encodeURIComponent(ok)}`}`);

export async function createAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  let err = "";
  try {
    if (fd.get("confirm") !== "1") throw new Error("Cần xác nhận PO NCC và item trước khi tạo kiện.");
    const lines = fd.getAll("oid").map((id) => ({ supplier_order_id: Number(id), qty: toFloat(fd.get(`q_${id}`)) })).filter((l) => l.qty > 0);
    if (!lines.length) throw new Error("Chưa có item nào trong kiện.");
    if (!g(fd, "bill")) throw new Error("Thiếu mã kiện / Bill.");
    await saveShipment(u, null, null, { carrier: g(fd, "carrier_other") || g(fd, "carrier"), bill_no: g(fd, "bill"), dispatched_on: g(fd, "day"), eta: g(fd, "eta") || null }, lines);
  } catch (e: any) { err = e?.message ?? String(e); }
  back("", err, "Đã tạo kiện, PO NCC chuyển sang đang vận chuyển.");
}

export async function updateAction(fd: FormData) {
  const u = getUser(); if (!u) redirect("/login");
  const id = Number(g(fd, "id")); let err = "";
  try {
    if (fd.get("confirm") !== "1") throw new Error("Cần xác nhận trước khi lưu.");
    const all = fd.get("all") === "1", day = g(fd, "received_on");
    const receipts = fd.getAll("lid").filter((l) => all || fd.get(`r_${l}`) === "1").map((l) => {
      const qty = toFloat(fd.get(`t_${l}`)), was = toFloat(fd.get(`w_${l}`)), full = toFloat(fd.get(`f_${l}`));
      return { id: Number(l), received_qty: all || !qty || qty === was ? full : qty, received_on: day };
    });
    await saveShipment(u, id, Number(g(fd, "version")), { status: g(fd, "phase"), customs_provider: g(fd, "provider"), invoice_no: g(fd, "invoice"), invoice_date: g(fd, "invoice_date") || null, note: g(fd, "note") }, [], receipts);
  } catch (e: any) { err = e?.message ?? String(e); }
  back(`id=${id}&`, err, "Đã đồng bộ kiện, số lượng nhận, PO NCC và Invoice(HQ).");
}
