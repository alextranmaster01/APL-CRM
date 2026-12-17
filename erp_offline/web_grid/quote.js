/* Tab Báo giá – lưới kiểu Excel. Mỗi lần sửa ô: gửi bảng lên /api/quote/calculate (quote_calculate + estimate_after_tax gốc). */
(() => {
  const PRICE_VARS = ["Q'ty", "Buying price(RMB)", "Exchange rate", "Buying price(VND)", "AP price(VND)", "Unit price(VND)", "Nego price(VND)"];
  const LINE_PCT = { end: "End user %", buy: "Buyer %", mgmt: "Quản lý %", pay: "Payback %", trans: "Ship/dòng", tax: "Thuế NK %", vat: "VAT %", hqm: "Lãi khai HQ %", vatr: "VAT khấu trừ %" };
  const TEXT_IN = ["Item code", "Item name", "Specs", "Loại hàng", "ĐVT", "Supplier", "Leadtime", "Remark", "English name for customs", "Tên VAT"];
  const HQ_DEFAULT = { hqm: 5, vatr: 0 };
  let applied = null;          // params đang áp (như profile "Apply chi phí" của tab gốc)
  let grid, busy = 0, pending = false;

  const inp = (field, title, w, extra) => Object.assign({ title, field, width: w, editor: "input" }, extra || {});
  const num = (field, title, w, extra) => Object.assign({ title, field, width: w, hozAlign: "right", cssClass: "num", editor: fxEditor, formatter: money }, extra || {});
  const calc = (field, title, w, extra) => Object.assign({ title, field, width: w, hozAlign: "right", cssClass: "num calc", formatter: money, editable: false }, extra || {});
  const pct = (field, title, extra) => Object.assign({ title, field, width: 70, hozAlign: "right", cssClass: "num", editor: "input", formatter: dec }, extra || {});
  const wrapped = { cssClass: "quote-wrap", variableHeight: true, resizable: false };
  const lineCostColumns = [
    pct("Payback %", "Payback %"),
    pct("Ship/dòng", "Ship/dòng", { formatter: money }),
    pct("Thuế NK %", "NK %"),
    pct("VAT %", "VAT %"),
    pct("Lãi khai HQ %", "Lãi khai HQ %"),
    pct("VAT khấu trừ %", "VAT KT %"),
  ];

  const imgFmt = cell => { const v = String(cell.getValue() || ""); if (!/^https?:/i.test(v)) return "";
    const m = /(?:thumbnail\?id=|[?&]id=|\/file\/d\/|\/d\/)([A-Za-z0-9_-]{20,})/.exec(v);
    const src = m ? `https://drive.google.com/thumbnail?id=${m[1]}&sz=w200` : v;
    return `<a href="${v}" target="_blank"><img class="thumb" src="${src}" loading="lazy"></a>`; };

  function columns() {
    const nego = $("#q-nego").checked, remark = $("#q-remark").checked, image = $("#q-image").checked, tndn = citMode().cit_on_sales || citMode().cit_on_profit;
    const target = $("#q-target-on").checked, repl = $("#q-repl").checked;
    const PRODUCT_CATS = ["Machine", "Spare part", "Service", "Solution", "Consumable", "Khác"];   // PRODUCT_CATS gốc (streamlit_app.py:4415)
    const UNIT_OPTS = ["EA", "PCS", "SET", "PACK", "BOX", "ROLL", "PAIR", "LOT", "M", "KG", "L", "SHEET", "CARTON", "UNIT"];   // UNIT_OPTS gốc (:5981)
    return fitCols([
      { rowHandle: true, formatter: "handle", headerSort: false, frozen: true, width: 28, minWidth: 28, resizable: false, cssClass: "drag", title: "" },
      { title: "☑", field: "__sel", width: 34, minWidth: 34, frozen: true, hozAlign: "center", cssClass: "selcol", formatter: "tickCross",
        formatterParams: { crossElement: false }, editable: false,
        cellClick: (e, cell) => { cell.getRow().update({ __sel: !cell.getValue() }); updateCtx(); } },
      { title: "No", field: "No", width: 46, editor: "input", frozen: true, hozAlign: "right", cssClass: "num" },
      inp("Item code", "Item code", 120, { frozen: true }),
      inp("Item name", "Tên hạng mục", 210, wrapped), inp("Specs", "Specs", 180, wrapped),
      num("Q'ty", "SL", 48, { formatter: dec }),
      inp("ĐVT", "ĐVT", 60, { editor: "list", editorParams: { values: UNIT_OPTS, autocomplete: true, freetext: true, listOnEmpty: true } }),
      num("Buying price(RMB)", "Giá vốn (ngoại tệ)", 125, { formatter: dec }),
      num("Unit price(VND)", "Đơn giá bán (VND)", 125),
      calc("Total price(VND)", "Thành tiền", 105),
      calc("Profit(VND)", "Lãi ròng", 100),
      inp("Supplier", "NCC", 120, { editor: "list", editorParams: { valuesLookup: () => SHARED.suppliers || [], autocomplete: true, freetext: true, listOnEmpty: true } }),
      ...($("#q-line-costs").checked ? lineCostColumns : []),
      ...(repl ? [inp("Tên quy đổi", "Tên quy đổi", 130)] : []),
      ...(image ? [{ title: "Image", field: "Image", width: 70, formatter: imgFmt, editor: "input" }] : []),
      inp("English name for customs", "English name for customs", 170), inp("Tên VAT", "Tên VAT", 150),
      num("Exchange rate", "Exchange rate", 80),
      num("Buying price(VND)", "Buying price (VND)", 105),
      ...(target ? [inp("Loại giá target", "Loại giá target", 130, { editor: "list", editorParams: { values: ["Giá mua mới", "Giá đang sửa"], listOnEmpty: true } }),
                    num("Giá target (VND)", "Giá target (VND)", 120)] : []),
      num("AP price(VND)", "AP price (VND)", 105),
      ...(nego ? [num("Nego price(VND)", "Nego price (VND)", 110)] : []),
      inp("Leadtime", "Leadtime", 80),
      ...(remark ? [inp("Remark", "Remark", 140)] : []),
      inp("Loại hàng", "Loại hàng", 100, { editor: "list", editorParams: { values: PRODUCT_CATS, autocomplete: true, freetext: true, listOnEmpty: true } }),
      { title: "Mã khách hàng", field: "Mã khách hàng", width: 100, editable: false, cssClass: "calc",
        formatter: () => (customerRec($("#q-customer").value.trim()) || {}).cust_code || "" },
      calc("Total buying price(rmb)", "Total buying price (RMB)", 100, { formatter: dec }),   // nhãn = QUOTE_SHEET_LABELS gốc (streamlit_app.py:9463)
      calc("Total buying price(VND)", "Total buying price (VND)", 115), calc("AP total price(VND)", "AP total price (VND)", 115),
      calc("GAP", "GAP", 95),
      calc("End user(%)", "End user (VND)", 95), calc("Buyer(%)", "Buyer (VND)", 95), calc("Import tax(%)", "Import tax (VND)", 95),
      calc("VAT", "VAT (VND)", 90), calc("Transportation", "Transportation (VND)", 95), calc("Management fee(%)", "Management fee (VND)", 95),
      calc("Payback(%)", "Payback (VND)", 95), ...(tndn ? [calc("TNDN(VND)", "TNDN (VND)", 95)] : []),
      { title: "Profit (%)", field: "Profit(%)", width: 70, hozAlign: "right", cssClass: "num calc" },
      { title: "Cảnh báo", field: "Cảnh báo", width: 380, cssClass: "warn", formatter: warnFmt, tooltip: true,
        cellClick: (e, cell) => { if (BUYOPT[cell.getRow().getData()._rid]) openBuyOptions(); } },
      pct("End user %", "End user %"), pct("Buyer %", "Buyer %"), pct("Quản lý %", "Quản lý %"),
    ]);
  }
  const BUYOPT = {};   // _rid -> phương án giá mua cần xác nhận (⚖️) từ match_working_quote gốc

  function blankRows(n) { return Array.from({ length: n }, () => ({ _rid: newRid() })); }   // như bản gốc: ô SL để trống; quote_calculate gốc tự tính SL trống = 1

  /* Dòng có dữ liệu (như quote_row_active gốc: có mã/tên/specs/NCC hoặc ô giá khác 0) */
  function active(r) {
    if (["Item code", "Item name", "Specs", "SKU", "Supplier"].some(c => String(r[c] ?? "").trim())) return true;
    return PRICE_VARS.filter(c => c !== "Q'ty").some(c => { const v = r[c]; return (typeof v === "string" && v.trim().startsWith("=")) || (v !== null && v !== undefined && String(v).trim() !== "" && Number(v) !== 0 && String(v).trim() !== "0"); })
      || Object.keys(r.__formulas || {}).length > 0;
  }

  function citMode() {
    const service = $("#q-type").value === "service";
    const noInvoice = service && $("#q-invoice").value === "no";
    return { service, cit_on_sales: noInvoice, cit_on_profit: service && !noInvoice };
  }
  const nondeduct = () => $$("[data-nd]").filter(x => x.checked).map(x => x.dataset.nd);

  /* Đọc ô cấu hình bằng parse_number gốc (hiểu 500.000 / 12,5 / 1,5tr…) */
  async function readParams() {
    const els = $$("[data-p]"); const vals = els.map(e => e.value);
    const r = await api("/api/utils/parse-number", { values: vals, default: 0 });
    const p = {}; els.forEach((e, i) => { p[e.dataset.p] = r.values[i]; });
    els.forEach(e => { if ((e.dataset.p === "hqm" || e.dataset.p === "vatr") && !String(e.value).trim()) p[e.dataset.p] = HQ_DEFAULT[e.dataset.p]; });
    return p;
  }
  function liveParams() {
    const m = citMode();
    return Object.assign({}, applied, { cit: applied.cit, cit_on_sales: m.cit_on_sales, cit_on_profit: m.cit_on_profit,
      nego: $("#q-nego").checked, remark: $("#q-remark").checked, image: $("#q-image").checked, target_on: $("#q-target-on").checked, vat_out: $("#q-vat-on").checked ? Number($("#q-vat-rate").value) : 0 });
  }

  async function recalc() {
    if (!grid || !applied) return;
    if (busy) { pending = true; return; }
    busy++; pending = false;
    try {
      let all = grid.getData(); let rows = all.filter(active);
      const needFill = rows.filter(r => !r.__cf_try && (!String(r["English name for customs"] ?? "").trim() || !String(r["Tên VAT"] ?? "").trim() || !String(r.Leadtime ?? "").trim()));
      if (needFill.length) {   // customs_fill gốc: tên khai HQ / tên VAT theo mã hàng; Leadtime trống -> 2-4WKS (như tab gốc)
        try {
          const f = await api("/api/customs/fill", { rows: needFill });
          await grid.updateData(f.rows.map(x => Object.assign(x, { __cf_try: true })));
          rows = grid.getData().filter(active);
        } catch (_) {}
      }
      rows.forEach((r, i) => { if (!String(r.No ?? "").trim()) r.No = i + 1; });
      const params = liveParams();
      const res = await api("/api/quote/calculate", { rows, params, nondeduct: nondeduct(), target_pct: Number($("#q-target").value) || 15 });
      if (res.rows && res.rows.length) await grid.updateData(res.rows);   // bảng trống: không có gì để cập nhật
      renderSummary(res, rows.length);
      cfgSummary(); statusSoon(); updateChip(); saveDraftSoon();
    } catch (e) { toast("Lỗi tính: " + (e && e.message ? e.message : String(e)), true); }
    finally { busy--; if (pending) recalc(); }
  }
  const recalcSoon = debounce(recalc, 120);

  function renderSummary(res, n) {
    const s = res.summary || {}; const c = res.checks || {};
    const cell = (lab, v, pc) => `<div><small>${lab}</small><b class="${v < 0 ? "neg" : ""}">${pc ? fmt2.format(v || 0) + "%" : fmt0.format(v || 0)}</b></div>`;
    $("#q-summary").innerHTML = `<div><small>Số dòng</small><b>${n}</b></div>` + cell("Doanh số (VND)", s.revenue) + cell("Lãi trước thuế", s.pre) +
      cell("Thu nhập chịu thuế", s.taxable) + cell("Thuế TNDN ước tính", s.cit) + cell("Lãi sau thuế", s.after) + cell("% lãi sau thuế", s.after_pct, true);
    const w = [];
    if (c.ap_over_rows?.length) w.push(`🔴 Dòng ${c.ap_over_rows.join(", ")}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế. Kiểm tra lại AP.`);
    if (c.ap_missing_rows?.length) w.push(`⚠ Dòng ${c.ap_missing_rows.join(", ")}: chưa nhập AP, chưa tính được GAP.`);
    if (c.low_margin_rows?.length) w.push(`⚠️ Lãi thấp (${c.low_margin_rows.length}) – dòng ${c.low_margin_rows.join(", ")} dưới mục tiêu ${$("#q-target").value}%.`);
    $("#q-warns").innerHTML = w.map(x => `<div>${x}</div>`).join("");
  }

  /* Tóm tắt khung cấu hình (khi thu gọn) */
  function cfgSummary() {
    const p = applied || {}, m = citMode();
    $("#q-cfg-sum").textContent = [`Loại: ${m.service ? (m.cit_on_sales ? "Dịch vụ (không HĐ đầu vào)" : "Dịch vụ (có HĐ đầu vào)") : "Hàng mới"}`,
      `End user: ${p.end}%`, `Buyer: ${p.buy}%`, `Payback: ${p.pay}%`, `QL: ${p.mgmt}%`, `NK: ${p.tax}%`, `VAT: ${p.vat}%`,
      p.trans ? `Ship: ${fmt0.format(p.trans)}` : "", p.rate ? `Tỷ giá: ${fmt0.format(p.rate)}` : "", `TNDN: ${p.cit}%`, `Lãi: ${$("#q-target").value}%`,
      $("#q-nego").checked ? "Nego" : "", $("#q-vat-on").checked ? `VAT BG ${$("#q-vat-rate").value}%` : ""].filter(Boolean).join(" • ");
  }

  /* Duyệt báo giá lãi thấp (quote_approval gốc) -> huy hiệu + khoá nút Xuất như nút XUẤT gốc */
  let QSTAT = { can_send: true };
  async function refreshStatus() {
    try {
      const rows = grid.getData().filter(active);
      QSTAT = await api("/api/quote/status", { customer: $("#q-customer").value.trim(), quote_no: $("#q-no").value.trim(), user: QS.get("user") || localStorage.getItem("apl_user") || "", rows });
      const b = [];
      if (QSTAT.needs_approval) b.push(`<span class="badge ${QSTAT.status === "Đã duyệt" ? "ok" : QSTAT.status === "Từ chối" ? "bad" : "wait"}" title="Lãi ${fmt2.format(QSTAT.pct || 0)}% < ngưỡng ${QSTAT.min_pct}%">🟡 ${QSTAT.status || "Chờ duyệt"}</span>`);
      if (!QSTAT.can_send) b.push(`<span class="badge bad" title="${(QSTAT.message || "").replace(/"/g, "&quot;")}">🔒 Chưa được xuất</span>`);
      $("#q-badges").innerHTML = b.join(" ");
      ["#q-xlsx", "#q-pdf"].forEach(s => { $(s).disabled = !QSTAT.can_send; $(s).title = QSTAT.can_send ? "" : QSTAT.message; });
    } catch (_) {}
  }
  const statusSoon = debounce(refreshStatus, 600);

  /* Sửa ô: công thức '=...' ở cột giá -> __formulas (như công thức ô Excel của tab gốc) */
  function onEdited(cell) {
    const f = cell.getField(), row = cell.getRow(), d = row.getData(), v = cell.getValue();
    if (PRICE_VARS.includes(f)) {
      const forms = Object.assign({}, d.__formulas || {}); const upd = {};
      if (typeof v === "string" && v.trim().startsWith("=")) { forms[f] = v.trim(); if (f === "Unit price(VND)") upd.__explicit_unit_formula = true; }
      else { delete forms[f]; if (f === "Unit price(VND)") upd.__explicit_unit_formula = false; }
      upd.__formulas = forms; row.update(upd);
    }
    if (["Item code", "Item name", "Specs"].includes(f)) { row.update({ __matched: false }); autoMatchSoon(); }
    recalcSoon();
  }

  async function applyCosts() {
    try {
      applied = await readParams();
      const rows = grid.getData().filter(active);
      const upd = rows.map(r => {
        const u = { _rid: r._rid };
        for (const [k, col] of Object.entries(LINE_PCT)) u[col] = Number(applied[k]);
        if ("Buying price(RMB)" in r) {
          if (applied.rate > 0) { if (!String(r.__rate_before_global ?? "").trim()) u.__rate_before_global = r["Exchange rate"]; u["Exchange rate"] = applied.rate; }
          else if (String(r.__rate_before_global ?? "").trim()) u["Exchange rate"] = r.__rate_before_global;
        }
        return u;
      });
      await grid.updateData(upd);
      toast("Đã áp chi phí cho " + rows.length + " dòng");
      recalc();
    } catch (e) { toast("Lỗi cấu hình: " + e.message, true); }
  }

  function rebuildColumns() { grid.setColumns(columns()); recalcSoon(); }

  function newQuote() {
    Object.keys(BUYOPT).forEach(k => delete BUYOPT[k]); DRAFT.clear("quote");
    grid.setData(blankRows(5)); $("#q-no").value = ""; $("#q-customer").value = "";
    $("#q-summary").innerHTML = ""; $("#q-warns").innerHTML = "";
  }

  /* ---------- Mở báo giá cũ (crm_quotations_log) ---------- */
  let openGrid, openLoaded = false;
  async function openDialog() {
    $("#dlg-open").showModal();
    if (!openGrid) {
      openGrid = new Tabulator("#open-grid", { height: 420, layout: "fitColumns", placeholder: "Đang tải…",
        columns: [{ title: "Số báo giá", field: "quote_no", widthGrow: 3 }, { title: "Khách", field: "customer", widthGrow: 1 }, { title: "Ngày", field: "date", width: 100 }] });
      openGrid.on("rowClick", (e, row) => { $("#dlg-open").close(); loadQuote(row.getData()); });
      $("#open-search").addEventListener("input", e => {
        const k = e.target.value.trim().toLowerCase();
        openGrid.setFilter(k ? (d => (d.quote_no + " " + d.customer).toLowerCase().includes(k)) : null);
      });
    }
    if (!openLoaded) {
      const rows = await db("crm_quotations_log", { select: "quote_no,customer,date", order: "date.desc", limit: "20000" });
      const seen = new Set(), list = [];
      for (const r of rows) { const k = r.customer + "\u0000" + r.quote_no; if (r.quote_no && !seen.has(k)) { seen.add(k); list.push(r); } }
      openGrid.setData(list); openLoaded = true;
    }
  }

  async function loadQuote(q) {
    try {
      const ver = await api("/api/doc/version", { kind: "quote", customer: q.customer, number: q.quote_no });   // 30/11 chống ghi đè: phiên bản lúc mở
      const recs = await db("crm_quotations_log", { select: "config_data,customer,date,quote_no", quote_no: "eq." + q.quote_no, customer: "eq." + q.customer });
      const cfg = recs.map(r => parseJSON(r.config_data, {})).find(c => c && Array.isArray(c.full_data) && c.full_data.length);
      if (!cfg) throw new Error("Báo giá này không có bảng chi tiết (full_data)");
      const p = cfg.params || {};
      $$("[data-p]").forEach(e => { const k = e.dataset.p; if (k in p) e.value = k === "vat" ? String(Number(p[k]) >= 9 ? 10 : Number(p[k]) >= 7 ? 8 : 0) : String(p[k] ?? ""); });
      $$("[data-nd]").forEach(x => { x.checked = (cfg.nondeduct || ["GAP", "End user", "Buyer"]).includes(x.dataset.nd); });
      const service = cfg.quote_type === "service" || p.cit_on_profit || p.cit_on_sales;
      $("#q-type").value = service ? "service" : "new"; $("#q-invoice-wrap").hidden = !service;
      $("#q-invoice").value = p.cit_on_sales ? "no" : "yes";
      $("#q-nego").checked = !!p.nego; $("#q-remark").checked = !!p.remark; $("#q-image").checked = !!p.image;
      $("#q-target-on").checked = "target_on" in p ? !!p.target_on : cfg.full_data.some(r => Number(r["Giá target (VND)"]) > 0);   // như gốc streamlit_app.py:9565
      const vo = Number(p.vat_out || 0); $("#q-vat-on").checked = vo > 0; if (vo > 0) $("#q-vat-rate").value = vo >= 9 ? "10" : "8";
      if (cfg.entity) $("#q-entity").value = cfg.entity; if (cfg.warranty) $("#q-warranty").value = cfg.warranty;
      $("#q-no").value = q.quote_no; $("#q-customer").value = q.customer;
      if (recs[0]?.date) $("#q-date").value = String(recs[0].date).slice(0, 10);
      let rows = cfg.full_data.map(r => { const x = Object.assign({}, r); delete x.Select; x._rid = newRid(); return x; });
      if (rows.some(r => "List price(VND)" in r)) rows = (await api("/api/quote/nego/load", { rows })).rows;   // quote_nego_load gốc
      applied = await readParams();
      grid.setColumns(columns()); await grid.setData(rows.concat(blankRows(5)));
      rows.forEach(r => { r.__matched = true; });   // báo giá đã lưu: không tự khớp lại (dùng ⋯ Khớp lại toàn bảng khi cần)
      await grid.updateData(rows.map(r => ({ _rid: r._rid, __matched: true })));
      LOADED = { customer: q.customer, quote_no: q.quote_no, date: String(q.date || ""), version: ver.version || "" }; OCC.hide();
      toast(`Đã mở ${q.quote_no} (${rows.length} dòng)`); recalc();
    } catch (e) { toast("Không mở được báo giá: " + e.message, true, 6000); }
  }

  /* ---------- Báo giá đã lưu: 🏁 Kết quả Trúng / Trượt · 📋 Nhân bản · 🗑 Xoá (màn Lịch sử báo giá gốc) ---------- */
  let LOADED = null, OC = null, ocGrid;
  const me = () => QS.get("user") || localStorage.getItem("apl_user") || "";
  function curQuote() {
    const customer = $("#q-customer").value.trim(), quote_no = $("#q-no").value.trim();
    if (!customer || !quote_no) throw new Error("Mở báo giá đã lưu trước (⋯ › 📂 Mở báo giá cũ) hoặc nhập Khách + Số báo giá.");
    const date = LOADED && LOADED.customer === customer && LOADED.quote_no === quote_no ? LOADED.date : "";
    return { customer, quote_no, date, user: currentUser() };
  }
  async function openOutcome() {
    try {
      const q = curQuote(); OC = await api("/api/quote/outcomes", q); OC.q = q;
      $("#oc-title").textContent = `🏁 Kết quả báo giá ${OC.quote_no} · ${OC.customer} · ${OC.date}`;
      $("#oc-sum").textContent = `${OC.items.length} item · ✅ trúng ${OC.won} · ❌ trượt ${OC.lost} · ⏳ chờ PO ${OC.pending}`;
      $("#oc-reason").innerHTML = OC.lost_reasons.map(r => `<option>${r}</option>`).join("");
      $("#oc-reset-wrap").hidden = !OC.can_reset;
      $("#oc-qalock").hidden = !OC.qa_lock;
      $("#dlg-outcome").showModal();
      const data = OC.items.map(x => ({ ...x, sel: x.state === "pending", qpo: x.qty }));   // như gốc: tick sẵn item đang CHỜ
      if (!ocGrid) {
        ocGrid = new Tabulator("#oc-grid", { height: 340, layout: "fitColumns", index: "i", data,
          columns: [{ title: "☐", field: "sel", width: 44, hozAlign: "center", formatter: "tickCross", editor: true, headerSort: false },
            { title: "No", field: "no", width: 50 }, { title: "Item code", field: "code", widthGrow: 1 }, { title: "Item name", field: "name", widthGrow: 2 },
            { title: "Specs", field: "specs", widthGrow: 1 }, { title: "Q'ty PO", field: "qpo", width: 80, editor: "input", hozAlign: "right" },
            { title: "Trạng thái", field: "label", widthGrow: 2 }] });
      } else await ocGrid.setData(data);
    } catch (e) { toast(e.message, true, 7000); }
  }
  async function doOutcome(action) {
    try {
      const sel = ocGrid.getData().filter(r => r.sel);
      if (!sel.length) return toast("Chọn item trước.", true);
      const body = Object.assign({}, OC.q, { action, lines: sel.map(r => r.i) });
      if (action === "won") { body.po_no = $("#oc-po").value.trim(); body.qty = Object.fromEntries(sel.map(r => [r.i, r.qpo])); }
      if (action === "lost") { body.reason = $("#oc-reason").value; body.note = $("#oc-note").value.trim(); }
      if (action === "reset") { body.password = $("#oc-pw").value; }
      const r = await api("/api/quote/outcome", body);
      (r.messages || []).forEach(m => toast(m.text, m.kind === "error"));
      $("#oc-pw").value = ""; await openOutcome();
    } catch (e) { toast(e.message, true, 7000); }
  }
  function cloneQuote() {   // 📋 Nhân bản gốc: giữ bảng, khách, pháp nhân, bảo hành; bỏ số BG -> lưu = báo giá mới
    const no = $("#q-no").value.trim();
    if (!no) return toast("Mở báo giá đã lưu trước (⋯ › 📂 Mở báo giá cũ).", true);
    $("#q-no").value = ""; LOADED = null; statusSoon();
    toast(`Đã nhân bản ${no} thành báo giá mới – nhập / 🔢 số báo giá mới rồi 💾 Lưu.`, false, 6000);
  }
  async function openQDel() {
    try {
      const q = curQuote(); const o = await api("/api/quote/outcomes", q);
      if (!o.can_delete) return toast(o.delete_msg, true, 9000);
      $("#qdel-what").textContent = `Xoá báo giá ${o.quote_no} · ${o.customer} · ${o.date}?`;
      $("#qdel-pw").value = ""; $("#dlg-qdel").dataset.q = JSON.stringify(Object.assign(q, { date: o.date })); $("#dlg-qdel").showModal();
    } catch (e) { toast(e.message, true, 7000); }
  }
  async function doQDel() {
    try {
      const q = JSON.parse($("#dlg-qdel").dataset.q || "{}"); q.password = $("#qdel-pw").value;
      if (!q.password) return toast("Nhập mật khẩu của bạn.", true);
      const r = await api("/api/quote/delete", q);
      $("#dlg-qdel").close(); toast(r.message, false, 9000);
      if ($("#q-no").value.trim() === q.quote_no && $("#q-customer").value.trim() === q.customer) newQuote();   // clear_deleted_quote_cache gốc
      LOADED = null; openLoaded = false;
    } catch (e) { toast(e.message, true, 9000); }
  }

  /* ---------- Xuất file ---------- */
  function exportBody(format) {
    const quote_no = $("#q-no").value.trim(); if (!quote_no) throw new Error("Nhập số báo giá trước khi xuất file.");
    const entity = $("#q-entity").value; if (!entity) throw new Error("Chọn pháp nhân (cần form QUOTE-<pháp nhân> trong Master data › Template).");
    const rows = grid.getData().filter(active); const p = liveParams(); const cust = $("#q-customer").value.trim(); const c = customerRec(cust);
    const lines = rows.map(r => ({ name: r["Item name"], code: r["Item code"], specs: r["Specs"], qty: r["Q'ty"], unit: String(r["ĐVT"] || "").trim() || "EA",
      price: r["Unit price(VND)"], nego: r["Nego price(VND)"], note: p.remark ? (r["Remark"] || "") : "", leadtime: r["Leadtime"] || "", category: r["Loại hàng"] || "", image: null }));
    const info = { quote_no, date: $("#q-date").value, vat_out: p.vat_out, nego: !!p.nego, remark: !!p.remark, warranty: $("#q-warranty").value || "N/A",
      leadtimes: rows.map(r => r["Leadtime"]), prepared_by: "", known_shorts: SHARED.customers.map(x => x.short_name),
      customer: { short: cust, name: c.eng_name || c.vn_name || cust, name_vn: c.vn_name || "", address: c.address_1 || "", address2: c.address_2 || "",
        contact: c.contact_person || "", phone: c.phone || "", is_epe: c.is_epe || "" } };
    return { entity, template_name: "QUOTE-" + entity, info, lines, add_images: !!p.image, format, check_rows: rows,
             user: QS.get("user") || localStorage.getItem("apl_user") || "" };
  }
  async function doExport(fmt) {
    try { const b = exportBody(fmt); toast("Đang tạo file…"); await apiFile("/api/export/quote", b, "BAO_GIA." + fmt); }
    catch (e) { toast(e.message, true, 7000); }
  }

  /* ---------- Công thức giá (🧮 Apply AP / Unit, 🎯 Theo % lãi) – khối gốc qua /api/quote/price-formula ---------- */
  async function priceFormula(action) {
    try {
      await recalc();
      const rows = grid.getData().filter(active);
      if (!rows.length) return toast("Chưa có dòng nào trong bảng báo giá.", true);
      const body = { action, rows, params: liveParams(), formula: action === "ap" ? $("#f-ap").value : $("#f-unit").value,
                     target_pct: Number(String($("#q-target").value).replace(",", ".")) || 0 };
      const r = await api("/api/quote/price-formula", body);
      await grid.updateData(r.rows);
      (r.messages || []).forEach(m => toast(m, /⚠|không hợp lệ|Chưa/.test(m), 6000));
      recalc();
    } catch (e) { toast("Lỗi công thức: " + (e && e.message ? e.message : String(e)), true); }
  }

  /* ---------- Lưu lịch sử (khối lưu gốc qua /api/quote/save) ---------- */
  async function saveQuote(overwrite = false) {
    const user = currentUser(); if (!user) return toast("Cần tên người lưu", true);
    const customer = $("#q-customer").value.trim(), quote_no = $("#q-no").value.trim();
    if (!customer) return toast("Chọn khách!", true);
    if (!quote_no) return toast("Nhập Số Báo Giá trước khi lưu!", true);
    try {
      await recalc();   // lưu đúng bảng vừa tính bằng hàm gốc
      const rows = grid.getData().filter(active);
      const body = { user, customer, quote_no, quote_type: citMode().service ? "service" : "new", entity: $("#q-entity").value,
        warranty: $("#q-warranty").value || "N/A", params: liveParams(), nondeduct: nondeduct(), rows, overwrite,
        base_version: LOADED && LOADED.customer === customer && LOADED.quote_no === quote_no ? (LOADED.version || "") : "" };   // 30/11 chống ghi đè
      toast("Đang lưu…");
      const r = await api("/api/quote/save", body);
      if (!r.ok) return toast(r.error, true, 9000);
      if (r.status === "ask_overwrite") {
        if (confirm(r.message + "\n\nGhi đè = cập nhật ngày báo giá và ngày giá mua trong Kho thành hôm nay.")) return saveQuote(true);
        return toast("Không lưu gì thêm – dữ liệu đã có sẵn.");
      }
      toast(r.message + (r.warnings?.length ? " · " + r.warnings.join(" ") : ""), false, 9000);
      if (r.version !== undefined) LOADED = { customer, quote_no, date: (LOADED && LOADED.quote_no === quote_no && LOADED.date) || "", version: r.version };
      DRAFT.clear("quote");   // như bản gốc: lưu chính thức xong thì xoá nháp (delete_draft)
      openLoaded = false;   // danh sách báo giá cũ tải lại lần sau
    } catch (e) {
      if (e.conflict) return OCC.show(e.conflict, () => loadQuote({ customer, quote_no, date: "" }));   // 409: 🔄 Tải dữ liệu mới nhất
      toast("Lỗi lưu: " + e.message, true, 9000);
    }
  }

  /* ---------- Khớp kho / lịch sử giá (match_working_quote gốc) ---------- */
  async function matchStock() {
    try {
      await recalc();
      const rows = grid.getData().filter(active);
      if (!rows.length) return toast("Nhập ít nhất một hạng mục trong bảng.", true);
      toast("Đang khớp Kho / PO NCC / Lịch sử báo giá…");
      const r = await api("/api/quote/match", { customer: $("#q-customer").value.trim(), quote_no: $("#q-no").value.trim(), params: liveParams(), rows });
      await grid.updateData(r.rows.map(x => Object.assign(x, { __matched: true })));
      Object.keys(BUYOPT).forEach(k => delete BUYOPT[k]);
      Object.entries(r.options || {}).forEach(([i, v]) => { const rid = r.rows[+i]?._rid; if (rid) BUYOPT[rid] = v.options; });
      (r.messages || []).forEach(m => toast(m.text, m.kind === "error" || m.kind === "warning", 7000));
      recalc();
      updateChip();
      if (Object.keys(BUYOPT).length) openBuyOptions();
    } catch (e) { toast("Lỗi khớp kho: " + (e && e.message ? e.message : String(e)), true, 8000); }
  }

  let boGrid;
  function openBuyOptions() {
    const rowsAll = grid.getData().filter(active);
    const list = [];
    rowsAll.forEach((r, i) => (BUYOPT[r._rid] || []).forEach((o, j) => list.push({
      _key: r._rid + "#" + j, _rid: r._rid, _i: i, _o: o, pick: false, No: r.No, item: r["Item code"] || r["Item name"],
      rmb: o.buying_price_rmb, rate: o.exchange_rate, vnd: o.buying_price_vnd, ncc: o.supplier_name, date: o.po_date || String(o.created_at || "").slice(0, 10),
      src: o._src || ("Kho " + (o.po_no || "")).trim(), sim: o._similarity ?? "", kh: o._source_customer || o.customer || "", specs: o._source_specs || o.specs || "", lt: o.leadtime || "" })));
    if (!list.length) return toast("Không còn dòng nào chờ chọn giá mua.");
    $("#dlg-buyopt").showModal();
    const cols = fitCols([{ title: "Chọn", field: "pick", formatter: "tickCross", editor: true, hozAlign: "center", width: 56 }, { title: "No", field: "No", width: 46 },
      { title: "Hàng", field: "item", width: 160 }, { title: "Giá mua RMB", field: "rmb", formatter: dec, hozAlign: "right" }, { title: "Tỷ giá", field: "rate", formatter: dec, hozAlign: "right" },
      { title: "Giá mua VND", field: "vnd", formatter: money, hozAlign: "right" }, { title: "NCC", field: "ncc", width: 150 }, { title: "Ngày", field: "date" },
      { title: "Nguồn", field: "src", width: 220 }, { title: "Tương đồng (%)", field: "sim", hozAlign: "right" }, { title: "Khách nguồn", field: "kh" },
      { title: "SPECS nguồn", field: "specs", width: 180 }, { title: "Leadtime", field: "lt" }]);
    if (!boGrid) boGrid = new Tabulator("#buyopt-grid", { height: 440, layout: "fitDataStretch", index: "_key", data: list, columns: cols, columnDefaults: { headerSort: false } });
    else { boGrid.setColumns(cols); boGrid.setData(list); }
  }
  async function applyBuyOptions(skip) {
    const rowsAll = grid.getData().filter(active);
    const picks = boGrid ? boGrid.getData().filter(x => x.pick) : [];
    const byRow = {}; picks.forEach(p => { byRow[p._rid] = (byRow[p._rid] || 0) + 1; });
    const multi = Object.entries(byRow).filter(([, n]) => n > 1).map(([rid]) => rowsAll.find(r => r._rid === rid)?.No);
    if (!skip && !picks.length) return toast("Chưa tick giá nào.", true);
    if (multi.length) return toast(`Dòng ${multi.join(", ")}: chỉ tick 1 giá cho mỗi dòng.`, true);
    try {
      const body = { customer: $("#q-customer").value.trim(), params: liveParams(), rows: rowsAll,
        picks: skip ? [] : picks.map(p => ({ row: rowsAll.findIndex(r => r._rid === p._rid), option: p._o })),
        skip: skip ? rowsAll.map((r, i) => BUYOPT[r._rid] ? i : -1).filter(i => i >= 0) : [] };
      const r = await api("/api/quote/buy-options/apply", body);
      await grid.updateData(r.rows);
      (skip ? rowsAll.filter(x => BUYOPT[x._rid]) : picks).forEach(x => delete BUYOPT[x._rid]);
      $("#dlg-buyopt").close();
      (r.messages || []).forEach(m => toast(m)); updateChip(); recalc();
    } catch (e) { toast("Lỗi áp giá: " + (e && e.message ? e.message : String(e)), true); }
  }

  /* Image bật: dòng MỚI (chưa thử) tự lấy ảnh Kho 1 lần (quote_fill_images gốc) */
  async function fillImages() {
    if (!$("#q-image").checked) return;
    const rows = grid.getData().filter(active);
    const idx = rows.map((r, i) => (!String(r.Image || "").trim() && !r.__img_try) ? i : -1).filter(i => i >= 0);
    if (!idx.length) return;
    try {
      const r = await api("/api/quote/fill-images", { rows, only: idx });
      await grid.updateData(r.rows.map((x, i) => idx.includes(i) ? Object.assign(x, { __img_try: true }) : x));
      if (r.filled) toast(`Đã lấy ${r.filled} ảnh từ Kho`);
    } catch (e) { toast("Lỗi lấy ảnh: " + e.message, true); }
  }

  /* Kéo thả đổi thứ tự (move_rows gốc: đánh lại No theo vị trí) */
  function renumber() {
    let n = 0; const upd = [];
    grid.getRows().forEach(row => { const d = row.getData(); if (active(d)) { n++; if (String(d.No) !== String(n)) upd.push({ _rid: d._rid, No: n }); } });
    if (upd.length) grid.updateData(upd);
    recalcSoon();
  }

  function bulkSupplier() {
    const v = $("#q-bulk-ncc").value.trim(); if (!v) return toast("Chọn / gõ tên NCC trước", true);
    const rows = tickedRows(); if (!rows.length) return;
    grid.updateData(rows.map(r => ({ _rid: r.getData()._rid, Supplier: v })));
    toast(`Đã điền NCC ${v} cho ${rows.length} dòng`); recalcSoon();
  }


  /* ---------- Gate 1: thanh theo ngữ cảnh (hiện khi tick ≥1 dòng) ---------- */
  const tickedRows = () => grid.getRows().filter(r => r.getData().__sel);
  function updateCtx() {
    const n = tickedRows().length;
    $("#q-ctx").hidden = n === 0;
    $("#q-ctx-n").textContent = `${n} dòng đang chọn`;
    $("#q-ctx-buyopt").hidden = !tickedRows().some(r => BUYOPT[r.getData()._rid]);
  }
  /* ↕ Vị trí (move_rows gốc): dòng tick dồn lại giữ thứ tự, dòng đầu tới vị trí No gõ vào; đánh lại No */
  function moveTicked() {
    const to = parseInt($("#q-move-to").value, 10); if (!(to >= 1)) return toast("Gõ số No muốn chuyển tới", true);
    const all = grid.getData().filter(active), moved = all.filter(r => r.__sel), rest = all.filter(r => !r.__sel);
    if (!moved.length || moved.length === all.length) return;
    const pos = Math.max(0, Math.min(to - 1, rest.length));
    const out = [...rest.slice(0, pos), ...moved, ...rest.slice(pos)].map((r, i) => Object.assign(r, { No: i + 1 }));
    const blanks = grid.getData().filter(r => !active(r));
    grid.setData(out.concat(blanks)); updateCtx(); recalcSoon();
  }

  /* ---------- Khớp kho tự động cho dòng mới (chỉ dòng chưa có giá – không đè giá đã gõ) + chip trạng thái ---------- */
  const hasPrice = r => ["Unit price(VND)", "Buying price(VND)", "Buying price(RMB)", "AP price(VND)"].some(c => { const v = r[c]; return v !== null && v !== undefined && String(v).trim() !== "" && Number(v) !== 0 && String(v).trim() !== "0"; });
  let matching = false;
  async function autoMatch() {
    if (matching || !grid) return;
    const cand = grid.getData().filter(r => active(r) && !r.__matched && !hasPrice(r) && ["Item code", "Item name", "Specs"].some(c => String(r[c] ?? "").trim()));
    if (!cand.length) return;
    matching = true; updateChip(true);
    try {
      const r = await api("/api/quote/match", { customer: $("#q-customer").value.trim(), quote_no: $("#q-no").value.trim(), params: liveParams(), rows: cand });
      await grid.updateData(r.rows.map(x => Object.assign(x, { __matched: true })));
      Object.entries(r.options || {}).forEach(([i, v]) => { const rid = r.rows[+i]?._rid; if (rid) BUYOPT[rid] = v.options; });
      (r.messages || []).filter(m => m.kind === "error" || m.kind === "warning").forEach(m => toast(m.text, true, 7000));
      recalc();
    } catch (e) { toast("Lỗi khớp kho: " + (e && e.message ? e.message : String(e)), true); }
    finally { matching = false; updateChip(); }
  }
  const autoMatchSoon = debounce(autoMatch, 1000);
  function updateChip(running) {
    const chip = $("#q-match-chip"); if (!grid) return;
    const rows = grid.getData().filter(active);
    const done = rows.filter(r => r.__matched).length, wait = rows.filter(r => BUYOPT[r._rid]).length;
    chip.hidden = !rows.length;
    chip.classList.toggle("wait", wait > 0);
    chip.textContent = running ? "🔍 Đang khớp kho…" : `🔍 Khớp ${done}/${rows.length}` + (wait ? ` · ⚖️ ${wait} chờ chọn giá` : "");
  }

  /* ---------- Nháp trình duyệt: tự lưu, quay lại tự khôi phục ---------- */
  function saveDraft() {
    if (!grid) return;
    const rows = grid.getData().filter(active);
    if (!rows.length) return DRAFT.clear("quote");
    DRAFT.save("quote", { rows, buyopt: BUYOPT, fields: { customer: $("#q-customer").value, no: $("#q-no").value, entity: $("#q-entity").value, date: $("#q-date").value,
      type: $("#q-type").value, invoice: $("#q-invoice").value, warranty: $("#q-warranty").value, target: $("#q-target").value,
      nego: $("#q-nego").checked, remark: $("#q-remark").checked, image: $("#q-image").checked, target_on: $("#q-target-on").checked, repl: $("#q-repl").checked, vat_on: $("#q-vat-on").checked, vat_rate: $("#q-vat-rate").value,
      nd: nondeduct(), params: Object.fromEntries($$("[data-p]").map(e => [e.dataset.p, e.value])) } });
  }
  const saveDraftSoon = debounce(saveDraft, 800);
  async function restoreDraft() {
    const d = DRAFT.load("quote"); if (!d || !d.rows || !d.rows.length) return;
    const f = d.fields || {};
    $("#q-customer").value = f.customer || ""; $("#q-no").value = f.no || ""; if (f.date) $("#q-date").value = f.date;
    $("#q-type").value = f.type || "new"; $("#q-invoice").value = f.invoice || "yes"; $("#q-invoice-wrap").hidden = $("#q-type").value !== "service";
    $("#q-warranty").value = f.warranty || ""; if (f.target) $("#q-target").value = f.target;
    ["nego", "remark", "image"].forEach(k => { $("#q-" + k).checked = !!f[k]; }); $("#q-target-on").checked = !!f.target_on; $("#q-repl").checked = !!f.repl;
    $("#q-vat-on").checked = !!f.vat_on; if (f.vat_rate) $("#q-vat-rate").value = f.vat_rate;
    $$("[data-nd]").forEach(x => { x.checked = (f.nd || []).includes(x.dataset.nd); });
    $$("[data-p]").forEach(e => { if (f.params && e.dataset.p in f.params) e.value = f.params[e.dataset.p]; });
    Object.assign(BUYOPT, d.buyopt || {});
    try { applied = await readParams(); } catch (_) {}
    grid.setColumns(columns());
    await grid.setData(d.rows.concat(blankRows(5)));
    if (f.entity) setTimeout(() => { $("#q-entity").value = f.entity; }, 800);
    toast(`Đã khôi phục bảng đang làm dở (${d.rows.length} dòng, ${new Date(d.t).toLocaleString("vi-VN")}).`);
    recalc();
  }

  /* ---------- 📥 Upload RFQ + 🔍 Matching 3 biến · 🔢 Số tự động · ＋ KH mới (khối gốc chạy nguyên văn) ---------- */
  const fileB64q = f => new Promise((ok, err) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",", 2)[1]); r.onerror = err; r.readAsDataURL(f); });
  async function rfqMatch() {
    const f = $("#rfq-file").files[0]; if (!f) return toast("Chọn file RFQ trước", true);
    try {
      toast("Đang đọc RFQ & khớp Kho… (PDF/ảnh cần OCR có thể mất 10-40 giây)", false, 8000);
      const append = $("#rfq-append").checked;
      const r = await api("/api/quote/rfq-match", { file: { name: f.name, type: f.type, data: await fileB64q(f) }, append,
        rows: append ? grid.getData().filter(active) : [], customer: $("#q-customer").value.trim(), quote_no: $("#q-no").value.trim(),
        entity: $("#q-entity").value, params: liveParams() });
      (r.messages || []).forEach(m => toast(m.text, m.kind === "error" || m.kind === "warning", 9000));
      if (!r.rows || !r.rows.length) return;
      $("#dlg-rfq").close();
      if (r.customer) $("#q-customer").value = r.customer;
      Object.keys(BUYOPT).forEach(k => delete BUYOPT[k]);
      const rows = r.rows.map(x => Object.assign(x, { _rid: newRid(), __matched: true }));
      Object.entries(r.options || {}).forEach(([i, v]) => { if (rows[+i]) BUYOPT[rows[+i]._rid] = v.options; });
      grid.setColumns(columns()); await grid.setData(rows.concat(blankRows(5)));
      updateChip(); recalc();
      if (Object.keys(BUYOPT).length) openBuyOptions();
    } catch (e) { toast("Lỗi đọc RFQ: " + (e && e.message ? e.message : String(e)), true, 9000); }
  }
  async function autoNumber() {
    try { const r = await fetch(API + "/api/quote/auto-number").then(x => x.json()); $("#q-no").value = r.quote_no; statusSoon(); saveDraftSoon(); }
    catch (e) { toast(e.message, true); }
  }
  async function newCustomer() {
    try {
      const r = await api("/api/customers/new", { user: currentUser(), short: $("#nk-short").value, name: $("#nk-name").value, term: $("#nk-term").value });
      (r.messages || []).forEach(m => toast(m.text, m.kind === "error", 8000));
      if (!r.ok) return;
      $("#dlg-newcust").close(); toast(`Đã lưu khách hàng ${r.customer}`);
      await loadShared(); $("#q-customer").value = r.customer;
    } catch (e) { toast(e.message, true); }
  }

  /* ---------- Khởi tạo ---------- */
  window.addEventListener("shared-loaded", () => {
    $("#q-entity").innerHTML = `<option value="">— chọn —</option>` + SHARED.entities.map(e => `<option>${e}</option>`).join("");
    if (SHARED.entities.includes("APL")) $("#q-entity").value = "APL";
  });
  window.addEventListener("load", async () => {
    $("#q-date").value = new Date().toISOString().slice(0, 10);
    grid = new Tabulator("#q-grid", excelGridOptions({ data: blankRows(5), columns: columns(), placeholder: "Gõ hoặc dán (Ctrl+V) từ Excel", movableRows: true }));
    $("#q-line-costs").addEventListener("change", () => grid.setColumns(columns()));
    grid.on("cellEdited", onEdited);
    grid.on("rowMoved", renumber);
    grid.on("clipboardPasted", () => {
      grid.getData().forEach(d => { /* dán công thức '=...' từ Excel vào cột giá */
        const forms = Object.assign({}, d.__formulas || {}); let ch = false;
        PRICE_VARS.forEach(c => { const v = d[c]; if (typeof v === "string" && v.trim().startsWith("=") && forms[c] !== v.trim()) { forms[c] = v.trim(); ch = true; } });
        if (ch) grid.updateData([{ _rid: d._rid, __formulas: forms }]);
      });
      autoMatchSoon(); recalcSoon();
    });
    try { applied = await readParams(); } catch (_) { applied = { end: 0, buy: 0, pay: 0, mgmt: 0, tax: 0, vat: 0, trans: 0, rate: 0, cit: 20, hqm: 5, vatr: 0, round_step: 0 }; }
    $("#q-apply").addEventListener("click", applyCosts);
    $("#q-type").addEventListener("change", () => { $("#q-invoice-wrap").hidden = $("#q-type").value !== "service"; $("#q-nondeduct-wrap").style.opacity = $("#q-type").value === "service" ? .4 : 1; rebuildColumns(); });
    $("#q-invoice").addEventListener("change", rebuildColumns);
    ["#q-nego", "#q-remark", "#q-target-on", "#q-repl"].forEach(s => $(s).addEventListener("change", rebuildColumns));
    $("#q-customer").addEventListener("change", () => grid.redraw(true));   // cột Mã khách hàng theo khách đang chọn
    $("#q-image").addEventListener("change", () => { rebuildColumns(); fillImages(); });
    $("#q-match").addEventListener("click", matchStock);
    $("#q-rfq-btn").addEventListener("click", () => { $("#rfq-file").value = ""; $("#dlg-rfq").showModal(); });
    $("#rfq-go").addEventListener("click", rfqMatch);
    $("#q-autono").addEventListener("click", autoNumber);
    $("#q-newcust-btn").addEventListener("click", () => { ["#nk-short", "#nk-name"].forEach(s => { $(s).value = ""; }); $("#dlg-newcust").showModal(); });
    $("#nk-save").addEventListener("click", newCustomer);
    $("#buyopt-apply").addEventListener("click", () => applyBuyOptions(false));
    $("#buyopt-skip").addEventListener("click", () => applyBuyOptions(true));
    $("#q-bulk-ncc-btn").addEventListener("click", bulkSupplier);
    ["#q-customer", "#q-no"].forEach(s => $(s).addEventListener("change", statusSoon));
    ["#q-vat-on", "#q-vat-rate", "#q-target"].forEach(s => $(s).addEventListener("change", recalcSoon));
    $$("[data-nd]").forEach(x => x.addEventListener("change", recalcSoon));
    $$("[data-p]").forEach(x => x.addEventListener("keydown", e => { if (e.key === "Enter") applyCosts(); }));
    $("[data-p=cit]").addEventListener("change", async () => { const p = await readParams(); applied.cit = p.cit; recalcSoon(); });
    $("#q-add").addEventListener("click", () => grid.addData(blankRows(10)));
    $("#q-del").addEventListener("click", () => {
      const rows = tickedRows(); if (!rows.length) return;
      if (!confirm(`Xoá ${rows.length} dòng đang chọn khỏi bảng?`)) return;
      rows.forEach(r => r.delete()); renumber(); updateCtx();
    });
    $("#q-move-btn").addEventListener("click", moveTicked);
    $("#q-move-to").addEventListener("keydown", e => { if (e.key === "Enter") moveTicked(); });
    $("#q-ctx-clear").addEventListener("click", () => { grid.updateData(tickedRows().map(r => ({ _rid: r.getData()._rid, __sel: false }))); updateCtx(); });
    $("#q-ctx-buyopt").addEventListener("click", openBuyOptions);
    $("#q-match-chip").addEventListener("click", () => Object.keys(BUYOPT).length ? openBuyOptions() : matchStock());
    window.addEventListener("before-leave", saveDraft);
    restoreDraft();
    $("#q-new").addEventListener("click", newQuote);
    $("#q-open").addEventListener("click", () => openDialog().catch(e => toast(e.message, true)));
    $("#q-save").addEventListener("click", () => saveQuote(false));
    $("#q-outcome-btn").addEventListener("click", openOutcome);
    $("#q-clone").addEventListener("click", cloneQuote);
    $("#q-delquote").addEventListener("click", openQDel);
    $("#oc-won").addEventListener("click", () => doOutcome("won"));
    $("#oc-lost").addEventListener("click", () => doOutcome("lost"));
    $("#oc-reset").addEventListener("click", () => doOutcome("reset"));
    $("#qdel-go").addEventListener("click", doQDel);
    $("#f-ap-btn").addEventListener("click", () => priceFormula("ap"));
    $("#f-unit-btn").addEventListener("click", () => priceFormula("unit"));
    $("#f-target-btn").addEventListener("click", () => priceFormula("target"));
    $("#f-ap").addEventListener("keydown", e => { if (e.key === "Enter") priceFormula("ap"); });
    $("#f-unit").addEventListener("keydown", e => { if (e.key === "Enter") priceFormula("unit"); });
    $("#q-xlsx").addEventListener("click", () => doExport("xlsx"));
    $("#q-pdf").addEventListener("click", () => doExport("pdf"));
    $("#q-csv").addEventListener("click", () => grid.download("csv", `BANG_TINH_${$("#q-no").value || "bao_gia"}.csv`, { bom: true }));
  });
  window.QUOTE = { recalc, grid: () => grid };
})();
