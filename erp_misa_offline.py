"""Read-only, offline handoff from confirmed ERP deliveries to MISA accounting."""
from datetime import date
from decimal import Decimal, InvalidOperation
from io import BytesIO

COLUMNS = ("Mã đợt ERP", "Khóa dòng ERP", "Ngày giao", "Pháp nhân ERP", "Khách hàng", "PO khách",
           "Mã hàng ERP", "Mã MISA gợi ý", "SL giao đợt này", "Mã kho MISA", "ĐVT MISA", "Số CT MISA",
           "SL xuất MISA", "Đối chiếu", "Lưu ý")
_DOC_TYPE = "Biên bản giao hàng"

def _s(value):
    return str(value).strip() if value is not None else ""

def _flag(value):
    return _s(value).casefold() in {"1", "true", "t", "yes"}

def delivery_export_rows(batches, documents, start: date, end: date, sku_of=lambda item, customer:""):
    if start > end or (end - start).days > 31:
        raise ValueError("Chọn khoảng ngày hợp lệ, tối đa 32 ngày.")
    entities = {}
    for d in documents:
        if (_flag(d.get("deleted")) or _flag(d.get("purged")) or d.get("doc_type") != _DOC_TYPE
                or not _s(d.get("file_id")) or not _s(d.get("doc_no"))):
            continue
        scope = (_s(d.get("doc_no")), _s(d.get("customer")).casefold())
        entities.setdefault(scope, set()).add(_s(d.get("entity")))
    result, seen = [], set()
    for b in batches:
        if _s(b.get("reversed_at")):
            continue
        try:
            day = date.fromisoformat(_s(b.get("delivered_on")))
        except ValueError as exc:
            raise ValueError("Không đọc được ngày giao của một đợt ERP.") from exc
        if not start <= day <= end:
            continue
        batch_id, label, customer = (_s(b.get(k)) for k in ("id", "proof_doc", "customer"))
        if not all((batch_id, label, customer)):
            raise ValueError("Đợt giao ERP thiếu mã hoặc khách hàng.")
        found = entities.get((label, customer.casefold()), set())
        entity = next(iter(found)) if len(found) == 1 else ""
        details = b.get("details")
        if not isinstance(details, list) or not details:
            raise ValueError("Đợt giao ERP thiếu dòng chi tiết.")
        for d in details:
            line_id, po, code = (_s(d.get(k)) for k in ("id", "po_no", "item_code"))
            if not line_id or not po:
                raise ValueError("Dòng giao ERP thiếu khóa hoặc số PO.")
            identity = (batch_id, line_id)
            if identity in seen:
                raise ValueError("Dữ liệu có khóa dòng đợt ERP trùng. Chưa xuất file.")
            seen.add(identity)
            try:
                before, after = (Decimal(_s(d.get(k))) for k in ("qty_before", "qty_after"))
                delta = after - before
            except InvalidOperation as exc:
                raise ValueError("Không đọc được số lượng giao.") from exc
            if not before.is_finite() or not after.is_finite() or before < 0 or delta <= 0:
                raise ValueError("Đợt ERP có số lượng giao không hợp lệ.")
            sku = _s(sku_of(code, customer)) if code else ""
            warnings = ["Kiểm tra mã kho, ĐVT và số chứng từ kiêm xuất MISA."]
            if not entity: warnings.append("Chưa xác minh pháp nhân.")
            if not sku: warnings.append("Chưa đối chiếu mã MISA.")
            result.append({"Mã đợt ERP":label, "Khóa dòng ERP":f"{batch_id}/{line_id}", "Ngày giao":day,
                           "Pháp nhân ERP":entity, "Khách hàng":customer, "PO khách":po, "Mã hàng ERP":code,
                           "Mã MISA gợi ý":sku, "SL giao đợt này":delta, "Mã kho MISA":"",
                           "ĐVT MISA":"", "Số CT MISA":"", "SL xuất MISA":"", "Đối chiếu":"Chưa đối chiếu",
                           "Lưu ý":" ".join(warnings)})
            if len(result) > 10000:
                raise ValueError("Hơn 10.000 dòng. Chọn khoảng ngày ngắn hơn.")
    return sorted(result, key=lambda r:(r["Ngày giao"],r["Mã đợt ERP"],r["Khóa dòng ERP"]))

def build_delivery_handoff(rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Doi chieu"
    def row(values):
        ws.append(list(values))
        for c in ws[ws.max_row]:
            if isinstance(c.value, str):
                c.data_type = "s"  # domain strings are literal text, never spreadsheet formulas
    row(COLUMNS)
    for c in ws[1]:
        c.font = Font(color="FFFFFF", bold=True)
        c.fill = PatternFill("solid", fgColor="152740")
    for r in rows:
        row(r.get(k, "") for k in COLUMNS)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i, width in enumerate((30, 51, 14, 18, 30, 22, 22, 22, 16, 18, 16, 22, 16, 19, 86), 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    guide = wb.create_sheet("Huong dan")
    guide.column_dimensions["A"].width = 118
    for text in (
        "BÀN GIAO MISA OFFLINE | Theo đợt giao đã xác nhận trong ERP",
        "Chỉ dùng đối chiếu, không phải mẫu nhập khẩu trực tiếp. Tải file không ghi chứng từ MISA.",
        "Điền số chứng từ bán hàng kiêm phiếu xuất, mã kho, ĐVT và số lượng MISA cho từng khóa dòng ERP.",
        "Kiểm tra chứng từ đã ghi xuất trước khi lập mới; không lập thêm phiếu xuất kho rời cho cùng lần giao.",
        "Số lượng ERP là phát sinh của đợt, không phải tổng PO hay số lũy kế. Đợt đã hoàn tác không xuất.",
        "Chưa đối chiếu không có nghĩa chưa ghi sổ MISA. Xác minh pháp nhân, SKU, kho và mốc ngày trước khi kết luận chênh lệch.",
    ):
        guide.append([text])
    dest = BytesIO()
    wb.save(dest)
    return dest.getvalue()


def misa_sku_suggestion(alias_candidates, verified_catalog, customer):
    """An unambiguous alias for this customer or the shared catalog; not a posted voucher."""
    customer = _s(customer).casefold()
    own, shared = set(), set()
    for sku, partner, _kind in alias_candidates:
        sku, partner = _s(sku).upper(), _s(partner).casefold()
        if not sku:
            continue
        if customer and partner == customer:
            own.add(sku)
        elif not partner:
            shared.add(sku)
    candidates = own or shared
    if len(candidates) == 1:
        sku = next(iter(candidates))
        return sku if sku in verified_catalog else ""
    return ""


def render_delivery_handoff(st, pd, batches, today, load_context):
    from datetime import timedelta
    if not st.toggle("Đối chiếu MISA offline", key="misa_delivery_offline_show"):
        return
    st.caption("Chỉ tải bảng bàn giao từ ERP. Không kết nối, ghi sổ hoặc tạo phiếu xuất riêng trong MISA.")
    c1, c2 = st.columns(2)
    start = c1.date_input("Từ ngày giao", value=today-timedelta(days=6), max_value=today,
                          format="DD/MM/YYYY", key="misa_delivery_offline_start")
    end = c2.date_input("Đến ngày giao", value=today, max_value=today,
                        format="DD/MM/YYYY", key="misa_delivery_offline_end")
    try:
        documents, sku_of = load_context()
        rows = delivery_export_rows(batches, documents, start, end, sku_of)
    except ValueError as exc:
        st.warning(str(exc))
        return
    except Exception:
        st.warning("Chưa đọc đủ dữ liệu ERP. Làm mới rồi thử lại.")
        return
    if not rows:
        st.caption("Không có đợt giao còn hiệu lực trong khoảng đã chọn.")
        return
    st.caption(f"{len(rows)} dòng ERP · xem trước tối đa 30 dòng. Đối chiếu với chứng từ bán hàng kiêm phiếu xuất đã ghi kho.")
    st.dataframe(pd.DataFrame(rows[:30]), hide_index=True, width="stretch")
    st.download_button("Tải Excel đối chiếu MISA", data=lambda: build_delivery_handoff(rows),
                       file_name=f"DOI_CHIEU_MISA_GIAO_HANG_{start:%Y%m%d}_{end:%Y%m%d}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       key="misa_delivery_offline_download")
