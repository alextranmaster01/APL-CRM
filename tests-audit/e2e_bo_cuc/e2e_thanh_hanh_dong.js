// Robot quy tắc bố cục (docs/QUY_TAC_BO_CUC.md, anh Alex 15/11). Cần server giả:
//   STREAMLIT_CLIENT_TOOLBAR_MODE=viewer (giả lập thanh Share/☆ của Streamlit Cloud) TZ=ICT-7 streamlit run tests-audit/e2e_tu_an_sau_xong_viec/serve.py --server.port 8599 --server.headless true
// Chạy: NODE_PATH=$(npm root -g) node tests-audit/e2e_bo_cuc/e2e_thanh_hanh_dong.js [port]
const {chromium} = require('playwright');
const PAGES = ["Trung tâm công việc","Việc của tôi","Dashboard","Báo giá","Quản lý PO","Dự án","Tracking","Sửa chữa & bảo hành","Hóa đơn & Chứng từ","Chi phí","Kho hàng","Master data","Người dùng"];
const port = process.argv[2] || 8599; const bad = [];
const check = (n, ok, info = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n, ok ? '' : JSON.stringify(info)); if (!ok) bad.push(n); };
(async () => {
  const br = await chromium.launch(); const p = await br.newPage({viewport: {width: 1100, height: 700}});
  const wait = async (ms = 3000) => { await p.waitForTimeout(400); await p.waitForFunction(() => !document.querySelector('[data-testid=stStatusWidget]'), null, {timeout: 60000}).catch(() => {}); await p.waitForTimeout(ms); };
  const go = async pg => { await p.locator('[data-testid=stSidebar]').getByRole('button', {name: pg, exact: true}).first().click(); await wait(); };
  await p.goto(`http://localhost:${port}/?s=tok-audit_gd`); await wait(9000);
  // 1) Mọi tab: không lỗi, ≤1 nút chính trên thanh hành động, nhóm nút PHẢI căn sát phải, không nút xoá/reset để ngoài thanh
  for (const pg of PAGES) {
    await go(pg);
    check(`${pg}: không lỗi`, await p.locator('[data-testid=stException]').count() === 0);
    const r = await p.evaluate(() => [...document.querySelectorAll('[class*="st-key-crm_bar_"]')].map(b => {
      const R = [...b.querySelectorAll(':scope [class*="st-key-crm_barr_"]')][0]; const br = b.getBoundingClientRect();
      const btns = R ? [...R.querySelectorAll('button')].filter(x => x.offsetParent) : [];
      const last = btns.length ? Math.max(...btns.map(x => x.getBoundingClientRect().right)) : br.right;
      return {primary: b.querySelectorAll('[data-testid=stBaseButton-primary]').length, gapRight: Math.round(br.right - last),
              danger: btns.filter(x => /Xo[áa]|Reset|🗑/.test(x.innerText)).map(x => x.innerText)};
    }));
    for (const [i, b] of r.entries()) {
      check(`${pg}: thanh ${i} ≤1 nút chính`, b.primary <= 1, b);
      check(`${pg}: thanh ${i} nút căn phải`, b.gapRight <= 4, b);
      check(`${pg}: thanh ${i} không để nút xoá/reset ngoài ⋯`, !b.danger.length, b);
    }
  }
  // 2) Báo giá: 1 hàng nút, Xoá bảng nằm trong ⋯
  await go("Báo giá");
  const ys = await p.evaluate(() => [...document.querySelectorAll('.st-key-crm_barr_quote button')].filter(x => x.offsetParent).map(x => Math.round(x.getBoundingClientRect().y)));
  check('Báo giá: nút cùng 1 hàng', ys.length >= 3 && Math.max(...ys) - Math.min(...ys) <= 4, ys);
  await p.locator('.st-key-crm_barr_quote [data-testid=stPopover] button:visible').last().click(); await p.waitForTimeout(600);
  check('Báo giá: ⋯ có "Xoá bảng đang làm"', await p.locator('[data-testid=stPopoverBody]:visible').getByText('Xoá bảng đang làm').count() > 0);
  await p.keyboard.press('Escape'); await p.waitForTimeout(500);
  // 3) Quản lý PO: tab con · Lọc · nút cùng 1 thanh
  await go("Quản lý PO");
  const po = await p.evaluate(() => { const y = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().y) : null; };
    return [y('.st-key-crm_barl_po .st-key-subtab_po_register_mode'), y('.st-key-crm_barr_po button')]; });
  check('Quản lý PO: tab con + nút cùng hàng', po[0] !== null && po[1] !== null && Math.abs(po[0] - po[1]) <= 12, po);
  await p.locator('.st-key-crm_barr_po [data-testid=stPopover] button:visible').last().click(); await p.waitForTimeout(600);
  check('Quản lý PO: ⋯ có "Xoá bảng đang làm"', await p.locator('[data-testid=stPopoverBody]:visible').getByText('Xoá bảng đang làm').count() > 0);
  await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  await p.locator('.st-key-crm_barl_po [data-testid=stPopover] button:visible').first().click(); await p.waitForTimeout(600);
  check('Quản lý PO: ⏷ Lọc vẫn mở được (Khách/Năm/Tháng)', await p.locator('[data-testid=stPopoverBody]:visible').getByText('Tháng').count() > 0);
  await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  // Giao nhận: ô có thì mở nằm bên TRÁI thanh, gõ được
  await go("Sửa chữa & bảo hành");
  const gn = p.locator('.st-key-crm_barl_sua_chua_bao_hanh input');
  check('Giao nhận: ô có thì mở nằm trong thanh hành động', await gn.count() === 1);
  // 4) ↻ 🔍 🔔 bấm ăn ngay (không rê chuột trước), kể cả khi đã cuộn trang xuống dưới thanh công cụ Streamlit
  await go("Báo giá"); await p.mouse.move(600, 500); await p.mouse.wheel(0, 40); await p.waitForTimeout(800);
  const hit = await p.evaluate(() => { const out = {}; const pops = [...document.querySelectorAll('.st-key-crm_header [data-testid=stPopover] button')];
    const btns = {refresh: document.querySelector('.st-key-hdr_refresh button'), search: pops[0], bell: pops[1]};
    for (const [k, b] of Object.entries(btns)) { const r = b.getBoundingClientRect(); let ok = 0;
      for (const fx of [.1, .5, .9]) for (const fy of [.1, .5, .9]) { const e = document.elementFromPoint(r.x + r.width * fx, r.y + r.height * fy); if (e && b.contains(e)) ok++; }
      out[k] = ok; } return out; });
  for (const [k, v] of Object.entries(hit)) check(`Thanh đầu ${k}: 9/9 điểm bấm trúng sau khi cuộn`, v === 9, hit);
  const [tb, hasTb] = await p.evaluate(() => [getComputedStyle(document.querySelector('[data-testid=stToolbar]') || document.body).pointerEvents, !!document.querySelector('[data-testid=stToolbar]')]);
  check('Thanh công cụ Streamlit không chặn click', tb === 'none' || tb === 'auto' && !hasTb, tb);
  for (const [k, idx] of [['🔍', 0], ['🔔', 1]]) {
    await p.mouse.move(5, 690); await p.mouse.click(600, 650); await p.waitForTimeout(500);
    const b = await p.locator('.st-key-crm_header [data-testid=stPopover] button').nth(idx).boundingBox();
    await p.mouse.click(b.x + b.width / 2, b.y + 4); await p.waitForTimeout(400);   // bấm sát mép trên, không rê trước
    check(`${k}: bấm 1 lần mở ngay`, await p.locator('[data-testid=stPopoverBody]:visible').count() > 0);
  }
  await p.keyboard.press('Escape'); await p.mouse.click(600, 650); await p.waitForTimeout(500);
  await p.evaluate(() => { window.__rf = 0; document.querySelector('.st-key-hdr_refresh button').addEventListener('click', () => window.__rf++); });
  const rb = await p.locator('.st-key-hdr_refresh button').boundingBox(); await p.mouse.move(5, 690);
  await p.mouse.click(rb.x + rb.width / 2, rb.y + 4); await p.waitForTimeout(200);
  check('↻: bấm 1 lần ăn ngay', await p.evaluate(() => window.__rf) === 1);
  await br.close();
  console.log('\nKẾT QUẢ:', bad.length ? `${bad.length} LỖI ${JSON.stringify(bad)}` : 'ĐẠT HẾT'); process.exit(bad.length ? 1 : 0);
})();
