// Trình duyệt thật: mở BG trong Lịch sử → bấm ⋯ → thấy 🗑 Xoá báo giá; BG chưa trúng phải thấy ô mật khẩu + 🗑 Xoá; BG đã trúng thấy 🔒.
// Chạy (serve.py cổng 8599): node tests-audit/e2e_xoa_bao_gia_20261128/robot.js [thư mục ảnh]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); let bad = 0; const dir = process.argv[2];
  for (const [q, won] of [['BG-XOA-1', false], ['BG-TRUNG-1', true]]) {
    const pg = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await pg.goto(`http://localhost:8599/?s=tok-audit_gd&bg=${q}`, { timeout: 180000 });
    await pg.getByRole('button', { name: '✏️ Sửa nhanh' }).waitFor({ timeout: 180000 });
    if (dir) await pg.screenshot({ path: `${dir}/${q}_1_mo.png` });
    await pg.getByRole('button', { name: /^⋯/ }).first().click(); await pg.waitForTimeout(1500);
    const top = await pg.getByText(won ? '🗑 Xoá báo giá' : /Xoá báo giá BG-XOA-1/).count();
    const pw = await pg.getByLabel('Mật khẩu của bạn').count();
    const lock = await pg.getByText('Không xoá được').count();
    if (dir) await pg.screenshot({ path: `${dir}/${q}_2_bam_xoa.png` });
    const ok = top && (won ? lock && !pw : pw && !lock);
    console.log(ok ? 'PASS' : 'FAIL', q, { thayXoa: top, oMatKhau: pw, khoa: lock }); if (!ok) bad++;
    await pg.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
