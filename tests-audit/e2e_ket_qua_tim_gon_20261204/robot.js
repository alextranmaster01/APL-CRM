// Chụp màn 🔍 kết quả tìm (serve.py cổng 8599). node robot.js anh.png [rộng]
const { chromium } = require('playwright');
(async () => {
  const w = +(process.argv[3] || 1440);
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: w, height: 1000 }, deviceScaleFactor: 1 });
  await pg.goto('http://localhost:8599/?s=tok-audit_gd&q=HEL-3R9GS' + (process.argv[4] ? '&nav=' + encodeURIComponent(process.argv[4]) : ''), { timeout: 180000 });
  await pg.getByText('Kết quả tìm:').first().waitFor({ timeout: 180000 });
  await pg.waitForTimeout(6000);
  const box = await pg.locator('.st-key-global_search_results').boundingBox();
  const heads = await pg.locator('.st-key-global_search_results h4, .st-key-global_search_results strong').allInnerTexts();
  await pg.screenshot({ path: process.argv[2], fullPage: true });
  console.log(JSON.stringify({ box, heads }));
  await b.close();
})();
