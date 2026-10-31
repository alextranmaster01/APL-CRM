"use client";
export default function PrintButton() {
  return <button onClick={() => window.print()} className="rounded-xl bg-gradient-to-b from-electric to-royal px-4 py-2 text-sm font-semibold">🖨 In / Lưu PDF</button>;
}
