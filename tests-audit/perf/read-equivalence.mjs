// So JSON thật của các hàm trước/sau; Supabase giả có phân trang và ghi trong RAM.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, "../..");
const req = createRequire(path.join(root, "web/package.json")), ts = req("typescript");
const hashes = JSON.parse(fs.readFileSync(path.join(here, "baseline-hashes.json"), "utf8"));
const compiled = new Map();
const fixed = Date.parse("2026-11-13T03:00:00Z");
class Clock extends Date {
  constructor(...args) { super(...(args.length ? args : [fixed])); }
  static now() { return fixed; }
}
const json = (x) => JSON.stringify(x);
const clone = (x) => structuredClone(x);
const user = { username: "audit", role: "Kế toán", full_name: "Audit" };

function source(name, before) {
  let src = fs.readFileSync(path.join(root, "web/lib", name + ".ts"), "utf8");
  if (!before) return src;
  if (name === "db") return fs.readFileSync(path.join(here, "baseline-db.ts"), "utf8");
  if (hashes[name]) {
    src = src.replace("fetchAll, fetchOne, MOCK", "fetchAll, MOCK")
      .replaceAll('await fetchOne("crm_payments", id)', '(await fetchAll("crm_payments")).find((r) => Number(r.id) === id)')
      .replace('return await fetchOne(TABLE[kind], id);', 'return (await fetchAll(TABLE[kind])).find((r) => Number(r.id) === id) ?? null;')
      .replace('await fetchOne(SUP_PAY, id)', '(await fetchAll(SUP_PAY)).find((r) => Number(r.id) === id)');
    assert.equal(crypto.createHash("sha256").update(src).digest("hex"), hashes[name], `Bản gốc ${name} phải khớp ZIP`);
  }
  return src;
}

function runtime({ before = false, mock = false, data = {}, delay = 0, off = false } = {}) {
  const tables = clone(data), modules = new Map(), log = [], writes = [];
  let fail = false;
  const stats = { queries: 0, rows: 0, bytes: 0 };
  const transport = async (_url, init) => { assert.equal(init.cache, "no-store"); return {}; };
  function createClient(_url, _key, config) {
    return { from(table) {
      let cols = "*", filters = [], start = 0, end = Infinity, op = "select", payload;
      const q = {
        select(c = "*") { cols = c; return q; },
        eq(c, v) { filters.push([c, v]); return q; },
        is(c, v) { filters.push([c, v]); return q; },
        ilike(c, v) { filters.push([c, v]); return q; },
        range(a, b) { start = a; end = b; return q; },
        limit(n) { end = n - 1; return q; },
        update(p) { op = "update"; payload = p; return q; },
        insert(p) { op = "insert"; payload = p; return q; },
        delete() { op = "delete"; return q; },
        async then(resolve, reject) {
          try {
            if (delay) await new Promise((r) => setTimeout(r, delay));
            const rows = tables[table] ?? [], match = (r) => filters.every(([c, v]) => v == null ? r[c] == null : String(r[c]) === String(v));
            if (op !== "select") {
              writes.push({ table, op, payload: clone(payload), filters: clone(filters) });
              if (op === "insert") tables[table] = [...rows, ...(Array.isArray(payload) ? payload : [payload])];
              if (op === "update") for (const r of rows.filter(match)) Object.assign(r, payload);
              if (op === "delete") tables[table] = rows.filter((r) => !match(r));
              // Đi qua transport thật trong db.ts để kiểm chứng vô hiệu cache sau ghi.
              if (config.global?.fetch) await config.global.fetch("https://mock.invalid/" + table, { method: op === "delete" ? "DELETE" : "POST" });
              return resolve({ data: [], error: null });
            }
            stats.queries++; log.push({ table, cols, filters, start });
            if (fail) { fail = false; return resolve({ data: null, error: { message: "lỗi mạng giả" } }); }
            let result = rows.filter(match).slice(start, end + 1);
            if (cols !== "*") result = result.map((r) => Object.fromEntries(cols.split(",").map((c) => [c.trim(), r[c.trim()]])));
            // Chi phí chuyển JSON được đo ở cả hai phía giống nhau.
            const wire = json(result); stats.rows += result.length; stats.bytes += Buffer.byteLength(wire);
            return resolve({ data: JSON.parse(wire), error: null });
          } catch (e) { return reject(e); }
        },
      };
      return q;
    } };
  }
  function load(name) {
    if (modules.has(name)) return modules.get(name).exports;
    const m = { exports: {} }; modules.set(name, m);
    const src = source(name, before), key = name + src;
    if (!compiled.has(key)) compiled.set(key, ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText);
    const localRequire = (id) => {
      if (id === "server-only") return {};
      if (id === "@supabase/supabase-js") return { createClient };
      // Ngoài RSC React không memo; phạm vi request được mở bằng withReadCache của db thật.
      if (id === "react") return { cache: (fn) => fn };
      if (id.startsWith("./")) return load(id.slice(2));
      return req(id);
    };
    vm.runInNewContext(compiled.get(key), { require: localRequire, module: m, exports: m.exports,
      process: { env: { MOCK: mock ? "1" : "0", SUPABASE_URL: "https://mock.invalid", SUPABASE_KEY: "mock", CRM_READ_OPTIMIZATIONS: off ? "0" : "1" } },
      Date: Clock, Buffer, Request, fetch: transport, structuredClone, console, setTimeout }, { filename: name + ".ts" });
    return m.exports;
  }
  const db = load("db");
  return { db, load, stats, log, writes, tables, failNext() { fail = true; }, scope: (fn) => db.withReadCache ? db.withReadCache(fn) : fn() };
}

function fixture(n = 2505) {
  return {
    crm_payments: Array.from({ length: n }, (_, i) => ({ id: i + 1, po_no: i % 2 ? " po-1 " : "PO-1", partner: i % 3 ? " KH " : "KH",
      amount: [0, -500, 12345, ""][i % 4], currency: ["VND", "USD", "RMB"][i % 3], invoice_no: i % 4 ? "HD1" : "",
      eta_payment: i % 2 ? "01/11/2026" : "20/11/2026", delivered_date: "30/11/2026", payment_date: "01/11/2026",
      payment_status: ["Đợi xuất hóa đơn", "Đợi thanh toán", "Đã nhận thanh toán"][i % 3], source: i % 9 ? "" : "giao gấp", extra: "x".repeat(100) })),
    crm_documents: [{ id: 1, po_no: "PO-1; po-2", doc_type: "Hóa đơn GTGT", doc_no: "HD1", deleted: " Y " },
      { id: 2, po_no: "po-1", doc_type: "Biên bản giao hàng", purged: "" }],
    crm_customers: [{ id: 1, short_name: " KH ", payment_term: "NET 45" }],
    crm_tracking: [{ id: 1, po_no: "po-1-ncc", order_type: "NCC", status: "Arrived" }],
    db_supplier_orders: [{ id: 1, po_number: "PO-1-NCC", customer_po: " po-1 " }],
    crm_supplier_payments: [0, -1, 1, 2].map((x) => ({ id: x, amount_fc: x * 10, amount_vnd_est: x * 10000, currency: x % 2 ? "RMB" : "VND", due_date: "01/11/2026", status: "Chờ trả", supplier_po: "PO-NCC" })),
  };
}
const results = {};
async function check(name, fn) { await fn(); results[name] = true; }
const outcome = async (fn) => { try { return { value: await fn() }; } catch (e) { return { error: e.message }; } };
async function page(r) {
  const inv = r.load("invoices");
  return r.scope(async () => [await inv.invoices(), await inv.waiting(), await inv.urgentWait(), await inv.dueDate("KH", new Clock()), await r.load("supPay").supPay()]);
}

await check("outputs", async () => {
  for (const data of [{}, fixture(0), fixture(1001)]) {
    const a = runtime({ before: true, data }), b = runtime({ data });
    assert.equal(json(await page(b)), json(await page(a)));
    for (const kind of ["payment", "tracking"]) for (const id of [0, -1, 1, 2, 1001, 9999, NaN, Infinity])
      assert.equal(json(await b.load("progress").loadTarget(kind, id)), json(await a.load("progress").loadTarget(kind, id)));
  }
});
await check("writes", async () => {
  for (const id of [0, -1, 1, 2, 3, 9999]) for (const amount of [0, -1, 12345, ""]) {
    const a = runtime({ before: true, data: fixture(4) }), b = runtime({ data: fixture(4) });
    for (const r of [a, b]) {
      const inv = r.load("invoices"), sup = r.load("supPay");
      r.answers = await r.scope(async () => [
        await outcome(() => inv.markPaid(user, id, "2020-01-01")),
        await outcome(() => inv.savePayment(user, id, "", "2026-11-30", "Đợi xuất hóa đơn", "", [])),
        await outcome(() => sup.savePay(user, id, { due: "2020-01-01", paid: "2019-01-01", vnd: amount, unc: "UNC" })),
      ]);
    }
    assert.equal(json(b.answers), json(a.answers)); assert.equal(json(b.writes), json(a.writes)); assert.equal(json(b.tables), json(a.tables));
  }
});
await check("pagination", async () => {
  for (const n of [0, 999, 1000, 1001, 2505]) {
    const r = runtime({ data: { x: Array.from({ length: n }, (_, i) => ({ id: i, group: "x", amount: i })) } });
    assert.equal((await r.db.fetchAll("x")).length, n);
    assert.equal((await r.db.fetchWhere("x", "group", "x", "id,amount")).length, n);
    assert.equal(json(await r.db.fetchOne("x", 1000)), json(n > 1000 ? { id: 1000, group: "x", amount: 1000 } : null));
  }
});
await check("request_isolation", async () => {
  const r = runtime({ data: fixture() });
  const base = r.stats.queries;
  await r.scope(async () => {
    const [a, b] = await Promise.all([r.db.fetchAll("crm_payments"), r.db.fetchAll("crm_payments")]);
    assert.equal(r.stats.queries - base, 3);
    a.reverse(); a[0].amount = 999;
    assert.equal(json(await r.db.fetchAll("crm_payments")), json(b));
  });
  const q = r.stats.queries;
  await Promise.all([r.scope(() => r.db.fetchAll("crm_payments")), r.scope(() => r.db.fetchAll("crm_payments"))]);
  assert.equal(r.stats.queries - q, 6);
  await r.scope(async () => {
    await r.db.fetchAll("crm_payments", "id"); const q2 = r.stats.queries;
    assert.ok((await r.db.fetchAll("crm_payments"))[0].partner); assert.equal(r.stats.queries - q2, 3);
  });
});
await check("edit_cancel", async () => {
  const r = runtime({ data: fixture(3) });
  await r.scope(async () => {
    assert.equal((await r.db.fetchOne("crm_payments", 1)).amount, 0);
    const client = r.db.writeDb();
    await client.from("crm_payments").update({ amount: -10 }).eq("id", 1);
    assert.equal((await r.db.fetchOne("crm_payments", 1)).amount, -10);
    await client.from("crm_payments").delete().eq("id", 1);
    assert.equal(await r.db.fetchOne("crm_payments", 1), null);
    assert.equal((await r.db.fetchAll("crm_payments")).length, 2);
  });
});
await check("retry", async () => {
  const r = runtime({ data: fixture(3) });
  await r.scope(async () => {
    r.failNext(); await assert.rejects(r.db.fetchAll("crm_payments"), /lỗi mạng giả/);
    assert.equal((await r.db.fetchAll("crm_payments")).length, 3);
    r.failNext(); await assert.rejects(r.db.fetchWhere("crm_payments", "id", 1), /lỗi mạng giả/);
    assert.equal((await r.db.fetchOne("crm_payments", 1)).id, 1);
  });
});
await check("mock_and_off", async () => {
  const a = runtime({ before: true, mock: true }), b = runtime({ mock: true });
  assert.equal(json(await page(a)), json(await page(b)));
  for (const id of [0, -1, 1, 2, NaN, Infinity]) assert.equal(json(await b.load("progress").loadTarget("payment", id)), json(await a.load("progress").loadTarget("payment", id)));
  const r = runtime({ data: fixture(1001), off: true });
  await r.scope(async () => { await r.db.fetchAll("crm_payments"); await r.db.fetchAll("crm_payments"); await r.db.fetchOne("crm_payments", 1); });
  assert.equal(r.stats.queries, 6);
});

if (process.argv.includes("--measure")) {
  const measure = async (before, lookup) => {
    const times = []; let stats;
    for (let i = 0; i < 7; i++) {
      const r = runtime({ before, data: fixture(), delay: 3 });
      // Nạp và biên dịch trước khi bấm đồng hồ; đo riêng đường đọc dữ liệu.
      r.load("invoices"); r.load("supPay"); r.load("progress");
      const t = performance.now();
      if (lookup) await r.load("progress").loadTarget("payment", 2505); else await page(r);
      times.push(performance.now() - t); stats = r.stats;
    }
    return { median_ms: +times.sort((a, b) => a - b)[3].toFixed(2), ...stats };
  };
  results.measurement = { data: "2505 phiếu; Supabase giả, 3 ms/lượt; trung vị 7 lần; không đo DB thật", node: process.version,
    page: { before: await measure(true, false), after: await measure(false, false) }, lookup: { before: await measure(true, true), after: await measure(false, true) } };
  assert.ok(results.measurement.page.after.queries < results.measurement.page.before.queries);
  assert.ok(results.measurement.lookup.after.rows < results.measurement.lookup.before.rows);
  fs.writeFileSync(path.join(here, "results.json"), JSON.stringify(results.measurement, null, 2) + "\n");
}
console.log(JSON.stringify(results));
