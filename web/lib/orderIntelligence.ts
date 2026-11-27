/** Read-only urgency classifier, parity with order_intelligence.py. No network or DB access. */
export type UrgencyLevel = "done" | "unknown" | "critical" | "warning" | "attention" | "normal";
export type Urgency = { level: UrgencyLevel; days: number | null; reason: string };
export function urgency(dueIso: string | null | undefined, completed = false, missingPrerequisite = false, todayIso?: string): Urgency {
  if (completed) return { level: "done", days: null, reason: "Đã hoàn tất" };
  if (!dueIso) return { level: "unknown", days: null, reason: "Thiếu hạn giao" };
  const valid = (s: string) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s+"T00:00:00Z").toISOString().slice(0,10) === s;
  if (!valid(dueIso)) return { level: "unknown", days: null, reason: "Hạn giao không hợp lệ" };
  const now = todayIso || new Date().toLocaleDateString("en-CA",{ timeZone:"Asia/Ho_Chi_Minh" });
  if (!valid(now)) return { level: "unknown", days: null, reason: "Ngày hiện tại không hợp lệ" };
  const days = Math.round((Date.parse(dueIso+"T00:00:00Z") - Date.parse(now+"T00:00:00Z")) / 86400000);
  if (days < 0) return { level: "critical", days, reason: "Quá hạn chưa hoàn tất" };
  if (missingPrerequisite && days <= 3) return { level: "warning", days, reason: "Sắp đến hạn và thiếu điều kiện giao" };
  if (missingPrerequisite) return { level: "attention", days, reason: "Thiếu điều kiện giao" };
  return { level: "normal", days, reason: "Chưa phát hiện nguy cơ theo quy tắc cơ bản" };
}
