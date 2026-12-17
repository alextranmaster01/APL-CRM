import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const browser = await chromium.launch({
  executablePath: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", headless: true,
});
try {
  for (const [width, height] of [[1280, 720], [1920, 1080]]) {
  for (const [name, tab] of [["Tracking", "tracking"], ["Giao nhận & sửa chữa", "repair"]]) {
    const page = await browser.newPage({ viewport: { width, height } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("console", item => {
      if (item.type() === "error") errors.push(item.text());
    });
    await page.goto(`http://127.0.0.1:${process.env.APL_E2E_UI_PORT || "8529"}/?p=` + encodeURIComponent(name));
    const iframe = page.locator('iframe[src*="phase-two/"][src*="tab=' + tab + '"]');
    const login = page.getByRole("button", { name: "Đăng nhập", exact: true });
    await iframe.or(login).first().waitFor({ timeout: 60000 });
    if (await login.isVisible()) {
      await page.getByLabel("Tên đăng nhập", { exact: true }).fill(process.env.APL_TEST_TAG);
      await page.getByLabel("Mật khẩu", { exact: true }).fill(process.env.APL_TEST_TOKEN);
      await login.click();
    }
    await iframe.waitFor({ timeout: 60000 });
    assert.equal(new URL(await iframe.getAttribute("src")).port, process.env.APL_E2E_PORT || "8019");
    const frame = iframe.contentFrame();
    const layout = await frame.locator(".shell").evaluate(el => {
      const r = el.getBoundingClientRect();
      return [getComputedStyle(el).backgroundColor, r.x, r.y, r.right - innerWidth, r.bottom - innerHeight, document.documentElement.scrollHeight - innerHeight];
    });
    assert.equal(layout[0], "rgb(15, 23, 42)");
    assert.ok(layout.slice(1).every(x => Math.abs(x) < 2), JSON.stringify(layout));
    async function open(action, dialog, close) {
      if (!(await action.isVisible()) && await frame.locator("#actions").getAttribute("aria-expanded") === "false") {
        await frame.locator("#actions").click();
      }
      await action.click();
      await frame.locator(dialog + "[open]").waitFor({state: "visible"});
      const bounds = await frame.locator(dialog).evaluate(element => {
        const {x, y, right, bottom} = element.getBoundingClientRect();
        return x >= 0 && y >= 0 && right <= innerWidth + 1 && bottom <= innerHeight + 1;
      });
      assert.ok(bounds, dialog + " overflows the iframe");
      await frame.locator(close).click();
      console.log(`${tab} ${width}×${height}: opened ${dialog}`);
    }
    async function selectRow(field, value, onlyRow = false) {
      assert.equal(await frame.locator("#grid").evaluate(async (element, {field, value, onlyRow}) => {
        for (let attempt = 0; attempt < 80; attempt++) {
          const [table] = window.Tabulator.findTable(element);
          const rows = table?.getRows();
          const row = (!onlyRow || rows?.length === 1) && rows?.find(item => item.getData()[field] === value);
          if (row) {
            row.select();
            return true;
          }
          await new Promise(resolve => setTimeout(resolve, 250));
        }
        return false;
      }, {field, value, onlyRow}), true, "Fixture row missing for " + field);
    }
    if (tab === "tracking") {
      const tag = process.env.APL_TEST_TAG;
      const filtered = page.waitForResponse(response => {
        const url = new URL(response.url());
        return url.pathname.endsWith("/tracking/rows") && url.searchParams.get("q") === tag;
      });
      await frame.locator("#filter").evaluate((input, query) => { input.value = query; }, tag);
      await frame.locator("#refresh").click();
      await filtered;
      const selected = await frame.locator("#grid").evaluate(async (element, po) => {
        for (let attempt = 0; attempt < 60; attempt++) {
          const [table] = window.Tabulator.findTable(element);
          const rows = table?.getRows();
          const row = rows?.find(item => item.getData().po_no === po);
          if (row) {
            row.select();
            return true;
          }
          await new Promise(resolve => setTimeout(resolve, 250));
        }
        return false;
      }, tag);
      assert.equal(selected, true, "Fixture PO must be present in Tracking");
      await frame.locator("#tracking-status:not([hidden])").waitFor({ state: "attached" });
      await frame.locator(".menu-btn").first().click();
      await frame.locator("#bill-inbox-open").click();
      const pending = frame.locator("#bill-inbox li").filter({ hasText: tag });
      assert.match(await pending.innerText(), /Chờ ghép tay/);
      await pending.getByRole("button", { name: "Gán vào " + tag, exact: true }).waitFor();
      await frame.locator("#bill-inbox-close").click();
      for (const [action, dialog, close] of [
        ["#bill-inbox-open", "#bill-inbox", "#bill-inbox-close"], ["#ecus-action", "#ecus", "#ecus-close"], ["#hq-price-action", "#hq-price", "#hq-price-close"],
      ]) {
        if (!(await frame.locator(action).isVisible())) await frame.locator(".menu-btn").first().click();
        await frame.locator(action).click();
        await frame.locator(dialog + "[open]").waitFor();
        await frame.locator(close).click();
      }
      for (const id of ["#ecus-clearance", "#signed-handover", "#receipt", "#hq-price", "#bill-import input[type=file]"]) {
        assert.equal(await frame.locator(id).count(), 1);
      }
      for (const [action, dialog, close] of [["#tracking-status", "#editor", "#cancel"],
        ["#awb-action", "#editor", "#cancel"], ["#receipt-open", "#receipt", "#receipt-close"]]) {
        await open(frame.locator(action), dialog, close);
      }
      await open(frame.getByRole("button", {name: "Tạo đợt giao hàng", exact: true}), "#delivery", "#delivery-cancel");
      if (width === 1920) {
        await frame.locator("#receipt-open").click();
        await frame.locator("#receipt-delivered").click();
        await frame.locator("#receipt[open]").waitFor({state: "hidden"});
        await frame.locator("#notice").filter({hasText: "Đã chuyển PO NCC"}).waitFor();
        console.log("Tracking delivery confirmed from the receipt dialog");
      }
      await frame.locator("#filter").evaluate((input, query) => { input.value = query; }, tag + "-KH");
      await frame.locator("#refresh").click();
      await selectRow("po_no", tag + "-KH", true);
      await open(frame.locator("#bbgh-signed"), "#signed-handover", "#signed-close");
      await frame.locator("#view").selectOption("ecus");
      await selectRow("decl_no", process.env.APL_TEST_DECLARATION);
      await open(frame.locator("#ecus-release-action"), "#ecus-clearance", "#ecus-release-close");
      await frame.locator("#filter").evaluate((input, query) => { input.value = query; }, tag);
      await frame.locator("#view").selectOption("shipments");
      await open(frame.locator("#primary").filter({hasText: "Tạo kiện"}), "#shipment", "#shipment-close");
    } else {
      await open(frame.locator("#primary").filter({hasText: "Tạo dự án"}), "#editor", "#cancel");
      await selectRow("project_key", process.env.APL_TEST_TAG);
      await frame.locator("#primary").filter({hasText: "Mở dự án"}).click();
      await open(frame.locator("#primary").filter({hasText: "Nhận hàng mới"}), "#editor", "#cancel");
      for (const [action, dialog, close] of [["#excel-action", "#excel", "#excel-cancel"],
        ["#ocr-action", "#ocr", "#ocr-cancel"], ["#dossier-action", "#dossier", "#dossier-close"]]) {
        await open(frame.locator(action), dialog, close);
      }
    }
    assert.deepEqual(errors, []);
    console.log(tab + " " + width + "×" + height + ": authenticated iframe, no outer overflow or console errors");
    await page.close();
  }
  }
} finally {
  await browser.close();
}


