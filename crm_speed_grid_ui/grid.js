/* APL Speed Grid – lưới nhập kiểu Excel, chạy hoàn toàn trên trình duyệt.
 * Chỉ là LỚP GIAO DIỆN: không tính công thức/giá. Ô tự tính (Thành tiền, Lãi, ...) lấy nguyên giá trị Python gửi xuống.
 * Mọi thao tác gõ / di chuyển / chọn vùng / copy-paste xử lý tại chỗ (0 lần gọi server); thay đổi gom lại gửi 1 lần.
 */
(function (root) {
  "use strict";
  const NUM_TYPES = new Set(["number", "money", "percent", "rate"]);
  const fmtCache = {};
  function fmt(digits) {
    return fmtCache[digits] || (fmtCache[digits] = new Intl.NumberFormat("en-US", { minimumFractionDigits: 0, maximumFractionDigits: digits }));
  }
  const PLAIN_NUM = /^-?\d+(\.\d+)?(e[+-]?\d+)?$/i;
  const isBlank = v => v === null || v === undefined || v === "" || (typeof v === "number" && Number.isNaN(v));
  function asNumber(v) {
    if (typeof v === "number") return Number.isFinite(v) ? v : null;
    if (typeof v === "string" && PLAIN_NUM.test(v.trim())) return parseFloat(v);
    return null;
  }
  /* Ô số (NumberColumn) – nhận 1.500.000 / 1,500,000 / 12,5 như Excel VN. Ô chữ giữ NGUYÊN chuỗi gõ (server tự đọc như cũ). */
  function parseTypedNumber(s) {
    s = String(s).trim().replace(/\s/g, "");
    if (s === "") return null;
    if (!/^[-+]?[\d.,]+$/.test(s)) return undefined;
    if (s.includes(".") && s.includes(",")) {
      const dec = s.lastIndexOf(".") > s.lastIndexOf(",") ? "." : ",";
      s = s.split(dec === "." ? "," : ".").join("").replace(",", ".");
    } else if (s.includes(",")) {
      s = /^[-+]?[1-9]\d{0,2}(,\d{3})+$/.test(s) ? s.replace(/,/g, "") : s.replace(",", ".");
    } else if (/^[-+]?[1-9]\d{0,2}(\.\d{3}){2,}$/.test(s)) s = s.replace(/\./g, "");
    const f = Number(s);
    return Number.isFinite(f) ? f : undefined;
  }
  /* Bảng chép từ Excel (TSV). Ô có xuống dòng / tab được Excel bọc trong "..." ("" = 1 dấu "): phải đọc là MỘT ô, tách theo dòng sẽ đẩy
   * dữ liệu sang ô khác. Ô chỉ có dấu " bình thường (3/4", "DN20") giữ nguyên chữ. */
  function parseTsv(text) {
    const t = String(text).replace(/\r\n?/g, "\n"), rows = [[]];
    let i = 0;
    while (true) {
      const m = t[i] === '"' ? /^"((?:[^"]|"")*)"(?=[\t\n]|$)/.exec(t.slice(i)) : null;
      let v;
      if (m && /[\t\n]/.test(m[1])) { v = m[1].replace(/""/g, '"'); i += m[0].length; }
      else { let j = i; while (j < t.length && t[j] !== "\t" && t[j] !== "\n") j++; v = t.slice(i, j); i = j; }
      rows[rows.length - 1].push(v);
      if (i >= t.length) break;
      if (t[i++] === "\n") { if (i >= t.length) break; rows.push([]); }
    }
    return rows;
  }
  const tsvCell = s => /[\t\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  /* Chữ hiểu được ở cột nhãn Original / Copy (cùng danh sách với erp_origin.parse). */
  const ORIGIN = /^(original|o|org|orig|ori|genuine|chinhhang|hangchinhhang|hanghang|hanggoc|copy|c|cp|hangcopy|replica|hangnhai|nhai)$/;
  const isOrigin = v => ORIGIN.test(String(v).toLowerCase().replace(/đ/g, "d").normalize("NFD").replace(/[^a-z]/g, ""));
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v;

  class SpeedGrid {
    constructor(host, opts) {
      this.host = host;
      this.o = Object.assign({ rowHeight: 30, headerHeight: 34, rowNumWidth: 46, dynamic: false, wrap: false, lineHeight: 17, maxLines: 10, onChange: null, onSelect: null, onStatus: null }, opts);
      this.cols = []; this.rows = []; this.live = {}; this.formulas = {}; this.pending = new Set();
      this.sel = { r: 0, c: 0, r2: 0, c2: 0 }; this.undo = []; this.redo = []; this.copyRange = null;
      this.editor = null; this.pool = []; this.firstRow = -1; this.hits = null;
      this._build();
      this.setColumns(opts.columns || []);
      this.setRows(opts.rows || []);
    }

    /* ---------- dựng khung ---------- */
    _build() {
      const r = this.root = el("div", "sg-root");
      r.tabIndex = 0;
      r.style.setProperty("--sg-rh", this.o.rowHeight + "px");
      r.style.setProperty("--sg-hh", this.o.headerHeight + "px");
      this.scroll = el("div", "sg-scroll");
      this.canvas = el("div", "sg-canvas");
      this.header = el("div", "sg-header");
      this.body = el("div", "sg-body");
      this.canvas.append(this.header, this.body);
      this.scroll.append(this.canvas);
      r.append(this.scroll);
      this.host.append(r);
      /* font Inter tải xong sau lần đo đầu -> đo lại chiều cao dòng */
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { this._font = null; this._lc && this._lc.clear(); this._schedule(true); });
      this.scroll.addEventListener("scroll", () => this._schedule(), { passive: true });
      new ResizeObserver(() => this._schedule(true)).observe(this.scroll);
      r.addEventListener("keydown", e => this._onKey(e));
      r.addEventListener("mousedown", e => this._onDown(e));
      r.addEventListener("dblclick", e => {
        const p = this._cellAt(e); if (!p || !(p.r >= 0 && p.c >= 0)) return;
        const cell = e.target.closest(".sg-c"), b = cell.getBoundingClientRect();
        /* Nhấp đúp nút góc ô = điền xuống tới dòng cuối (như Excel). */
        if (cell.classList.contains("act") && e.clientX > b.right - 10 && e.clientY > b.bottom - 10) return this.fillDown(Math.max(this.range().r1, this.rows.length - 1));
        if (this.cols[p.c].type !== "check") this.beginEdit(null, true);
      });
      r.addEventListener("copy", e => this._onCopy(e, false));
      r.addEventListener("cut", e => this._onCopy(e, true));
      r.addEventListener("paste", e => this._onPaste(e));
      r.addEventListener("focusout", e => { if (this.editor && !r.contains(e.relatedTarget)) this.commitEdit(); });
    }

    setColumns(cols) {
      const oldCols = this.cols;
      const selectedKey = oldCols[this.sel.c]?.key;
      const editKey = this.editor && oldCols[this.editor.c]?.key;
      this.cols = cols.map(c => Object.assign({ width: 120, type: "text", editable: false }, c));
      const changed = oldCols.length !== this.cols.length || oldCols.some((c, i) => c.key !== this.cols[i]?.key);
      if (changed) {
        // A render can insert/hide a column while a cell is still open. Indices are
        // display coordinates; never let an existing edit or undo inherit another key.
        const byKey = new Map(this.cols.map((col, i) => [col.key, i]));
        this.sel.c = byKey.get(selectedKey) ?? clamp(this.sel.c, 0, Math.max(0, this.cols.length - 1));
        this.sel.c2 = this.sel.c;
        this.sel.r2 = this.sel.r;
        this.copyRange = null;
        const moveHistory = stack => stack.map(op => (op.before || op.after) ? op :
          op.filter(d => byKey.has(d.key) && this.cols[byKey.get(d.key)].editable)
            .map(d => ({ ...d, c: byKey.get(d.key) }))).filter(op => op.before || op.after || op.length);
        this.undo = moveHistory(this.undo);
        this.redo = moveHistory(this.redo);
        if (this.editor) {
          const c = byKey.get(editKey);
          if (c === undefined || !this.cols[c].editable) {
            this._closeEditor();
            this._flash("Cột đang sửa đã ẩn hoặc bị khóa. Chưa lưu nội dung đang gõ.");
          } else {
            this.editor.c = c;
          }
        }
      }
      let x = this.o.rowNumWidth, pinX = this.o.rowNumWidth, lastPin = -1;
      this.cols.forEach((c, i) => { c.x = x; x += c.width; if (c.pinned) { c.pinLeft = pinX; pinX += c.width; lastPin = i; } });
      this.totalWidth = x; this.lastPin = lastPin;
      this.cols.forEach(c => { c._wrap = !!this.o.wrap && (c.type === "text" || c.type === "select") && !c.numeric; });
      this.cols.forEach((c, i) => { c._base = "sg-c" + (c.pinned ? " pin" : "") + (i === lastPin ? " pin-last" : "") + (c.editable ? "" : c.calc ? " calc" : " ro"); });
      this._firstEditable = this.cols.find(k => k.editable && k.type !== "check");
      this._renderHeader();
      this.pool.forEach(p => p.el.remove()); this.pool = []; this.firstRow = -1;
      this._schedule(true);
    }

    /* at(r) = vị trí mới của dòng r cũ (undefined: dòng không còn). Bảng vẽ lại có thể bỏ dòng trống / dòng xoá -> con trỏ và ô đang gõ
     * phải đi theo ĐÚNG DÒNG, không giữ số thứ tự (giữ số thì chữ gõ tiếp rơi vào mặt hàng khác). */
    setRows(rows, live, formulas, at) {
      if (at) {
        const s = this.sel, r = at(s.r), r2 = s.r2 === s.r ? r : at(s.r2);
        if (this.editor) {
          const er = at(this.editor.r);
          if (er === undefined) { this._closeEditor(); this.root.focus({ preventScroll: true }); this._flash("Dòng đang sửa đã bị xoá. Chưa lưu nội dung đang gõ."); }
          else this.editor.r = er;
        }
        s.r = r ?? s.r; s.r2 = r === undefined || r2 === undefined ? s.r : r2;
        this.copyRange = null; this._fill = null;
      }
      this.rows = rows;
      if (live) this.live = live;
      if (formulas) this.formulas = formulas;
      this.pending.clear();
      this.sel.r = clamp(this.sel.r, 0, Math.max(0, this.rowCount() - 1));
      this.sel.r2 = clamp(this.sel.r2, 0, Math.max(0, this.rowCount() - 1));
      this._schedule(true);
    }
    /* Ô tự tính mới từ Python (không tính lại ở đây). */
    setLive(live) { this.live = live || {}; this.pending.clear(); this._schedule(true); }
    rowCount() { return this.rows.length + (this.o.dynamic ? 1 : 0); }

    _renderHeader() {
      const h = this.header; h.textContent = "";
      h.style.width = this.totalWidth + "px";
      const corner = el("div", "sg-c sg-rn", ""); corner.style.width = this.o.rowNumWidth + "px"; corner.title = "Chọn tất cả (Ctrl+A)";
      corner.dataset.h = "all"; h.append(corner);
      this.headCells = this.cols.map((c, i) => {
        const d = el("div", "sg-c" + (NUM_TYPES.has(c.type) ? " num" : "") + (c.editable ? " edit" : "") + (c.pinned ? " pin" : "") + (i === this.lastPin ? " pin-last" : ""));
        d.append(el("span", "", c.label || c.key));
        d.style.width = c.width + "px"; if (c.pinned) d.style.left = c.pinLeft + "px";
        d.title = (c.help || c.label || c.key) + (c.editable ? " · nhập được" : " · tự tính");
        d.dataset.h = i;
        const rz = el("div", "sg-rz"); rz.dataset.rz = i; d.append(rz);
        h.append(d); return d;
      });
    }

    /* ---------- vẽ (chỉ các dòng đang thấy) ---------- */
    _schedule(force) {
      if (force) this.firstRow = -1;
      if (this._raf) return;
      this._raf = requestAnimationFrame(() => { this._raf = 0; this._paint(); });
    }
    _paint() {
      const rh = this.o.rowHeight, hh = this.o.headerHeight, n = this.rowCount();
      const ys = this._layout();
      const ch = hh + ys[n] + "px", cw = this.totalWidth + "px";
      if (this._ch !== ch) this.canvas.style.height = this._ch = ch;
      if (this._cw !== cw) this.canvas.style.width = this._cw = cw;
      const top = this.scroll.scrollTop, vh = this.scroll.clientHeight || 600;
      const size = Math.ceil(vh / rh) + 8;
      if (this.pool.length < size) { while (this.pool.length < size) this.pool.push(this._makeRow()); this.pool.forEach(p => { p.r = -2; }); }
      const P = this.pool.length;
      const first = Math.max(0, Math.min(this._rowAtY(top - hh) - 3, n - P));
      const last = Math.min(n, first + P);
      /* Dòng r luôn ở ô nhớ r % P: cuộn 1 dòng chỉ vẽ lại đúng 1 dòng mới (như Excel). */
      for (let r = first; r < first + P; r++) {
        const p = this.pool[r % P];
        if (r >= last) { if (p.r !== -1) { p.el.style.display = "none"; p.r = -1; } continue; }
        if (p.r === -1) p.el.style.display = "";
        const y = hh + ys[r]; if (p.y !== y) { p.el.style.transform = `translateY(${y}px)`; p.y = y; }
        const h = ys[r + 1] - ys[r]; if (p.h !== h) { p.el.style.height = h + "px"; p.h = h; }
        this._fillRow(p, r);
      }
      this.firstRow = first;
      this._paintHeaderSel();
      if (this.editor) this._placeEditor();
    }
    /* Chiều cao từng dòng: ô chữ dài tự xuống dòng (như Wrap Text của Excel). Đo bằng canvas, có cache. */
    _textLines(text, w) {
      if (!text) return 1;
      const key = w + "|" + text, hit = this._lc.get(key); if (hit) return hit;
      const ctx = this._ctx || (this._ctx = document.createElement("canvas").getContext("2d"));
      ctx.font = this._font || (this._font = getComputedStyle(this.root).font || "13px Inter, sans-serif");
      let lines = 0;
      for (const para of String(text).split("\n")) {
        let cur = 0; lines++;
        for (const word of para.split(/\s+/)) {
          if (!word) continue;
          let ww = ctx.measureText(word).width;
          const sp = cur ? ctx.measureText(" ").width : 0;
          if (cur && cur + sp + ww <= w) { cur += sp + ww; continue; }
          if (cur) { lines++; cur = 0; }
          while (ww > w) { lines++; ww -= w; }   /* từ quá dài: cắt ngang như Excel */
          cur = ww;
        }
      }
      if (this._lc.size > 20000) this._lc.clear();
      this._lc.set(key, lines); return lines;
    }
    _layout() {
      const n = this.rowCount(), rh = this.o.rowHeight;
      if (!this._lc) this._lc = new Map();
      const ys = this._ys && this._ys.length === n + 1 ? this._ys : (this._ys = new Array(n + 1));
      ys[0] = 0;
      const wc = this.o.wrap ? this.cols.map((c, i) => c._wrap ? i : -1).filter(i => i >= 0) : [];
      const ic = this.cols.map((c, i) => c.type === "image" ? i : -1).filter(i => i >= 0);
      for (let r = 0; r < n; r++) {
        let h = rh;
        if (wc.length && r < this.rows.length) {
          let L = 1;
          for (const i of wc) {
            const c = this.cols[i], t = this.displayText(c, this.valueAt(r, i));
            if (t && t.length * 9 > c.width - 20) L = Math.max(L, this._textLines(t, c.width - 18 - (c.type === "select" && c.editable ? 16 : 0)));
          }
          L = Math.min(L, this.o.maxLines);
          if (L > 1) h = Math.max(rh, L * this.o.lineHeight + 12);
        }
        /* dòng có ảnh: ảnh 48px đủ nhìn xem có đúng hàng không */
        if (this.o.wrap && r < this.rows.length && ic.some(i => !isBlank(this.valueAt(r, i)))) h = Math.max(h, 58);
        ys[r + 1] = ys[r] + h;
      }
      return ys;
    }
    _rowAtY(y) {
      const ys = this._ys || this._layout(), n = this.rowCount();
      let lo = 0, hi = n;
      while (lo < hi) { const m = (lo + hi + 1) >> 1; if (ys[m] <= y) lo = m; else hi = m - 1; }
      return clamp(lo, 0, Math.max(0, n));
    }
    _makeRow() {
      const row = el("div", "sg-row"); row.style.width = this.totalWidth + "px"; row.style.top = "0";
      const rn = el("div", "sg-c sg-rn", " "); rn.style.width = this.o.rowNumWidth + "px"; row.append(rn);
      const cells = this.cols.map(c => {
        const d = el("div", c._base);
        d.style.width = c.width + "px"; if (c.pinned) d.style.left = c.pinLeft + "px";
        row.append(d); return d;
      });
      cells.forEach((d, i) => { d.dataset.c = i; });
      this.body.append(row);
      return (row._p = { el: row, rn, cells, r: -1, sig: [], look: [], pd: [], rr: [], cls2: [] });
    }
    /* Chỉ ghi DOM khi khác: mỗi ô giữ sẵn chữ/lớp đã vẽ, cuộn hay di chuyển chỉ đổi đúng phần thay đổi. */
    _fillRow(p, r) {
      const isNew = r >= this.rows.length;
      const rowCls = (isNew ? "sg-row sg-new" : "sg-row") + (r % 2 ? " odd" : "");
      if (p.cls !== rowCls) { p.el.className = rowCls; p.cls = rowCls; }
      const s = this.sel, r0 = Math.min(s.r, s.r2), r1 = Math.max(s.r, s.r2), c0 = Math.min(s.c, s.c2), c1 = Math.max(s.c, s.c2);
      const cp = this.copyRange, fl = this._fill, hits = this.hits, pend = this.pending.size ? this.pending : null;
      if (p.r !== r) { p.rn.firstChild.nodeValue = isNew ? "＋" : String(r + 1); p.rn.dataset.r = r; p.r = r; }
      const rnCls = r >= r0 && r <= r1 ? "sg-c sg-rn hsel" : "sg-c sg-rn";
      if (p.rnCls !== rnCls) { p.rn.className = rnCls; p.rnCls = rnCls; }
      const inRow = r >= r0 && r <= r1;
      for (let i = 0; i < this.cols.length; i++) {
        const c = this.cols[i], d = p.cells[i];
        const raw = isNew ? "" : this.valueAt(r, i);
        const pd = !!pend && pend.has(r + ":" + c.key);
        const sig = isNew ? "\u0001" : raw;
        let look = p.look[i];
        if (p.sig[i] !== sig || p.pd[i] !== pd || p.rr[i] !== r) { look = p.look[i] = this._drawCell(d, c, raw, isNew, pd, p.sig[i] === undefined); p.sig[i] = sig; p.pd[i] = pd; p.rr[i] = r; }
        let cls = c._base + look;
        if (inRow && i >= c0 && i <= c1) cls += (r === s.r && i === s.c) ? " act" : " in";
        if (cp && r >= cp.r0 && r <= cp.r1 && i >= cp.c0 && i <= cp.c1) cls += " copy";
        if (fl && r > r1 && r <= fl.to && i >= c0 && i <= c1) cls += " fill";
        if (hits && hits.has(r + ":" + i)) cls += " hit";
        if (p.cls2[i] !== cls) { d.className = cls; p.cls2[i] = cls; }
      }
    }
    displayText(c, raw) {
      if (isBlank(raw)) return "";
      if (c.type === "check" || c.type === "image") return "";
      const n = asNumber(raw);
      if (n !== null && (NUM_TYPES.has(c.type) || c.numeric)) {
        if (c.type === "percent") return fmt(2).format(n) + "%";
        return fmt(c.digits ?? (c.type === "rate" ? 2 : 0)).format(n);
      }
      return String(raw);
    }
    /* Vẽ nội dung 1 ô; trả về phần lớp (class) phụ thuộc giá trị. Ô chữ thường chỉ đổi nodeValue (không tạo phần tử). */
    _drawCell(d, c, raw, isNew, pend, first) {
      let look = "";
      const n = asNumber(raw);
      if (NUM_TYPES.has(c.type) || c.numeric) look += " num";
      if (c._wrap && !isNew) look += " wrap";
      if (pend) look += " pend";
      const t = c.type;
      if (t === "text" || t === "number" || t === "money" || t === "percent" || t === "rate" || t === "select") {
        if (first || !d._txt) { d.textContent = ""; d._sp = el("span"); d._txt = document.createTextNode(""); d._sp.append(d._txt); d.append(d._sp); if (t === "select" && c.editable) d.append(el("span", "sg-sel-caret", "▾")); }
        const text = isNew ? (c === this._firstEditable ? "Gõ để thêm dòng…" : "") : this.displayText(c, raw);
        if (d._txt.nodeValue !== text) d._txt.nodeValue = text;
        const tip = text.length > c.width / 7 ? text : "";
        if (d.title !== tip) d.title = tip;
        if (n !== null && n < 0 && look.includes("num")) look += " neg";
        return look;
      }
      d.textContent = ""; d._txt = null;
      if (isNew) return look;
      if (t === "check") d.append(el("div", "sg-chk" + (raw === true || raw === "true" ? " on" : "")));
      else if (t === "image") {
        if (raw) { const im = el("img", "sg-img"); im.loading = "lazy"; im.decoding = "async"; im.src = raw; im.alt = ""; d.append(im); d.title = "Bấm để đổi / cập nhật ảnh"; }
        else { d.append(el("span", "sg-imgadd", "＋ Ảnh")); d.title = "Bấm để thêm ảnh (upload hoặc lấy từ Kho)"; }
      }
      else if (t === "tag" && !isBlank(raw)) { const s = String(raw); d.append(el("span", "sg-tag" + (/LỖ|AP >|🔴/.test(s) ? " bad" : ""), s)); d.title = s; }
      else if (t === "tag") d.title = "";
      return look;
    }
    _paintHeaderSel() {
      const s = this.sel, c0 = Math.min(s.c, s.c2), c1 = Math.max(s.c, s.c2);
      this.headCells.forEach((h, i) => h.classList.toggle("hsel", i >= c0 && i <= c1));
    }
    valueAt(r, ci) {
      const c = this.cols[ci], row = this.rows[r];
      if (!row) return "";
      const lv = this.live[row.__row_id];
      if (!c.editable && lv && c.key in lv) return lv[c.key];
      return row[c.key];
    }
    rawForEdit(r, ci) {
      const row = this.rows[r], c = this.cols[ci];
      if (!row) return "";
      const f = this.formulas[row.__row_id]?.[c.key];
      if (f) return f;
      const v = row[c.key];
      return isBlank(v) ? "" : String(v);
    }

    /* ---------- chọn ô ---------- */
    select(r, c, extend) {
      r = clamp(r, 0, Math.max(0, this.rowCount() - 1)); c = clamp(c, 0, this.cols.length - 1);
      if (extend) { this.sel.r2 = r; this.sel.c2 = c; } else this.sel = { r, c, r2: r, c2: c };
      this._reveal(extend ? r : this.sel.r, extend ? c : this.sel.c);
      this._schedule(true); this._emitSelect();
    }
    _reveal(r, c) {
      const sc = this.scroll, hh = this.o.headerHeight, ys = this._ys || this._layout();
      const y = hh + (ys[r] ?? 0), rh = (ys[r + 1] ?? ys[r] + this.o.rowHeight) - (ys[r] ?? 0);
      if (y < sc.scrollTop + hh) sc.scrollTop = y - hh;
      else if (y + rh > sc.scrollTop + sc.clientHeight) sc.scrollTop = y + rh - sc.clientHeight;
      const col = this.cols[c]; if (!col || col.pinned) return;
      const pinW = this.lastPin >= 0 ? this.cols[this.lastPin].pinLeft + this.cols[this.lastPin].width : this.o.rowNumWidth;
      if (col.x < sc.scrollLeft + pinW) sc.scrollLeft = col.x - pinW;
      else if (col.x + col.width > sc.scrollLeft + sc.clientWidth) sc.scrollLeft = col.x + col.width - sc.clientWidth;
    }
    range() { const s = this.sel; return { r0: Math.min(s.r, s.r2), r1: Math.max(s.r, s.r2), c0: Math.min(s.c, s.c2), c1: Math.max(s.c, s.c2) }; }
    _emitSelect() {
      if (!this.o.onSelect) return;
      const g = this.range(); let sum = 0, cnt = 0, nums = 0;
      const cells = (g.r1 - g.r0 + 1) * (g.c1 - g.c0 + 1);
      if (cells <= 20000) for (let r = g.r0; r <= Math.min(g.r1, this.rows.length - 1); r++) for (let c = g.c0; c <= g.c1; c++) {
        const v = this.valueAt(r, c); if (isBlank(v) || this.cols[c].type === "check") continue;
        cnt++; const n = asNumber(v); if (n !== null) { sum += n; nums++; }
      }
      const col = this.cols[this.sel.c];
      this.o.onSelect({ r: this.sel.r, c: this.sel.c, col, raw: this.rawForEdit(this.sel.r, this.sel.c), shown: this.displayText(col, this.valueAt(this.sel.r, this.sel.c)), count: cnt, sum, nums, avg: nums ? sum / nums : 0, cells, range: g });
    }
    _edge(r, c, dr, dc) {
      const filled = (rr, cc) => rr < this.rows.length && !isBlank(this.valueAt(rr, cc)) && this.valueAt(rr, cc) !== false;
      const maxR = this.rowCount() - 1, maxC = this.cols.length - 1;
      let nr = r + dr, nc = c + dc;
      if (nr < 0 || nc < 0 || nr > maxR || nc > maxC) return [clamp(nr, 0, maxR), clamp(nc, 0, maxC)];
      if (filled(r, c) && filled(nr, nc)) {
        while (true) { const tr = nr + dr, tc = nc + dc; if (tr < 0 || tc < 0 || tr > maxR || tc > maxC || !filled(tr, tc)) break; nr = tr; nc = tc; }
      } else {
        while (!filled(nr, nc)) { const tr = nr + dr, tc = nc + dc; if (tr < 0 || tc < 0 || tr > maxR || tc > maxC) break; nr = tr; nc = tc; }
      }
      return [nr, nc];
    }

    /* ---------- bàn phím ---------- */
    _onKey(e) {
      if (this.findBox && this.findBox.contains(e.target)) return;
      if (this.editor) return this._onEditKey(e);
      const s = this.sel, k = e.key, ctrl = e.ctrlKey || e.metaKey, sh = e.shiftKey;
      const cur = sh ? [s.r2, s.c2] : [s.r, s.c];
      const page = Math.max(1, Math.floor(this.scroll.clientHeight / this.o.rowHeight) - 1);
      if (e.altKey && (k === "ArrowUp" || k === "ArrowDown")) { e.preventDefault(); return this.moveBy(k === "ArrowUp" ? -1 : 1); }
      const mv = (dr, dc) => { e.preventDefault(); const [nr, nc] = ctrl ? this._edge(cur[0], cur[1], dr, dc) : [cur[0] + dr, cur[1] + dc]; this.select(nr, nc, sh); };
      switch (k) {
        case "ArrowUp": return mv(-1, 0);
        case "ArrowDown": return mv(1, 0);
        case "ArrowLeft": return mv(0, -1);
        case "ArrowRight": return mv(0, 1);
        case "PageDown": e.preventDefault(); return this.select(cur[0] + page, cur[1], sh);
        case "PageUp": e.preventDefault(); return this.select(cur[0] - page, cur[1], sh);
        case "Home": e.preventDefault(); return this.select(ctrl ? 0 : cur[0], 0, sh);
        case "End": e.preventDefault(); return this.select(ctrl ? Math.max(0, this.rows.length - 1) : cur[0], this.cols.length - 1, sh);
        case "Tab": if ((!sh && s.c >= this.cols.length - 1) || (sh && s.c <= 0)) return; e.preventDefault(); return this.select(s.r, s.c + (sh ? -1 : 1));
        case "Enter": e.preventDefault(); return sh ? this.select(s.r - 1, s.c) : this.select(s.r + 1, s.c);
        case "F2": e.preventDefault(); return this.beginEdit(null, true);
        case "Escape": this.copyRange = null; this._schedule(true); return;
        case "Delete": case "Backspace":
          e.preventDefault();
                    return this.clearRange();
        case " ":
          if (this.cols[s.c].type === "check") { e.preventDefault(); return this.toggleChecks(); }
      }
      if (ctrl) {
        const lk = k.toLowerCase();
        if (lk === "z") { e.preventDefault(); return sh ? this.doRedo() : this.doUndo(); }
        if (lk === "y") { e.preventDefault(); return this.doRedo(); }
        if (lk === "a") { e.preventDefault(); this.sel = { r: 0, c: 0, r2: Math.max(0, this.rows.length - 1), c2: this.cols.length - 1 }; this._schedule(true); return this._emitSelect(); }
        if (lk === "d") { e.preventDefault(); return this.fillDown(); }
        if (lk === "f") { e.preventDefault(); return this.openFind(); }
        return;
      }
      if (e.isComposing || k === "Process") { if (this.cols[s.c].editable && this.cols[s.c].type !== "check") this.beginEdit("", false); return; }   /* bộ gõ tiếng Việt (IME): để phím đi thẳng vào ô sửa */
      if (k.length === 1 && !e.altKey) { e.preventDefault(); this.beginEdit(k, false); }
    }
    _onEditKey(e) {
      if (e.isComposing || e.keyCode === 229 || e.key === "Process") return;
      const k = e.key, ed = this.editor;
      if (ed.list && (k === "ArrowDown" || k === "ArrowUp")) { e.preventDefault(); this._moveList(k === "ArrowDown" ? 1 : -1); return; }
      if (k === "Escape") { e.preventDefault(); this.cancelEdit(); return; }
      if (k === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); this.commitEdit(false, true); return; }
      if (k === "Enter" && !e.altKey) { e.preventDefault(); if (this.commitEdit() === false) return; this.select(this.sel.r + (e.shiftKey ? -1 : 1), this.sel.c); return; }
      if (k === "Enter" && e.altKey) { e.preventDefault(); const t = ed.input; const p = t.selectionStart; t.value = t.value.slice(0, p) + "\n" + t.value.slice(t.selectionEnd); t.selectionStart = t.selectionEnd = p + 1; return; }
      if (k === "Tab") { e.preventDefault(); if (this.commitEdit() === false) return; this.select(this.sel.r, this.sel.c + (e.shiftKey ? -1 : 1)); return; }
      if (!ed.caretMode && k.startsWith("Arrow")) {
        e.preventDefault(); this.commitEdit();
        const d = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[k];
        this.select(this.sel.r + d[0], this.sel.c + d[1]); return;
      }
      if (k === "F2") { e.preventDefault(); ed.caretMode = !ed.caretMode; }
    }

    /* ---------- sửa ô ---------- */
    beginEdit(initial, caretMode) {
      const c = this.cols[this.sel.c];
      if (!c.editable) { this._flash("Ô tự tính – không sửa tay"); return; }
      if (c.type === "check") return this.toggleChecks();
      const input = el("textarea", "sg-editor"); input.rows = 1; input.spellcheck = false;
      input.value = initial === null ? this.rawForEdit(this.sel.r, this.sel.c) : initial;
      this.editor = { input, r: this.sel.r, c: this.sel.c, caretMode, list: null, li: -1 };
      this.root.classList.add("editing");
      this.root.append(input);
      if (c.type === "select") this._openList(initial === null);
      input.addEventListener("compositionstart", () => { if (this.editor?.input === input) this.editor.composing = true; });
      input.addEventListener("compositionend", () => { if (this.editor?.input === input) this.editor.composing = false; });
      input.addEventListener("input", () => { if (this.editor?.list) this._filterList(); this._emitTyping(); });
      this._placeEditor(); input.focus({ preventScroll: true });
      const L = input.value.length; input.setSelectionRange(L, L);
      this._emitTyping();
    }
    _emitTyping() { if (this.o.onSelect && this.editor) { const c = this.cols[this.editor.c]; this.o.onSelect({ r: this.editor.r, c: this.editor.c, col: c, raw: this.editor.input.value, editing: true, count: 0, sum: 0, nums: 0, avg: 0, cells: 1, range: this.range() }); } }
    _placeEditor() {
      const ed = this.editor; if (!ed) return;
      const cell = this._cellEl(ed.r, ed.c);
      const rb = this.root.getBoundingClientRect();
      /* Không dùng display:none: ẩn ô đang gõ làm mất focus -> tự ghi chữ gõ dở, phím gõ tiếp bị mất. */
      ed.input.style.opacity = cell ? "" : "0"; ed.input.style.pointerEvents = cell ? "" : "none";
      if (ed.list) ed.list.style.visibility = cell ? "" : "hidden";
      if (!cell) return;
      const b = cell.getBoundingClientRect();
      Object.assign(ed.input.style, { left: b.left - rb.left - 1 + "px", top: b.top - rb.top - 1 + "px", minWidth: b.width + 2 + "px", width: Math.max(b.width + 2, Math.min(420, ed.input.value.length * 7.6 + 24)) + "px", height: b.height + 2 + "px", lineHeight: b.height - 4 + "px" });
      if (ed.list) {
        /* Dưới ô không đủ chỗ mà trên ô đủ -> mở lên trên; còn lại mở xuống dưới, khung cao thêm (onOverlay) để không bị mép bảng cắt. */
        const h = ed.list.offsetHeight, below = b.bottom - rb.top + 2, above = b.top - rb.top - h - 2;
        const up = below + h > this.root.clientHeight && above >= this.o.headerHeight;
        Object.assign(ed.list.style, { left: Math.max(0, Math.min(b.left - rb.left, this.root.clientWidth - ed.list.offsetWidth)) + "px", top: (up ? above : below) + "px", minWidth: Math.max(180, b.width) + "px" });
        this.o.onOverlay && this.o.onOverlay(ed.list);
      }
    }
    _cellEl(r, c) { const p = this.pool.find(p => p.r === r); return p ? p.cells[c] : null; }
    _openList(showAll) {
      const list = el("div", "sg-list"); this.editor.list = list; this.root.classList.add("listing"); this.root.append(list);
      /* luôn preventDefault: kéo thanh cuộn của danh sách không làm ô sửa mất focus (mất focus = tự ghi ô) */
      list.addEventListener("mousedown", e => { e.preventDefault(); const d = e.target.closest("[data-v]"); if (d) { this.editor.input.value = d.dataset.v; this.commitEdit(true); this.root.focus(); } });
      this._filterList(showAll);
    }
    _filterList(initial) {
      const ed = this.editor, c = this.cols[ed.c];
      const q = initial ? "" : ed.input.value.trim().toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
      const opts = (c.options || []).filter(o => String(o).trim() && (!q || String(o).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").includes(q))).slice(0, 200);
      ed.list.textContent = "";
      opts.forEach(o => { const d = el("div", "", o); d.dataset.v = o; ed.list.append(d); });
      ed.li = opts.length ? (initial ? Math.max(0, opts.indexOf(ed.input.value)) : 0) : -1;
      ed.list.style.display = opts.length ? "" : "none";
      if (!q && !initial) ed.li = -1; else this._moveList(0);
      this._placeEditor();
    }
    _moveList(d) {
      const ed = this.editor, items = ed.list.children; if (!items.length) return;
      ed.li = clamp(ed.li + d, 0, items.length - 1);
      [...items].forEach((x, i) => x.classList.toggle("on", i === ed.li));
      /* chỉ cuộn trong danh sách: scrollIntoView cuộn luôn cả bảng và trang */
      const it = items[ed.li], L = ed.list; if (!it) return;
      if (it.offsetTop < L.scrollTop) L.scrollTop = it.offsetTop; else if (it.offsetTop + it.offsetHeight > L.scrollTop + L.clientHeight) L.scrollTop = it.offsetTop + it.offsetHeight - L.clientHeight;
    }
    /* fillRange (Ctrl+Enter như Excel): ghi cùng 1 giá trị/công thức vào MỌI ô đang chọn. */
    commitEdit(fromList, fillRange) {
      const ed = this.editor; if (!ed) return;
      const c = this.cols[ed.c];
      let v = ed.input.value;
      if (!fillRange && NUM_TYPES.has(c.type) && parseTypedNumber(v) === undefined) { this._flash("Ô này chỉ nhận số"); ed.input.focus(); ed.input.select(); return false; }   /* giữ ô sửa mở, không mất chữ đã gõ */
      if (c.type === "select" && ed.list && !fromList && ed.li >= 0 && v.trim()) v = ed.list.children[ed.li].dataset.v;
      this._closeEditor();
      const conv = col => {
        if (NUM_TYPES.has(col.type)) return parseTypedNumber(v);
        if (col.type === "select" && v === "") return col.blank ?? "";
        if (col.type === "check") return undefined;
        return v;
      };
      const edits = [];
      if (fillRange) {
        const g = this.range();
        for (let r = g.r0; r <= g.r1; r++) for (let ci = g.c0; ci <= g.c1; ci++) { const col = this.cols[ci], cv = col.editable ? conv(col) : undefined; if (cv !== undefined) edits.push({ r, c: ci, v: cv }); }
      } else {
        const cv = conv(c); if (cv === undefined) { this._flash("Ô này chỉ nhận số"); this.root.focus({ preventScroll: true }); return; }
        edits.push({ r: ed.r, c: ed.c, v: cv });
        this.sel = { r: ed.r, c: ed.c, r2: ed.r, c2: ed.c };
      }
      this.apply(edits);
      if (fillRange) this._flash(`Đã áp cho ${edits.length} ô`);
      this.root.focus({ preventScroll: true });
    }
    cancelEdit() { this._closeEditor(); this.root.focus({ preventScroll: true }); this._emitSelect(); }
    /* editor = null TRƯỚC khi gỡ ô sửa: gỡ phần tử đang focus bắn focusout đồng bộ -> commitEdit lồng nhau làm Tab/Enter không chuyển ô. */
    _closeEditor() { const ed = this.editor; if (!ed) return; this.editor = null; this.root.classList.remove("editing"); if (ed.input.isConnected) ed.input.remove(); if (ed.list?.isConnected) ed.list.remove(); this.root.classList.remove("listing"); if (ed.list && this.o.onOverlay) this.o.onOverlay(null); }

    /* ---------- ghi thay đổi (1 thao tác = 1 bước Undo) ---------- */
    apply(edits, isHistory) {
      const done = [];
      let grew = false;
      for (const { r, c, v } of edits) {
        const col = this.cols[c]; if (!col || !col.editable) continue;
        if (r >= this.rows.length) {
          if (!this.o.dynamic) continue;
          while (this.rows.length <= r) { this.rows.push({ __new: true }); grew = true; }
        }
        const row = this.rows[r], old = row[col.key];
        if (old === v || (isBlank(old) && isBlank(v))) continue;
        row[col.key] = v;
        if (this.formulas[row.__row_id]) delete this.formulas[row.__row_id][col.key];
        done.push({ r, key: col.key, c, old, v });
      }
      if (!done.length && !grew) return;
      if (!isHistory) { this.undo.push(done); if (this.undo.length > 300) this.undo.shift(); this.redo = []; }
      this.cols.forEach(col => { if (col.calc) done.forEach(d => this.pending.add(d.r + ":" + col.key)); });
      this._schedule(true); this._emitSelect();
      this.o.onChange && this.o.onChange(done, this);
    }
    doUndo() { const op = this.undo.pop(); if (!op) return; this.redo.push(op); if (op.before) return this._swapRows(op.before); this.apply(op.map(d => ({ r: d.r, c: d.c, v: d.old })).reverse(), true); this._selectOp(op); }
    doRedo() { const op = this.redo.pop(); if (!op) return; this.undo.push(op); if (op.after) return this._swapRows(op.after); this.apply(op.map(d => ({ r: d.r, c: d.c, v: d.v })), true); this._selectOp(op); }
    _selectOp(op) { if (!op.length) return; const rs = op.map(d => d.r), cs = op.map(d => d.c); this.sel = { r: Math.min(...rs), c: Math.min(...cs), r2: Math.max(...rs), c2: Math.max(...cs) }; this._reveal(this.sel.r, this.sel.c); this._schedule(true); this._emitSelect(); }
    clearRange() {
      const g = this.range(), edits = [];
      for (let r = g.r0; r <= Math.min(g.r1, this.rows.length - 1); r++) for (let c = g.c0; c <= g.c1; c++) {
        const col = this.cols[c]; if (col.editable) edits.push({ r, c, v: col.type === "check" ? false : null });   /* Delete = ô trống null, đúng như st.data_editor gửi */
      }
      this.apply(edits);
    }
    toggleChecks() {
      const g = this.range(), edits = [];
      const col = this.cols[this.sel.c]; if (!col.editable) return;
      const on = !(this.valueAt(this.sel.r, this.sel.c) === true);
      /* Dòng trống chưa phải hàng của báo giá (app bỏ qua khi lưu) -> tick vào sẽ không có gì để Xoá / Vị trí: báo rõ thay vì im lặng. */
      const empty = r => this.cols.every((k, i) => k.type === "check" || isBlank(this.valueAt(r, i)) || String(this.valueAt(r, i)).trim() === "");   /* NCC trống app gửi " " */
      let skipped = 0;
      for (let r = g.r0; r <= Math.min(g.r1, this.rows.length - 1); r++) {
        if (on && empty(r)) { skipped++; continue; }
        for (let c = g.c0; c <= g.c1; c++) if (this.cols[c].type === "check" && this.cols[c].editable) edits.push({ r, c, v: on });
      }
      if (edits.length) this.apply(edits);
      if (skipped) this._flash(edits.length ? `Bỏ qua ${skipped} dòng trống` : "Dòng trống – nhập hàng vào dòng trước rồi mới tick để Xoá / Vị trí / NCC");
    }
    fillDown(toRow) {
      const g = this.range(), edits = [];
      /* Ctrl+D: 1 dòng chọn -> chép từ dòng trên (như Excel); nhiều dòng -> chép dòng đầu xuống. Kéo điền: lặp lại mẫu các dòng đã chọn. */
      const drag = toRow !== undefined, single = g.r0 === g.r1;
      if (!drag && single && g.r0 === 0) return;
      const srcRows = drag ? Array.from({ length: g.r1 - g.r0 + 1 }, (_, i) => g.r0 + i) : [single ? g.r0 - 1 : g.r0];
      const start = drag ? g.r1 + 1 : (single ? g.r0 : g.r0 + 1), last = drag ? toRow : g.r1;
      for (let c = g.c0; c <= g.c1; c++) {
        if (!this.cols[c].editable) continue;
        for (let r = start; r <= last; r++) {
          const src = srcRows[(r - start) % srcRows.length];
          const v = this.rows[src]?.[this.cols[c].key], f = this.formulas[this.rows[src]?.__row_id]?.[this.cols[c].key];
          edits.push({ r, c, v: f || v });
        }
      }
      this.apply(edits);
      if (toRow !== undefined) { this.sel.r2 = toRow; this._schedule(true); }
    }

    /* ---------- copy / paste như Excel (TSV) ---------- */
    _onCopy(e, cut) {
      if (this.editor) return;
      e.preventDefault();
      const g = this.range(), lines = [];
      for (let r = g.r0; r <= Math.min(g.r1, this.rows.length - 1); r++) {
        const vals = [];
        for (let c = g.c0; c <= g.c1; c++) { const v = this.valueAt(r, c); vals.push(isBlank(v) ? "" : (typeof v === "boolean" ? (v ? "TRUE" : "FALSE") : tsvCell(String(v)))); }
        lines.push(vals.join("\t"));
      }
      const text = lines.join("\r\n");
      e.clipboardData.setData("text/plain", text); this._copied = text.replace(/\r/g, "");
      this.copyRange = g; this._schedule(true);
      if (cut) this.clearRange();
      this._flash(`Đã copy ${g.r1 - g.r0 + 1} × ${g.c1 - g.c0 + 1} ô`);
    }
    _onPaste(e) {
      if (this.editor) return;
      e.preventDefault();
      const text = e.clipboardData.getData("text/plain"); if (!text) return;
      const grid = parseTsv(text), own = this._copied !== undefined && text.replace(/\r/g, "").replace(/\n$/, "") === this._copied;
      const g = this.range(), edits = [];
      const tileR = (g.r1 > g.r0 && (g.r1 - g.r0 + 1) % grid.length === 0) ? g.r1 - g.r0 + 1 : grid.length;
      const width = Math.max(...grid.map(l => l.length));
      const tileC = (g.c1 > g.c0 && (g.c1 - g.c0 + 1) % width === 0) ? g.c1 - g.c0 + 1 : width;
      /* Cột nhãn Original / Copy không có trong file Excel của khách / NCC: dán khối nhiều cột từ ngoài đi ngang qua mà cột đó không phải
       * nhãn thì nhảy qua cột nhãn, để NCC, English name, Q'ty... vào đúng cột. Chép trong bảng hoặc dán đúng cột nhãn: dán bình thường. */
      const at = [];
      for (let c = g.c0; at.length < tileC && c < this.cols.length; c++) {
        if (this.cols[c].aux && !own && at.length && at.length < width) {
          const vals = grid.map(l => String(l[at.length] ?? "").trim()).filter(Boolean);
          if (!vals.length || !vals.every(isOrigin)) continue;
        }
        at.push(c);
      }
      const maxRow = this.o.dynamic ? Infinity : this.rows.length - 1;
      let skipped = 0;
      for (let i = 0; i < tileR; i++) for (let j = 0; j < tileC; j++) {
        const r = g.r0 + i, c = at[j]; if (r > maxRow || c === undefined) continue;
        const col = this.cols[c]; if (!col.editable) { skipped++; continue; }
        let v = grid[i % grid.length][j % width] ?? "";
        if (col.type === "check") v = /^(true|1|x|✓|có|yes)$/i.test(v.trim());
        else if (NUM_TYPES.has(col.type)) { const n = parseTypedNumber(v); if (n === undefined) { skipped++; continue; } v = n; }
        edits.push({ r, c, v });
      }
      this.apply(edits);
      this.sel = { r: g.r0, c: g.c0, r2: Math.min(g.r0 + tileR - 1, this.rowCount() - 1), c2: at[at.length - 1] ?? g.c0 };
      this.copyRange = null; this._schedule(true); this._emitSelect();
      this._flash(`Đã dán ${edits.length} ô` + (skipped ? ` · bỏ qua ${skipped} ô tự tính` : ""));
    }

    /* ---------- chuột ---------- */
    _cellAt(e) {
      const d = e.target.closest(".sg-c"); if (!d) return null;
      if (d.dataset.h !== undefined) return { h: d.dataset.h };
      const p = d.parentElement && d.parentElement._p; if (!p || p.r < 0) return null;
      if (d.classList.contains("sg-rn")) return { r: p.r, c: -1 };
      return d.dataset.c !== undefined ? { r: p.r, c: +d.dataset.c } : null;
    }
    _onDown(e) {
      if (e.button !== 0) return;
      if (this.editor && this.root.contains(e.target) && (e.target === this.editor.input || this.editor.list?.contains(e.target))) return;
      if (this.findBox?.contains(e.target)) return;
      if (this.editor) this.commitEdit();
      const rz = e.target.dataset?.rz;
      if (rz !== undefined) return this._resizeCol(e, +rz);
      const p = this._cellAt(e); if (!p) return;
      e.preventDefault(); this.root.focus({ preventScroll: true });
      if (p.h !== undefined) {
        if (p.h === "all") { this.sel = { r: 0, c: 0, r2: Math.max(0, this.rows.length - 1), c2: this.cols.length - 1 }; }
        else {
          const c = +p.h;
          if (this.cols[c].type === "check" && this.cols[c].editable) return this.tickAll(!this.rows.length || !this.rows.every(r => r[this.cols[c].key] === true), c);
          if (e.shiftKey) this.sel.c2 = c; else this.sel = { r: 0, c, r2: Math.max(0, this.rows.length - 1), c2: c };
        }
        this._schedule(true); return this._emitSelect();
      }
      if (p.c === -1) return this._rowHeaderDown(e, p.r);
      const cell = e.target.closest(".sg-c"), b = cell.getBoundingClientRect();
      const onHandle = cell.classList.contains("act") && e.clientX > b.right - 9 && e.clientY > b.bottom - 9;
      if (onHandle) return this._dragFill(e);
      if (this.cols[p.c].type === "check" && !e.shiftKey && this.cols[p.c].editable) { this.select(p.r, p.c); return this.toggleChecks(); }
      /* Ô ảnh: bấm = chọn đúng dòng đó (tick) để thanh dưới hiện nút 🖼 Thêm ảnh (upload / Lấy từ Kho / Bỏ ảnh) – hàm ảnh cũ của app */
      if (this.cols[p.c].type === "image" && !e.shiftKey && p.r < this.rows.length && this.o.onImage) { this.select(p.r, p.c); return this.o.onImage(p.r); }
      this.select(p.r, p.c, e.shiftKey);
      const move = ev => { const q = this._cellAt(ev); if (q && q.c >= 0 && q.r >= 0 && (q.r !== this.sel.r2 || q.c !== this.sel.c2)) { this.sel.r2 = q.r; this.sel.c2 = q.c; this._schedule(true); this._emitSelect(); } this._autoScroll(ev); };
      const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); };
      addEventListener("mousemove", move); addEventListener("mouseup", up);
    }
    _autoScroll(ev) {
      const b = this.scroll.getBoundingClientRect();
      if (ev.clientY > b.bottom - 16) this.scroll.scrollTop += 18; else if (ev.clientY < b.top + this.o.headerHeight + 6) this.scroll.scrollTop -= 18;
      if (ev.clientX > b.right - 16) this.scroll.scrollLeft += 24; else if (ev.clientX < b.left + 16) this.scroll.scrollLeft -= 24;
    }
    _dragFill(e) {
      const g = this.range(); this._fill = { to: g.r1 };
      const move = ev => { const q = this._cellAt(ev); if (q && q.r >= 0) { this._fill.to = Math.max(g.r1, Math.min(q.r, this.rowCount() - 1)); this._schedule(true); } this._autoScroll(ev); };
      const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); const to = this._fill.to; this._fill = null; if (to > g.r1) this.fillDown(to); else this._schedule(true); };
      addEventListener("mousemove", move); addEventListener("mouseup", up);
    }
    _resizeCol(e, i) {
      e.preventDefault(); e.stopPropagation();
      const x0 = e.clientX, w0 = this.cols[i].width;
      const move = ev => { this.cols[i].width = Math.max(40, w0 + ev.clientX - x0); this._resizeTick ||= requestAnimationFrame(() => { this._resizeTick = 0; this.setColumns(this.cols); }); };
      const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); this.o.onResize && this.o.onResize(this.cols[i].key, this.cols[i].width); };
      addEventListener("mousemove", move); addEventListener("mouseup", up);
    }

    /* ---------- thao tác theo DÒNG (tick / chọn dòng) ----------
     * Trong app thật các thao tác này gọi lại đúng hàm sẵn có (_q_del, _q_copy, move_rows, gán NCC...) qua onStructure;
     * ở đây chỉ đổi thứ tự/hiển thị tại chỗ để phản hồi ngay. */
    tickKey() { const c = this.cols.find(k => k.type === "check" && k.editable); return c && c.key; }
    tickedRows() { const k = this.tickKey(); return k ? this.rows.reduce((a, r, i) => (r[k] === true && a.push(i), a), []) : []; }
    /* Dòng đang thao tác: dòng đã tick; không tick thì các dòng của vùng đang chọn. */
    targetRows() { const t = this.tickedRows(); if (t.length) return t; const g = this.range(); const a = []; for (let r = g.r0; r <= Math.min(g.r1, this.rows.length - 1); r++) a.push(r); return a; }
    tickAll(on, c) {
      c = c ?? this.cols.findIndex(k => k.type === "check" && k.editable); if (c < 0) return;
      this.apply(this.rows.map((_, r) => ({ r, c, v: !!on })));
      this._flash(on ? `Đã chọn tất cả ${this.rows.length} dòng` : "Đã bỏ chọn tất cả");
    }
    _structural(type, fn, info) {
      const before = this.rows.slice();
      fn();
      this.undo.push({ before, after: this.rows.slice() }); this.redo = [];
      this.pending.clear(); this._schedule(true); this._emitSelect();
      this.o.onStructure && this.o.onStructure(Object.assign({ type }, info), this);
    }
    _swapRows(list) { this.rows.splice(0, this.rows.length, ...list); this._schedule(true); this._emitSelect(); this.o.onStructure && this.o.onStructure({ type: "undo" }, this); }
    moveRows(idx, to) {
      idx = [...new Set(idx)].filter(i => i >= 0 && i < this.rows.length).sort((a, b) => a - b); if (!idx.length) return;
      const set = new Set(idx), picked = idx.map(i => this.rows[i]);
      to = clamp(to, 0, this.rows.length);
      const before = idx.filter(i => i < to).length;
      if (idx.every((i, k) => i === to - before + k)) return;
      this._structural("move", () => {
        const rest = this.rows.filter((_, i) => !set.has(i));
        rest.splice(to - before, 0, ...picked);
        this.rows.splice(0, this.rows.length, ...rest);
      }, { rows: idx, to });
      const r0 = to - before; this.sel = { r: r0, c: this.sel.c, r2: r0 + idx.length - 1, c2: this.sel.c2 }; this._reveal(r0, this.sel.c); this._schedule(true);
      this._flash(`Đã chuyển ${idx.length} dòng tới vị trí ${r0 + 1}`);
    }
    moveBy(step) { const t = this.targetRows(); if (!t.length) return; const to = step < 0 ? Math.max(0, t[0] + step) : Math.min(this.rows.length, t[t.length - 1] + 1 + step); this.moveRows(t, to); }
    deleteRows(idx) {
      idx = idx ?? this.targetRows(); if (!idx.length) return; const set = new Set(idx);
      this._structural("delete", () => this.rows.splice(0, this.rows.length, ...this.rows.filter((_, i) => !set.has(i))), { rows: idx });
      this.sel = { r: clamp(idx[0], 0, Math.max(0, this.rows.length - 1)), c: this.sel.c, r2: clamp(idx[0], 0, Math.max(0, this.rows.length - 1)), c2: this.sel.c }; this._schedule(true);
      this._flash(`Đã xoá ${idx.length} dòng · Ctrl+Z để lấy lại`);
    }
    duplicateRows(idx) {
      idx = idx ?? this.targetRows(); if (!idx.length) return; const k = this.tickKey();
      this._structural("duplicate", () => { const copies = idx.map(i => { const o = Object.assign({}, this.rows[i]); delete o.__row_id; if (k) o[k] = false; return o; }); this.rows.push(...copies); }, { rows: idx });
      this._flash(`Đã nhân bản ${idx.length} dòng (thêm ở cuối bảng)`);
    }
    /* Gán 1 giá trị/công thức cho 1 cột ở các dòng đã chọn (NCC, Leadtime, % chi phí, =AP/0.8 ...). */
    setForRows(key, value, idx) {
      idx = idx ?? this.targetRows(); const c = this.cols.findIndex(k => k.key === key); if (c < 0 || !idx.length) return;
      const col = this.cols[c]; let v = value;
      if (NUM_TYPES.has(col.type)) { v = parseTypedNumber(value); if (v === undefined) return this._flash("Cột này chỉ nhận số"); }
      this.apply(idx.map(r => ({ r, c, v })));
      this._flash(`Đã áp "${value}" cho ${idx.length} dòng · cột ${col.label}`);
    }
    _rowHeaderDown(e, r) {
      if (r >= this.rows.length) return;
      const g = this.range(), fullRow = g.c0 === 0 && g.c1 === this.cols.length - 1, inSel = fullRow && r >= g.r0 && r <= g.r1;
      if (e.shiftKey) { this.sel.r2 = r; this.sel.c = 0; this.sel.c2 = this.cols.length - 1; this._schedule(true); return this._emitSelect(); }
      if (!inSel) { this.sel = { r, c: 0, r2: r, c2: this.cols.length - 1 }; this._schedule(true); this._emitSelect(); }
      /* Kéo số dòng lên/xuống để đổi vị trí (như kéo dòng trong Excel). */
      const y0 = e.clientY, drag = this.range(); let line = null, target = null;
      const move = ev => {
        if (!line && Math.abs(ev.clientY - y0) < 5) return;
        if (!line) { line = el("div", "sg-drop"); this.canvas.append(line); this.root.classList.add("dragging"); }
        const b = this.scroll.getBoundingClientRect();
        const y = ev.clientY - b.top + this.scroll.scrollTop - this.o.headerHeight;
        const ys = this._ys || this._layout(), ri = this._rowAtY(y);
        target = clamp(ri + (y - ys[ri] > ((ys[ri + 1] ?? ys[ri]) - ys[ri]) / 2 ? 1 : 0), 0, this.rows.length);
        line.style.transform = `translateY(${this.o.headerHeight + ys[target] - 1}px)`;
        line.style.width = this.totalWidth + "px";
        this._autoScroll(ev);
      };
      const up = () => {
        removeEventListener("mousemove", move); removeEventListener("mouseup", up);
        if (line) { line.remove(); this.root.classList.remove("dragging"); }
        if (target !== null) { const idx = []; for (let i = drag.r0; i <= drag.r1; i++) idx.push(i); this.moveRows(idx, target); }
      };
      addEventListener("mousemove", move); addEventListener("mouseup", up);
    }

    /* ---------- tìm (Ctrl+F) ---------- */
    openFind() {
      if (!this.findBox) {
        const box = this.findBox = el("div", "sg-find"), inp = el("input"), info = el("span");
        inp.placeholder = "Tìm trong bảng…"; box.append(inp, info); this.root.append(box);
        let idx = -1, list = [];
        const run = () => {
          const q = inp.value.trim().toLowerCase(); list = []; this.hits = new Set();
          if (q) for (let r = 0; r < this.rows.length; r++) for (let c = 0; c < this.cols.length; c++) { const v = this.valueAt(r, c); if (!isBlank(v) && String(v).toLowerCase().includes(q)) { list.push([r, c]); this.hits.add(r + ":" + c); } }
          idx = -1; info.textContent = q ? `${list.length} ô` : ""; this._schedule(true);
        };
        inp.addEventListener("input", run);
        inp.addEventListener("keydown", e => {
          if (e.key === "Escape") { e.preventDefault(); box.style.display = "none"; this.hits = null; this._schedule(true); this.root.focus(); }
          if (e.key === "Enter" && list.length) { e.preventDefault(); idx = (idx + (e.shiftKey ? -1 : 1) + list.length) % list.length; const [r, c] = list[idx]; this.select(r, c); info.textContent = `${idx + 1}/${list.length}`; }
        });
        this._findInput = inp;
      }
      this.findBox.style.display = ""; this._findInput.focus(); this._findInput.select();
    }

    _flash(msg) { this.o.onStatus && this.o.onStatus(msg); }
    focus() { this.root.focus({ preventScroll: true }); }
  }

  SpeedGrid.parseTypedNumber = parseTypedNumber;
  SpeedGrid.parseTsv = parseTsv;
  root.SpeedGrid = SpeedGrid;
  if (typeof module !== "undefined") module.exports = SpeedGrid;
})(typeof window !== "undefined" ? window : globalThis);
