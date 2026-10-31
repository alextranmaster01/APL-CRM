// So web (quoteCalc.ts / quoteRecs.ts) với Streamlit (cases.json do py_side.py sinh): cùng đầu vào -> cùng số tiền, cùng cảnh báo, cùng payload DB.
// node tests-parity/run.mjs <cases.json> <out_web_recs.json>
import fs from "fs"; import path from "path"; import { createRequire } from "module";
const here = path.dirname(new URL(import.meta.url).pathname), web = path.join(here, "..", "web"), req = createRequire(path.join(web, "package.json"));
const ts = req("typescript"), out = fs.mkdtempSync("/tmp/parity-");
for (const f of ["num", "quoteCalc", "quoteRecs"]) {
  const src = fs.readFileSync(path.join(web, "lib", f + ".ts"), "utf8");
  fs.writeFileSync(path.join(out, f + ".js"), ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText);
}
const R = createRequire(path.join(out, "x.js")), Q = R("./quoteCalc.js"), QR = R("./quoteRecs.js");
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const MONEY = { "Q'ty": "qty", "Buying price(RMB)": "rmb", "Exchange rate": "rate", "Buying price(VND)": "buy", "AP price(VND)": "ap", "Unit price(VND)": "unit",
  "Total buying price(VND)": "btotal", "AP total price(VND)": "aptotal", "Total price(VND)": "total", GAP: "gap", "End user(%)": "endV", "Buyer(%)": "buyerV",
  "Import tax(%)": "taxV", VAT: "vatV", "Management fee(%)": "mgmtV", Transportation: "ship", "Payback(%)": "payV", "Profit(VND)": "profit" };
const near = (a, b) => Math.abs(Number(a) - Number(b)) <= 1e-6 * Math.max(1, Math.abs(Number(a)), Math.abs(Number(b)));
const wset = (s) => String(s ?? "").split("|").map((x) => x.trim()).filter((x) => x && !x.startsWith("⚠️ Công thức vòng") && !x.startsWith("⚠️ Công thức không hợp lệ")).sort().join(" | ");
let fails = 0, n = 0, skipped = 0; const err = (c, m) => { if (fails++ < 25) console.log(`✗ ca ${c}: ${m}`); };
const webRecs = [];
cases.forEach((cs, ci) => {
  const lines = cs.lines.map((l) => ({ ...l })), act = lines.filter(QR.rowActive);
  if (act.length !== cs.rows.length) return err(ci, `số dòng ${act.length} ≠ ${cs.rows.length}`);
  const recs = QR.quoteRecords({ customer: "ACME", quoteNo: "Q", entity: "", warranty: "", params: cs.params, lines, service: false, custCode: "KH01" }, "demo", "h1", "2026-11-01");
  webRecs.push(recs.map(({ _bad, ...r }) => r));
  act.forEach((l, i) => {
    n++; const py = cs.rows[i], c = Q.calcLine(l, cs.params);
    if (!!py.__formula_error !== c.bad) return err(ci, `dòng ${i} lỗi công thức: py=${py.__formula_error} web=${c.bad} ${JSON.stringify(l)}`);
    if (py.__formula_error) { skipped++; return; }   // cả 2 cùng khóa Lưu -> không so số
    for (const [col, k] of Object.entries(MONEY)) if (!near(py[col], c[k])) err(ci, `dòng ${i} ${col}: py=${py[col]} web=${c[k]} ${JSON.stringify(l)} ${JSON.stringify(cs.params)}`);
    if (String(py["Profit(%)"]) !== Q.pctStr(c.pct)) err(ci, `dòng ${i} Profit(%) py=${py["Profit(%)"]} web=${c.pct.toFixed(2)}%`);
    if (wset(py["Cảnh báo"]) !== wset(c.warn.join(" | "))) err(ci, `dòng ${i} cảnh báo py="${py["Cảnh báo"]}" web="${c.warn.join(" | ")}"`);
    const pr = cs.recs[i], wr = recs[i];
    for (const k of Object.keys(pr)) if (k !== "config_data" && !(k in wr)) err(ci, `payload thiếu cột ${k}`);
    for (const k of Object.keys(wr)) if (k !== "_bad" && !(k in pr)) err(ci, `payload thừa cột ${k}`);
    for (const k of Object.keys(pr)) if (k !== "config_data" && k in wr && (typeof pr[k] === "number" ? !near(pr[k], wr[k]) : String(pr[k]) !== String(wr[k]))) err(ci, `dòng ${i} payload ${k}: py=${pr[k]} web=${wr[k]}`);
  });
  if (cs.rows.some((r) => r.__formula_error)) return;
  const wrecs = webRecs[webRecs.length - 1];
  // plan_quote_save: web đọc bản Streamlit đã lưu
  const prev = cs.recs.map((r) => ({ ...r, quote_no: "Q" }));
  const same = QR.planSave("Q", "ACME", wrecs, prev), chg = wrecs.map((r, j) => (j ? r : { ...r, unit_price: r.unit_price + 1000 }));
  if (JSON.stringify(same) !== JSON.stringify(cs.plan_same)) err(ci, `planSave giống hệt: py=${cs.plan_same} web=${same}`);
  if (JSON.stringify(QR.planSave("Q", "ACME", chg, prev)) !== JSON.stringify(cs.plan_rev)) err(ci, `planSave đổi giá: py=${cs.plan_rev}`);
  if (JSON.stringify(QR.planSave("Q", "ACME", wrecs, [])) !== JSON.stringify(cs.plan_new)) err(ci, `planSave mới: py=${cs.plan_new}`);
});
fs.writeFileSync(process.argv[3], JSON.stringify(webRecs));
console.log(`${cases.length} báo giá, ${n} dòng (${skipped} dòng cùng báo lỗi công thức) – ${fails ? fails + " LỆCH" : "KHỚP 100%"}`);
process.exit(fails ? 1 : 0);
