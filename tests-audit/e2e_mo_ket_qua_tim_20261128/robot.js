// Robot trình duyệt thật: popup 🔎 (mở từ Kho hàng) → bấm "Mở Báo giá" → phải sang Báo giá, thấy VTN00001461 + ✏️ Sửa nhanh, popup đóng.
// Chạy (serve.py đang chạy cổng 8598): node tests-audit/e2e_mo_ket_qua_tim_20261128/robot.js [ảnh.png]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  await pg.goto('http://localhost:8598/?s=tok-audit_gd&gsrec=1', { timeout: 180000 });
  const btn = pg.getByRole('button', { name: 'Mở Báo giá' });
  await btn.waitFor({ timeout: 180000 }); await btn.click();
  let ok = true;
  try { await pg.getByRole('heading', { name: 'VTN00001461' }).waitFor({ timeout: 120000 }); } catch (e) { ok = false; }
  await pg.waitForTimeout(3000);
  const quick = await pg.getByRole('button', { name: '✏️ Sửa nhanh' }).count();
  const dialog = await pg.getByRole('dialog').count();
  if (process.argv[2]) await pg.screenshot({ path: process.argv[2] });
  console.log(ok && quick && !dialog ? 'PASS' : 'FAIL', { thayBG: ok, suaNhanh: quick, popupConMo: dialog });
  await b.close();
})();
