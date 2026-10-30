export const fmtShort = (v: number) => (Math.abs(v) >= 1e9 ? (v / 1e9).toFixed(1) + "B" : Math.abs(v) >= 1e6 ? Math.round(v / 1e6) + "M" : v.toLocaleString("vi-VN"));
