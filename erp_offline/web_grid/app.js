/* APL ERP Web Grid – phần dùng chung.
   Mọi phép tính / kiểm tra / xuất file gọi API gốc (FastAPI :8000 bọc nguyên văn hàm Python cũ). Giao diện KHÔNG tự tính công thức nghiệp vụ.
   Dữ liệu đọc qua API cùng cổng (/api/db/<bảng>, chỉ GET, chuyển tiếp PostgREST) -> LAN / Tailscale không lỗi localhost/CORS. */
const API = location.origin;
const QS = new URLSearchParams(location.search);

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

function toast(msg, err = false, ms = 3500) {
  const d = document.createElement("div"); d.textContent = msg; if (err) d.className = "err";
  $("#toast").appendChild(d); setTimeout(() => d.remove(), ms);
}
/* Người lưu: Streamlit nhúng tự gửi tài khoản đang đăng nhập (?user=); mở riêng thì hỏi 1 lần */
function currentUser() {
  let u = QS.get("user") || localStorage.getItem("apl_user") || "";
  if (!u) { u = (prompt("Tên đăng nhập APL của bạn (ghi vào 'người lưu'):") || "").trim(); if (u) localStorage.setItem("apl_user", u); }
  return u;
}
function setStatus(t) { $("#status").textContent = t; }

async function api(path, body) {
  const r = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (r.status === 409) {   // 30/11 chống ghi đè: người khác vừa lưu chứng từ / dòng này – server KHÔNG ghi gì
    let j = {}; try { j = await r.json(); } catch (_) {}
    const e = new Error(j.error || "Dữ liệu vừa được người khác cập nhật"); e.conflict = j; throw e;
  }
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m; } catch (_) {} throw new Error(typeof m === "string" ? m : JSON.stringify(m)); }
  return r.json();
}

/* ---------- 30/11 Chống ghi đè (Optimistic Locking): phiên bản lúc mở + dòng thay đổi (created / updated / deleted) ---------- */
const OCC = {
  sig(r) {   // nội dung 1 dòng (bỏ khoá chỉ có trên lưới) để biết dòng nào thật sự đổi
    const o = {}; Object.keys(r).sort().forEach(k => { if (!k.startsWith("_") || k === "_hidden_cfg" || k === "_manual") if (!k.startsWith("__") && k !== "Select") o[k] = r[k]; });
    return JSON.stringify(o);
  },
  snapshot(rows) { const m = new Map(); rows.forEach(r => { if (r._base_ver) m.set(r._rid, OCC.sig(r)); }); return m; },
  /* rows: dòng hiện tại trên lưới; snap: Map _rid -> nội dung lúc mở; base: [{_rid, _base_ver}] lúc mở */
  changes(rows, snap, base) {
    const now = new Set(rows.map(r => r._rid)), clean = r => { const x = Object.assign({}, r); delete x._rid; delete x._base_ver; return x; };
    return {
      created: rows.filter(r => !r._base_ver).map(clean),
      updated: rows.filter(r => r._base_ver && snap.get(r._rid) !== OCC.sig(r)).map(r => ({ base_ver: r._base_ver, row: clean(r) })),
      deleted: (base || []).filter(b => !now.has(b._rid)).map(b => b._base_ver),
    };
  },
  /* Cảnh báo 409 ngay trên màn hình + nút 🔄 Tải dữ liệu mới nhất */
  show(c, reload) {
    let el = document.getElementById("occ-banner");
    if (!el) { el = document.createElement("div"); el.id = "occ-banner"; document.body.appendChild(el); }
    const who = [c.updated_by && `bởi <b>${String(c.updated_by).replace(/</g, "&lt;")}</b>`, c.updated_at && `lúc <b>${String(c.updated_at).replace(/</g, "&lt;")}</b>`].filter(Boolean).join(" ");
    el.innerHTML = `<div class="occ-msg">⚠️ <b>Chưa lưu – dữ liệu vừa được người khác cập nhật</b>${who ? " (" + who + ")" : ""}.<br>
      <span>${String(c.error || "").replace(/</g, "&lt;")}</span><br><small>Bản của bạn vẫn còn trên lưới. Tải bản mới nhất để đối chiếu rồi sửa lại và lưu.</small></div>
      <button type="button" class="primary" id="occ-reload">🔄 Tải dữ liệu mới nhất</button><button type="button" id="occ-close" title="Đóng">✕</button>`;
    el.hidden = false;
    el.querySelector("#occ-close").onclick = () => { el.hidden = true; };
    el.querySelector("#occ-reload").onclick = async () => { el.hidden = true; try { await reload(); toast("Đã tải bản mới nhất từ hệ thống"); } catch (e) { toast("Không tải được: " + e.message, true); } };
  },
  hide() { const el = document.getElementById("occ-banner"); if (el) el.hidden = true; },
};
async function apiFile(path, body, fallbackName) {
  const r = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m; } catch (_) {} throw new Error(m); }
  const cd = r.headers.get("content-disposition") || ""; const m = /filename="([^"]+)"/.exec(cd);
  const blob = await r.blob(); const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = m ? m[1] : fallbackName; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
async function db(table, params = {}) {
  const q = new URLSearchParams(params).toString();
  const r = await fetch(`${API}/api/db/${table}${q ? "?" + q : ""}`);
  if (!r.ok) throw new Error(`Đọc dữ liệu ${table}: ${r.status}`);
  return r.json();
}
function parseJSON(v, d) { if (v && typeof v === "object") return v; try { let x = JSON.parse(v || "null"); while (typeof x === "string") x = JSON.parse(x); return x ?? d; } catch (_) { return d; } }

/* Định dạng hiển thị (chỉ hiển thị, không làm tròn dữ liệu) */
const fmt0 = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const fmt2 = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
function money(cell) {
  const v = cell.getValue(); if (v === null || v === undefined || v === "") return "";
  if (typeof v === "string" && v.trim().startsWith("=")) return `<span class="fx">ƒ</span>${v}`;
  const n = typeof v === "number" ? v : Number(v); if (!isFinite(n)) return String(v);
  const f = (cell.getRow().getData().__formulas || {})[cell.getField()];
  if (n < 0) cell.getElement().classList.add("neg"); else cell.getElement().classList.remove("neg");
  return (f ? `<span class="fx" title="${String(f).replace(/"/g, "&quot;")}">ƒ</span>` : "") + fmt0.format(n);
}
function dec(cell) { const v = cell.getValue(); if (v === null || v === undefined || v === "") return ""; const n = Number(v); return isFinite(n) ? fmt2.format(n) : String(v); }
function warnFmt(cell) {
  const v = cell.getValue() || ""; const el = cell.getElement();
  el.classList.toggle("bad", /🔴/.test(v)); return v;
}

/* Ô nhập kiểu Excel: hiện công thức (=...) nếu dòng có công thức ở cột này */
function fxEditor(cell, onRendered, success, cancel) {
  const d = cell.getRow().getData(); const f = (d.__formulas || {})[cell.getField()];
  const inp = document.createElement("input"); inp.style.cssText = "width:100%;box-sizing:border-box;padding:2px 4px;border:1px solid #1f6feb;font:inherit";
  const v = cell.getValue(); inp.value = f ?? (v === null || v === undefined ? "" : v);
  onRendered(() => { inp.focus(); inp.select(); });
  let done = false; const ok = () => { if (!done) { done = true; success(inp.value); } };
  inp.addEventListener("blur", ok);
  inp.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === "Tab") ok(); if (e.key === "Escape") { done = true; cancel(); } });
  return inp;
}

/* Cấu hình chung cho lưới kiểu Excel: chọn vùng, Ctrl+C / Ctrl+V nhiều ô, sửa bằng double-click / gõ phím */
function excelGridOptions(extra) {
  return Object.assign({
    height: "100%", layout: "fitDataStretch", index: "_rid", reactiveData: false,
    selectableRange: 1, selectableRangeColumns: true, selectableRangeRows: true, selectableRangeClearCells: true,
    editTriggerEvent: "dblclick", clipboard: true, clipboardCopyStyled: false,
    clipboardCopyConfig: { rowHeaders: false, columnHeaders: false }, clipboardCopyRowRange: "range",
    clipboardPasteParser: "range", clipboardPasteAction: "range",
    rowHeader: { resizable: false, frozen: true, width: 38, hozAlign: "center", formatter: "rownum", cssClass: "range-header-col", editor: false },
    columnDefaults: { headerSort: false, resizable: "header", minWidth: 60 },
  }, extra || {});
}

/* Độ rộng tối thiểu theo chữ tiêu đề -> không cột nào bị cắt thành "…" */
const _cv = document.createElement("canvas").getContext("2d");
function textW(t, font = "600 13px Inter, Segoe UI, Arial") { _cv.font = font; return Math.ceil(_cv.measureText(String(t || "")).width); }
function fitCols(cols) {
  return cols.map(c => {
    if (c.formatter === "handle" || c.rowHandle) return c;
    const need = textW(c.title) + 26;
    return Object.assign({}, c, { minWidth: need, width: Math.max(c.width || 0, need) });
  });
}

let RID = 1; const newRid = () => "r" + (RID++) + "_" + Date.now().toString(36);

function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

/* Tabs (?tab=po mở thẳng Quản lý PO; ?embed=1 ẩn thanh trên cùng khi nhúng trong Streamlit) */
function showTab(name) {
  $$(".tab").forEach(x => x.classList.toggle("active", x.dataset.tab === name));
  $$(".page").forEach(p => p.classList.toggle("active", p.id === "tab-" + name));
  window.dispatchEvent(new Event("resize"));
  if (name === "po" && window.PO) PO.ensureList();
}
$$(".tab").forEach(b => b.addEventListener("click", () => showTab(b.dataset.tab)));
if (QS.get("embed") === "1") document.body.classList.add("embed");
window.addEventListener("load", () => { if (QS.get("tab") === "po") showTab("po"); });

/* Menu ⋯ (Action Popover) */
document.addEventListener("click", e => {
  const btn = e.target.closest(".menu-btn");
  $$(".menu.open").forEach(m => { if (!btn || m !== btn.parentElement) m.classList.remove("open"); });
  if (btn) btn.parentElement.classList.toggle("open");
  else if (e.target.closest(".menu-pop button")) e.target.closest(".menu").classList.remove("open");
});
/* Hộp thoại nổi (Popover) trên Ribbon: bấm nút data-pop để mở/đóng; Esc, click ra ngoài hoặc bấm Apply thì đóng */
function closePops(except) {
  $$(".pop").forEach(p => { if (p !== except) p.hidden = true; });
  $$("[data-pop]").forEach(b => b.classList.toggle("on", !!except && b.dataset.pop === except.id));
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-pop]");
  if (b) { const p = document.getElementById(b.dataset.pop); const open = p.hidden; closePops(open ? p : null); p.hidden = !open; return; }
  if (e.target.closest(".pop")) {
    if (e.target.closest("#q-apply, #f-ap-btn, #f-unit-btn, #f-target-btn")) closePops(null);   // Apply -> đóng
    return;
  }
  if (!e.target.closest(".menu")) closePops(null);
});
document.addEventListener("keydown", e => { if (e.key === "Escape") { closePops(null); $$(".menu.open").forEach(m => m.classList.remove("open")); } });

/* ↩ Bản cũ: báo trang Streamlit (bộ thu erp_web_grid_bridge) đổi chế độ tại chỗ – không tải lại trang */
document.addEventListener("click", e => {
  if (!e.target.closest(".go-old")) return;
  if (window.parent === window) return toast("Nút này dùng khi lưới nằm trong app Streamlit (tab Báo giá / Quản lý PO).", true);
  window.dispatchEvent(new Event("before-leave"));   // lưu nháp trước khi rời
  window.parent.postMessage({ apl_wg: "old", tab: QS.get("tab") || "quote" }, "*");
});

/* Nháp trong trình duyệt (như nháp trình duyệt của bản gốc): mỗi lần sửa lưu bảng đang làm, quay lại tự khôi phục */
const DRAFT = {
  key: name => `apl_wg_draft_${name}_${QS.get("user") || localStorage.getItem("apl_user") || "anon"}`,
  save(name, data) { try { localStorage.setItem(this.key(name), JSON.stringify(Object.assign({ t: Date.now() }, data))); } catch (_) {} },
  load(name) { try { return JSON.parse(localStorage.getItem(this.key(name)) || "null"); } catch (_) { return null; } },
  clear(name) { localStorage.removeItem(this.key(name)); },
};

/* Danh mục dùng chung */
const SHARED = { customers: [], entities: [] };
async function loadShared() {
  try {
    const h = await fetch(API + "/api/health").then(r => r.json());
    setStatus(`API ✓ ${h.legacy_functions} hàm gốc · PDF ${h.pdf_engine ? "✓" : "✗ (chưa cài LibreOffice)"}`);
  } catch (e) { setStatus("⚠ Không kết nối được API :8000"); toast("Không kết nối được API cổng 8000 – chạy backend_api\\START_API.bat", true, 8000); }
  try {
    SHARED.customers = await db("crm_customers", { select: "short_name,eng_name,vn_name,address_1,address_2,contact_person,phone,is_epe", order: "short_name" });
    $("#dl-customers").innerHTML = SHARED.customers.map(c => `<option value="${(c.short_name || "").replace(/"/g, "&quot;")}">${c.eng_name || c.vn_name || ""}</option>`).join("");
  } catch (e) { toast("Không đọc được danh sách khách: " + e.message, true, 8000); }
  try {
    const t = await db("crm_templates", { select: "template_name" });
    SHARED.entities = [...new Set(t.map(x => (x.template_name || "").trim().toUpperCase()).filter(n => n.startsWith("QUOTE-")).map(n => n.slice(6)))].sort();
  } catch (_) { SHARED.entities = []; }
  try {
    SHARED.suppliers = (await fetch(API + "/api/suppliers").then(r => r.json())).suppliers || [];
    $("#dl-suppliers").innerHTML = SHARED.suppliers.map(s => `<option value="${String(s).replace(/"/g, "&quot;")}">`).join("");
  } catch (_) { SHARED.suppliers = []; }
  window.dispatchEvent(new Event("shared-loaded"));
}
const customerRec = short => SHARED.customers.find(c => (c.short_name || "") === short) || {};

window.addEventListener("load", loadShared);

// 01/12 (v2 theo yêu cầu anh Alex): bấm vào ô mà chữ dài hơn ô -> hiện khung nổi ngay dưới ô (kiểu danh sách gợi ý) ghi ĐỦ 100% nội dung,
// gõ tới đâu cập nhật tới đó, rời ô thì ẩn. Áp cho ô header + hộp thoại (Báo giá, PO) và ô đang sửa trong lưới. Chỉ giao diện, không đụng dữ liệu.
(function fieldFullTextPopup() {
  const SEL = ".shell .hdr input, .shell .hdr select, dialog .bar input, dialog .bar select, .pop input, .tabulator-cell input";
  const SKIP = /^(checkbox|radio|date|file|password|hidden|button|submit|color|range)$/i;
  const cv = document.createElement("canvas").getContext("2d");
  const tip = document.createElement("div");
  tip.className = "fulltext-pop"; tip.hidden = true;
  const ok = el => el && el.matches && el.matches(SEL) && !(el.tagName === "INPUT" && SKIP.test(el.type || ""));
  const textOf = el => el.tagName === "SELECT" ? ((el.options[el.selectedIndex] || {}).text || "") : (el.value || "");
  function overflow(el, txt) {
    if (!txt) return false;
    if (el.tagName === "INPUT" && el.scrollWidth > el.clientWidth + 1) return true;
    const cs = getComputedStyle(el);
    cv.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + (el.tagName === "SELECT" ? 22 : 0);
    return cv.measureText(txt).width + pad > el.clientWidth;
  }
  function show(el) {
    const txt = textOf(el);
    if (!overflow(el, txt)) { tip.hidden = true; return; }
    if (!tip.isConnected) document.body.appendChild(tip);
    // trong <dialog> đang mở (top layer) phải gắn khung vào dialog, không thì bị che
    const host = el.closest("dialog[open]") || document.body;
    if (tip.parentNode !== host) host.appendChild(tip);
    tip.textContent = txt;
    tip.hidden = false;
    const r = el.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight;
    tip.style.maxWidth = Math.min(640, vw - 16) + "px";
    tip.style.minWidth = Math.max(r.width, 120) + "px";
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    let left = Math.min(r.left, vw - tw - 8); left = Math.max(8, left);
    // ô trong lưới: hiện phía trên (phía dưới dành cho danh sách gợi ý của ô); ô header: phía dưới, hết chỗ thì lật lên
    const inCell = !!el.closest(".tabulator-cell");
    let top = inCell ? r.top - th - 4 : r.bottom + 4;
    if (inCell && top < 4) top = r.bottom + 4;
    if (!inCell && top + th > vh - 4 && r.top - th - 4 >= 4) top = r.top - th - 4;
    tip.style.left = left + "px"; tip.style.top = top + "px";
  }
  const cur = () => { const a = document.activeElement; return ok(a) ? a : null; };
  document.addEventListener("focusin", e => { if (ok(e.target)) show(e.target); else tip.hidden = true; });
  document.addEventListener("input", e => { if (ok(e.target) && e.target === document.activeElement) show(e.target); });
  document.addEventListener("change", e => { if (ok(e.target) && e.target === document.activeElement) show(e.target); });
  document.addEventListener("focusout", e => { if (ok(e.target)) tip.hidden = true; });
  window.addEventListener("resize", () => { const a = cur(); if (a && !tip.hidden) show(a); });
  document.addEventListener("scroll", () => { const a = cur(); if (a && !tip.hidden) show(a); else if (tip._cell) { tip.hidden = true; tip._cell = null; } }, true);
  // Ô lưới KHÔNG đang sửa (cột tính sẵn, cột chỉ đọc, bảng danh sách PO…): bấm vào ô bị cắt chữ -> khung nổi ghi đủ nội dung ô.
  document.addEventListener("click", e => {
    const cell = e.target.closest && e.target.closest(".tabulator-cell");
    if (!cell) { if (tip._cell) { tip.hidden = true; tip._cell = null; } return; }
    setTimeout(() => {
      if (cur() && cell.contains(document.activeElement)) return;      // ô chuyển sang chế độ sửa -> khung của ô nhập lo
      const txt = (cell.innerText || "").trim();
      if (!txt || cell.scrollWidth <= cell.clientWidth + 1) { if (tip._cell) { tip.hidden = true; tip._cell = null; } return; }
      const host = cell.closest("dialog[open]") || document.body;
      if (tip.parentNode !== host) host.appendChild(tip);
      tip.textContent = txt; tip.hidden = false; tip._cell = cell;
      const r = cell.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight;
      tip.style.maxWidth = Math.min(640, vw - 16) + "px"; tip.style.minWidth = Math.max(r.width, 120) + "px";
      const tw = tip.offsetWidth, th = tip.offsetHeight;
      tip.style.left = Math.max(8, Math.min(r.left, vw - tw - 8)) + "px";
      tip.style.top = (r.bottom + th + 4 <= vh ? r.bottom + 4 : Math.max(4, r.top - th - 4)) + "px";
    }, 0);
  }, true);
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !tip.hidden) { tip.hidden = true; tip._cell = null; } });
})();