// 18/11 anh Alex: nút 🖼 Thêm ảnh ở Báo giá – tick dòng → upload; đã có ảnh thì HỎI ghi đè (Ghi đè / Không).
// Cần serve.py cổng 8598 + http.server 8599. Chạy: OUT=/tmp/ node tests-audit/e2e_image_bao_gia/e2e_them_anh.js
const { chromium } = require('playwright'); const path = require('path');
const out = process.env.OUT || '/tmp/'; const D = __dirname;
const wait = async (p, ms = 2500) => { await p.waitForTimeout(400); try { await p.waitForFunction(() => !document.querySelector('[data-testid=stStatusWidget]'), null, { timeout: 60000 }); } catch (e) {} await p.waitForTimeout(ms); };
(async () => {
  const res = {}; const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 577 }, deviceScaleFactor: 1.5 });
  await p.goto('http://localhost:8598/?s=tok-audit_gd'); await wait(p, 8000);
  await p.getByRole('button', { name: 'Báo giá' }).first().click(); await wait(p);
  await p.getByText('Import Excel/CSV').click(); await wait(p);
  await p.locator('input[type=file]').first().setInputFiles(path.join(D, 'rfq_anh.xlsx')); await wait(p, 4000);
  await p.getByRole('button', { name: 'Matching' }).first().click(); await wait(p, 4000);
  if (await p.getByRole('button', { name: 'Áp giá đã chọn' }).count()) { await p.getByRole('button', { name: 'Áp giá đã chọn' }).first().click(); await wait(p, 3000); }
  const btn = p.getByRole('button', { name: '🖼 Thêm ảnh' }).first();
  res.nut_luon_hien = await btn.count() > 0;
  await btn.scrollIntoViewIfNeeded(); await btn.click(); await wait(p, 1200);
  res.chua_tick_nhac = await p.getByText('Tick dòng cần gắn ảnh').count() > 0;
  await p.screenshot({ path: out + 'anh_0_nut_them_anh.png' });
  await p.keyboard.press('Escape'); await wait(p, 800);
  const grid = p.locator('[data-testid=stDataFrame]:visible').filter({ hasText: 'Item code' }).first();
  let bb = await grid.boundingBox();
  await p.mouse.click(bb.x + 22, bb.y + 54); await wait(p);           // tick dòng 1 (Kho đã có ảnh)
  for (let k = 0; k < 3 && !(await p.locator('[data-testid=stPopoverBody] input[type=file]').count()); k++) {
    await p.getByRole('button', { name: '🖼 Thêm ảnh' }).first().click(); await wait(p, 1500); }
  await p.locator('[data-testid=stPopoverBody] input[type=file]').first().setInputFiles(path.join(D, 'b.png')); await wait(p, 3000);
  res.hoi_ghi_de = await p.getByText('Ghi đè bằng ảnh mới?').count() > 0 && await p.getByRole('button', { name: '✅ Ghi đè' }).count() > 0;
  await p.screenshot({ path: out + 'anh_1_hoi_ghi_de.png' });
  await p.getByRole('button', { name: 'Không', exact: true }).first().click(); await wait(p, 2500);
  res.khong_thi_giu = await p.getByText('Ghi đè bằng ảnh mới?').count() === 0;
  // Ô NCC trống không hiện chữ "None" (lỗi cũ) + vẫn chọn được NCC
  const g2 = p.locator('[data-testid=stDataFrame]:visible').filter({ hasText: 'Item code' }).first();
  const rowTxt = async () => (await g2.locator('table').innerText()).split('\n').filter(l => l.includes('XYZ-999')).join(' ');
  res.ncc_trong_khong_none = !(await rowTxt()).includes('None');
  await p.screenshot({ path: out + 'anh_2_ncc_trong.png' });
  res.khong_loi = await p.locator('[data-testid=stException]').count() === 0;
  await b.close(); console.log(res); if (!Object.values(res).every(Boolean)) process.exit(1); console.log('PASS');
})();
