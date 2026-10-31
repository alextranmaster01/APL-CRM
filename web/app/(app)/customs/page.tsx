import { redirect } from "next/navigation";

// Invoice & tờ khai HQ đã gộp vào Tracking › Kiện hàng & HQ (31/10 v2)
export default function Customs() { redirect("/shipments"); }
