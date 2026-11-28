// Robot trình duyệt thật: popup 🔎 của BÁO GIÁ NHÁP phải gọn (không cao quá nửa màn), không lộ draft_key; bấm "Mở nháp báo giá" → bảng soạn đúng số BG.
// Chạy (serve.py đang chạy cổng 8598): node tests-audit/e2e_mo_ket_qua_tim_20261128/robot_nhap.js [ảnh_popup.png] [ảnh_sau.png]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  await pg.goto('http://localhost:8598/?s=tok-audit_gd&gsrec=draft', { timeout: 180000 });
  const btn = pg.getByRole('button', { name: 'Mở nháp báo giá' });
  await btn.waitFor({ timeout: 180000 }); await pg.waitForTimeout(1500);
  const box = await pg.getByRole('dialog').boundingBox();
  const txt = await pg.getByRole('dialog').innerText();
  if (process.argv[2]) await pg.screenshot({ path: process.argv[2] });
  await btn.click();
  let opened = true;
  try { await pg.getByText('Soạn thảo báo giá').first().waitFor({ timeout: 120000 }); opened = (await pg.getByText('AJAX-SPARE PART-20260910').count()) > 0 && (await pg.getByRole('dialog').count()) === 0; } catch (e) { opened = false; }
  await pg.waitForTimeout(3000);
  if (process.argv[3]) await pg.screenshot({ path: process.argv[3] });
  const r = { caoPopup: Math.round(box.height), khongDraftKey: !txt.includes('draft_key') && !txt.includes('266db5999eca'), coSoBG: txt.includes('Số báo giá'), moNhap: opened };
  console.log(r.caoPopup < 600 && r.khongDraftKey && r.coSoBG && r.moNhap ? 'PASS' : 'FAIL', r);
  await b.close();
})();
