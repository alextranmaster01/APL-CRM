// Chạy UI production với file/dữ liệu giả; tính phân bổ bằng Python thật, không ghi DB.
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const { spawn, spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '../..');
if (process.env.T02_FETCH_HOOK === '1') {
  const original = global.fetch;
  global.fetch = async (url, options) => {
    if (!String(url).startsWith('https://t02-test.invalid/')) return original(url, options);
    const request = JSON.parse(options.body), fixture = JSON.parse(Buffer.from(request.file, 'base64').toString());
    if (!request.preview) {
      const run = spawnSync(process.env.T02_PYTHON, ['-c', 'import sys,json;sys.path.insert(0,"web/api");from _ecus import allocate_freight;d=json.load(sys.stdin);allocate_freight(d["lines"],d["freight"],method=d["method"],manual_values=d["values"],manual_unit=d["unit"]);print(json.dumps(d["lines"]))'], {
        cwd: root, input: JSON.stringify({ lines: fixture.lines, freight: request.freight, method: request.method, values: request.manual_values, unit: request.manual_unit }), encoding: 'utf8', windowsHide: true, env: { ...process.env, PYTHONUTF8: '1' },
      });
      if (run.status !== 0) return new Response(run.stderr, { status: 422 });
      fixture.lines = JSON.parse(run.stdout);
      fs.appendFileSync(process.env.T02_RESULTS, JSON.stringify({ method: request.method, lines: fixture.lines }) + '\n');
    }
    return new Response(JSON.stringify(fixture), { headers: { 'content-type': 'application/json' } });
  };
} else {
  const assert = require('node:assert/strict');
  const { chromium } = require(process.env.T02_PLAYWRIGHT || 'C:/Users/alext/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
  (async () => {
    const outputDir = path.join(__dirname, 'evidence'); fs.mkdirSync(outputDir, { recursive: true });
    const results = path.join(outputDir, 'allocations.jsonl'); fs.writeFileSync(results, '');
    const child = spawn(process.execPath, ['--require', __filename, path.join(root, 'web/node_modules/next/dist/bin/next'), 'start', '-p', '3112'], {
      cwd: path.join(root, 'web'), windowsHide: true, env: { ...process.env, MOCK: '1', SESSION_SECRET: 't02-test-only', VERCEL_PROJECT_PRODUCTION_URL: 't02-test.invalid', T02_FETCH_HOOK: '1', T02_RESULTS: results }, stdio: ['ignore', 'pipe', 'pipe'],
    });
    let output = ''; child.stdout.on('data', b => output += b); child.stderr.on('data', b => output += b);
    let browser;
    try {
      for (let i = 0; i < 100; i++) {
        try { if ((await fetch('http://localhost:3112/login')).ok) break; } catch {}
        await new Promise(r => setTimeout(r, 300));
      }
      browser = await chromium.launch({ headless: true, ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}) });
      const context = await browser.newContext({ viewport: { width: 1440, height: 1100 } });
      const body = Buffer.from(JSON.stringify({ username: 't02-test', full_name: 'T02 Test', role: 'Giám đốc', exp: Date.now() + 600000 })).toString('base64url');
      await context.addCookies([{ name: 'apl_s', value: body + '.' + crypto.createHmac('sha256', 't02-test-only').update(body).digest('base64url'), url: 'http://localhost:3112' }]);
      const page = await context.newPage();
      const fixture = { h: { decl_no: 'T02-TEST', kind: 'EXP', gross_kg: 3 }, lines: [1, 2, 3].map((n) => ({ line_no: n, description: 'Hàng thử ' + n, qty: n, customs_value_vnd: n * 25000, est_kg: n })) };
      const upload = () => page.locator('input[name="files"]').setInputFiles({ name: 'test-ecus.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', buffer: Buffer.from(JSON.stringify(fixture)) });
      await page.goto('http://localhost:3112/shipments');
      const method = page.locator('select[name="method"]');
      assert.equal(await method.inputValue(), 'kg'); assert.equal(await method.locator('option').count(), 4);
      await upload(); await page.locator('input[name="freight"]').fill('1000001');
      await method.selectOption('manual'); await page.locator('select[name="manual_unit"]').selectOption('percent');
      await page.getByLabel('Phân bổ dòng 1').fill('33'); await page.getByLabel('Phân bổ dòng 2').fill('33'); await page.getByLabel('Phân bổ dòng 3').fill('33');
      const save = page.getByRole('button', { name: '💾 Đọc & lưu tờ khai' });
      async function submit(count) {
        await save.click();
        for (let i = 0; i < 200; i++) {
          if (fs.readFileSync(results, 'utf8').trim().split('\n').filter(Boolean).length >= count) break;
          await new Promise(r => setTimeout(r, 100));
        }
        assert.equal(fs.readFileSync(results, 'utf8').trim().split('\n').filter(Boolean).length, count);
        await page.getByText('Đã đọc tờ khai T02-TEST.', { exact: false }).waitFor();
        await page.waitForFunction(() => [...document.querySelectorAll('button')].some(b => b.textContent.includes('Đọc & lưu tờ khai') && !b.disabled));
      }
      await page.getByText('Tổng tự nhập lệch -1 %', { exact: false }).waitFor(); assert.ok(await save.isDisabled());
      await method.scrollIntoViewIfNeeded(); await page.locator('form').filter({ has: method }).screenshot({ path: path.join(outputDir, 'manual-99.png') });
      await page.getByLabel('Phân bổ dòng 3').fill('34'); assert.ok(await save.isEnabled());
      await page.locator('form').filter({ has: method }).screenshot({ path: path.join(outputDir, 'manual-100.png') });
      await submit(1);
      let count = 1;
      for (const value of ['kg', 'qty', 'value']) {
        await upload(); await page.locator('input[name="freight"]').fill('1000001'); await method.selectOption(value);
        await submit(++count);
      }
      const allocations = fs.readFileSync(results, 'utf8').trim().split('\n').map(JSON.parse);
      assert.deepEqual(allocations.map(x => x.method), ['manual', 'kg', 'qty', 'value']);
      for (const result of allocations) assert.equal(result.lines.reduce((a, l) => a + l.freight_vnd, 0), 1000001);
      console.log('PASS: KG mặc định; 99% chặn lưu; 100% lưu; 4 cách dùng Python thật và tổng đúng 1.000.001 VND.');
      console.log('Ảnh: tests-audit/t02/evidence/manual-{99,100}.png; dữ liệu giả, không ghi DB.');
    } catch (e) { console.error(output); throw e; }
    finally { if (browser) await browser.close(); child.kill(); }
  })().catch(e => { console.error(e); process.exitCode = 1; });
}
