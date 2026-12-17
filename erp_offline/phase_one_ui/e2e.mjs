import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const { APL_TEST_TOKEN: token, APL_TEST_TAG: tag, APL_TEST_SKU_ID: skuId } = process.env;
const origin = "http://127.0.0.1:8009";
const authorization = { Authorization: "Bearer " + token };
const browser = await chromium.launch({
  executablePath: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  headless: true, args: ["--disable-gpu"],
});
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const issues = [];
  const assets = new Set();
  page.on("pageerror", error => issues.push(error.message));
  page.on("console", message => { if (message.type() === "error" && !message.text().includes("status of 409")) issues.push(message.text()); });
  page.on("response", response => {
    const url = new URL(response.url());
    if (url.origin === origin && /\.(js|css|woff2)$/.test(url.pathname)) {
      if (!response.ok() && response.status() !== 304) issues.push(url.pathname + " " + response.status());
      else assets.add(url.pathname);
    }
  });
  async function open(tab) {
    const response = await page.goto(origin + "/grid/phase-one/?embed=1&tab=" + tab + "#session=" + token);
    assert.equal(response.status(), 200);
    await page.getByRole("textbox", { name:"Tìm trong bảng" }).fill(tag);
    await page.getByRole("row").filter({ hasText: tag }).first().waitFor();
    assert.equal(await page.locator(".top").isVisible(), false);
    assert.equal(await page.locator(".shell").evaluate(el => getComputedStyle(el).backgroundColor), "rgb(15, 23, 42)");
    const geometry = await page.locator(".shell").evaluate(el => {
      const r = el.getBoundingClientRect();
      return [r.x, r.y, r.width, r.height, document.body.scrollHeight];
    });
    assert.deepEqual(geometry, [0, 0, 1280, 800, 800]);
    await page.getByRole("textbox", { name:"Tìm trong bảng" }).fill(tag);
    await page.waitForFunction(value => [...document.querySelectorAll(".ag-center-cols-container .ag-row")].every(
      row => row.textContent.includes(value)), tag);
    assert.ok(await page.locator(".ag-center-cols-container .ag-row").count() >= 1);
    assert.equal(await page.locator(".hdr .primary").count(), 1);
    assert.equal(await page.locator(".hdr .primary").innerText(), "+ Thêm mới");
    assert.ok(await page.locator('.ag-pinned-left-header [col-id="sku"]').count());
    assert.ok(await page.locator(".ag-pinned-left-cols-container .ag-selection-checkbox").count());
    console.log(tab + ": HTTP 200, AG Grid data, exact frame/theme and filtering");
  }
  async function openImport(filename, button) {
    await page.getByRole("button", { name:"Thao tác khác" }).click();
    await page.getByRole("button", { name:button }).click();
    await page.locator('input[type="file"]').setInputFiles(filename);
    await page.getByRole("button", { name:"Xem trước Excel" }).click();
    await page.locator(".phase-preview .ag-row").first().waitFor();
    await page.getByRole("button", { name:"Hủy", exact:true }).click();
  }
  if (!process.env.APL_TEST_EMBED_ONLY) {
  await open("inventory");
  assert.ok(await page.getByRole("columnheader", { name:"Tên hàng" }).count());
  await openImport(process.env.APL_TEST_STOCK_FILE, "Import / Thay tồn MISA");
  console.log("Inventory Excel preview: 200 and rows rendered");

  await open("master");
  await page.locator(".ag-selection-checkbox").first().click();
  await page.getByRole("button", { name:"Sửa dòng", exact:true }).click();
  let dialog = page.getByRole("dialog");
  await dialog.getByLabel("Tên hàng", { exact:true }).fill("Tên SKU sau khi sửa");
  await dialog.getByRole("button", { name:"Lưu thay đổi" }).click();
  await page.getByText("Đã lưu thay đổi.", { exact:true }).waitFor();
  assert.ok((await page.request.get(origin + "/api/master/skus/" + skuId, { headers: authorization })).ok());
  await page.locator(".ag-selection-checkbox").first().click();
  await page.getByRole("button", { name:"Sửa dòng", exact:true }).click();
  dialog = page.getByRole("dialog");
  const api = origin + "/api/master/skus/" + skuId;
  const current = await (await page.request.get(api, { headers: authorization })).json();
  const external = await page.request.patch(api, { headers: authorization, data: { xmin: String(current.xmin), item_name: "Cập nhật đồng thời" } });
  assert.equal(external.status(), 200);
  await dialog.getByLabel("Tên hàng", { exact:true }).fill("Phiên bản cũ");
  await dialog.getByRole("button", { name:"Lưu thay đổi" }).click();
  await page.getByRole("button", { name:"Tải lại dòng mới nhất" }).click();
  await page.getByText("Đã tải bản mới nhất từ hệ thống.", { exact:true }).waitFor();
  await openImport(process.env.APL_TEST_PARTNER_FILE, "Đồng bộ đối tác MISA");
  console.log("Master: selection, save, conflict banner/reload and Excel preview");
  assert.ok([...assets].some(path => path.endsWith(".js")));
  assert.ok([...assets].some(path => path.endsWith(".css")));
  assert.deepEqual(issues, []);
  console.log("Static JS/CSS loaded, zero console errors");

  }
  const st = await browser.newPage({ viewport: { width:1280, height:800 } });
  for (const [name, tab] of [["Kho hàng", "inventory"], ["Master data", "master"]]) {
    await st.goto("http://127.0.0.1:8519/?p=" + encodeURIComponent(name) + "&s=" + token);
    const iframe = st.locator('iframe[src*="tab=' + tab + '"]');
    const login = st.getByRole("button", { name:"Đăng nhập", exact:true });
    await iframe.or(login).first().waitFor({ timeout:35000 });
    if (await login.isVisible()) {
      await st.getByLabel("Tên đăng nhập", { exact:true }).fill(tag);
      await st.getByLabel("Mật khẩu", { exact:true }).fill(token);
      await login.click();
    }
    try {
      await iframe.waitFor({ timeout:35000 });
    } catch (error) {
      console.error("Streamlit diagnosis:", JSON.stringify(await st.evaluate(() => ({
        title: document.title,
        text: document.body.innerText.slice(0, 1200),
        frames: [...document.querySelectorAll("iframe")].map(frame => ({
          title: frame.title, path: new URL(frame.src, location.href).pathname,
        })),
      }))));
      throw error;
    }
    const frame = iframe.contentFrame();
    await frame.locator(".ag-row").first().waitFor({ timeout:60000 });
    const box = await iframe.boundingBox();
    assert.ok(box.width >= 1000 && box.height <= 800 && box.height >= 550, JSON.stringify(box));
    assert.ok(box.y + box.height <= 801, JSON.stringify(box));
    assert.ok(await frame.locator("body").evaluate(el => el.scrollHeight === el.clientHeight));
    const {gap, header} = await iframe.evaluate(el => {
      const top = document.querySelector(".st-key-crm_header").getBoundingClientRect();
      return {gap:Math.round(el.getBoundingClientRect().top - top.bottom), header:top.toJSON()};
    });
    console.log(name + ": Streamlit iframe authenticated, header gap " + gap + " px");
    if (Math.abs(gap) > 4) {
      console.log(JSON.stringify(await iframe.evaluate(el => {
        const describe = node => {
          const r = node.getBoundingClientRect(), css = getComputedStyle(node);
          return [node.tagName, node.dataset.testid, node.className, r.y, r.height, css.gap, css.margin, css.padding];
        };
        const ancestry = [];
        for (let node=el; node && ancestry.length<5; node=node.parentElement) {
          ancestry.push({element: describe(node), siblings:[...node.parentElement.children].map(describe).slice(-18)});
        }
        return ancestry;
      })));
    }
    assert.ok(Math.abs(gap) <= 4, JSON.stringify({ box, header, gap }));
    if (tab === "inventory") {
      await frame.getByRole("button", { name:"Thao tác khác" }).click();
      await frame.getByRole("button", { name:"Nhập / Xuất kho", exact:true }).click();
      await st.getByRole("heading", { name:"Nhập/Xuất", exact:true }).waitFor({ timeout:60000 });
    } else {
      await frame.getByRole("button", { name:"+ Thêm mới", exact:true }).click();
      await st.getByRole("textbox", { name:"Tên hàng chuẩn *", exact:true }).waitFor({ timeout:60000 });
    }
    await st.getByRole("button", { name:"Quay lại Web Grid" }).waitFor({ timeout:60000 });
    await st.getByRole("button", { name:"Quay lại Web Grid" }).click();
    await frame.locator(".ag-row").first().waitFor({ timeout:60000 });
  }
} finally {
  await browser.close();
}

