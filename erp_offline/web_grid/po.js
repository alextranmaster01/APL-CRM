/* Tab Quản lý PO – danh sách PO khách (db_customer_orders) + bảng chi phí (crm_shared_history.full_data).
   Tính lại bằng /api/po/calculate (recalculate_po_logic_final / po_line_calc gốc). Lưu bằng các nút gốc (/api/po/save, /api/po/save-cost). */
(() => {
  const MONEY_IN = ["End user(%)", "Buyer(%)", "Import tax(%)", "VAT", "Management fee(%)", "Transportation", "Payback(%)"];
  const PCT_KEYS = ["end", "buy", "tax", "vat", "mgmt", "pay"];
  let list, grid, cur = null, listLoaded = false, busy = false, pending = false, OPTS = { logo: ["Có logo", "Không logo"], decl: [] };

  const inp = (field, title, w, extra) => Object.assign({ title, field, width: w, editor: "input" }, extra || {});
  const num = (field, title, w, extra) => Object.assign({ title, field, width: w, hozAlign: "right", cssClass: "num", editor: "input", formatter: money }, extra || {});
  const calc = (field, title, w, extra) => Object.assign({ title, field, width: w, hozAlign: "right", cssClass: "num calc", formatter: money, editable: false }, extra || {});
  const pick = (field, title, w, values) => inp(field, title, w, { editor: "list", editorParams: { valuesLookup: values, autocomplete: true, freetext: true, listOnEmpty: true } });
  const cols = () => fitCols([
    { rowHandle: true, formatter: "handle", headerSort: false, frozen: true, width: 28, minWidth: 28, resizable: false, cssClass: "drag", title: "" },
    { title: "☑", field: "__sel", width: 34, minWidth: 34, frozen: true, hozAlign: "center", cssClass: "selcol", formatter: "tickCross",
      formatterParams: { crossElement: false }, editable: false, cellClick: (e, cell) => { cell.getRow().update({ __sel: !cell.getValue() }); updateCtx(); } },
    { title: "No", field: "No", width: 46, frozen: true },
    // 30/11: đủ cột + đúng thứ tự bảng PO gốc (streamlit_tab_po.py cols_show ~946-953)
    inp("Item code", "Item code", 120, { frozen: true }),
    { title: "Cảnh báo", field: "Cảnh báo", width: 160, cssClass: "warn", formatter: warnFmt, tooltip: true, editable: false },
    inp("Tên quy đổi", "Tên quy đổi", 120), inp("Item name", "Tên hàng", 210), inp("SPECS", "Specs", 140),
    inp("English name for customs", "English name for customs", 170, { tooltip: true }), inp("Tên VAT", "Tên VAT", 170, { tooltip: true }),
    pick("Loại hàng", "Loại hàng", 90, () => OPTS.cats || []), pick("Logo", "Logo", 100, () => OPTS.logo), pick("Khai báo", "Khai báo", 100, () => OPTS.decl),
    num("Q'ty", "Q'ty", 60, { formatter: dec }), num("Exchange rate", "Exchange rate", 80), num("Buying price(RMB)", "Buying (RMB)", 85, { formatter: dec }),
    calc("Total buying price(rmb)", "Total buying (RMB)", 90, { formatter: dec }), num("Buying price(VND)", "Buying (VND)", 105),
    calc("Total buying price(VND)", "Total buying (VND)", 110), num("AP price(VND)", "AP price (VND)", 105), calc("AP total price(VND)", "AP total (VND)", 110),
    num("Unit price(VND)", "Unit price (VND)", 110),
    { title: "Báo giá nguồn", field: "Báo giá nguồn", width: 150, editable: false, tooltip: true },
    calc("Giá báo giá(VND)", "Giá báo giá (VND)", 105), calc("Total báo giá(VND)", "Total báo giá (VND)", 115), calc("Chênh PO-BG(VND)", "Chênh PO-BG", 95),
    { title: "Đối chiếu BG", field: "Đối chiếu BG", width: 220, cssClass: "warn", formatter: warnFmt, tooltip: true },
    calc("Total price(VND)", "Total price (VND)", 115), calc("GAP", "GAP", 95),
    num("End user(%)", "End User (Tiền)", 95), num("Buyer(%)", "Buyer (Tiền)", 95), num("Import tax(%)", "Thuế NK", 95), num("VAT", "VAT", 90),
    num("Management fee(%)", "Quản lý (Tiền)", 95), num("Transportation", "Vận chuyển", 95), num("Payback(%)", "Payback", 95),
    calc("Profit(VND)", "Profit (VND)", 110), { title: "Profit (%)", field: "Profit(%)", width: 70, hozAlign: "right", cssClass: "num calc" },
    pick("Supplier", "Supplier", 140, () => SHARED.suppliers || []), inp("Leadtime", "Leadtime", 80),
  ]);
  /* English name for customs / Tên VAT ô trống -> bảng gốc crm_customs_names theo mã hàng (customs_fill gốc, như tab PO dòng ~956) */
  const NAME_COLS = ["English name for customs", "Tên VAT"];
  async function fillNames(rowsIn) {
    const rows = (rowsIn || grid.getData()).filter(r => String(r.No) !== "TOTAL" && (r["Item code"] || r["Item name"]) && NAME_COLS.some(c => !r[c]));
    if (!rows.length) return;
    try {
      const r = await api("/api/customs/fill", { leadtime: false, rows: rows.map(x => ({ _rid: x._rid, "Item code": x["Item code"] || "", "Item name": x["Item name"] || "",
        ...Object.fromEntries(NAME_COLS.map(c => [c, x[c] || ""])) })) });
      const upd = (r.rows || []).filter(x => x._rid && NAME_COLS.some(c => x[c])).map(x => ({ _rid: x._rid, ...Object.fromEntries(NAME_COLS.map(c => [c, x[c] || ""])) }));
      if (upd.length) await grid.updateData(upd);
    } catch (_) {}
  }

  /* ================= LIST_VIEW: danh sách PO toàn màn hình (/api/po/register = po_register_groups + po_where gốc) ================= */
  let REG = [], SCALE = {}, stFilter = "", expanded = new Set(), DETAIL = new Map(), subTab = new Map(), curReg = null, curStage = "";
  const vnd = v => v === null || v === undefined || v === "" ? "–" : fmt0.format(v);
  function stagePill(label) {
    const k = String(label || "").split(" ").slice(1).join(" "), c = SCALE[k];
    return c ? `<span class="stage" style="background:linear-gradient(180deg,${c.dark},${c.dark}cc);border-color:${c.light}">${esc(label)}</span>` : esc(label || "");
  }
  function showView(name) {   // Mutual exclusion: LIST_VIEW ⇄ DETAIL_VIEW
    $("#po-listview").hidden = name !== "list"; $("#po-detailview").hidden = name !== "detail";
    closeDrawer(); window.dispatchEvent(new Event("resize"));
    if (name === "detail" && grid) setTimeout(() => grid.redraw(true), 0);
    if (name === "list" && list) setTimeout(() => list.redraw(true), 0);
  }
  const fold = t => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();
  function matches(d, st) {
    const words = fold($("#po-search").value).split(/\s+/).filter(Boolean);
    if (words.length && !d._hay) d._hay = fold([d.number, d.customer, d.customer_full, d.supplier, d.customer_po, d.kind, d.items_text,
      d["Số PO"], d["Khách hàng"], d["Loại"], d["NCC / PO khách"], d["Người xoá"], d["Ngày xoá"]].filter(Boolean).join(" "));
    return (!st || d.status === st) && words.every(w => d._hay.includes(w));
  }
  /* 30/11: 3 màn danh sách (Hub gốc): cust = Quản lý PO khách · ncc = Quản lý PO NCC · arc = PO Hoàn tất & Lưu trữ (✅ Hoàn tất / 🗑 Đã xoá) */
  let MODE = "cust", ARC = "done", nccList = null, delList = null, NCC = [], NCC_STATES = [], DEL = [], nccLoaded = false, delLoaded = false;
  const regPass = d => (MODE === "arc" ? d.done : true) && matches(d, MODE === "cust" ? stFilter : "");
  const nccPass = d => (!$("#po-ncc-state").value || d.state === $("#po-ncc-state").value) && matches(d, "");
  function applyListFilter() {
    const note = $("#po-note");
    if (MODE === "ncc") {
      if (nccList) nccList.setFilter(nccPass);
      const vis = NCC.filter(nccPass);
      $("#po-list-sum").textContent = `${vis.length} PO NCC · Mua ${fmt0.format(vis.reduce((a, d) => a + (Number(d.buy_vnd) || 0), 0))} VND · ${fmt2.format(vis.reduce((a, d) => a + (Number(d.buy_rmb) || 0), 0))} RMB`;
      note.hidden = false; note.textContent = "Tiền mua VND/RMB tách riêng; không cộng vào doanh số PO khách. Bấm số PO NCC để kiểm item / file / xác nhận đã đặt hàng.";
      return;
    }
    $$("#po-arc button")[0].querySelector("i").textContent = `(${REG.filter(d => d.done).length})`;
    $$("#po-arc button")[1].querySelector("i").textContent = delLoaded ? `(${DEL.length})` : "";
    if (MODE === "arc" && ARC === "del") {
      const words = d => matches(d, "");
      if (delList) delList.setFilter(words);
      const n = DEL.filter(words).length;
      $("#po-list-sum").textContent = `${n} PO đã xoá`;
      note.hidden = false; note.textContent = DEL.length ? "Bản đã xóa được tách khỏi danh sách và tổng tiền. Bấm ↩ Khôi phục (mật khẩu, Giám đốc / Admin)." :
        "Chưa có PO nào bị xoá. Xoá PO: mở PO → ⋯ → 🗑️ Xóa PO.";
      return;
    }
    if (list) list.setFilter(regPass);
    const base = REG.filter(d => matches(d, ""));
    $$("#po-filter button").forEach(b => {
      b.querySelector("i").textContent = `(${b.dataset.st ? base.filter(d => d.status === b.dataset.st).length : base.length})`;
      b.classList.toggle("on", b.dataset.st === stFilter);
    });
    const vis = REG.filter(regPass);
    $("#po-list-sum").textContent = `${vis.length} PO${MODE === "arc" ? " đã xong" : ""} · Tổng ${fmt0.format(vis.reduce((a, d) => a + (Number(d.value) || 0), 0))} VND`;
    note.hidden = MODE !== "arc";
    note.textContent = "PO đã xong (giao đủ + thu đủ, hoặc đã đóng khi chưa đủ bước). Bấm số PO để xem hồ sơ (item, PO NCC, hóa đơn, thu tiền, chứng từ).";
  }
  function setMode(m, arc) {
    MODE = m; if (arc) ARC = arc;
    const del = m === "arc" && ARC === "del";
    $$("#po-mode button").forEach(b => b.classList.toggle("on", b.dataset.mode === m));
    $$("#po-arc button").forEach(b => b.classList.toggle("on", b.dataset.arc === ARC));
    $("#po-filter").hidden = m !== "cust"; $("#po-ncc-state").hidden = m !== "ncc"; $("#po-arc").hidden = m !== "arc";
    $("#po-reg").hidden = m === "ncc" || del; $("#po-ncc-reg").hidden = m !== "ncc"; $("#po-del-reg").hidden = !del;
    $("#po-list-expand").hidden = m === "ncc" || del; $("#po-done-xlsx").hidden = !(m === "arc" && !del);
    if (list) { if (m === "arc") list.showColumn("done_score"); else list.hideColumn("done_score"); }
    closeDrawer();
    if (m === "ncc") ensureNcc(); else if (del) ensureDel();
    applyListFilter();
    setTimeout(() => [list, nccList, delList].forEach(t => t && t.element.offsetParent && t.redraw(true)), 0);
  }

  /* ---------- 🏭 Quản lý PO NCC (render_po_register gốc, mode "PO NCC") ---------- */
  async function ensureNcc(force) {
    if (nccLoaded && !force) return; nccLoaded = true;
    if (!nccList) {
      nccList = new Tabulator("#po-ncc-reg", { height: "100%", layout: "fitDataStretch", placeholder: "Đang tải…", index: "key",
        columnDefaults: { headerSort: true, resizable: "header", tooltip: false }, initialSort: [{ column: "number", dir: "desc" }],
        columns: [
          { title: "PO NCC", field: "number", minWidth: 150, formatter: c => `<a class="po-link" href="#" title="Kiểm item / file / xác nhận đã đặt">${esc(c.getValue())}</a>`,
            cellClick: (e, c) => { e.preventDefault(); e.stopPropagation(); openNccDrawer(c.getRow().getData()); } },
          { title: "Công đoạn", field: "stage", minWidth: 120, formatter: c => stagePill(c.getValue()) },
          { title: "Nhà cung cấp", field: "supplier", minWidth: 150 },
          { title: "Loại hàng", field: "kind", minWidth: 90 },
          { title: "PO khách", field: "customer_po", minWidth: 140, formatter: c => c.getValue() ? `<a class="po-link" href="#" title="Mở PO khách gốc">${esc(c.getValue())}</a>` : "",
            cellClick: (e, c) => { e.preventDefault(); e.stopPropagation(); openParent(c.getRow().getData()); } },
          { title: "Khách hàng", field: "customer", minWidth: 110 },
          { title: "Số dòng", field: "lines", minWidth: 70, hozAlign: "right" },
          { title: "Giá mua (VND)", field: "buy_vnd", minWidth: 120, hozAlign: "right", formatter: c => vnd(c.getValue()) },
          { title: "Giá mua (RMB)", field: "buy_rmb", minWidth: 110, hozAlign: "right", formatter: c => c.getValue() ? fmt2.format(c.getValue()) : "–" },
          { title: "Đặt hàng", field: "ordered", minWidth: 110, formatter: c => `<span class="badge ${c.getValue() === "Đã xác nhận" ? "" : "wait"}">${esc(c.getValue())}</span>` },
          { title: "Trạng thái nhận", field: "state", minWidth: 140 },
        ] });
      nccList.on("rowDblClick", (e, row) => openNccDrawer(row.getData()));
    }
    try {
      const r = await fetch(API + "/api/po/ncc-register").then(x => { if (!x.ok) throw new Error("HTTP " + x.status); return x.json(); });
      NCC = r.rows || []; (r.scale || []).forEach(s => { SCALE[s.name] = s; });
      if (!NCC_STATES.length) {
        NCC_STATES = r.states || [];
        $("#po-ncc-state").innerHTML = `<option value="">Trạng thái PO NCC: Tất cả</option>` + NCC_STATES.map(s => `<option>${esc(s)}</option>`).join("");
      }
      await nccList.setData(NCC); applyListFilter();
    } catch (e) { nccLoaded = false; nccList.setData([]); toast("Không đọc được danh sách PO NCC: " + e.message, true); }
  }
  function openParent(d) {   // PO khách gốc của PO NCC (ncc_open_parent gốc: mở đúng PO khách đó)
    const g = REG.find(x => x.customer.trim().toLowerCase() === String(d.parent_customer || d.customer).trim().toLowerCase() &&
                            x.number.trim().toLowerCase() === String(d.parent_number || d.customer_po).trim().toLowerCase());
    if (!g) return toast(`PO NCC ${d.number} chưa gắn PO khách đã lưu (${d.customer_po || "trống"}). Cách đặt: mở PO khách gốc → 🏭 Đặt hàng NCC.`, true, 9000);
    setMode("cust"); $("#po-search").value = g.number; stFilter = ""; applyListFilter(); openDrawer(g);
  }
  let curNcc = null;
  function openNccDrawer(d) {
    curReg = null; curNcc = d; drEdit = () => openParent(d); $("#dr-edit").textContent = "Mở PO khách gốc";
    $("#dr-title").innerHTML = `PO NCC <span class="po-link">${esc(d.number)}</span> · ${esc(d.supplier)} ${stagePill(d.stage)}`;
    $("#dr-body").innerHTML = '<span class="muted">Đang tải…</span>'; showDrawer();
    api("/api/po/ncc-detail", { po: d.number }).then(x => {
      if (curNcc !== d) return;
      const f = x.file || {}, money = v => v === null || v === undefined || v === "" ? "" : fmt2.format(v);
      $("#dr-body").innerHTML = `
        <div class="kvgrid">
          <div class="kv"><small>Nhà cung cấp</small><b>${esc(x.supplier)}</b></div><div class="kv"><small>PO khách</small><b>${esc(x.customer_po || "–")} · ${esc(x.customer)}</b></div>
          <div class="kv"><small>Loại hàng</small><b>${esc(d.kind || "–")}</b></div><div class="kv"><small>Trạng thái nhận</small><b>${esc(d.state)}</b></div>
          <div class="kv"><small>Giá mua (VND)</small><b>${vnd(d.buy_vnd)}</b></div><div class="kv"><small>Giá mua (RMB)</small><b>${d.buy_rmb ? fmt2.format(d.buy_rmb) : "–"}</b></div>
        </div>
        <h4>① Nội dung đặt hàng</h4>${tbl(["Mã", "Tên hàng", "English name for customs", "Tên VAT", "SL", "Đã nhận", "Đơn giá", "ETA"],
          x.lines.map(r => `<tr>${td(r["Mã"])}${td(r["Tên hàng"])}${td(r["English name for customs"])}${td(r["Tên VAT"])}<td class="n">${money(r.SL)}</td><td class="n">${money(r["Đã nhận"])}</td><td class="n">${money(r["Đơn giá"])}</td>${td(r.ETA)}</tr>`))}
        <h4>② File PO NCC để gửi NCC</h4>${f.link ? `<p class="hint">${esc(f.path)}</p><a href="${esc(f.link)}" target="_blank" rel="noopener"><button type="button">📂 Mở file PO NCC</button></a>
          ${f.folder ? `<a href="${esc(f.folder)}" target="_blank" rel="noopener"><button type="button">📁 Mở thư mục PO NCC</button></a>` : ""}`
          : `<p class="hint">⚠️ PO NCC này chưa có file. Mở PO khách gốc → 🏭 Đặt hàng NCC để xuất file rồi gửi NCC.</p>`}
        <h4>③ Xác nhận khi NCC đã nhận đơn</h4>${x.ordered_at ? `<p class="pos">✅ Đã đặt hàng: ${esc(x.ordered_at)} · ${esc(x.ordered_by)}</p>`
          : `<label class="chk"><input type="checkbox" id="ncc-sent"> Tôi đã gửi PO này cho NCC và NCC đã xác nhận đơn</label>
             <p><button type="button" id="ncc-confirm" class="primary" disabled>✅ Xác nhận đã đặt hàng với NCC</button></p>`}
        <h4>🗑 Xoá</h4><p><button type="button" id="ncc-del" class="danger">🗑️ Xóa PO NCC</button> <small class="muted">Giám đốc / Admin · mật khẩu · tự lưu bản chụp để khôi phục</small></p>`;
      const sent = $("#ncc-sent"), btn = $("#ncc-confirm");
      if (sent) sent.addEventListener("change", () => { btn.disabled = !sent.checked; });
      if (btn) btn.addEventListener("click", async () => {
        btn.disabled = true;
        try { const r = await api("/api/po/confirm-ncc", { po_no: x.po, user: currentUser() }); toast(r.message || "Đã xác nhận đặt hàng với NCC."); ensureNcc(true); openNccDrawer(d); }
        catch (e) { btn.disabled = false; toast("Chưa xác nhận được: " + e.message, true, 8000); }
      });
      $("#ncc-del").addEventListener("click", () => askDeleteNcc(Object.assign({}, d, { customer: x.customer, customer_po: x.customer_po, supplier: x.supplier })));
    }).catch(e => { $("#dr-body").innerHTML = `<span class="neg">Không tải được PO NCC: ${esc(e.message)}</span>`; });
  }

  /* ---------- 🗑 Đã xoá + ↩ Khôi phục (deleted_po_rows / render_po_manager gốc) ---------- */
  let curDel = null;
  async function ensureDel(force) {
    if (delLoaded && !force) return; delLoaded = true;
    if (!delList) {
      delList = new Tabulator("#po-del-reg", { height: "100%", layout: "fitDataStretch", placeholder: "Đang tải…",
        columnDefaults: { headerSort: true, resizable: "header", tooltip: true },
        columns: [
          { title: "Số PO", field: "Số PO", minWidth: 150 }, { title: "Khách hàng", field: "Khách hàng", minWidth: 120 },
          { title: "Loại", field: "Loại", minWidth: 100 }, { title: "NCC / PO khách", field: "NCC / PO khách", minWidth: 160 },
          { title: "Ngày xoá", field: "Ngày xoá", minWidth: 130 }, { title: "Người xoá", field: "Người xoá", minWidth: 100 },
          { title: "Thao tác", field: "_a", width: 110, headerSort: false, hozAlign: "center", formatter: () => `<button type="button" class="mini-edit">↩ Khôi phục</button>`,
            cellClick: (e, c) => { e.stopPropagation(); askRestore(c.getRow().getData()); } },
        ] });
    }
    try {
      const r = await fetch(API + "/api/po/deleted").then(x => { if (!x.ok) throw new Error("HTTP " + x.status); return x.json(); });
      DEL = r.rows || [];
      await delList.setData(DEL);
      if (!DEL.some(x => x["NCC / PO khách"])) delList.hideColumn("NCC / PO khách"); else delList.showColumn("NCC / PO khách");
      applyListFilter();
    } catch (e) { delLoaded = false; delList.setData([]); toast("Không đọc được danh sách PO đã xoá: " + e.message, true); }
  }
  function askRestore(d) {
    curDel = d; $("#pores-what").innerHTML = `${esc(d["Loại"])} <b>${esc(d["Số PO"])}</b> · ${esc(d["Khách hàng"])} · xoá ${esc(d["Ngày xoá"])} bởi ${esc(d["Người xoá"])}`;
    $("#pores-pw").value = ""; $("#dlg-porestore").showModal(); setTimeout(() => $("#pores-pw").focus(), 0);
  }
  async function doRestore() {
    const user = currentUser(); if (!user || !curDel) return;
    const pw = $("#pores-pw").value; if (!pw) { $("#pores-pw").focus(); return toast("Nhập mật khẩu của bạn", true); }
    $("#pores-go").disabled = true;
    try {
      const r = await api("/api/po/restore", { id: curDel._id, user, password: pw });
      if (!r.ok) return toast(r.error || "Chưa khôi phục", true, 9000);
      $("#dlg-porestore").close(); toast(r.message);
      ensureDel(true); ensureList(true); nccLoaded = false;
    } catch (e) { toast("Chưa khôi phục: " + e.message, true, 9000); }
    finally { $("#pores-go").disabled = false; $("#pores-pw").value = ""; }
  }

  /* ---------- Multi PO (_po_load_batch gốc): xem trước + 'Lưu PO mới vào doanh số' ---------- */
  let MULTI = null;
  function showMulti(batch) {
    MULTI = batch;
    const n = batch.reduce((a, g) => a + (g.items || []).length, 0);
    $("#mp-title").textContent = `Multi PO · ${batch.length} PO · ${n} dòng hàng`;
    $("#mp-body").innerHTML = `<table class="tbl"><thead><tr><th>Số PO</th><th>Khách hàng</th><th>Ngày PO</th><th>Mã hàng</th><th>Tên hàng</th><th>Số lượng</th><th>Đơn giá</th></tr></thead><tbody>` +
      batch.flatMap(g => (g.items || []).map(r => `<tr>${td(g.poNo)}${td(g.customer)}${td(g.poDate)}${td(r.code)}${td(r.name)}<td class="n">${fmt2.format(r.qty || 0)}</td>${td(r.price, 1)}</tr>`)).join("") + "</tbody></table>";
    $("#dlg-multipo").showModal();
  }
  async function saveMulti() {
    const user = currentUser(); if (!user || !MULTI) return;
    $("#mp-save").disabled = true;
    try {
      const r = await api("/api/po/multi-save", { user, batch: MULTI });
      if (!r.ok) return toast("Lỗi lưu Multi PO: " + (r.error || "chưa lưu được"), true, 10000);
      $("#dlg-multipo").close(); MULTI = null; toast(r.message, false, 10000);
      setMode("cust"); ensureList(true);
    } catch (e) { toast("Lỗi lưu Multi PO: " + e.message, true, 10000); }
    finally { $("#mp-save").disabled = false; }
  }
  async function doneXlsx() {   // ⬇ Xuất Excel tab ✅ Hoàn tất gốc: PO_HOAN_TAT_<yyyymmdd>.xlsx, sheet "PO hoan tat"
    const rows = REG.filter(regPass).map(d => ({ "Số PO": d.number, "Hoàn tất": d.done_score || "", "Khách hàng": d.customer, "Ngày PO": d.date, "Sale": d.sales || "Chưa gán sale",
      "Người lưu": d.created_by, "Số dòng": d.items, "Giá trị PO (VND)": d.value, "Đặt NCC": d.placing, "Nhận từ NCC": d.receiving, "Giao khách": d.delivery,
      "Thanh toán": d.payment, "Hạn giao gần nhất": d.deadline, "Cảnh báo": (d.alerts || []).join(" · "), "Nguồn": d.source }));
    if (!rows.length) return toast("Không có PO hoàn tất phù hợp bộ lọc", true);
    const t = new Date(), p = n => String(n).padStart(2, "0");
    try { await apiFile("/api/export/xlsx", { file_name: `PO_HOAN_TAT_${t.getFullYear()}${p(t.getMonth() + 1)}${p(t.getDate())}`, sheets: { "PO hoan tat": rows } }, "PO_HOAN_TAT.xlsx"); }
    catch (e) { toast(e.message, true); }
  }
  const subTabs = [["items", "📦 Danh sách hàng"], ["cost", "💰 Chi phí & Lãi"], ["ship", "🚚 Giao hàng & Chứng từ"], ["info", "📝 Thông tin khác"]];
  function getDetail(d) {
    if (!DETAIL.has(d.key)) DETAIL.set(d.key, api("/api/po/detail", { customer: d.customer, number: d.number }).catch(e => { DETAIL.delete(d.key); throw e; }));
    return DETAIL.get(d.key);
  }
  const tbl = (head, rows, foot) => `<div class="tblwrap"><table class="tbl"><thead><tr>${head.map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("") || `<tr><td colspan="${head.length}" class="muted">Chưa có dữ liệu.</td></tr>`}</tbody>${foot || ""}</table></div>`;
  const td = (v, n) => `<td class="${n ? "n" : ""}">${n ? (v === null || v === undefined || v === "" ? "" : fmt0.format(v)) : esc(v)}</td>`;
  function paneItems(x) {
    // tab Item gốc (~14568): item_code, item_name, specs, English name for customs, Tên VAT, qty, unit_price, total_price, has_logo, customs_method, eta (+ giá mua / AP đã lưu)
    return tbl(["#", "Item code", "Tên hàng", "Specs", "English name for customs", "Tên VAT", "Q'ty", "Buying (RMB)", "Buying (VND)", "AP price", "Unit price", "Total", "Logo", "Khai báo", "ETA"],
      x.items.map((r, i) => `<tr><td class="n">${i + 1}</td>${td(r.code)}${td(r.name)}${td(r.specs)}${td(r.en)}${td(r.vat)}<td class="n">${fmt2.format(r.qty || 0)}</td><td class="n">${r.buy_rmb ? fmt2.format(r.buy_rmb) : ""}</td>${td(r.buy_vnd || "", 1)}${td(r.ap || "", 1)}${td(r.unit, 1)}${td(r.total, 1)}${td(r.logo)}${td(r.decl)}${td(r.eta)}</tr>`),
      `<tfoot><tr><td colspan="11"><b>Tổng</b></td><td class="n"><b>${fmt0.format(x.items.reduce((a, r) => a + (r.total || 0), 0))}</b></td><td colspan="3"></td></tr></tfoot>`);
  }
  function paneCost(x) {
    const c = x.cost, s = c.sums || {}, p = c.pcts || {};
    if (!c.has_cost) return `<p class="muted">PO chưa có bảng chi phí đã lưu. Bấm Sửa → nhập giá mua / AP → 💾 Lưu PO.</p>`;
    const kv = (k, v, cls) => `<div class="kv"><small>${k}</small><b class="${cls || ""}">${v}</b></div>`;
    const pc = k => p[k] === undefined || p[k] === "" ? "" : ` (${fmt2.format(p[k])}%)`;
    const rev = s["Total price(VND)"] || 0, pr = c.profit_saved ?? s["Profit(VND)"] ?? 0;
    return `<div class="kvgrid">
      ${kv("Tỷ giá RMB", c.rates.length ? c.rates.map(r => fmt0.format(r)).join(" / ") : "–")}
      ${kv("Giá mua (RMB)", fmt2.format(s["Total buying price(rmb)"] || 0))}
      ${kv("Giá mua (VND)", fmt0.format(s["Total buying price(VND)"] || 0))}
      ${kv("AP total", fmt0.format(s["AP total price(VND)"] || 0))}
      ${kv("Doanh số", fmt0.format(rev))}
      ${kv("GAP", fmt0.format(s.GAP || 0))}
      ${kv("Thuế NK" + pc("tax"), fmt0.format(s["Import tax(%)"] || 0))}
      ${kv("VAT chi phí" + pc("vat"), fmt0.format(s.VAT || 0))}
      ${kv("Vận chuyển", fmt0.format(s.Transportation || 0))}
      ${kv("End user" + pc("end"), fmt0.format(s["End user(%)"] || 0))}
      ${kv("Buyer" + pc("buy"), fmt0.format(s["Buyer(%)"] || 0))}
      ${kv("Quản lý" + pc("mgmt"), fmt0.format(s["Management fee(%)"] || 0))}
      ${kv("Payback" + pc("pay"), fmt0.format(s["Payback(%)"] || 0))}
      ${kv("Chi không hóa đơn", esc((c.nondeduct || []).join(", ") || "–"))}
      ${kv("Lãi dự kiến (đã lưu)", fmt0.format(pr), pr < 0 ? "neg" : "pos")}
      ${kv("% lãi / doanh số", rev ? fmt2.format(pr / rev * 100) + "%" : "–", pr < 0 ? "neg" : "")}
    </div><p class="hint">Số đã lưu ở bảng chi phí PO (giá trị gốc, không tính lại). Lãi thực theo giá vốn thực tế: Sửa → ⋯ → 💰 Lãi thực.</p>`;
  }
  function paneShip(x) {
    const s = x.ship;
    const f = s.files.map(f => (f.link ? `<a href="${esc(f.link)}" target="_blank" rel="noopener"><button type="button">📄 ${esc(f.kind ? f.kind + " · " : "")}${esc(f.name)}</button></a>` : `<span class="badge">${esc(f.kind)} · ${esc(f.no || f.name)}</span>`) +
      (f.folder ? ` <a href="${esc(f.folder)}" target="_blank" rel="noopener"><button type="button" title="Mở thư mục">📁</button></a>` : "")).join(" ");
    return `<div class="sub-h">Tiến độ: ${esc(x.head.placing)} · ${esc(x.head.receiving)} · ${esc(x.head.delivery)} · ${esc(x.head.payment)}</div>` +
      tbl(["PO NCC", "NCC", "Dòng", "SL đặt", "SL đã nhận", "Đặt hàng", "Trạng thái", "ETA", "AWB"],
        s.ncc.map(r => `<tr>${td(r.po)}${td(r.supplier)}<td class="n">${r.lines}</td><td class="n">${fmt2.format(r.qty)}</td><td class="n">${fmt2.format(r.received)}</td>${td(r.ordered ? "Đã xác nhận" : "Chưa xác nhận")}${td(r.state)}${td(r.eta)}${td(r.awb)}</tr>`)) +
      // tab PO NCC gốc (~14573-14575): matching PO khách ↔ PO NCC (po_ncc_matching) + chi tiết từng dòng PO NCC
      ((s.matching || []).length ? `<div class="sub-h">Matching PO khách ↔ PO NCC</div>` + tbl(["PO NCC", "Nhà cung cấp", "SL đặt", "SL đã nhận", "Còn thiếu", "Trạng thái", "Bill", "Kết quả"],
        s.matching.map(m => `<tr>${td(m["PO NCC"])}${td(m["Nhà cung cấp"])}<td class="n">${m["SL đặt"] === "" ? "" : fmt2.format(m["SL đặt"] || 0)}</td><td class="n">${m["SL đã nhận"] === "" ? "" : fmt2.format(m["SL đã nhận"] || 0)}</td><td class="n">${m["Còn thiếu"] === "" ? "" : fmt2.format(m["Còn thiếu"] || 0)}</td>${td(m["Trạng thái"])}${td(m.Bill)}${td(m["Kết quả"])}</tr>`)) : "") +
      ((s.ncc_lines || []).length ? `<div class="sub-h">Chi tiết từng dòng PO NCC</div>` + tbl(["PO NCC", "NCC", "Item code", "Tên hàng", "English name for customs", "Tên VAT", "SL", "SL đã nhận", "ETA"],
        s.ncc_lines.map(r => `<tr>${td(r.po)}${td(r.supplier)}${td(r.code)}${td(r.name)}${td(r.en)}${td(r.vat)}<td class="n">${fmt2.format(r.qty || 0)}</td>${td(r.received ?? "")}${td(r.eta)}</tr>`)) : "") +
      (s.tracking.length ? tbl(["Tracking KH", "ETA", "Cập nhật", "Hãng / AWB", "Đã giao", "Ghi chú"], s.tracking.map(t => `<tr>${td(t.status)}${td(t.eta)}${td(t.update)}${td([t.carrier, t.awb].filter(Boolean).join(" · "))}${td(t.delivered)}${td(t.note)}</tr>`)) : "") +
      (s.follows.length ? tbl(["Giao khách · Item", "Tên", "SL", "Hạn giao", "Trạng thái"], s.follows.map(t => `<tr>${td(t.code)}${td(t.name)}<td class="n">${fmt2.format(t.qty)}</td>${td(t.deadline)}${td(t.status)}</tr>`)) : "") +
      tbl(["Số hóa đơn", "Ngày HĐ", "Số tiền", "Thanh toán", "Hạn thu", "Ngày thu", "Ngày giao"], s.payments.map(p => `<tr>${td(p.invoice)}${td(p.invoice_date)}${td(p.amount, 1)}${td(p.status)}${td(p.eta)}${td(p.paid)}${td(p.delivered)}</tr>`)) +
      `<div class="sub-h">Thư mục / file chứng từ</div><div class="files">${f || '<span class="muted">Chưa có liên kết file khả dụng. Xem thêm tại Hóa đơn &amp; Chứng từ.</span>'}</div>`;
  }
  function paneInfo(x) {
    const i = x.info, kv = (k, v) => `<div class="kv"><small>${k}</small><b>${esc(v || "–")}</b></div>`;
    return `<div class="kvgrid">${kv("Số báo giá gốc", i.quotes.join(", "))}${kv("Pháp nhân", i.entity)}${kv("Điều khoản thanh toán", i.payment_term ? i.payment_term + " ngày" : "")}
      ${kv("Sale phụ trách", i.sales)}${kv("Sale trên PO", i.sales_owner)}${kv("Người lưu", i.created_by)}${kv("Lưu lúc", (i.created_at || "").replace("T", " ").slice(0, 16))}
      ${kv("Mã số thuế", i.tax_code)}${kv("Liên hệ", i.contact)}${kv("Địa chỉ", i.address)}</div>
      <div class="sub-h">Ghi chú / việc cần xử lý</div><div>${i.alerts.length ? i.alerts.map(a => `<span class="badge wait">${esc(a)}</span>`).join(" ") : '<span class="muted">Không có.</span>'}</div>`;
  }
  const PANES = { items: paneItems, cost: paneCost, ship: paneShip, info: paneInfo };
  function subFormatter(row) {   // khung chi tiết con xổ ngay dưới dòng PO (Inline Expandable Sub-tabs)
    const d = row.getData(), el = row.getElement();
    let box = el.querySelector(":scope > .po-sub");
    if (!expanded.has(d.key)) { if (box) box.remove(); return; }
    if (!box) {
      box = document.createElement("div"); box.className = "po-sub"; el.appendChild(box);
      ["click", "dblclick", "mousedown"].forEach(ev => box.addEventListener(ev, e => e.stopPropagation()));
    }
    const t = subTab.get(d.key) || "items";
    box.innerHTML = `<div class="subtabs">${subTabs.map(([k, l]) => `<button type="button" data-sub="${k}" class="${k === t ? "on" : ""}">${l}</button>`).join("")}</div><div class="subpane"><span class="muted">Đang tải…</span></div>`;
    box.querySelectorAll("[data-sub]").forEach(b => b.addEventListener("click", () => { subTab.set(d.key, b.dataset.sub); row.reformat(); }));
    getDetail(d).then(x => { if (box.isConnected) { box.querySelector(".subpane").innerHTML = PANES[t](x); row.normalizeHeight(); } })
      .catch(e => { if (box.isConnected) box.querySelector(".subpane").innerHTML = `<span class="neg">Không tải được: ${esc(e.message)}</span>`; });
  }
  function toggleRow(row) { const k = row.getData().key; expanded.has(k) ? expanded.delete(k) : expanded.add(k); row.reformat(); }
  async function ensureList(force) {
    if (listLoaded && !force) return; listLoaded = true;
    if (!list) {
      list = new Tabulator("#po-reg", { height: "100%", layout: "fitDataStretch", renderVertical: "basic", placeholder: "Đang tải…", index: "key",
        columnDefaults: { headerSort: true, resizable: "header", tooltip: false }, rowFormatter: subFormatter,
        initialSort: [{ column: "date_iso", dir: "desc" }],
        columns: [
          { title: "", field: "_x", width: 42, minWidth: 42, headerSort: false, hozAlign: "center", cssClass: "xcol", resizable: false,
            formatter: c => expanded.has(c.getRow().getData().key) ? "▼" : "▶", cellClick: (e, c) => { e.stopPropagation(); toggleRow(c.getRow()); } },
          { title: "Số PO", field: "number", minWidth: 150, formatter: c => `<a class="po-link" href="#" title="Xem hồ sơ PO">${esc(c.getValue())}</a>`,
            cellClick: (e, c) => { e.preventDefault(); e.stopPropagation(); openDrawer(c.getRow().getData()); } },
          { title: "Hoàn tất", field: "done_score", minWidth: 90, visible: false },   // tab ✅ Hoàn tất gốc: nhãn 🟡 x/8 ngay cạnh số PO
          { title: "Khách hàng", field: "customer_full", minWidth: 220, formatter: c => `${esc(c.getValue())} <small class="muted">${esc(c.getRow().getData().customer)}</small>` },
          { title: "End user (VND)", field: "end_user", minWidth: 120, hozAlign: "right", formatter: c => c.getValue() ? fmt0.format(c.getValue()) : "–" },
          { title: "Ngày PO", field: "date_iso", minWidth: 100, formatter: c => esc(c.getRow().getData().date) },
          { title: "Số item", field: "items", minWidth: 80, hozAlign: "right" },
          { title: "Trạng thái", field: "stage", minWidth: 140, formatter: c => stagePill(c.getValue()) },
          { title: "Tổng trị giá (VND)", field: "value", minWidth: 150, hozAlign: "right", formatter: c => vnd(c.getValue()) },
          { title: "Lãi dự kiến", field: "profit", minWidth: 150, hozAlign: "right",
            formatter: c => { const v = c.getValue(), d = c.getRow().getData(); if (v === null || v === undefined) return '<span class="muted">chưa có chi phí</span>';
              return `<span class="${v < 0 ? "neg" : "pos"}">${fmt0.format(v)}</span>${d.value ? ` <small class="muted">${fmt2.format(v / d.value * 100)}%</small>` : ""}`; } },
          // 30/11: các cột còn lại của bảng PO khách gốc (render_po_register ~14433-14438)
          { title: "Sale", field: "sales", minWidth: 110, formatter: c => esc(c.getValue() || "Chưa gán sale") },
          { title: "Người lưu", field: "created_by", minWidth: 100 },
          { title: "Đặt NCC", field: "placing", minWidth: 170, tooltip: true },
          { title: "Nhận từ NCC", field: "receiving", minWidth: 120 },
          { title: "Giao khách", field: "delivery", minWidth: 120 },
          { title: "Thanh toán", field: "payment", minWidth: 120 },
          { title: "Hạn giao gần nhất", field: "deadline_iso", minWidth: 120, formatter: c => esc(c.getRow().getData().deadline) },
          { title: "Cảnh báo", field: "alerts", minWidth: 220, tooltip: c => (c.getValue() || []).join(" · "), sorter: (a, b) => (a || []).length - (b || []).length,
            formatter: c => (c.getValue() || []).map(a => `<span class="badge wait">${esc(a)}</span>`).join(" ") },
          { title: "Nguồn", field: "source", minWidth: 100 },
          { title: "Thao tác", field: "_a", width: 90, minWidth: 90, headerSort: false, hozAlign: "center", resizable: false,
            formatter: () => `<button type="button" class="mini-edit">Sửa</button>`, cellClick: (e, c) => { e.stopPropagation(); editPO(c.getRow().getData()); } },
        ] });
      list.on("rowDblClick", (e, row) => editPO(row.getData()));
      $("#po-search").addEventListener("input", debounce(applyListFilter, 120));
      $$("#po-filter button").forEach(b => b.addEventListener("click", () => { stFilter = b.dataset.st; applyListFilter(); }));
    }
    try {
      const r = await fetch(API + "/api/po/register").then(x => { if (!x.ok) throw new Error("HTTP " + x.status); return x.json(); });
      SCALE = Object.fromEntries((r.scale || []).map(s => [s.name, s])); REG = r.rows || []; DETAIL.clear();
      await list.setData(REG); applyListFilter();
    } catch (e) { listLoaded = false; list.setData([]); toast("Không đọc được danh sách PO: " + e.message, true); }
  }

  /* ---------- Ngăn kéo hồ sơ PO (Slide-over Drawer, 45% bên phải) ---------- */
  let drEdit = () => {};
  function showDrawer() { $("#po-drawer").classList.add("open"); $("#po-drawer").setAttribute("aria-hidden", "false"); $("#po-drawer-mask").hidden = false; }
  function openDrawer(d) {
    curReg = d; curNcc = null; drEdit = () => editPO(d); $("#dr-edit").textContent = "Sửa";
    $("#dr-title").innerHTML = `PO <span class="po-link">${esc(d.number)}</span> · ${esc(d.customer_full)} ${stagePill(d.stage)}`;
    $("#dr-body").innerHTML = '<span class="muted">Đang tải hồ sơ…</span>';
    showDrawer();
    getDetail(d).then(x => {
      if (curReg !== d) return;
      const h = x.head, pdf = x.ship.files.filter(f => f.kind !== "PO NCC");
      const hist = x.history.map(a => `<tr>${td(a.ts)}${td(a.user)}${td(a.action)}${td(a.detail)}</tr>`);
      const kv = (k, v, cls) => `<div class="kv"><small>${k}</small><b class="${cls || ""}">${v}</b></div>`;
      $("#dr-body").innerHTML = `
        <div class="kvgrid">
          ${kv("Khách hàng", `${esc(h.customer_full)} (${esc(h.customer)})`)}${kv("Ngày PO", esc(h.date))}
          ${kv("Số item", h.items)}${kv("Tổng trị giá (VND)", vnd(h.value))}
          ${kv("Lãi dự kiến", vnd(h.profit), (h.profit || 0) < 0 ? "neg" : "pos")}${kv("End user (VND)", vnd(h.end_user))}
          ${kv("Đặt NCC", esc(h.placing))}${kv("Nhận · Giao · Thu", `${esc(h.receiving)} · ${esc(h.delivery)} · ${esc(h.payment)}`)}
        </div>
        <h4>📝 Thông tin khác</h4>${paneInfo(x)}
        <h4>📦 Danh sách hàng</h4>${paneItems(x)}
        <h4>💰 Chi phí &amp; Lãi</h4>${paneCost(x)}
        <h4>🚚 Giao hàng &amp; Chứng từ</h4>${paneShip(x)}
        <h4>📄 File PO đính kèm</h4>${pdf.length ? pdf.map(f => `<div class="pdfrow">${f.link ? `<a href="${esc(f.link)}" target="_blank" rel="noopener">${esc(f.kind ? f.kind + " · " : "")}${esc(f.name)}</a>` : esc(f.name)}${f.file_id ? ` <button type="button" data-prev="${esc(f.file_id)}">👁 Xem tại đây</button>` : ""}</div>`).join("") : '<p class="muted">Chưa có file PO khách gắn với PO này (Hóa đơn &amp; Chứng từ).</p>'}
        <div id="dr-prev"></div>
        <h4>🕘 Lịch sử thay đổi</h4>${tbl(["Lúc", "Người", "Thao tác", "Chi tiết"], hist)}`;
      $$("#dr-body [data-prev]").forEach(b => b.addEventListener("click", () => {
        $("#dr-prev").innerHTML = `<iframe class="pdf" src="https://drive.google.com/file/d/${encodeURIComponent(b.dataset.prev)}/preview"></iframe>`; }));
    }).catch(e => { $("#dr-body").innerHTML = `<span class="neg">Không tải được hồ sơ: ${esc(e.message)}</span>`; });
  }
  function closeDrawer() { $("#po-drawer").classList.remove("open"); $("#po-drawer").setAttribute("aria-hidden", "true"); $("#po-drawer-mask").hidden = true; }
  const drawerOpen = () => $("#po-drawer").classList.contains("open");

  /* ---------- DETAIL_VIEW: header + khối tóm tắt 2 cột ---------- */
  function setSumBox() {
    const rows = grid ? grid.getData().filter(r => String(r.No) !== "TOTAL") : [];
    const sum = c => rows.reduce((a, r) => a + (Number(r[c]) || 0), 0);
    const c = cur ? customerRec(cur.customer) : {};
    $("#ps-no").textContent = (cur && cur.po_number) || "(chưa có số)";
    $("#ps-cust").textContent = cur ? (c.eng_name || c.vn_name ? `${c.eng_name || c.vn_name} (${cur.customer})` : cur.customer) : "";
    $("#ps-date").textContent = (cur && cur.order_date) || "";
    $("#ps-eu").textContent = fmt0.format(sum("End user(%)")) + " VND";
    $("#ps-n").textContent = rows.filter(r => r["Item code"] || r["Item name"]).length;
    $("#ps-val").textContent = fmt0.format(sum("Total price(VND)")) + " VND";
    $("#ps-st").innerHTML = cur && cur.isNew ? '<span class="badge wait">Mới · chưa lưu</span>' : stagePill(curStage);
  }
  function setTitle(extra) {
    $("#po-title").innerHTML = `PO: ${esc((cur && cur.po_number) || "(chưa có số)")} <span class="muted">(${cur && cur.isNew ? "New" : "Editing"})</span>` + (extra || "");
  }
  async function editPO(d) {
    curStage = d.stage || ""; showView("detail");
    await openPO({ po_number: d.number, customer: d.customer, order_date: d.date });
  }
  function backToList() {
    if (cur && cur.isNew && grid && grid.getData().some(r => r["Item code"] || r["Item name"]) &&
        !confirm("Rời màn PO mới? Bảng chưa bấm 💾 Lưu PO sẽ không được lưu vào hệ thống.")) return;
    showView("list"); ensureList(true);
  }

  /* ---------- 🗑️ Xóa PO (po_delete_btn → quick_delete gốc: quyền Giám đốc/Admin + mật khẩu + RPC crm_recover_data có bản chụp) ---------- */
  let delNcc = null;   // 30/11: hộp xoá dùng chung cho PO NCC (po_delete_btn(..., supplier, customer_po, key="regncc") gốc)
  function askDelete() {
    if (!cur || cur.isNew) return toast("PO chưa lưu – không có gì để xoá. Dùng ← Quay lại danh sách PO để bỏ bảng đang làm.", true);
    delNcc = null;
    $("#podel-what").innerHTML = `PO <b>${esc(cur.po_number)}</b> · ${esc(cur.customer)} · ${esc(cur.order_date || "")}`;
    $("#podel-pw").value = ""; $("#dlg-podel").showModal(); setTimeout(() => $("#podel-cancel").focus(), 0);
  }
  function askDeleteNcc(d) {
    delNcc = d;
    $("#podel-what").innerHTML = `PO NCC <b>${esc(d.number)}</b> · ${esc(d.supplier)} · PO khách ${esc(d.customer_po || "–")} · ${esc(d.customer)}`;
    $("#podel-pw").value = ""; $("#dlg-podel").showModal(); setTimeout(() => $("#podel-cancel").focus(), 0);
  }
  async function doDeleteNcc(user, pw) {
    const d = delNcc;
    const r = await api("/api/po/ncc-delete", { customer: d.customer, number: d.number, supplier: d.supplier, customer_po: d.customer_po, user, password: pw });
    if (!r.ok) return toast(r.error || "Chưa xoá", true, 9000);
    $("#dlg-podel").close(); toast(r.message, false, 9000); delNcc = null; closeDrawer(); ensureNcc(true); listLoaded = false; delLoaded = false;
  }
  async function doDelete() {
    const user = currentUser(); if (!user) return toast("Cần tài khoản người xoá", true);
    const pw = $("#podel-pw").value; if (!pw) { $("#podel-pw").focus(); return toast("Nhập mật khẩu của bạn để xác nhận xoá", true); }
    $("#podel-go").disabled = true;
    if (delNcc) {
      try { await doDeleteNcc(user, pw); } catch (e) { toast("Chưa xoá: " + e.message, true, 9000); }
      finally { $("#podel-go").disabled = false; $("#podel-pw").value = ""; }
      return;
    }
    try {
      const r = await api("/api/po/delete", { customer: cur.customer, number: cur.po_number, user, password: pw, base_version: cur.version || "" });
      if (!r.ok) return toast(r.error || "Chưa xoá", true, 9000);
      $("#dlg-podel").close(); toast(r.message, false, 9000);
      cur = null; delLoaded = false; nccLoaded = false; await grid.setData([]); showView("list"); ensureList(true);
    } catch (e) { if (occFail(e)) $("#dlg-podel").close(); else toast("Chưa xoá: " + e.message, true, 9000); }
    finally { $("#podel-go").disabled = false; $("#podel-pw").value = ""; }
  }

  async function openPO(g) {
    try {
      cur = g; setTitle(); $("#po-ncc-out").innerHTML = ""; $("#po-overwrite").checked = false;
      // 30/11 chống ghi đè: bảng chi tiết đã lưu + phiên bản (xmin) đọc cùng 1 lần -> gửi lại khi bấm Lưu
      const ver = await api("/api/doc/version", { kind: "po", customer: g.customer, number: g.po_number });
      const cfg = ver.full_data && ver.full_data.length ? { full_data: ver.full_data.map((r, i) => Object.assign({}, r, { _base_ver: ver.row_versions[i] })) } : null;
      g.version = ver.version || ""; OCC.hide();
      const lines = await db("db_customer_orders", { select: "item_code,item_name,specs,qty,unit_price,quote_ref,has_logo,customs_method,category", po_number: "eq." + g.po_number, customer: "eq." + g.customer, order: "id" });
      let rows;
      if (cfg) rows = cfg.full_data.filter(r => String(r.No) !== "TOTAL").map(r => { const x = Object.assign({}, r); delete x.Select; return x; });
      else {   // PO chưa có bảng chi phí: lấy dòng hàng từ PO khách
        rows = lines.map((l, i) => ({ No: i + 1, "Item code": l.item_code, "Item name": l.item_name, "SPECS": l.specs, "Q'ty": l.qty, "Unit price(VND)": l.unit_price, "Báo giá nguồn": l.quote_ref || "" }));
        toast("PO chưa có bảng chi phí – hiện dòng hàng từ PO khách, nhập giá mua / AP để tính lãi");
      }
      rows.forEach((r, i) => {   // bảng PO gốc luôn đủ các cột chi phí (save_cost cộng tổng từng cột)
        r._rid = newRid();
        if (!("SPECS" in r) && "Specs" in r) r.SPECS = r.Specs;
        if (!("Specs" in r) && "SPECS" in r) r.Specs = r.SPECS;
        ["Buying price(RMB)", "Exchange rate", "Buying price(VND)", "AP price(VND)", ...MONEY_IN].forEach(c => { if (!(c in r)) r[c] = 0; });
        const l = lines[i] || {};   // Logo / Khai báo / Loại hàng đã lưu ở PO khách
        if (!r.Logo && l.has_logo) r.Logo = l.has_logo;
        if (!r["Khai báo"] && l.customs_method) r["Khai báo"] = l.customs_method;
        if (!r["Loại hàng"] && l.category) r["Loại hàng"] = l.category;
      });
      await grid.setData(rows); setSumBox(); await recalc(); loadPcts(); await fillNames(); occMark();
      $("#po-save").hidden = false; $("#po-delete").hidden = false;   // PO trong danh sách = đã lưu -> có nút 💾 Lưu chi phí (như bản gốc)
      try {   // khóa kỳ (erp_period_lock gốc): PO có ngày <= ngày khóa -> khóa nút Lưu
        const lk = await api("/api/period-lock", { date: g.order_date || "" });
        ["#po-save", "#po-save-full", "#po-save-sales", "#po-save-ncc"].forEach(s => { $(s).disabled = !!lk.locked; if (lk.locked) $(s).title = lk.message; });
        setTitle(lk.locked ? ` <span class="badge bad">${esc(lk.message)}</span>` : "");
      } catch (_) {}
    } catch (e) { toast("Không mở được PO: " + e.message, true, 6000); }
  }

  /* 30/11 chống ghi đè: ảnh chụp lúc mở (dòng nào đã lưu, nội dung) -> lúc Lưu chỉ gửi kèm dòng created / updated / deleted */
  let SNAP = new Map(), BASE = [];
  function occMark() {
    const rows = grid.getData().filter(r => String(r.No) !== "TOTAL");
    SNAP = OCC.snapshot(rows); BASE = rows.filter(r => r._base_ver).map(r => ({ _rid: r._rid, _base_ver: r._base_ver }));
  }
  function occBody(extra) {
    const b = poBody(extra);
    b.base_version = cur && !cur.isNew ? (cur.version || "") : "";
    if (cur && !cur.isNew && BASE.length) b.changes = OCC.changes(b.rows, SNAP, BASE);   // chỉ khi bảng mở từ bảng chi tiết đã lưu (có phiên bản dòng)
    return b;
  }
  async function occDone(r) {   // lưu xong: nhận phiên bản mới; người khác vừa sửa dòng khác -> server đã ghép, hiện bảng ghép
    if (!r || !r.ok || !cur) return;
    if (r.version !== undefined) cur.version = r.version;
    const vers = r.row_versions || [];
    if (r.merged && Array.isArray(r.rows)) {
      await grid.setData(r.rows.map((x, i) => Object.assign(x, { _rid: newRid(), _base_ver: vers[i] })));
      setSumBox(); await recalc();
    } else if (vers.length) {
      const rows = grid.getData().filter(x => String(x.No) !== "TOTAL");
      if (rows.length === vers.length) await grid.updateData(rows.map((x, i) => ({ _rid: x._rid, _base_ver: vers[i] })));
    }
    occMark();
  }
  function occFail(e) {   // 409: cảnh báo + 🔄 Tải dữ liệu mới nhất (mở lại PO từ DB)
    if (!e || !e.conflict) return false;
    const g = { po_number: cur.po_number, customer: cur.customer, order_date: cur.order_date };
    OCC.show(e.conflict, () => openPO(g));
    return true;
  }

  async function recalc() {
    if (!grid) return; if (busy) { pending = true; return; } busy = true; pending = false;
    try {
      const rows = grid.getData();
      if (!rows.length) return;
      const cit = (await api("/api/utils/parse-number", { values: [$("#po-cit").value], default: 20 })).values[0];
      const res = await api("/api/po/calculate", { rows, cit_pct: cit });
      if (res.rows && res.rows.length) await grid.updateData(res.rows);
      setSumBox(); const s = res.summary || {}; const rev = res.rows.reduce((a, r) => a + (Number(r["Total price(VND)"]) || 0), 0);
      const cell = (lab, v, pc) => `<div><small>${lab}</small><b class="${v < 0 ? "neg" : ""}">${pc ? fmt2.format(v || 0) + "%" : fmt0.format(v || 0)}</b></div>`;
      $("#po-summary").innerHTML = cell("Doanh số (VND)", rev) + cell("Lãi trước thuế", s.pre) + cell("Thuế TNDN ước tính", s.cit) + cell("Lãi sau thuế", s.after) +
        cell("% lãi sau thuế", s.after_pct, true) + `<div id="po-actual-box"></div>`;
      const bad = res.checks?.ap_over_rows || [];
      $("#po-warns").innerHTML = bad.length ? `<div>🔴 Dòng ${bad.join(", ")}: AP price > Unit price (GAP âm) → lãi đang bị tính cao hơn thực tế.</div>` : "";
    } catch (e) { toast("Lỗi tính PO: " + (e && e.message ? e.message : String(e)), true); }
    finally { busy = false; if (pending) recalc(); }
  }
  const recalcSoon = debounce(recalc, 120);

  function onEdited(cell) {
    const f = cell.getField(), row = cell.getRow(), d = row.getData();
    if (MONEY_IN.includes(f) && String(d._hidden_cfg || "").trim()) {   // số tiền gõ tay 1 dòng -> giữ (cột _manual như tab PO gốc)
      const man = new Set(parseJSON(d._manual, []) || []); man.add(f); row.update({ _manual: JSON.stringify([...man].sort()) });
    }
    if (f === "Item code" || f === "Item name") fillNames([row.getData()]);
    recalcSoon();
  }

  /* ---------- Ô % chi phí cả PO (po_row_pct / po_apply_pct gốc) ---------- */
  const poBody = extra => Object.assign({ customer: cur ? cur.customer : "", po_no: cur ? cur.po_number : "", po_date: cur ? cur.order_date : "",
    user: QS.get("user") || localStorage.getItem("apl_user") || "", rows: grid.getData().filter(r => String(r.No) !== "TOTAL") }, extra || {});
  async function loadPcts() {
    try {
      const p = await api("/api/po/row-pcts", poBody());
      $$("[data-pp]").forEach(e => { e.value = fmt2.format(p[e.dataset.pp] || 0).replace(/,/g, ""); });
      $("#po-cfg-sum").textContent = PCT_KEYS.map((k, i) => `${["End user", "Buyer", "Thuế NK", "VAT", "Quản lý", "Payback"][i]} ${fmt2.format(p[k] || 0)}%`).join(" · ");
    } catch (_) {}
  }
  async function applyPct(key, val) {
    if (!cur) return toast("Chọn PO trước");
    try {
      const v = (await api("/api/utils/parse-number", { values: [val], default: 0 })).values[0];
      const r = await api("/api/po/apply-pct", poBody({ key, value: v }));
      const rids = grid.getData().filter(r => String(r.No) !== "TOTAL").map(r => r._rid);
      await grid.updateData(r.rows.map((x, i) => Object.assign(x, { _rid: rids[i] })));
      toast("Đã áp % cho cả PO – tiền từng dòng đã tính lại"); recalc(); loadPcts();
    } catch (e) { toast("Lỗi áp %: " + e.message, true); }
  }
  function setAll(col, v) {   // Logo / Khai báo áp cho cả PO (po_all_logo / po_all_decl gốc)
    if (!v) return; grid.updateData(grid.getData().map(r => ({ _rid: r._rid, [col]: v }))); toast(`Đã đặt ${col}: ${v} cho cả PO`);
  }

  /* ---------- Thanh theo ngữ cảnh ---------- */
  const tickedRows = () => grid.getRows().filter(r => r.getData().__sel);
  function updateCtx() { const n = tickedRows().length; $("#po-ctx").hidden = n === 0; $("#po-ctx-n").textContent = `${n} dòng đang chọn`; }
  function renumber() {
    let n = 0; const upd = [];
    grid.getRows().forEach(row => { n++; if (String(row.getData().No) !== String(n)) upd.push({ _rid: row.getData()._rid, No: n }); });
    if (upd.length) grid.updateData(upd);
  }
  function moveTicked() {   // move_rows gốc
    const to = parseInt($("#po-move-to").value, 10); if (!(to >= 1)) return toast("Gõ số No muốn chuyển tới", true);
    const all = grid.getData(), moved = all.filter(r => r.__sel), rest = all.filter(r => !r.__sel);
    if (!moved.length || moved.length === all.length) return;
    const pos = Math.max(0, Math.min(to - 1, rest.length));
    grid.setData([...rest.slice(0, pos), ...moved, ...rest.slice(pos)].map((r, i) => Object.assign(r, { No: i + 1 }))); updateCtx(); recalcSoon();
  }

  async function actual() {
    if (!cur) return toast("Chọn PO trước");
    try {
      toast("Đang tính giá vốn thực tế…");
      const r = await api("/api/cost-recalc/snapshot", { keys: [[cur.customer, cur.po_number]] });
      const s = (r.snapshot || [])[0];
      if (!s || !s.n) return toast("PO chưa có dữ liệu giá vốn thực tế (PO NCC / tờ khai / chi phí)");
      const pct = s.revenue ? s.profit / s.revenue * 100 : 0;
      $("#po-actual-box").outerHTML = `<div><small>Giá vốn thực tế</small><b>${fmt0.format(s.cost)}</b></div><div><small>Lãi thực</small><b class="${s.profit < 0 ? "neg" : ""}">${fmt0.format(s.profit)}</b></div><div><small>% lãi thực</small><b>${fmt2.format(pct)}%</b></div>`;
    } catch (e) { toast("Lỗi: " + e.message, true); }
  }

  function info(title, html) { $("#info-title").textContent = title; $("#info-body").innerHTML = html; $("#dlg-info").showModal(); }
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* Lãi báo giá ↔ Lãi HQ (erp_customs_profit.po_view gốc) */
  async function hqProfit() {
    if (!cur) return toast("Chọn PO trước");
    try {
      const r = await api("/api/po/hq-profit", { customer: cur.customer, po: cur.po_number });
      const t = r.total || {};
      if (!r.rows || !r.rows.length) return info("🛃 Lãi HQ", "<p>PO chưa có bảng chi phí (báo giá → PO) nên chưa tính được lãi theo HQ.</p>");
      const keys = Object.keys(r.rows[0]);
      const head = keys.map(k => `<th>${esc(k)}</th>`).join("");
      const body = r.rows.map(x => "<tr>" + keys.map(k => `<td class="${typeof x[k] === "number" ? "n" : ""}">${typeof x[k] === "number" ? fmt0.format(x[k]) : esc(x[k])}</td>`).join("") + "</tr>").join("");
      const foot = "<tr><td colspan='2'><b>Tổng</b></td>" + keys.slice(2).map(k => `<td class="n"><b>${fmt0.format(t[k] || 0)}</b></td>`).join("") + "</tr>";
      const mg = t["Trị giá bán"] ? t["Lãi theo HQ"] / t["Trị giá bán"] * 100 : 0;
      info(`🛃 PO ${cur.po_number} · Lãi lý thuyết ${fmt0.format(t["Lãi lý thuyết"] || 0)} ↔ Lãi theo HQ ${fmt0.format(t["Lãi theo HQ"] || 0)} (${fmt2.format(mg)}%)`,
        `<p class="hint">Tỉ lệ khai HQ: ${r.saved ? "đã lưu " + fmt2.format((1 - r.rate) * 100) + "% profit" : "chưa lưu – tạm tính theo dòng / mặc định 5%"}.` +
        (t["Giá mua khai HQ"] < t["Giá mua PO"] ? ` <b style="color:var(--orange)">Giá khai ${fmt0.format(t["Giá mua khai HQ"])} thấp hơn giá mua ${fmt0.format(t["Giá mua PO"])}, dễ bị HQ hỏi.</b>` : "") +
        `</p><div class="tblwrap"><table class="tbl"><thead><tr>${head}</tr></thead><tbody>${body}${foot}</tbody></table></div>`);
    } catch (e) { toast("Lỗi: " + e.message, true); }
  }

  /* Gợi ý HS cho dòng đang chọn (erp_hs_suggest.candidates gốc) */
  async function hsSuggest() {
    const row = tickedRows()[0]; if (!row) return toast("Tick 1 dòng cần gợi ý HS");
    const d = row.getData();
    const text = [d["English name for customs"], d["Item name"], d.SPECS ?? d.Specs].filter(Boolean).join(" ");
    try {
      const r = await api("/api/customs/hs-suggest", { text, code: d["Item code"] || "", name: d["Item name"] || "" });
      const c = r.candidates || [];
      info(`🔎 Gợi ý HS · dòng ${d.No} · ${d["Item code"] || d["Item name"] || ""}`, c.length ?
        `<table class="tbl"><thead><tr><th>Mã HS</th><th>Thuế NK %</th><th>Mô tả</th><th>Nguồn</th><th>Điểm</th></tr></thead><tbody>` +
        c.map(x => `<tr><td>${esc(x.hs_code)}</td><td class="n">${x.tax_pct ?? ""}</td><td>${esc(x.desc)}</td><td>${esc(x.src)}</td><td class="n">${fmt2.format(x.score || 0)}</td></tr>`).join("") + "</tbody></table>"
        : "<p>Chưa có dữ liệu tờ khai / IMPORT DATA trùng mô tả này.</p>");
    } catch (e) { toast("Lỗi: " + e.message, true); }
  }

  /* ---------- Các nút lưu gốc ---------- */
  async function saveCost() {
    if (!cur) return toast("Chọn PO trước");
    const user = currentUser(); if (!user) return toast("Cần tên người lưu", true);
    try {
      await recalc();
      const r = await api("/api/po/save-cost", occBody({ user }));
      toast(r.ok ? r.message : r.error, !r.ok, 9000); await occDone(r);
    } catch (e) { if (!occFail(e)) toast("Lỗi lưu chi phí: " + e.message, true, 9000); }
  }
  const b64 = bytes => `data:application/octet-stream;base64,${bytes}`;
  function showNccOut(outs) {
    $("#po-ncc-out").innerHTML = (outs || []).map((o, i) => `<div class="ncc"><b>🏭 ${esc(o.supplier)}</b> · PO NCC <b>${esc(o.po)}</b>
      ${o.link ? `<a href="${esc(o.link)}" target="_blank"><button type="button">📂 Mở Google Drive</button></a>` : "<span class='hint'>☁️ Chưa lưu được lên Drive</span>"}
      ${o.folder ? `<a href="${esc(o.folder)}" target="_blank"><button type="button">📁 Thư mục Excel + TXT</button></a>` : ""}
      <a download="${esc(o.fname)}" href="${b64(o.data)}"><button type="button">📥 Tải file PO</button></a>
      <a download="${esc(o.po)}.txt" href="data:text/plain;charset=utf-8,${encodeURIComponent(o.text || "")}"><button type="button">📋 Tải nội dung TXT</button></a>
      <button type="button" data-confirm="${esc(o.po)}">✅ Đã đặt hàng với NCC</button>
      <pre>${esc(o.text || "")}</pre></div>`).join("");
    $$("#po-ncc-out [data-confirm]").forEach(b => b.addEventListener("click", async () => {
      if (!confirm(`Đã gửi file PO ${b.dataset.confirm} cho NCC và NCC đã xác nhận đơn?`)) return;
      try { const r = await api("/api/po/confirm-ncc", { po_no: b.dataset.confirm, user: currentUser() }); toast(r.message); b.disabled = true; }
      catch (e) { toast(e.message, true); }
    }));
  }
  async function savePO(mode) {
    if (!cur) return toast("Chọn PO trước");
    const user = currentUser(); if (!user) return toast("Cần tên người lưu", true);
    try {
      await recalc();
      toast(mode === "ncc" ? "Đang đặt hàng NCC…" : "Đang lưu PO…");
      const r = await api("/api/po/save", occBody({ user, mode, overwrite: $("#po-overwrite").checked }));
      (r.messages || []).filter(m => m.kind !== "error").forEach(m => toast(m.text, m.kind === "warning", 8000));
      if (!r.ok) return toast(r.error || "Chưa lưu được", true, 10000);
      toast(r.message + (r.warning ? " " + r.warning : ""), !!r.warning, 10000);
      if (r.doc_err) toast("⚠️ " + r.doc_err + " – thêm tay ở Hóa đơn & Chứng từ.", true, 9000);
      (r.pay_warn || []).forEach(w => toast("⚠️ " + w, true, 9000));
      showNccOut(r.ncc_out);
      if (cur.isNew && (mode === "full" || mode === "sales")) { cur.isNew = false; $("#po-save").hidden = false; $("#po-delete").hidden = false; setTitle(); setSumBox(); }
      await occDone(r);
      listLoaded = false;
    } catch (e) { if (!occFail(e)) toast("Lỗi lưu PO: " + e.message, true, 10000); }
  }

  /* ---------- ＋ Nhập PO mới · 🚀 Tải PO & Load Lịch Sử (khối gốc chạy nguyên văn qua /api/po/load) ---------- */
  const fileB64 = f => new Promise((ok, err) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",", 2)[1]); r.onerror = err; r.readAsDataURL(f); });
  async function npDefaults() {
    const c = $("#np-cust").value.trim(); if (!c) return;
    try { const d = await api("/api/po/defaults", { customer: c }); $$("[data-np]").forEach(e => { e.value = d["d_" + e.dataset.np] ?? 0; }); } catch (_) {}
  }
  function newPODialog() {
    $("#np-date").value = new Date().toISOString().slice(0, 10); $("#np-files").value = "";
    $$("[data-np]").forEach(e => { e.value = e.value || 0; });
    // DETAIL_VIEW toàn màn hình cho PO mới (ẩn danh sách), hộp nhập PO nổi bên trên
    cur = { po_number: "", customer: "", order_date: "", isNew: true }; curStage = ""; npDone = false;
    $("#po-ncc-out").innerHTML = ""; $("#po-save").hidden = true; $("#po-delete").hidden = true;
    ["#po-save-full", "#po-save-sales", "#po-save-ncc"].forEach(x => { $(x).disabled = false; });
    grid.setData([]); showView("detail"); setTitle(` <span class="badge wait">chưa lưu</span>`); setSumBox(); $("#po-summary").innerHTML = ""; $("#po-warns").innerHTML = "";
    $("#dlg-newpo").showModal();
  }
  let npDone = false;
  const dmy = iso => iso ? iso.split("-").reverse().join("/") : "";
  async function startNewPO(rows, info) {
    cur = { po_number: info.po_no, customer: info.customer, order_date: info.po_date, isNew: true };
    curStage = ""; showView("detail"); setTitle(` <span class="badge wait">chưa lưu</span>`);
    $("#po-save").hidden = true; $("#po-delete").hidden = true; $("#po-overwrite").checked = false; $("#po-ncc-out").innerHTML = "";
    ["#po-save-full", "#po-save-sales", "#po-save-ncc"].forEach(s => { $(s).disabled = false; });
    rows.forEach(r => { r._rid = newRid(); ["Buying price(RMB)", "Exchange rate", "Buying price(VND)", "AP price(VND)", ...MONEY_IN].forEach(c => { if (!(c in r)) r[c] = 0; }); });
    await grid.setData(rows); setSumBox(); recalc(); loadPcts(); fillNames();
  }
  async function npLoad(empty) {
    const customer = $("#np-cust").value.trim(), po_no = $("#np-no").value.trim(), po_date = dmy($("#np-date").value);
    if (empty) {
      if (!customer) return toast("Chưa chọn Khách hàng!", true);
      npDone = true; $("#dlg-newpo").close();
      return startNewPO(Array.from({ length: 10 }, (_, i) => ({ No: i + 1, "Q'ty": 1 })), { customer, po_no, po_date });
    }
    const files = [...$("#np-files").files];
    if (!files.length) return toast("Chưa upload file PO!", true);
    try {
      toast("Đang đọc file PO… (PDF/ảnh cần OCR có thể mất 10-40 giây)", false, 8000);
      const cfg = Object.fromEntries($$("[data-np]").map(e => [e.dataset.np, Number(String(e.value).replace(",", ".")) || 0]));
      const r = await api("/api/po/load", { user: currentUser(), customer, po_no, po_date, cfg,
        files: await Promise.all(files.map(async f => ({ name: f.name, type: f.type, data: await fileB64(f) }))) });
      (r.messages || []).forEach(m => toast(m.text, m.kind === "error" || m.kind === "warning", 9000));
      if (r.batch) {   // Multi PO: file có nhiều số PO -> bản xem trước + 'Lưu PO mới vào doanh số' (như tab PO gốc)
        npDone = true; $("#dlg-newpo").close(); showView("list"); ensureList();
        return showMulti(r.batch);
      }
      if (!r.ok) return;
      npDone = true; $("#dlg-newpo").close();
      startNewPO(r.rows, { customer: r.customer || customer, po_no: r.po_no || po_no, po_date: r.po_date || po_date });
    } catch (e) { toast("Lỗi: " + e.message, true, 9000); }
  }

  async function exportStd() {
    if (!cur) return toast("Chọn PO trước");
    const c = customerRec(cur.customer);
    const lines = grid.getData().filter(r => String(r.No) !== "TOTAL").map(r => ({ name: r["Item name"], code: r["Item code"], specs: r["SPECS"] ?? r["Specs"], qty: r["Q'ty"], price: r["Unit price(VND)"], note: r["Remark"] || "" }));
    try { await apiFile("/api/export/po-standard", { customer: { short: cur.customer, name: c.eng_name || c.vn_name || "", address: c.address_1 || "" }, po_no: cur.po_number, po_date: cur.order_date || "", lines }, "PO.xlsx"); }
    catch (e) { toast(e.message, true); }
  }

  window.addEventListener("load", async () => {
    try { OPTS = await fetch(API + "/api/po/options").then(r => r.json()); } catch (_) {}
    $("#po-all-logo").innerHTML = `<option value="">— chọn —</option>` + (OPTS.logo || []).map(x => `<option>${x}</option>`).join("");
    $("#po-all-decl").innerHTML = `<option value="">— chọn —</option>` + (OPTS.decl || []).map(x => `<option>${x}</option>`).join("");
    grid = new Tabulator("#po-grid", excelGridOptions({ data: [], columns: cols(), placeholder: "Chưa có dòng hàng – ⋯ → ＋ 10 dòng hoặc dán từ Excel", movableRows: true }));
    grid.on("cellEdited", onEdited);
    grid.on("clipboardPasted", () => { recalcSoon(); fillNames(); });
    grid.on("rowMoved", () => { renumber(); recalcSoon(); });
    $("#po-cit").addEventListener("change", recalcSoon);
    $$("[data-pp]").forEach(e => e.addEventListener("keydown", ev => { if (ev.key === "Enter") applyPct(e.dataset.pp, e.value); }));
    $$("[data-pp]").forEach(e => e.addEventListener("change", () => applyPct(e.dataset.pp, e.value)));
    $("#po-all-logo").addEventListener("change", e => setAll("Logo", e.target.value));
    $("#po-all-decl").addEventListener("change", e => setAll("Khai báo", e.target.value));
    $("#po-actual").addEventListener("click", actual);
    $("#po-save").addEventListener("click", saveCost);
    $("#po-save-full").addEventListener("click", () => savePO("full"));
    $("#po-save-sales").addEventListener("click", () => savePO("sales"));
    $("#po-save-ncc").addEventListener("click", () => savePO("ncc"));
    $("#po-hq").addEventListener("click", hqProfit);
    $("#po-hs").addEventListener("click", hsSuggest);
    $("#po-del").addEventListener("click", () => { const rows = tickedRows(); if (rows.length && confirm(`Xoá ${rows.length} dòng khỏi bảng PO?`)) { rows.forEach(r => r.delete()); renumber(); updateCtx(); recalcSoon(); } });
    $("#po-move-btn").addEventListener("click", moveTicked);
    $("#po-ctx-clear").addEventListener("click", () => { grid.updateData(tickedRows().map(r => ({ _rid: r.getData()._rid, __sel: false }))); updateCtx(); });
    $("#po-xlsx").addEventListener("click", exportStd);
    $("#po-new").addEventListener("click", newPODialog);
    /* LIST_VIEW ⇄ DETAIL_VIEW, ngăn kéo, xoá PO */
    $("#po-back").addEventListener("click", backToList);
    $("#po-delete").addEventListener("click", askDelete);
    $("#podel-go").addEventListener("click", doDelete);
    $("#podel-pw").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); doDelete(); } });
    $("#dr-close").addEventListener("click", closeDrawer);
    $("#po-drawer-mask").addEventListener("click", closeDrawer);
    $("#dr-edit").addEventListener("click", () => drEdit());
    /* 30/11: 3 màn danh sách · PO NCC · Đã xoá · Multi PO */
    $$("#po-mode button").forEach(b => b.addEventListener("click", () => setMode(b.dataset.mode)));
    $$("#po-arc button").forEach(b => b.addEventListener("click", () => setMode("arc", b.dataset.arc)));
    $("#po-ncc-state").addEventListener("change", applyListFilter);
    $("#po-done-xlsx").addEventListener("click", doneXlsx);
    $("#pores-go").addEventListener("click", doRestore);
    $("#pores-pw").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); doRestore(); } });
    $("#mp-save").addEventListener("click", saveMulti);
    document.addEventListener("keydown", e => { if (e.key === "Escape" && drawerOpen() && !document.querySelector("dialog[open]")) closeDrawer(); });
    $("#po-list-reload").addEventListener("click", () => MODE === "ncc" ? ensureNcc(true) : MODE === "arc" && ARC === "del" ? ensureDel(true) : ensureList(true));
    $("#po-list-expand").addEventListener("click", () => {
      const rows = list ? list.getRows("active") : []; const open = rows.some(r => !expanded.has(r.getData().key));
      rows.forEach(r => { if (open) expanded.add(r.getData().key); else expanded.delete(r.getData().key); r.reformat(); });
    });
    $("#po-list-csv").addEventListener("click", () => {
      const [t, name] = MODE === "ncc" ? [nccList, "DANH_SACH_PO_NCC"] : MODE === "arc" && ARC === "del" ? [delList, "PO_DA_XOA"] : [list, MODE === "arc" ? "PO_HOAN_TAT" : "DANH_SACH_PO"];
      if (t) t.download("csv", name + ".csv", { bom: true });
    });
    $("#po-add10").addEventListener("click", () => {
      const n = grid.getData().length; grid.addData(Array.from({ length: 10 }, (_, i) => ({ _rid: newRid(), No: n + i + 1, "Q'ty": 1,
        ...Object.fromEntries(["Buying price(RMB)", "Exchange rate", "Buying price(VND)", "AP price(VND)", ...MONEY_IN].map(c => [c, 0])) })));
    });
    grid.on("cellClick", (e, cell) => {   // viền sáng dòng đang chọn
      $$("#po-grid .tabulator-row.row-active").forEach(r => r.classList.remove("row-active")); cell.getRow().getElement().classList.add("row-active");
    });
    $("#np-cust").addEventListener("change", npDefaults);
    $("#dlg-newpo").addEventListener("close", () => { if (!npDone && cur && cur.isNew && !grid.getData().length) showView("list"); });
    $("#np-load").addEventListener("click", () => npLoad(false));
    $("#np-empty").addEventListener("click", () => npLoad(true));
    $("#np-tam").addEventListener("click", () => {   // như bản gốc: TAM-<yyyymmdd>-<6 ký tự>
      const d = new Date(), p = n => String(n).padStart(2, "0");
      $("#np-no").value = `TAM-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${crypto.randomUUID().replace(/-/g, "").slice(0, 6).toUpperCase()}`;
    });
    $("#po-csv").addEventListener("click", () => grid.download("csv", `BANG_TINH_PO_${cur ? cur.po_number : ""}.csv`, { bom: true }));
  });
  window.PO = { ensureList, recalc, grid: () => grid };
})();
