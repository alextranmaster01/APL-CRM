import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { AgGridReact } from "ag-grid-react";
import { AllCommunityModule, ModuleRegistry, themeQuartz } from "ag-grid-community";
import "./grid.css";

ModuleRegistry.registerModules([AllCommunityModule]);
const query = new URLSearchParams(location.search);
const inventory = query.get("tab") !== "master";
const embedded = query.get("embed") === "1";
const token = new URLSearchParams(location.hash.slice(1)).get("session");
history.replaceState(null, "", location.pathname + location.search);
document.body.classList.toggle("embed", embedded);
const stylesheet = document.createElement("link");
stylesheet.rel = "stylesheet";
stylesheet.href = new URL("../style.css", location.href).href;
document.head.append(stylesheet);

const theme = themeQuartz.withParams({
  backgroundColor: "var(--bg)", foregroundColor: "var(--text)", borderColor: "var(--border)",
  headerBackgroundColor: "var(--grid-head)", headerTextColor: "var(--muted)",
  rowBorder: { color: "var(--grid-line)" }, columnBorder: { color: "var(--grid-line)" },
  accentColor: "var(--primary)", oddRowBackgroundColor: "var(--bg2)",
  fontFamily: "'Inter', 'Segoe UI', sans-serif", fontSize: 13,
  rowHeight: 27, headerHeight: 32, cellHorizontalPadding: 6, wrapperBorderRadius: 0,
  selectedRowBackgroundColor: "rgba(47,155,255,.20)",
});

const partnerColumns = [
  ["short_name", "Tên viết tắt", 180], ["vn_name", "Tên tiếng Việt", 220], ["eng_name", "Tên tiếng Anh", 220],
  ["tax_code", "Mã số thuế", 130], ["misa_code", "Mã MISA", 130], ["address_1", "Địa chỉ", 250],
  ["contact_person", "Người liên hệ", 160], ["phone", "Điện thoại", 130], ["payment_term", "Điều khoản thanh toán", 190],
];
const stockColumns = [
  ["sku", "SKU (MISA)", 145, false], ["item_name", "Tên hàng", 220], ["specs", "Quy cách", 210],
  ["item_code", "Mã nội bộ", 135], ["qty", "Số lượng", 100], ["buying_price_rmb", "Giá mua RMB", 130],
  ["exchange_rate", "Tỷ giá", 110], ["buying_price_vnd", "Giá mua VND", 130], ["total_buying_price_vnd", "Tổng giá mua VND", 155, false], ["supplier_name", "Nhà cung cấp", 150],
  ["customer", "Khách hàng", 150], ["po_no", "Số PO", 120], ["note", "Ghi chú", 190],
];
const views = {
  inventory: ["Tồn kho", "/api/inventory/rows", stockColumns.map(column => column[0] === "sku" ? column.slice(0, 3) : column)],
  groups: ["Dòng kho gộp", "/api/inventory/groups", [["_n", "Số dòng", 90, false], ...stockColumns.map(column => column[0] === "qty" ? [...column.slice(0, 3), false] : column[0] === "sku" ? column.slice(0, 3) : column)]],
  counts: ["Kiểm kê", null, [["count_id", "Phiếu kiểm kê", 195], ["item_code", "Mã hàng", 150], ["system_qty", "SL hệ thống", 125],
    ["actual_qty", "SL thực tế", 110], ["diff", "Chênh lệch", 105], ["reason", "Lý do", 175], ["status", "Trạng thái", 125]]],
  stock: ["Tồn MISA", null, [["as_of", "Đến ngày", 115], ["warehouse", "Kho", 155], ["sku", "Mã hàng", 135],
    ["item_name", "Tên hàng", 240], ["unit", "ĐVT", 85], ["qty", "Số lượng", 100], ["value", "Giá trị", 145]]],
  skus: ["SKU", "/api/master/skus", [["sku", "SKU", 150, false], ["item_name", "Tên hàng", 280], ["specs", "Quy cách", 140],
    ["unit", "ĐVT", 85], ["item_type", "Loại", 150], ["vat_pct", "VAT %", 90], ["source", "Nguồn", 110, false], ["misa_synced", "Đã có trong MISA", 145]]],
  customers: ["Khách hàng", "/api/master/customers", [...partnerColumns, ["cust_code", "Mã kín", 120, false]]],
  suppliers: ["Nhà cung cấp", "/api/master/suppliers", [...partnerColumns, ["supp_code", "Mã kín", 120, false]]],
};
const visibleViews = inventory ? ["inventory", "groups", "counts", "stock"] : ["skus", "customers", "suppliers"];
const historyLocked = new Set(["po_date", "customer", "po_no", "supplier_name", "item_name", "specs", "hev_code", "qty", "imv_code", "po_unit_price_vnd", "po_total_price_vnd", "buying_price_rmb", "nuoc"]);

async function request(path, options = {}) {
  if (!token) throw new Error("Phiên đăng nhập chưa được chuyển sang Web Grid. Hãy mở lưới từ Streamlit.");
  const headers = { Authorization: "Bearer " + token };
  let body = options.data;
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const response = await fetch(path, { method: options.method || "GET", headers, body, cache: "no-store" });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const detail = data.error || (typeof data.detail === "string" ? data.detail : "");
    const error = new Error(detail || ("Yêu cầu thất bại (HTTP " + response.status + ")."));
    error.status = response.status;
    throw error;
  }
  return response.json();
}

function Dialog({ title, close, children }) {
  const ref = useRef(null);
  useEffect(() => { ref.current.showModal(); }, []);
  return <dialog ref={ref} onCancel={close} className="phase-dialog">
    <h3>{title}</h3>{children}
  </dialog>;
}

function App() {
  const [view, setView] = useState(visibleViews[0]);
  const [rows, setRows] = useState([]);
  const [selected, setSelected] = useState([]);
  const [canApprove, setCanApprove] = useState(false);
  const [search, setSearch] = useState("");
  const [mode, setMode] = useState(null);
  const [menu, setMenu] = useState(false);
  const [toast, setToast] = useState(null);
  const [conflict, setConflict] = useState(null);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState({});
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [importKind, setImportKind] = useState("customers");
  const [countLines, setCountLines] = useState([{ item_code: "", actual_qty: "", reason: "" }]);
  const generation = useRef(0);
  const grid = useRef(null);
  const menuRef = useRef(null);
  const [label, endpoint, columns] = views[view];
  const row = selected.length === 1 ? selected[0] : null;
  const countId = selected[0]?.count_id;
  const canApproveSelection = view === "counts" && canApprove && countId &&
    selected.every(item => item.count_id === countId && item.status === "pending");

  function notify(message, error = false) {
    setToast({ message, error });
  }
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), toast.error ? 8000 : 3500);
    return () => clearTimeout(timer);
  }, [toast]);
  useEffect(() => {
    function dismiss(event) {
      if (event.key === "Escape" || (event.type === "pointerdown" && !menuRef.current?.contains(event.target))) setMenu(false);
    }
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("keydown", dismiss);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("keydown", dismiss);
    };
  }, []);

  async function load(currentView) {
    const run = ++generation.current;
    const data = await request("/api/phase-one/rows/" + currentView);
    if (run === generation.current) {
      setRows(data.rows);
      setCanApprove(data.can_approve);
      setSelected([]);
      grid.current?.api?.deselectAll();
    }
  }
  useEffect(() => {
    setRows([]);
    setSelected([]);
    setSearch("");
    setConflict(null);
    load(view).catch(error => notify(error.message, true));
    document.title = (inventory ? "Kho hàng" : "Master data") + " · APL ERP";
  }, [view]);

  function close() { setMode(null); setDraft({}); setFile(null); setPreview(null); }
  async function perform(action, message) {
    setBusy(true);
    try {
      await action();
      notify(message);
      close();
      await load(view);
    } catch (error) {
      if (error.status === 409) {
        setConflict(error.message);
        close();
      } else {
        notify(error.message, true);
      }
    } finally {
      setBusy(false);
    }
  }
  async function reloadConflict() {
    try {
      await load(view);
      setConflict(null);
      notify("Đã tải bản mới nhất từ hệ thống.");
    } catch (error) {
      notify(error.message, true);
    }
  }
  function openEdit() {
    const editable = columns.filter(([key, , , canChange]) =>
      canChange !== false && !((view === "groups" || view === "inventory") && row._history && historyLocked.has(key)));
    setDraft(Object.fromEntries(editable.map(([key]) => [key, key === "misa_synced" ? row[key] === "Y" : (row[key] ?? "")])));
    setMode("edit");
  }
  function editRequest() {
    const { password, ...fields } = draft;
    const changes = Object.fromEntries(Object.entries(fields)
      .filter(([key, value]) => value !== (key === "misa_synced" ? row[key] === "Y" : (row[key] ?? ""))));
    const data = { xmin: String(row.xmin), password: password || "" };
    let path = endpoint + "/" + row.id;
    if (view === "skus") Object.assign(data, changes);
    else data.changes = changes;
    if (view === "groups" && row._n > 1) data.versions = row.versions;
    if (view === "groups" && row._n === 1) path = "/api/inventory/rows/" + row.id;
    return request(path, { method: "PATCH", data });
  }
  function approve() {
    const versions = Object.fromEntries(rows.filter(item => item.count_id === countId && item.status === "pending")
      .map(item => [item.id, String(item.xmin)]));
    return request("/api/master/stock-counts/" + encodeURIComponent(countId) + "/approve", { method: "POST", data: { versions } });
  }
  function beginImport() {
    setMenu(false);
    setImportKind(view === "suppliers" ? "suppliers" : "customers");
    setMode("import");
  }
  async function previewFile() {
    setBusy(true);
    try {
      const data = new FormData();
      data.set("file", file);
      const path = "/api/phase-one/misa/" + (inventory ? "stock" : "partners/" + importKind) + "/preview";
      setPreview(await request(path, { method: "POST", data }));
    } catch (error) {
      notify(error.message, true);
    } finally {
      setBusy(false);
    }
  }
  function commitImport() {
    const data = new FormData();
    data.set("file", file);
    if (inventory) {
      data.set("item_versions", JSON.stringify({ versions: preview.item_versions }));
      data.set("stock_versions", JSON.stringify({ versions: preview.stock_versions }));
    } else data.set("versions", JSON.stringify({ versions: preview.versions }));
    return request("/api/master/misa/" + (inventory ? "stock/replace" : "partners/" + importKind + "/sync"), { method: "POST", data });
  }
  async function exportRows() {
    setMenu(false);
    const exported = [];
    grid.current.api.forEachNodeAfterFilterAndSort(({data}) => {
      exported.push(Object.fromEntries(columns.map(([field, title]) => [title, data[field] ?? ""])));
    });
    try {
      const response = await fetch("/api/export/xlsx", {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
        body: JSON.stringify({ file_name: view, sheets: { [label]: exported } }),
      });
      if (!response.ok) throw new Error("Không xuất được tệp Excel.");
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = view + ".xlsx";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      notify("Đã xuất Excel.");
    } catch (error) { notify(error.message, true); }
  }
  function oldView(destination) {
    setMenu(false);
    if (!embedded) return notify("Mở màn hình từ Streamlit để dùng Bản cũ.", true);
    window.parent.postMessage({ apl_wg: "old", tab: inventory ? "inventory" : "master", destination }, "*");
  }
  function addNew() {
    if (view === "counts") return addCount();
    if (view === "stock") return beginImport();
    oldView(inventory ? "import" : view);
  }
  function openCode() {
    setMenu(false);
    setDraft({ code: row[view === "customers" ? "cust_code" : "supp_code"] || "" });
    setMode("code");
  }
  function addCount() {
    setCountLines([{ item_code: "", actual_qty: "", reason: "" }]);
    setMode("count");
  }

  return <>
    <header className="top"><div className="brand">APL ERP <span>Web Grid</span></div></header>
    <section className="page active">
      <div className="shell">
        <div className="hdr">
          <div className="hl">
            <strong className="ttl">{inventory ? "Kho hàng" : "Master data"}</strong>
            <input className="search" aria-label="Tìm trong bảng" placeholder="Tìm trong bảng…" value={search} onChange={event => setSearch(event.target.value)}/>
          </div>

          <div className="hr">
            <button className="primary" disabled={Boolean(row && !endpoint)}
              onClick={row ? openEdit : addNew}>{row ? "Sửa dòng" : "+ Thêm mới"}</button>
            <button onClick={() => load(view).catch(error => notify(error.message, true))}>Tải lại</button>
            <div className={"menu" + (menu ? " open" : "")} ref={menuRef}>
              <button className="menu-btn" aria-label="Thao tác khác" aria-expanded={menu} onClick={() => setMenu(!menu)}>⋯</button>
              <div className="menu-pop">
                {inventory && <button onClick={() => oldView("movement")}>Nhập / Xuất kho</button>}
                {canApproveSelection && <button onClick={() => { setMenu(false); setMode("approve"); }}>Duyệt kiểm kê</button>}
                <button onClick={beginImport}>{inventory ? "📥 Import / Thay tồn MISA…" : "📥 Đồng bộ đối tác MISA…"}</button>
                {row && ["customers", "suppliers"].includes(view) && <button onClick={openCode}>
                  {view === "customers" ? "Sửa mã kín khách hàng" : "Sửa mã kín nhà cung cấp"}
                </button>}
                <button onClick={exportRows}>⬇ Xuất Excel</button>
                <hr />
                <button className="go-old" onClick={() => oldView()}>↩ Chuyển về Bản cũ</button>
              </div>
            </div>
          </div>
        </div>
        <div className="ribbon">
          <span className="sum">{rows.length.toLocaleString("vi-VN")} dòng</span>
          <div className="ctx" hidden={!selected.length}>
            <b>{selected.length} dòng đã chọn</b>
            <button onClick={() => grid.current.api.deselectAll()}>✕ Bỏ chọn</button>
          </div>
          <span className="grow"></span>
          {visibleViews.map(item => <button key={item} className={"rb" + (view === item ? " on" : "")} onClick={() => setView(item)}>{views[item][0]}</button>)}
        </div>
        <div className="grid phase-grid">
          <AgGridReact key={view} ref={grid} theme={theme}
            rowData={rows} quickFilterText={search}
            getRowId={event => String(event.data.id)}
            rowSelection={{ mode: view === "counts" ? "multiRow" : "singleRow", checkboxes: true, enableClickSelection: false, headerCheckbox: false }}
            selectionColumnDef={{ pinned: "left", lockPinned: true, lockPosition: "left" }}
            defaultColDef={{ resizable: true, sortable: true }}
            columnDefs={columns.map(([field, headerName, width]) => ({
              field, headerName, width,
              ...(field === "sku" && { pinned: "left", lockPinned: true }), 
              ...(field === "source" && { minWidth: 110 }),
            }))}
            onSelectionChanged={event => setSelected(event.api.getSelectedRows())} />
        </div>
      </div>
    </section>

    {conflict && <div id="occ-banner" role="alert">
      <div className="occ-msg"><span>{conflict}</span></div><button onClick={reloadConflict}>Tải lại dòng mới nhất</button>
    </div>}
    <div id="toast" aria-live="polite">{toast && <div className={toast.error ? "err" : ""}>{toast.message}</div>}</div>

    {mode === "edit" && <Dialog title={"Sửa dòng · " + label} close={close}>
      <form onSubmit={event => { event.preventDefault(); perform(editRequest, "Đã lưu thay đổi."); }}>
        <div className="grid3 phase-fields">{columns.filter(([field]) => Object.hasOwn(draft, field)).map(([field, title]) =>
          <label key={field}>{title}{field === "misa_synced" ?
            <input type="checkbox" checked={draft[field]} onChange={event => setDraft({ ...draft, [field]: event.target.checked })}/> :
            <input value={draft[field] ?? ""} onChange={event => setDraft({ ...draft, [field]: field === "vat_pct" ? (event.target.value === "" ? null : Number(event.target.value)) : event.target.value })}/>}</label>)}
          <label>Mật khẩu khi xóa trắng<input type="password" autoComplete="current-password" value={draft.password || ""} onChange={event => setDraft({ ...draft, password: event.target.value })}/></label>
        </div>
        <menu><button type="button" onClick={close}>Hủy</button><button className="primary" disabled={busy}>Lưu thay đổi</button></menu>
      </form>
    </Dialog>}
    {mode === "code" && <Dialog title="Sửa mã kín" close={close}>
      <form onSubmit={event => {
        event.preventDefault();
        perform(() => request(endpoint + "/" + row.id + "/code", { method: "POST", data: { xmin: String(row.xmin), ...draft } }), "Đã lưu mã kín.");
      }}>
        <div className="grid3 phase-fields">
          <label>Mã kín<input value={draft.code} onChange={event => setDraft({ ...draft, code: event.target.value })}/></label>
          <label>Mật khẩu khi xóa trắng<input type="password" value={draft.password || ""} onChange={event => setDraft({ ...draft, password: event.target.value })}/></label>
        </div>
        <menu><button type="button" onClick={close}>Hủy</button><button className="primary" disabled={busy}>Lưu mã kín</button></menu>
      </form>
    </Dialog>}
    {mode === "approve" && <Dialog title="Duyệt kiểm kê" close={close}>
      <p>Duyệt toàn bộ phiếu {countId} và ghi các dòng điều chỉnh tồn kho.</p>
      <menu><button onClick={close}>Hủy</button><button className="primary" disabled={busy} onClick={() => perform(approve, "Đã duyệt phiếu kiểm kê.")}>Duyệt phiếu</button></menu>
    </Dialog>}
    {mode === "count" && <Dialog title="Lập phiếu kiểm kê" close={close}>
      <form onSubmit={event => {
        event.preventDefault();
        perform(() => request("/api/phase-one/counts", { method: "POST",
          data: countLines.map(item => ({ ...item, actual_qty: Number(item.actual_qty) })) }), "Đã lập phiếu kiểm kê.");
      }}>
        {countLines.map((item, index) => <div className="grid3 phase-fields" key={index}>
          {[["item_code", "Mã hàng"], ["actual_qty", "SL thực tế"], ["reason", "Lý do"]].map(([field, title]) =>
            <label key={field}>{title}<input required={field !== "reason"} type={field === "actual_qty" ? "number" : "text"} step="any" value={item[field]}
              onChange={event => setCountLines(countLines.map((line, i) => i === index ? { ...line, [field]: event.target.value } : line))}/></label>)}
        </div>)}
        <menu><button type="button" onClick={() => setCountLines([...countLines, { item_code: "", actual_qty: "", reason: "" }])}>＋ Dòng</button>
          <button type="button" onClick={close}>Hủy</button><button className="primary" disabled={busy}>Lưu phiếu</button></menu>
      </form>
    </Dialog>}
    {mode === "import" && <Dialog title={inventory ? "Import tồn kho MISA" : "Đồng bộ đối tác MISA"} close={close}>
      <div className="grid3 phase-fields">
        {!inventory && <label>Đối tác<select value={importKind} onChange={event => { setImportKind(event.target.value); setPreview(null); }}>
          <option value="customers">Khách hàng</option><option value="suppliers">Nhà cung cấp</option>
        </select></label>}
        <label>Tệp Excel<input type="file" accept=".xlsx" onChange={event => { setFile(event.target.files[0]); setPreview(null); }}/></label>
      </div>
      {preview && <><p>{preview.rows.length} dòng{preview.as_of ? " · Đến ngày " + preview.as_of : " · Ghép " + preview.linked + " · Thêm " + preview.created}</p>
        {preview.anomalies && Object.entries(preview.anomalies).filter(([, n]) => n > 0).map(([title, count]) => <div className="warns" key={title}>{title} · {count}</div>)}
        <div className="phase-preview"><AgGridReact theme={theme} rowData={preview.rows}
          columnDefs={Object.keys(preview.rows[0] || {}).map(field => ({ field }))}/></div></>}
      <menu><button onClick={close}>Hủy</button><button disabled={!file || busy} onClick={previewFile}>Xem trước Excel</button>
        {preview && <button className="primary" disabled={busy} onClick={() => perform(commitImport, "Đã lưu dữ liệu MISA.")}>Xác nhận {inventory ? "thay tồn kho" : "đồng bộ"}</button>}
      </menu>
    </Dialog>}
  </>;
}

createRoot(document.getElementById("root")).render(<App />);

