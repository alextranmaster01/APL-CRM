"use strict";
const $ = id => document.getElementById(id);
const tab = new URLSearchParams(location.search).get("tab") === "repair" ? "repair" : "tracking";
const token = new URLSearchParams(location.hash.slice(1)).get("session");
if (location.hash) history.replaceState(null, "", location.pathname + location.search);
const api = "/api/phase-two/" + tab;
let data, selected, project, draft, gridReady, operationId, importedRows, searchTimer, loadSequence = 0, creatingProject = false, editingAwb = false, editingStatus = false, editingQc = false;
$("title").textContent = tab === "repair" ? "Repair / Warranty / Carryout" : "Tracking";
const grid = new Tabulator("#grid", { height: "100%", layout: "fitDataStretch", selectableRows: 1,
  placeholder: "Không có dòng phù hợp" });
const ready = new Promise(resolve => grid.on("tableBuilt", () => { gridReady = true; resolve(); }));
grid.on("rowSelectionChanged", rows => { selected = rows[0]; updateActions(); });

async function request(path = "", body, method = body ? "POST" : "GET") {
  const response = await fetch(api + path, {
    headers: { Authorization: "Bearer " + (token || ""), "Content-Type": "application/json" },
    method, body: body && JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || (typeof result.detail === "string" ? result.detail : "Dữ liệu không hợp lệ."));
    error.status = response.status;
    throw error;
  }
  return result;
}
function column(field, title) {
  return { field, title, formatter: "plaintext", minWidth: 100 };
}
function show() {
  const view = $("view").value;
  grid.clearFilter();
  const headers = view === "ecus"
    ? {decl_no:"Số tờ khai", kind:"Loại", reg_date:"Ngày đăng ký", release_date:"Ngày thông quan", invoice_no:"Hóa đơn", customs_value_vnd:"Trị giá HQ", import_tax:"Thuế NK", vat:"VAT", freight_vnd:"Cước/phí"}
    : view === "qc"
    ? {po_number:"PO NCC", supplier:"NCC", item_code:"Mã hàng", item_name:"Tên hàng", qty_received:"Đã nhận",
       qc_status:"QC", qc_fail_qty:"SL lỗi", qc_note:"Ghi chú", qc_at:"Ngày QC"}
    : view === "shipments"
    ? {bill_no:"Vận đơn", carrier:"Đơn vị vận chuyển", phase:"Giai đoạn", dispatched_on:"Ngày gửi", eta:"ETA", customs_provider:"Đơn vị HQ"}
    : view === "deliveries"
    ? { delivered_on: "Ngày giao", customer: "Khách hàng", actor: "Người giao",
        proof_doc: "Chứng từ", reversed_at: "Đã đảo lúc", reversed_by: "Người đảo" }
    : tab === "tracking" ? { deadline: "Hạn giao", po_no: "Số PO", partner: "Đối tác", order_type: "Loại", status: "Trạng thái",
        eta: "ETA", awb: "Bill / AWB", carrier: "Hãng", received_on: "Ngày nhận", delivered_on: "Ngày giao" }
    : view === "projects"
      ? { project_name: "Dự án", customer: "Khách", project_key: "Mã dự án" }
      : { job_key: "Phiếu", item_name: "Tên hàng", specs: "Specs", serial_no: "Serial No",
          stage: "Trạng thái", qty: "SL", supplier: "NCC", return_due_on: "Hạn trả khách", note: "Ghi chú" };
  grid.deselectRow();
  grid.setColumns(Object.entries(headers).map(([field, title]) => column(field, title)));
  const rows = tab === "tracking" ? data.rows : view === "projects" ? data.projects
    : data.jobs.filter(row => row.project_key === project);
  grid.setData(rows);
  filter();
  updateActions();
}
function filter() {
  if (tab === "tracking" && !["deliveries", "qc"].includes($("view").value)) return;
  const normalize = value => String(value ?? "").toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d");
  const words = normalize($("filter").value).trim().split(/\s+/);
  grid.setFilter(row => words.every(word => Object.values(row).some(value => normalize(value).includes(word))));
}
function updateActions() {
  const primary = $("primary");
  const inJobs = $("view").value === "jobs";
  if ($("ecus-release-action")) $("ecus-release-action").hidden = $("view").value !== "ecus" || !selected?.decl_no;
  primary.hidden = tab === "tracking" ? !selected || $("view").value === "history" || Boolean(selected.reversed_at) : (inJobs ? !data?.can_edit : !selected && !data?.can_edit);
  if ($("tracking-status")) $("tracking-status").hidden = $("view").value !== "active" || !selected || selected.status === "Delivered";
  if ($("receipt-open")) $("receipt-open").hidden = $("view").value !== "active" || selected?.order_type !== "NCC" || ["Delivered","Waiting","Chờ đặt hàng"].includes(selected?.status);
  if ($("awb-action")) $("awb-action").hidden = $("view").value !== "active" || selected?.order_type !== "NCC";
  for (const action of ["excel-action", "ocr-action"]) {
    if ($(action)) $(action).hidden = !inJobs || !data?.can_edit;
  }
  for (const format of ["xlsx", "pdf", "signed"]) {
    if ($("bbgh-" + format)) $("bbgh-" + format).hidden = selected?.order_type !== "KH";
  }
  if ($("repair-export")) $("repair-export").hidden = !inJobs;
  if ($("dossier-action")) $("dossier-action").hidden = !inJobs || !data?.project;
  if ($("view").value === "qc") {
    primary.hidden = !selected || ["Đạt", "Lỗi"].includes(selected.qc_status);
    primary.textContent = "Ghi kết quả QC";
    return;
  }
  if (tab === "tracking" && $("view").value === "shipments") {
    primary.hidden = !data?.available_items;
    primary.textContent = selected ? "Cập nhật kiện" : "＋ Tạo kiện";
    return;
  }
  primary.textContent = tab === "tracking" ? ($("view").value === "deliveries" ? "Hoàn tác đợt giao" : "Sửa ETA") : inJobs ? (selected ? "Sửa phiếu" : "＋ Nhận hàng mới") : selected ? "Mở dự án" : "＋ Tạo dự án";
}
function gridAction(id, caption, action) {
  const button = document.createElement("button");
  button.id = id;
  button.textContent = caption;
  button.onclick = action;
  $("tools").append(button);
  return button;
}
async function exportReport(path, filename, body) {
  try {
    const headers = { Authorization: "Bearer " + token };
    if (body) headers["Content-Type"] = "application/json";
    const response = await fetch(api + path, { headers, ...(body && {method:"POST", body:JSON.stringify(body)}) });
    if (!response.ok) {
      const failure = await response.json().catch(() => ({}));
      throw new Error(failure.error || failure.detail || "Không tải được báo cáo (" + response.status + ").");
    }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = filename || /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") || "")?.[1] || "bien-ban.pdf";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (error) { $(body ? "signed-result" : "notice").textContent = error.message; }
}
function menu(label, destination) {
  const button = document.createElement("button");
  button.textContent = label;
  button.onclick = () => {
    if (window.parent !== window) window.parent.postMessage({ apl_wg: "old", tab, destination }, "*");
    else $("notice").textContent = "Mở tab từ Streamlit để chuyển sang Bản cũ.";
  };
  $("tools").append(button);
}
function options(entries) {
  $("view").replaceChildren(...entries.map(([value, label]) => new Option(label, value)));
}
function openEditor(awb = false, status = false) {
  creatingProject = false;
  editingAwb = awb;
  editingStatus = status;
  editingQc = $("view").value === "qc";
  draft = selected;
  $("fields").replaceChildren();
  const reversing = $("view").value === "deliveries";
  if (reversing) {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    operationId = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("")
      .replace(/^(........)(....)(....)(....)/, "$1-$2-$3-$4-");
  }
  const fields = reversing ? {password: "Xác nhận mật khẩu để hoàn tác đợt giao"}
    : editingQc ? {qc_status:"Kết quả QC", fail_qty:"Số lượng lỗi", note:"Ghi chú"}
    : editingStatus ? {status: "Trạng thái"}
    : editingAwb ? {awb: "Số bill / AWB", carrier: "Hãng vận chuyển"}
    : tab === "tracking" ? {eta: "ETA"} : {
    item_name:"Tên hàng", specs:"Specs", serial_no:"Serial No", qty:"SL", unit:"ĐVT", supplier:"NCC",
    received_on:"Nhận từ khách", sent_on:"Gửi sửa", expected_return_on:"Hẹn nhận về", returned_on:"Nhận về",
    repair_success:"Kết quả sửa", repair_cost:"Giá sửa (VND)", warranty_required:"Có bảo hành",
    warranty_months:"Bảo hành (tháng)", warranty_claim_on:"Ngày yêu cầu bảo hành",
    delivered_on:"Ngày gửi trả khách", delivery_method:"Cách trả", return_due_on:"Hạn trả khách", note:"Ghi chú"
  };
  for (const [key, caption] of Object.entries(fields)) {
    if (key === "customer" || (key === "repair_cost" && !data.can_see_cost)) continue;
    const label = document.createElement("label");
    label.append(caption);
    const choices = {
      qc_status: ["Đạt", "Lỗi"],
      status: draft?.order_type === "NCC"
        ? (draft.status === "Arrived" ? ["Delivered"] : ["Chờ đặt hàng", "Ordered", "Shipping", "ImportClearance", "AtOffice", "Delivered"])
        : ["Waiting", "ImportClearance", "AtOffice"],
      carrier: ["DHL", "FedEx", "UPS", "SF Express", "TNT", "Khác"],
      repair_success: ["Chưa có kết quả", "Sửa thành công", "Không sửa được"],
      warranty_required: ["Không", "Có"],
      delivery_method: ["", "Taxi", "Xe ghép", "CPN", "Giao tận nơi", "Lái xe công ty", "Khác"],
    }[key];
    const input = document.createElement(choices ? "select" : "input");
    input.name = key;
    if (key === "password") { input.type = "password"; input.required = true; }
    if (choices) input.append(...choices.map(value => new Option(value, value)));
    if (key.endsWith("_on") || key === "eta") input.type = "date";
    if (["qty", "warranty_months", "repair_cost", "fail_qty"].includes(key)) {
      input.type = "number";
      input.step = key === "warranty_months" ? "1" : "any";
    }
    let value = draft?.[key];
    if (key === "status" && value === "Arrived") value = "Delivered";
    if (key === "repair_success") value = choices[value == null ? 0 : value ? 1 : 2];
    if (key === "warranty_required") value = choices[value ? 1 : 0];
    if (choices && value && !choices.includes(value)) input.add(new Option(value, value));
    if (key === "eta" && /^\d{2}\/\d{2}\/\d{4}$/.test(value || "")) value = value.split("/").reverse().join("-");
    input.value = value ?? (choices?.[0] || "");
    label.append(input);
    $("fields").append(label);
  }
  if (editingAwb) {
    const file = document.createElement("input");
    file.type = "file";
    file.accept = ".pdf,.png,.jpg,.jpeg,.webp,.eml";
    const label = document.createElement("label");
    const notice = document.createElement("span");
    notice.setAttribute("role", "status");
    file.accept = ".pdf,.png,.jpg,.jpeg,.webp,.eml";
    label.append("Đọc ảnh/PDF vận đơn hoặc email .eml", file, notice);
    file.onchange = async () => {
      if (!file.files.length) return;
      const form = new FormData();
      form.append("file", file.files[0]);
      try {
        const route = /\.eml$/i.test(file.files[0].name) ? "/awb/email/preview" : "/awb/preview";
        const result = await ocrRequest(route, form);
        $("fields").querySelector('[name="awb"]').value = result.awb || "";
        notice.textContent = (result.po_numbers || []).join(", ") || "Đối chiếu số PO trước khi lưu.";
      } catch (error) { notice.textContent = error.message; }
    };
    $("fields").append(label);
  }
  $("editor").showModal();
}
async function refresh() {
  const sequence = ++loadSequence;
  try {
    await ready;
    if (tab === "tracking") {
      const view = $("view").value;
      const query = new URLSearchParams({ view, q: $("filter").value.trim() });
      const result = await request(view === "ecus" ? "/customs/ecus" : view === "qc" ? "/qc" : view === "deliveries" ? "/deliveries" : view === "shipments" ? "/shipments?" + new URLSearchParams({q:$("filter").value.trim()}) : "/rows?" + query);
      if (sequence !== loadSequence) return;
      data = result;
      if (result.can_view_ecus && !$("view").querySelector('[value="ecus"]')) {
        $("view").add(new Option("Tờ khai ECUS", "ecus"));
      }
    }
    else if ($("view").value === "projects") data = await request("/projects");
    else {
      const detail = await request("/projects/" + encodeURIComponent(project) + "/jobs");
      if (sequence !== loadSequence) return;
      data = { ...data, ...detail, jobs: detail.rows };
    }
    $("conflict").hidden = true;
    $("notice").textContent = "";
    show();
  } catch (error) {
    if (sequence === loadSequence) $("notice").textContent = error.message;
  }
}

if (tab === "tracking") {
  options([["active", "Đang theo dõi"], ["history", "Lịch sử PO"], ["deliveries", "Lịch sử đợt giao"], ["shipments", "Kiện hàng"], ["qc", "Kiểm tra chất lượng"]]);
  gridAction("qc-action", "Kiểm tra chất lượng", () => {
    $("view").value = "qc";
    refresh();
  });
  gridAction("ecus-release-action", "Xác nhận thông quan", () => openEcusRelease(selected.decl_no)).hidden = true;
  gridAction("hq-price-action", "Giá khai Hải quan", () => {
    $("hq-price-form").reset();
    $("hq-price-po").value = selected?.order_type === "NCC" ? selected.po_no : "";
    $("hq-price-result").textContent = "";
    $("hq-price-save").disabled = true;
    $("hq-price-preview").textContent = "Xem trước";
    $("hq-price").showModal();
  });
  gridAction("ecus-action", "Tờ khai ECUS", () => {
    $("ecus-form").reset();
    $("ecus-result").textContent = "";
    $("ecus-save").disabled = true;
    $("ecus-preview").textContent = "Xem trước";
    $("ecus-manual").hidden = true;
    $("ecus").showModal();
  });
  const deliveryAction = document.createElement("button");
  deliveryAction.textContent = "Tạo đợt giao hàng";
  deliveryAction.onclick = () => {
    $("delivery-form").reset();
    resetDelivery();
    $("delivery-day").value = vietnamDate();
    if (selected?.order_type === "KH") $("delivery-customer").value = selected.partner;
    $("delivery").showModal();
  };
  $("tools").append(deliveryAction);
  gridAction("tracking-export", "Xuất báo cáo Tracking", () => exportReport(
    "/export?" + new URLSearchParams({view: $("view").value === "history" ? "history" : "active", q: $("filter").value}),
    "Tracking.xlsx"));
  for (const format of ["xlsx", "pdf"]) {
    gridAction("bbgh-" + format, "Tải biên bản nháp " + format.toUpperCase(), () => exportReport(
      "/handover/draft?" + new URLSearchParams({po: selected.po_no, day: vietnamDate(), format}),
      "BBGH-nhap." + format)).hidden = true;
  }
  gridAction("bbgh-signed", "Biên bản đã ký", showSignedHandover).hidden = true;
  menu("Đếm ngược và tạo biên bản · Bản cũ", "countdown");
  menu("Kiện hàng & HQ · Bản cũ", "customs");
  const awbAction = document.createElement("button");
  awbAction.id = "awb-action";
  awbAction.textContent = "Gán Bill / AWB";
  awbAction.hidden = true;
  awbAction.onclick = () => openEditor(true);
  $("tools").append(awbAction);
  gridAction("tracking-status", "Cập nhật trạng thái", () => openEditor(false, true)).hidden = true;
  gridAction("receipt-open", "Nhận hàng ngoài kiện", openReceipt).hidden = true;
  gridAction("bill-inbox-open", "Email DHL chờ xử lý", openBillInbox);
  menu("Đồng bộ DHL và nhận/giao ngoài kiện · Bản cũ", "active");
} else {
  options([["projects", "Dự án"]]);
  const excelAction = document.createElement("button");
  excelAction.id = "excel-action";
  excelAction.textContent = "Nhập phiếu từ Excel";
  excelAction.hidden = true;
  excelAction.onclick = () => {
    $("excel-form").reset();
    resetExcel();
    $("excel").showModal();
  };
  $("tools").append(excelAction);
  const ocrAction = document.createElement("button");
  ocrAction.id = "ocr-action";
  ocrAction.textContent = "Nhập từ ảnh Carry Out";
  ocrAction.hidden = true;
  ocrAction.onclick = () => {
    $("ocr-form").reset();
    resetOCR();
    $("ocr-day").value = vietnamDate();
    $("ocr").showModal();
  };
  $("tools").append(ocrAction);
  gridAction("repair-export", "Xuất báo cáo phiếu", () => exportReport("/projects/" + encodeURIComponent(project) + "/export", "Repair.xlsx")).hidden = true;
  gridAction("dossier-action", "Chứng từ dự án", openDossier).hidden = true;
}
menu("↩ Chuyển về Bản cũ");
$("actions").onclick = () => {
  const open = $("actions").parentElement.classList.toggle("open");
  $("actions").setAttribute("aria-expanded", String(open));
};
$("filter").oninput = () => {
  if (!gridReady || !data) return;
  if (tab === "tracking" && !["deliveries", "qc", "ecus"].includes($("view").value)) {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(refresh, 250);
  } else filter();
};
$("view").onchange = refresh;
$("refresh").onclick = refresh;
$("reload-row").onclick = refresh;
$("primary").onclick = () => {
  if (tab === "tracking" && $("view").value === "shipments") return openShipment();
  if (tab === "tracking" || $("view").value === "jobs") return openEditor();
  if (!selected) {
    creatingProject = true;
    const customer = document.createElement("select");
    customer.name = "customer";
    customer.add(new Option("Chọn khách hàng", ""));
    for (const name of data.customers) customer.add(new Option(name, name));
    customer.required = true;
    const name = document.createElement("input");
    name.name = "project_name";
    name.required = true;
    const titleLabel = document.createElement("label");
    titleLabel.append("Tên dự án", name);
    const customerLabel = document.createElement("label");
    customerLabel.append("Khách hàng", customer);
    $("fields").replaceChildren(titleLabel, customerLabel);
    $("editor").showModal();
    return;
  }
  project = selected.project_key;
  if ($("view").options.length === 1) $("view").add(new Option("Phiếu trong dự án", "jobs"));
  $("view").value = "jobs";
  refresh();
};
$("cancel").onclick = () => $("editor").close();
$("edit-form").onsubmit = async event => {
  event.preventDefault();
  const submit = event.submitter;
  submit.disabled = true;
  const row = Object.fromEntries(new FormData(event.currentTarget));
  try {
    if (creatingProject) {
      await request("/projects", row);
    } else if ($("view").value === "deliveries") {
      await request("/deliveries/" + draft.id + "/reverse",
        { operation_id: operationId, base_version: String(draft.xmin), password: row.password });
    } else if (editingQc) {
      await request("/qc/" + draft.id, { xmin:String(draft.xmin), status:row.qc_status,
        fail_qty:Number(row.fail_qty || 0), note:row.note }, "PATCH");
    } else if (editingStatus) {
      await request("/rows/" + draft.id + "/status", { xmin: String(draft.xmin), status: row.status }, "PATCH");
    } else if (editingAwb) {
      await request("/rows/" + draft.id + "/awb", { xmin: String(draft.xmin), ...row }, "PATCH");
    } else if (tab === "tracking") {
      await request("/rows/" + draft.id, { xmin: String(draft.xmin), eta: row.eta }, "PATCH");
    } else {
      for (const key of Object.keys(row)) {
        if (key.endsWith("_on") && !row[key]) delete row[key];
      }
      if (!draft && !row.received_on) {
        row.received_on = new Intl.DateTimeFormat("sv-SE", {timeZone:"Asia/Ho_Chi_Minh"}).format(new Date());
      }
      row.warranty_required = row.warranty_required === "Có";
      row.repair_success = row.repair_success === "Chưa có kết quả" ? null : row.repair_success === "Sửa thành công";
      if (!row.qty) delete row.qty;
      if (!row.repair_cost) delete row.repair_cost;
      if (!row.warranty_months) delete row.warranty_months;
      await request("/projects/" + encodeURIComponent(project) + "/jobs", draft
        ? { job_key: draft.job_key, xmin: String(draft.xmin), updated_at: draft.updated_at, item: row }
        : { additions: [row] });
    }
    $("editor").close();
    await refresh();
    $("notice").textContent = $("view").value === "deliveries" ? "Đã hoàn tác đợt giao." : tab === "tracking" ? (editingQc ? "Đã lưu QC." : editingAwb ? "Đã gán vận đơn." : editingStatus ? "Đã lưu trạng thái." : "Đã lưu ETA.") : creatingProject ? "Đã tạo dự án." : "Đã lưu phiếu.";
  } catch (error) {
    if (error.status === 409) {
      $("editor").close();
      $("conflict-text").textContent = error.message;
      $("conflict").hidden = false;
    } else {
      let message = $("editor").querySelector("[role=alert]");
      if (!message) {
        message = document.createElement("p");
        message.setAttribute("role", "alert");
        $("fields").after(message);
      }
      message.textContent = error.message;
    }
  } finally { submit.disabled = false; }
};
function resetExcel() {
  importedRows = undefined;
  $("excel-preview").replaceChildren();
  $("excel-notice").textContent = "";
  $("excel-save").disabled = true;
}
$("excel-file").onchange = resetExcel;
$("excel-cancel").onclick = () => $("excel").close();
$("excel-read").onclick = async () => {
  const file = $("excel-file").files[0];
  if (!file) return;
  resetExcel();
  $("excel-read").disabled = true;
  const form = new FormData();
  form.append("file", file);
  try {
    const response = await fetch(api + "/projects/" + encodeURIComponent(project) + "/excel/preview", {
      method: "POST", headers: { Authorization: "Bearer " + token }, body: form
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : "Không đọc được Excel.");
    if ($("excel-file").files[0] !== file) return;
    importedRows = payload.rows;
    const list = document.createElement("ol");
    for (const row of importedRows) {
      const line = document.createElement("li");
      line.textContent = [row.item_name, row.specs, row.serial_no, row.qty, row.return_due_on].filter(Boolean).join(" · ");
      list.append(line);
    }
    $("excel-preview").replaceChildren(list);
    $("excel-notice").textContent = "Đã đọc " + importedRows.length + " dòng.";
    $("excel-save").disabled = !importedRows.length;
  } catch (error) { $("excel-notice").textContent = error.message; }
  finally { $("excel-read").disabled = false; }
};
$("excel-form").onsubmit = async event => {
  event.preventDefault();
  $("excel-save").disabled = true;
  try {
    const additions = importedRows.map(row => {
      const result = {};
      for (const [field, value] of Object.entries(row)) {
        if (!value || field === "job_key" || field === "customer") continue;
        if (field.endsWith("_on")) {
          result[field] = /^\d{2}\/\d{2}\/\d{4}$/.test(value) ? value.split("/").reverse().join("-") : value;
        } else if (field === "warranty_required") {
          result[field] = { "Có": true, "Không": false }[value] ?? value;
        } else if (field === "repair_success") {
          result[field] = value === "Chưa có kết quả" ? null
            : ({ "Sửa thành công": true, "Không sửa được": false }[value] ?? value);
        } else if (["qty", "repair_cost"].includes(field)) {
          result[field] = value.replace(",", ".");
        } else result[field] = value;
      }
      result.received_on ||= new Intl.DateTimeFormat("sv-SE", {timeZone:"Asia/Ho_Chi_Minh"}).format(new Date());
      return result;
    });
    await request("/projects/" + encodeURIComponent(project) + "/jobs", { additions });
    $("excel").close();
    await refresh();
    $("notice").textContent = "Đã nhập " + additions.length + " phiếu.";
  } catch (error) { $("excel-notice").textContent = error.message; }
  finally { $("excel-save").disabled = false; }
};
function vietnamDate() {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).format(new Date());
}
function resetOCR() {
  $("ocr-preview").replaceChildren();
  $("ocr-reviewed").checked = false;
  $("ocr-notice").textContent = "";
  $("ocr-save").disabled = true;
}
function ocrFiles() {
  const form = new FormData();
  for (const file of $("ocr-files").files) form.append("files", file);
  return form;
}
async function ocrRequest(path, form) {
  const response = await fetch(api + path, {
    method: "POST", headers: { Authorization: "Bearer " + token }, body: form
  });
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || (typeof result.detail === "string" ? result.detail : "Dữ liệu không hợp lệ."));
    error.status = response.status;
    throw error;
  }
  return result;
}
let ecusVersion;
let hqPrice;
$("hq-price-close").onclick = () => $("hq-price").close();
$("hq-price-form").oninput = () => { $("hq-price-save").disabled = true; };
$("hq-price-form").onsubmit = async event => {
  event.preventDefault();
  $("hq-price-save").disabled = true;
  const po = $("hq-price-po").value.trim();
  const profit = $("hq-price-profit").valueAsNumber;
  try {
    const {version, rows} = await request("/customs/valuation?" + new URLSearchParams({po, profit}));
    hqPrice = {po, profit, version};
    $("hq-price-result").textContent = rows.map(row => `${row.item_code} · ${row.item_name} · ${row.declaration_unit ?? "Thiếu bảng chi phí"}`).join("\n");
    $("hq-price-save").disabled = !rows.length || rows.some(row => row.declaration_unit == null);
    $("hq-price-preview").textContent = "Xem trước";
  } catch (error) { $("hq-price-result").textContent = error.message; }
};
$("hq-price-save").onclick = async () => {
  $("hq-price-save").disabled = true;
  try {
    const result = await request("/customs/valuation", hqPrice);
    $("hq-price-result").textContent = `Đã lưu ${result.code} · ${result.lines} dòng`;
  } catch (error) {
    $("hq-price-result").textContent = error.message;
    if (error.status === 409) $("hq-price-preview").textContent = "Tải lại dòng mới nhất";
    else $("hq-price-save").disabled = false;
  }
};
let releaseDraft;
async function openEcusRelease(declaration) {
  const dialog = $("ecus-clearance");
  if (!dialog.open) {
    $("ecus-release-day").value = vietnamDate();
    dialog.showModal();
  }
  $("ecus-release-save").disabled = true;
  $("ecus-release-title").textContent = "Xác nhận thông quan · " + declaration;
  $("ecus-release-result").textContent = "Đang tải…";
  try {
    const state = await request("/customs/ecus/version?" + new URLSearchParams({declaration}));
    releaseDraft = {declaration, version:state.version};
    $("ecus-release-result").textContent = state.exists ? "" : "Tờ khai không còn trong danh sách.";
    $("ecus-release-save").disabled = !state.exists;
    $("ecus-release-reload").hidden = true;
  } catch (error) { $("ecus-release-result").textContent = error.message; }
}
$("ecus-release-close").onclick = () => $("ecus-clearance").close();
$("ecus-release-reload").onclick = () => openEcusRelease(releaseDraft.declaration);
$("ecus-release-form").onsubmit = async event => {
  event.preventDefault();
  const button = $("ecus-release-save");
  button.disabled = true;
  try {
    await request("/customs/ecus/clearance", {...releaseDraft, release_on:$("ecus-release-day").value});
    $("ecus-clearance").close();
    await refresh();
  } catch (error) {
    $("ecus-release-result").textContent = error.message;
    $("ecus-release-reload").hidden = error.status !== 409;
    button.disabled = error.status === 409;
  }
};
$("ecus-close").onclick = () => $("ecus").close();
$("ecus-form").onchange = () => { $("ecus-save").disabled = true; };
$("ecus-allocation").onchange = () => {
  $("ecus-manual").hidden = $("ecus-allocation").value !== "manual";
};
$("ecus-form").onsubmit = async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  $("ecus-save").disabled = true;
  try {
    const {header, lines} = await ocrRequest("/customs/ecus/preview", new FormData(event.currentTarget));
    $("ecus-result").textContent = [
      `Tờ khai ${header.decl_no || "chưa đăng ký"} · ${header.reg_date || ""}`,
      `${lines.length} dòng · Thuế NK ${header.import_tax ?? 0} · VAT ${header.vat ?? 0}`,
      ...lines.map(line => [line.line_no, line.hs_code, line.description, line.qty, line.uom, `Cước ${line.freight_vnd ?? 0} VND`].join(" · "))
    ].join("\n");
    if (header.decl_no && lines.length) {
      const snapshot = await request("/customs/ecus/version?" + new URLSearchParams({declaration: header.decl_no}));
      ecusVersion = snapshot.version;
      if (snapshot.exists) $("ecus-result").textContent += "\nTờ khai đã lưu. Lưu sẽ cập nhật bản hiện tại.";
      $("ecus-save").disabled = false;
      button.textContent = "Xem trước";
    }
  } catch (error) {
    $("ecus-result").textContent = error.message;
  } finally {
    button.disabled = false;
  }
};
$("ecus-save").onclick = async () => {
  const button = $("ecus-save");
  button.disabled = true;
  const form = new FormData($("ecus-form"));
  form.set("version", ecusVersion);
  try {
    const saved = await ocrRequest("/customs/ecus", form);
    $("ecus-result").textContent = `Đã lưu ${saved.declaration} · ${saved.lines} dòng`;
    if (saved.document_warning) $("ecus-result").textContent += "\n" + saved.document_warning;
  } catch (error) {
    $("ecus-result").textContent = error.message;
    if (error.status === 409) $("ecus-preview").textContent = "Tải lại dòng mới nhất";
    else button.disabled = false;
  }
};
$("ocr-files").onchange = resetOCR;
$("ocr-cancel").onclick = () => $("ocr").close();
$("ocr-read").onclick = async () => {
  resetOCR();
  const files = [...$("ocr-files").files];
  if (!files.length) return;
  if (files.length > 4 || files.some(file => file.size > 5 * 1024 * 1024)) {
    $("ocr-notice").textContent = "Chọn tối đa 4 ảnh, mỗi ảnh không quá 5 MiB.";
    return;
  }
  $("ocr-read").disabled = true;
  try {
    const result = await ocrRequest("/carryout/ocr/preview", ocrFiles());
    if (!files.every((file, index) => $("ocr-files").files[index] === file) || files.length !== $("ocr-files").files.length) return;
    for (const row of result.rows) {
      const group = document.createElement("fieldset");
      group.dataset.source = row["Ảnh nguồn"];
      const caption = document.createElement("legend");
      caption.textContent = ["Ảnh " + group.dataset.source, row.ocr_warning].filter(Boolean).join(" · ");
      group.append(caption);
      for (const [key, text] of Object.entries({item_name:"Tên hàng", specs:"Specs", serial_no:"Serial No", qty:"SL", unit:"ĐVT", return_due_on:"Hạn trả khách"})) {
        const label = document.createElement("label");
        label.append(text);
        const input = document.createElement("input");
        input.name = key;
        if (key === "qty") { input.type = "number"; input.min = "0.001"; input.step = "any"; input.required = true; }
        if (key === "item_name") input.required = true;
        if (key === "return_due_on") input.type = "date";
        input.value = row[key] ?? "";
        label.append(input);
        group.append(label);
      }
      $("ocr-preview").append(group);
    }
    $("ocr-save").disabled = !result.rows.length;
  } catch (error) { $("ocr-notice").textContent = error.message; }
  finally { $("ocr-read").disabled = false; }
};
$("ocr-form").onsubmit = async event => {
  event.preventDefault();
  $("ocr-save").disabled = true;
  const form = ocrFiles();
  const rows = [...$("ocr-preview").querySelectorAll("fieldset")].map(group => {
    const row = Object.fromEntries([...group.querySelectorAll("input")].map(input => [input.name, input.value]));
    return { ...row, return_due_on: row.return_due_on || null, source: Number(group.dataset.source) };
  });
  form.append("review", JSON.stringify({ rows, received_on: $("ocr-day").value, reviewed: $("ocr-reviewed").checked }));
  try {
    await ocrRequest("/projects/" + encodeURIComponent(project) + "/carryout", form);
    $("ocr").close();
    await refresh();
    $("notice").textContent = "Đã lưu " + rows.length + " phiếu Carry Out.";
  } catch (error) { $("ocr-notice").textContent = error.message; }
  finally { $("ocr-save").disabled = false; }
};
function resetDelivery() {
  $("delivery-lines").replaceChildren();
  $("delivery-notice").textContent = "";
  $("delivery-save").disabled = true;
}
$("delivery-customer").oninput = resetDelivery;
$("delivery-cancel").onclick = () => $("delivery").close();
$("delivery-load").onclick = async () => {
  const customer = $("delivery-customer").value.trim();
  if (!customer) return;
  resetDelivery();
  $("delivery-load").disabled = true;
  try {
    const { rows } = await request("/delivery-lines?" + new URLSearchParams({customer}));
    if (customer !== $("delivery-customer").value.trim()) return;
    for (const row of rows) {
      if (!(Number(row.remaining) > 0)) continue;
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "number";
      input.step = "any";
      input.min = "0";
      input.max = row.remaining;
      input.dataset.id = row.id;
      input.dataset.xmin = row.xmin;
      label.append([row.po_no, row.item_code, row.item_name, "SL còn " + row.remaining].filter(Boolean).join(" · "), input);
      $("delivery-lines").append(label);
    }
    $("delivery-save").disabled = !$("delivery-lines").childElementCount;
    if ($("delivery-save").disabled) $("delivery-notice").textContent = "Không có dòng còn phải giao.";
  } catch (error) { $("delivery-notice").textContent = error.message; }
  finally { $("delivery-load").disabled = false; }
};
$("delivery-form").onsubmit = async event => {
  event.preventDefault();
  const lines = [...$("delivery-lines").querySelectorAll("input")].filter(input => Number(input.value) > 0)
    .map(input => ({id: Number(input.dataset.id), xmin: input.dataset.xmin, qty: Number(input.value)}));
  if (!lines.length) {
    $("delivery-notice").textContent = "Nhập SL giao cho ít nhất một dòng.";
    return;
  }
  $("delivery-save").disabled = true;
  try {
    await request("/deliveries", {
      operation_id: $("delivery-proof").value.trim().replace(/^GH-/i, ""),
      customer: $("delivery-customer").value.trim(), day: $("delivery-day").value,
      lines, qc_override: $("delivery-qc").checked, urgent: $("delivery-urgent").checked
    });
    $("delivery").close();
    await refresh();
    $("notice").textContent = "Đã xác nhận đợt giao.";
  } catch (error) {
    if (error.status === 409) {
      resetDelivery();
      $("delivery-load").textContent = "Tải lại dòng mới nhất";
    }
    $("delivery-notice").textContent = error.message;
  } finally { $("delivery-save").disabled = !$("delivery-lines").childElementCount; }
};
refresh();

function openDossier() {
  $("dossier-form").reset();
  $("dossier-links").replaceChildren();
  $("dossier-notice").textContent = "";
  const docs = new Map();
  for (const group of [data.project.documents, ...data.jobs.map(job => job.images)]) {
    if (!Array.isArray(group)) continue;
    for (const doc of group) if (doc.file_id) docs.set(doc.file_id, doc);
  }
  for (const [id, doc] of docs) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = "https://drive.google.com/file/d/" + encodeURIComponent(id) + "/view";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = doc.file_name || id;
    item.append(link);
    $("dossier-links").append(item);
  }
  $("dossier-upload").hidden = $("dossier-save").hidden = !data.can_edit;
  $("dossier").showModal();
}
$("dossier-close").onclick = () => $("dossier").close();
$("dossier-form").onsubmit = async event => {
  event.preventDefault();
  if (!$("dossier-files").files.length) return;
  const form = new FormData();
  form.append("updated_at", data.project.updated_at);
  for (const file of $("dossier-files").files) form.append("files", file);
  $("dossier-save").disabled = true;
  try {
    await ocrRequest("/projects/" + encodeURIComponent(project) + "/documents", form);
    $("dossier").close();
    await refresh();
    $("notice").textContent = "Đã lưu chứng từ dự án.";
  } catch (error) {
    if (error.status === 409) {
      $("dossier").close();
      $("conflict-text").textContent = error.message;
      $("conflict").hidden = false;
    } else $("dossier-notice").textContent = error.message;
  } finally { $("dossier-save").disabled = false; }
};

let shipmentDraft;
function shipmentField(key, label, value, type = "text") {
  const wrapper = document.createElement("label");
  const input = document.createElement("input");
  input.name = key;
  input.type = type;
  input.value = value || "";
  wrapper.append(label, input);
  return wrapper;
}
function openShipment() {
  shipmentDraft = selected;
  $("shipment-form").reset();
  $("shipment-fields").replaceChildren();
  $("shipment-items").replaceChildren();
  $("shipment-notice").textContent = "";
  if (shipmentDraft) {
    const phase = document.createElement("select");
    phase.name = "phase";
    for (const value of ["In transit", "Customs pending", "Customs clearance"]) phase.add(new Option(value, value));
    phase.value = shipmentDraft.phase;
    const label = document.createElement("label");
    label.append("Giai đoạn", phase);
    $("shipment-fields").append(label,
      shipmentField("customs_provider", "Đơn vị HQ", shipmentDraft.customs_provider),
      shipmentField("invoice_no", "Số hóa đơn", shipmentDraft.invoice_no),
      shipmentField("invoice_date", "Ngày hóa đơn", shipmentDraft.invoice_date, "date"),
      shipmentField("note", "Ghi chú", shipmentDraft.note));
  } else {
    $("shipment-fields").append(shipmentField("carrier", "Đơn vị vận chuyển"), shipmentField("bill_no", "Số vận đơn"),
      shipmentField("dispatched_on", "Ngày gửi", vietnamDate(), "date"));
  }
  $("shipment-fields").append(shipmentField("eta", "ETA", shipmentDraft?.eta, "date"));
  for (const row of shipmentDraft ? shipmentDraft.lines : data.available_items) {
    const order = row.order || row;
    const group = document.createElement("fieldset");
    const caption = document.createElement("legend");
    caption.textContent = [order.po_number, order.item_code, order.item_name, row.available].filter(Boolean).join(" · ");
    const qty = shipmentField("qty", shipmentDraft ? "SL nhận lũy kế" : "SL xếp kiện", null, "number");
    const qtyInput = qty.querySelector("input");
    qtyInput.min = shipmentDraft ? "0" : "0.001";
    qtyInput.step = "any";
    if (!shipmentDraft) qtyInput.max = row.available;
    group.dataset.id = row.id;
    group.append(caption, qty);
    if (shipmentDraft) group.append(shipmentField("received_on", "Ngày nhận", vietnamDate(), "date"));
    $("shipment-items").append(group);
  }
  $("shipment").showModal();
}
$("shipment-close").onclick = () => $("shipment").close();
$("shipment-form").onsubmit = async event => {
  event.preventDefault();
  const record = Object.fromEntries([...$("shipment-fields").querySelectorAll("input,select")].map(input => [input.name, input.value]));
  for (const key of ["eta", "invoice_date"]) if (record[key] === "") record[key] = null;
  record.confirmed = $("shipment-confirm").checked;
  const items = [...$("shipment-items").querySelectorAll("fieldset")].filter(item => item.querySelector('[name="qty"]').value !== "");
  const submit = event.submitter;
  submit.disabled = true;
  try {
    if (shipmentDraft) {
      record.xmin = String(shipmentDraft.xmin);
      record.receipts = items.map(item => ({id:Number(item.dataset.id),
        received_qty:Number(item.querySelector('[name="qty"]').value),
        received_on:item.querySelector('[name="received_on"]').value}));
      await request("/shipments/" + shipmentDraft.id, record, "PATCH");
    } else {
      record.lines = items.map(item => ({supplier_order_id:Number(item.dataset.id),
        qty:Number(item.querySelector('[name="qty"]').value)}));
      await request("/shipments", record);
    }
    $("shipment").close();
    await refresh();
  } catch (error) {
    if (error.status === 409) {
      $("shipment").close();
      $("conflict-text").textContent = error.message;
      $("conflict").hidden = false;
    } else $("shipment-notice").textContent = error.message;
  } finally { submit.disabled = false; }
};

let signedDraft;
async function showSignedHandover() {
  signedDraft = {po:selected.po_no, operation: crypto.randomUUID()};
  $("signed-upload").reset();
  $("signed-day").value = vietnamDate();
  $("signed-handover").showModal();
  await refreshSignedHandover();
}
async function refreshSignedHandover() {
  const query = new URLSearchParams({po:signedDraft.po});
  $("signed-reload").hidden = true;
  const list = $("signed-files");
  list.replaceChildren();
  $("signed-result").textContent = "Đang tải…";
  try {
    const { documents } = await request("/handover/signed?" + query);
    $("signed-result").textContent = documents.length ? "" : "Chưa có biên bản đã ký.";
    for (const doc of documents) {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = doc.orig_name || doc.doc_no || "Tải biên bản";
      button.onclick = () => exportReport("/handover/signed/" + doc.id + "?" + query, doc.orig_name || "bien-ban-da-ky");
      item.append(button);
      list.append(item);
    }
  } catch (error) { $("signed-result").textContent = error.message; }
}
$("signed-upload").onsubmit = async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  const form = new FormData(event.currentTarget);
  form.set("po", signedDraft.po);
  form.set("operation_id", signedDraft.operation);
  try {
    const result = await ocrRequest("/handover/signed", form);
    $("delivery-proof").value = result.doc_no;
    await refreshSignedHandover();
    $("signed-result").textContent = result.doc_no;
  } catch (error) {
    $("signed-result").textContent = error.message;
    $("signed-reload").hidden = error.status !== 409;
  } finally {
    button.disabled = false;
  }
};
$("signed-print").onclick = async event => {
  const day = $("signed-day");
  if (!day.reportValidity() || !signedDraft) return;
  event.currentTarget.disabled = true;
  const button = event.currentTarget;
  try {
    await exportReport("/handover/print", "", {po:signedDraft.po, day:day.value});
  } finally {
    button.disabled = false;
  }
};
$("signed-reload").onclick = refreshSignedHandover;
$("signed-close").onclick = () => $("signed-handover").close();

async function openBillInbox() {
  const result = $("bill-inbox-result");
  const list = $("bill-inbox-list");
  list.replaceChildren();
  result.textContent = "Đang tải…";
  $("bill-reload").hidden = true;
  $("bill-sync").disabled = true;
  if (!$("bill-inbox").open) $("bill-inbox").showModal();
  try {
    const {rows} = await request("/awb/inbox");
    result.textContent = rows.length ? "" : "Không có email đang chờ.";
    for (const row of rows) {
      const item = document.createElement("li");
      const label = document.createElement("label");
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.dataset.id = row.id;
      checkbox.dataset.version = row.xmin;
      checkbox.disabled = row.status === "pending";
      checkbox.onchange = () => { $("bill-sync").disabled = !list.querySelector("input:checked"); };
      const status = row.status === "pending" ? "Chờ ghép tay" : "Chờ tự khớp";
      label.append(checkbox, [status, row.received_at, row.sender, row.awb, row.note].filter(Boolean).join(" · "));
      item.append(label);
      if (row.status === "pending" && selected?.order_type === "NCC") {
        const target = selected;
        const form = document.createElement("form");
        const awb = document.createElement("input");
        awb.value = row.awb || "";
        awb.required = true;
        awb.maxLength = 120;
        awb.setAttribute("aria-label", "Số AWB");
        const button = document.createElement("button");
        button.textContent = "Gán vào " + target.po_no;
        form.append(awb, button);
        form.onsubmit = async event => {
          event.preventDefault();
          button.disabled = true;
          try {
            await request("/awb/inbox/sync", { messages: { [row.id]: String(row.xmin) },
              manual: { tracking_id: target.id, xmin: String(target.xmin), awb: awb.value } });
            await refresh();
            await openBillInbox();
            result.textContent = "Đã gán AWB vào " + target.po_no;
          } catch (error) {
            result.textContent = error.message;
            if (error.status === 409) {
              $("bill-reload").hidden = false;
              await refresh();
            }
          } finally { button.disabled = false; }
        };
        item.append(form);
      }
      list.append(item);
    }
  } catch (error) { result.textContent = error.message; }
}
$("bill-inbox-close").onclick = () => $("bill-inbox").close();
$("bill-import").onsubmit = async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  try {
    const result = await ocrRequest("/awb/inbox/import", new FormData(event.currentTarget));
    await openBillInbox();
    $("bill-inbox-result").textContent = `Đã nhập ${result.inserted} · Khớp ${result.matched} · Trùng ${result.duplicate} · Chờ ${result.pending}`;
    await refresh();
  } catch (error) {
    $("bill-inbox-result").textContent = error.message;
    $("bill-reload").hidden = error.status !== 409;
  } finally { button.disabled = false; }
};
$("bill-reload").onclick = openBillInbox;
$("bill-sync").onclick = async () => {
  const selected = [...$("bill-inbox-list").querySelectorAll("input:checked")];
  $("bill-sync").disabled = true;
  try {
    const result = await request("/awb/inbox/sync", {messages:Object.fromEntries(selected.map(box=>[box.dataset.id, box.dataset.version]))});
    await openBillInbox();
    $("bill-inbox-result").textContent = `Đã khớp ${result.matched} · Chờ xử lý ${result.pending}`;
    await refresh();
  } catch (error) {
    $("bill-inbox-result").textContent = error.message;
    $("bill-reload").hidden = error.status !== 409;
    $("bill-sync").disabled = error.status === 409;
  }
};

let receiptDraft;
async function openReceipt() {
  const id = selected.id;
  receiptDraft = null;
  $("receipt-items").replaceChildren();
  $("receipt-notice").textContent = "Đang tải…";
  $("receipt-save").disabled = true;
  $("receipt-full").disabled = true;
  $("receipt-delivered").disabled = true;
  $("receipt-reason").value = "";
  $("receipt-date").value = vietnamDate();
  $("receipt").showModal();
  try {
    receiptDraft = await request("/rows/" + id + "/receipt");
    for (const row of receiptDraft.orders) {
      const item = document.createElement("li");
      const label = document.createElement("label");
      label.textContent = [row.item_code, row.item_name, "SL đặt " + row.qty, "SL đã nhận (tổng)"].filter(Boolean).join(" · ");
      const input = document.createElement("input");
      input.type = "number";
      input.step = "any";
      input.dataset.id = row.id;
      input.min = row.qty_received ?? 0;
      input.max = row.qty;
      input.value = row.qty_received ?? 0;
      input.required = true;
      label.append(input);
      item.append(label);
      $("receipt-items").append(item);
    }
    $("receipt-notice").textContent = receiptDraft.managed ? "PO đã chia kiện. Nhận từng dòng trong Kiện hàng."
      : receiptDraft.orders.length ? "" : "PO chưa có dòng hàng.";
    $("receipt-save").disabled = receiptDraft.managed || !receiptDraft.orders.length || receiptDraft.tracking.status === "Arrived";
    $("receipt-full").disabled = $("receipt-save").disabled;
    $("receipt-delivered").disabled = receiptDraft.managed || receiptDraft.tracking.status === "Delivered";
  } catch (error) { $("receipt-notice").textContent = error.message; }
}
$("receipt-close").onclick = () => $("receipt").close();
$("receipt-form").onsubmit = async event => {
  event.preventDefault();
  const delivered = event.submitter.id === "receipt-delivered";
  if (!receiptDraft || receiptDraft.managed || (!delivered && !receiptDraft.orders.length)) return;
  const {tracking, orders} = receiptDraft;
  const partial = event.submitter.id === "receipt-save";
  $("receipt-save").disabled = true;
  $("receipt-full").disabled = true;
  $("receipt-delivered").disabled = true;
  try {
    if (delivered) await request("/rows/" + tracking.id + "/status", {xmin: String(tracking.xmin), status: "Delivered"}, "PATCH");
    else await request("/rows/" + tracking.id + "/receipt", {
      xmin: String(tracking.xmin), received_on: $("receipt-date").value,
      order_versions: Object.fromEntries(orders.map(row => [row.id, String(row.xmin)])),
      ...(partial && {quantities:Object.fromEntries([...$("receipt-items").querySelectorAll("input")].map(input=>[input.dataset.id, input.valueAsNumber])),
                      reason:$("receipt-reason").value.trim()})
    });
    $("receipt").close();
    await refresh();
    $("notice").textContent = delivered ? "Đã chuyển PO NCC sang Đã giao." : "Đã lưu số lượng nhận. Mở Kiểm tra chất lượng để ghi kết quả.";
  } catch (error) {
    if (error.status === 409) {
      $("receipt").close();
      $("conflict-text").textContent = error.message;
      $("conflict").hidden = false;
    } else {
      $("receipt-notice").textContent = error.message;
      $("receipt-save").disabled = !orders.length || tracking.status === "Arrived";
      $("receipt-full").disabled = $("receipt-save").disabled;
      $("receipt-delivered").disabled = false;
    }
  }
};

