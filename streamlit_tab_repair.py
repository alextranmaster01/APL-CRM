from contextlib import nullcontext
from html import escape
from pathlib import Path
import os

from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_tab_fragment import crm_tab_fragment, rerun_local
from erp_repair_archive import archive_payload
from erp_repair_folders import project_folder_settings, render_attachment_menu, render_project_folder_menu, repair_qa_drive_preflight, render_repair_saved_files, remember_repair_saved_files, render_repair_file_links

@crm_tab_fragment
def render(
    ROW_PICK,
    sel_row,
    CURRENT_USER,
    _RUN_CACHE,
    _ocr_grid,
    _ocr_langs,
    _ocr_words,
    can,
    datetime,
    days_left,
    db_insert,
    download_from_drive,
    entry_hub,
    fetch_all_rows,
    find_tesseract,
    grid_row,
    hub_go,
    io,
    is_true,
    json,
    norm_key,
    open_or_new,
    page_head,
    parse_date,
    pd,
    safe_fname,
    safe_str,
    save_repair_grid,
    st,
    supabase,
    to_float,
    upload_to_drive_structured,
    vn_now,
    get_drive_service=None,
    repair_drive_target=('', ''),
    bump_table=None,
):
    def repair_warranty(row, today=None):
        import calendar
        today = today or vn_now().date()
        start = parse_date(row.get("returned_on"))
        if not is_true(row.get("warranty_required")) or not is_true(row.get("repair_success")) or not start:
            return {"start":None,"end":None,"days":None}
        months = int(to_float(row.get("warranty_months")))
        if months <= 0: return {"start":None,"end":None,"days":None}
        month_index = start.year*12 + start.month-1 + months
        year, month = divmod(month_index,12); month += 1
        end = start.replace(year=year,month=month,day=min(start.day,calendar.monthrange(year,month)[1]))
        return {"start":start,"end":end,"days":(end-today).days}

    def repair_stage(row):
        if parse_date(row.get("delivered_on")): return "Đã trả khách"
        if parse_date(row.get("returned_on")): return "Đã nhận về"
        if parse_date(row.get("sent_on")): return "Đang sửa tại NCC"
        return "Đã nhận từ khách"

    def validate_repair(row, today=None):
        today = today or vn_now().date(); errors=[]
        if not safe_str(row.get("item_name")) or not safe_str(row.get("customer")): errors.append("Điền tên hàng và khách hàng.")
        if to_float(row.get("qty")) <= 0: errors.append("Số lượng phải lớn hơn 0.")
        if to_float(row.get("repair_cost")) < 0: errors.append("Giá sửa không được âm.")
        dates = {k:parse_date(row.get(k)) for k in ("received_on","planned_sent_on","sent_on","expected_return_on","returned_on","delivered_on","warranty_claim_on")}
        if not dates["received_on"]: errors.append("Chọn ngày nhận hàng từ khách.")
        if dates["planned_sent_on"] and dates["received_on"] and dates["planned_sent_on"] < dates["received_on"]:
            errors.append("Ngày dự kiến gửi sửa không được trước ngày nhận từ khách.")
        if dates["planned_sent_on"] and dates["expected_return_on"] and dates["expected_return_on"] < dates["planned_sent_on"]:
            errors.append("Ngày dự kiến nhận về không được trước ngày dự kiến gửi sửa.")
        if dates["sent_on"] and not safe_str(row.get("supplier")): errors.append("Chọn NCC trước khi ghi ngày gửi sửa.")
        for later,earlier in (("sent_on","received_on"),("returned_on","sent_on"),("returned_on","received_on"),("delivered_on","returned_on")):
            if dates[later] and dates[earlier] and dates[later] < dates[earlier]: errors.append(f"Ngày {later} không được trước {earlier}.")
        if dates["delivered_on"] and not dates["returned_on"]: errors.append("Ghi ngày nhận về trước khi trả khách.")
        if dates["delivered_on"] and not safe_str(row.get("delivery_method")): errors.append("Chọn phương thức gửi trả khách.")
        for key in ("received_on","sent_on","returned_on","delivered_on","warranty_claim_on"):
            if dates[key] and dates[key] > today:
                names = {"received_on": "Ngày nhận từ khách", "sent_on": "Ngày gửi sửa thực tế",
                         "returned_on": "Ngày thực tế nhận về", "delivered_on": "Ngày gửi trả khách",
                         "warranty_claim_on": "Ngày yêu cầu bảo hành"}
                tip = ("Chưa gửi thì để trống; điền lịch vào Ngày dự kiến gửi sửa." if key == "sent_on"
                       else "Chưa nhận về thì để trống; điền lịch vào Ngày dự kiến nhận về." if key == "returned_on"
                       else "Chỉ điền sau khi việc này thực sự diễn ra.")
                errors.append(f"{names[key]} không được ở tương lai. {tip}")
        if is_true(row.get("warranty_required")) and int(to_float(row.get("warranty_months"))) <= 0: errors.append("Nhập số tháng bảo hành lớn hơn 0.")
        return list(dict.fromkeys(errors))

    @st.cache_data(ttl=300,max_entries=12,show_spinner=False)
    def repair_image_bytes(file_id):
        from PIL import Image
        data = download_from_drive(file_id)
        if data is None: return None
        image = Image.open(data).convert("RGB"); image.thumbnail((1400,1400))
        output=io.BytesIO(); image.save(output,format="JPEG",quality=85)
        return output.getvalue()

    repair_columns = {
        "item_name": ("Tên hàng", "Name", "Item Name", "Sản phẩm"),
        "specs": ("Model", "Specs", "Quy cách"),
        "serial_no": ("Serial No", "Serial", "Serial Number", "S/N"),
        "qty": ("Số lượng", "SL", "Qty", "Quantity"),
        "unit": ("ĐVT", "Đơn vị tính", "Unit"),
        "customer": ("Khách hàng", "Customer"),
        "supplier": ("Nhà cung cấp sửa", "NCC", "Supplier"),
        "received_on": ("Ngày nhận từ khách", "Nhận từ khách"),
        "planned_sent_on": ("Ngày dự kiến gửi sửa", "Dự kiến gửi sửa"),
        "sent_on": ("Ngày gửi sửa thực tế", "Ngày gửi đi sửa", "Gửi sửa"),
        "expected_return_on": ("Ngày dự kiến nhận về", "Hẹn nhận về"),
        "returned_on": ("Ngày thực tế nhận về", "Nhận về"),
        "repair_success": ("Kết quả sửa", "Kết quả"),
        "repair_cost": ("Giá sửa (VND)", "Giá sửa", "Repair Cost"),
        "warranty_required": ("Có bảo hành", "Bảo hành"),
        "warranty_months": ("Bảo hành (tháng)", "Số tháng bảo hành"),
        "warranty_claim_on": ("Ngày yêu cầu bảo hành", "Yêu cầu BH"),
        "delivered_on": ("Ngày gửi trả khách", "Trả khách"),
        "delivery_method": ("Phương thức gửi khách", "Cách trả"),
        "return_due_on": ("Hạn cam kết trả khách", "Hạn trả khách"),
        "note": ("Ghi chú", "Note", "Notes"),
    }
    date_fields = ("received_on", "planned_sent_on", "sent_on", "expected_return_on", "returned_on",
                   "warranty_claim_on", "delivered_on", "return_due_on")
    results = {None: "Chưa có kết quả", True: "Sửa thành công", False: "Không sửa được"}
    methods = ["", "Taxi", "Xe ghép", "CPN", "Giao tận nơi", "Lái xe công ty", "Khác"]

    def read_repair_excel(data, columns, customer):
        aliases = {
            norm_key(label): field
            for field, labels in repair_columns.items()
            for label in (field, *labels)
        }
        sheet = pd.read_excel(io.BytesIO(data), header=None, dtype=str, keep_default_na=False)
        if sheet.empty:
            raise ValueError("File Excel trống.")
        mapped = {}
        for index, label in enumerate(sheet.iloc[0]):
            field = aliases.get(norm_key(label))
            if field in mapped:
                raise ValueError(f"Excel có nhiều cột cho {repair_columns[field][0]}.")
            if field:
                mapped[field] = index
        if "item_name" not in mapped:
            raise ValueError("Dòng 1 của sheet đầu cần có cột Tên hàng hoặc Name.")
        if "repair_cost" not in columns and "repair_cost" in mapped:
            if sheet.iloc[1:, mapped["repair_cost"]].str.strip().ne("").any():
                raise ValueError("Tài khoản này không có quyền nhập giá sửa.")
        rows = pd.DataFrame({
            field: sheet.iloc[1:, mapped[field]].reset_index(drop=True) if field in mapped else ""
            for field in columns
        }).replace(r"^\s*$", None, regex=True).dropna(how="all").fillna("").reset_index(drop=True)
        if rows.empty:
            raise ValueError("File Excel chưa có dòng hàng.")
        if any(value.strip() not in ("", customer) for value in rows["customer"]):
            raise ValueError("Khách hàng trong Excel phải khớp với khách hàng của dự án.")
        rows["customer"] = customer
        for field in date_fields:
            rows[field] = rows[field].map(
                lambda value: parsed.strftime("%d/%m/%Y") if (parsed := parse_date(value)) else value
            )
        for field, choices in (
            ("repair_success", {"true": results[True], "false": results[False], **{norm_key(v): v for v in results.values()}}),
            ("warranty_required", {"true": "Có", "1": "Có", "co": "Có", "false": "Không", "0": "Không", "khong": "Không"}),
        ):
            rows[field] = rows[field].map(lambda value: choices.get(norm_key(value), value))
        rows.insert(0, "job_key", "")
        return rows

    def parse_grid_rows(edited, original, project, batch_key, visible_fields):
        import math

        existing = None
        additions = []
        errors = []
        for index, row in enumerate(edited.to_dict("records"), 1):
            values = {field: str(value).strip() for field, value in row.items() if pd.notna(value)}
            job_key = values.get("job_key", "")
            if not job_key and not any(values.get(field) for field in visible_fields if field != "customer"):
                continue
            try:
                qty = float((values.get("qty") or "1").replace(",", "."))
                price = values.get("repair_cost") or "0"
                cost = float(price.replace(",", ".")) if "repair_cost" in visible_fields else (original.get("repair_cost") if job_key else 0)
                months = int(values.get("warranty_months") or "0")
                if not math.isfinite(qty) or qty <= 0 or (cost is not None and (not math.isfinite(float(cost)) or float(cost) < 0)) or not 0 <= months <= 120:
                    raise ValueError
            except ValueError:
                errors.append(f"Dòng {index}: Kiểm tra số lượng, giá sửa và số tháng bảo hành (0–120).")
                continue
            dates = {}
            row_errors = []
            for field in date_fields:
                raw = values.get(field, "")
                parsed = parse_date(raw) if raw else None
                if raw and not parsed:
                    row_errors.append(f"{repair_columns[field][0]} phải là ngày hợp lệ (DD/MM/YYYY).")
                dates[field] = parsed.isoformat() if parsed else None
            if not job_key and not values.get("received_on"):
                dates["received_on"] = vn_now().date().isoformat()
            if dates["return_due_on"] and dates["received_on"] and dates["return_due_on"] < dates["received_on"]:
                row_errors.append("Hạn trả khách không được trước ngày nhận.")
            result = values.get("repair_success", "")
            valid_results = {label: flag for flag, label in results.items()}
            if result and result not in valid_results:
                row_errors.append("Chọn kết quả sửa hợp lệ.")
            warranty = values.get("warranty_required", "")
            if warranty not in ("", "Có", "Không"):
                row_errors.append("Cột Có bảo hành nhận Có hoặc Không.")
            payload = dict(
                dates, job_key=job_key or f"{batch_key}-{index:03d}", project_key=project["project_key"],
                customer=project["customer"], item_name=values.get("item_name", ""), specs=values.get("specs", ""),
                serial_no=values.get("serial_no", ""), qty=qty, unit=values.get("unit") or "EA",
                supplier=values.get("supplier", ""), repair_cost=cost, repair_success=valid_results.get(result),
                warranty_required=warranty == "Có", warranty_months=months,
                delivery_method=values.get("delivery_method", ""), note=values.get("note", ""), images=[],
            )
            if not job_key:
                payload["created_by"] = CURRENT_USER["username"]
            row_errors.extend(validate_repair(payload))
            if row_errors:
                errors.append(f"Dòng {index}: " + " ".join(row_errors))
            if job_key:
                if job_key != original.get("job_key") or existing is not None:
                    errors.append(f"Dòng {index}: Mã phiếu không hợp lệ.")
                existing = payload
            else:
                additions.append(payload)
        if original and existing is None:
            errors.append("Phiếu đang sửa phải có trong bảng. Bấm Tải lại phiếu để khôi phục dòng đã xóa.")
        if not original and not additions and not errors:
            errors.append("Nhập ít nhất một dòng hàng.")
        if errors:
            raise ValueError("\n".join(errors))
        return existing, additions

    def show_repair_grid(project, original, batch_key, editable, actions):
        import hashlib
        from PIL import Image

        fields = [field for field in repair_columns if field != "repair_cost" or can("see_cost")]
        images = original.get("images") or []
        if isinstance(images, str):
            try:
                images = json.loads(images)
            except ValueError:
                images = []
        slot = "_repair_grid_draft"
        draft = st.session_state.get(slot)
        if not draft or draft["key"] != batch_key:
            rows = []
            if original:
                row = {field: str(original[field]) if original.get(field) is not None else "" for field in fields}
                row["job_key"] = original["job_key"]
                row["repair_success"] = results[None if original.get("repair_success") is None else is_true(original["repair_success"])]
                row["warranty_required"] = "Có" if is_true(original.get("warranty_required")) else "Không"
                for field in date_fields:
                    day = parse_date(original.get(field))
                    row[field] = day.strftime("%d/%m/%Y") if day else row[field]
                rows.append(row)
            frame = pd.DataFrame(rows, columns=["job_key", *fields]).astype("string").fillna("")
            draft = {"key": batch_key, "base": frame, "edited": frame, "version": 0, "imports": set()}
            st.session_state[slot] = draft
        sheet = st.container()
        attachments = st.expander("Nhập Excel và đính kèm ảnh", expanded=False) if editable else st.container()
        sheet_panel = sheet.container(key="repair_sheet_title")
        with sheet_panel:
            from html import escape
            customer = escape(str(project["customer"]))
            st.markdown('<div class="repair-sheet-heading">'
                        '<h4 class="repair-section-title">Dòng hàng sửa chữa</h4>'
                        f'<p>Khách hàng: {customer} · Dòng mới mặc định ngày nhận hôm nay.</p></div>',
                        unsafe_allow_html=True)
        files = attachments.container(key="repair_sheet_files")
        if editable and not original:
            excel = files.file_uploader("Nhập dòng từ Excel", type=["xlsx"], key="repair_grid_excel_" + batch_key)
            if excel:
                data = excel.getvalue()
                signature = hashlib.sha256(data).hexdigest()
                if signature not in draft["imports"]:
                    try:
                        imported = read_repair_excel(data, fields, project["customer"])
                        draft["base"] = pd.concat([draft["edited"], imported], ignore_index=True).astype("string").fillna("")
                        draft["version"] += 1
                        draft["imports"].add(signature)
                    except Exception as exc:
                        st.error(f"Không đọc được Excel: {exc}")
            with files:
                ihint(st, "Dùng sheet đầu của Excel với tiêu đề ở dòng 1. Đặt cột Serial No ở dạng Text để giữ số 0 đầu.")
        config = {field: st.column_config.TextColumn(repair_columns[field][0]) for field in fields}
        config["planned_sent_on"] = st.column_config.TextColumn(repair_columns["planned_sent_on"][0],
            help="Lịch gửi dự kiến, có thể nhập trước. Không đổi trạng thái của phiếu.")
        config["sent_on"] = st.column_config.TextColumn(repair_columns["sent_on"][0],
            help="Chỉ điền khi đã gửi hàng cho NCC. Nếu chưa gửi, để trống và dùng cột Ngày dự kiến gửi sửa.")
        config["expected_return_on"] = st.column_config.TextColumn(repair_columns["expected_return_on"][0],
            help="Ngày kế hoạch, có thể ở tương lai và lưu ngay khi ngày thực tế còn trống.")
        config["returned_on"] = st.column_config.TextColumn(repair_columns["returned_on"][0],
            help="Chỉ điền sau khi nhận được hàng sửa về; không lấy ngày dự kiến điền thay.")
        st.caption("Chưa gửi hoặc chưa nhận về: để trống các ngày thực tế. Có thể lưu trước ngày dự kiến gửi sửa và ngày dự kiến nhận về.")
        config["specs"] = st.column_config.TextColumn("Quy cách")
        config["serial_no"] = st.column_config.TextColumn("Số sê-ri")
        config["job_key"] = st.column_config.TextColumn("Phiếu đã lưu")
        # Dropdowns retain historical and Excel values so they can be corrected in place.
        def options(field, defaults):
            return list(dict.fromkeys([*defaults, *draft["base"][field].dropna().tolist()]))
        suppliers = sorted({safe_str(row.get("short_name")) for row in fetch_all_rows("crm_suppliers")} - {""})
        config["supplier"] = st.column_config.SelectboxColumn("Nhà cung cấp sửa", options=options("supplier", ["", *suppliers]))
        config["repair_success"] = st.column_config.SelectboxColumn("Kết quả sửa", options=options("repair_success", ["", *results.values()]))
        config["warranty_required"] = st.column_config.SelectboxColumn("Có bảo hành", options=options("warranty_required", ["", "Có", "Không"]))
        config["delivery_method"] = st.column_config.SelectboxColumn("Phương thức gửi khách", options=options("delivery_method", methods))
        edited = sheet_panel.data_editor(
            draft["base"], key=f"repair_grid_{batch_key}_{draft['version']}", hide_index=True,
            num_rows="dynamic" if editable and not original else "fixed", width="stretch", height="auto",
            disabled=["job_key", "customer"] if editable else True, column_config=config,
        )
        draft["edited"] = edited
        if editable:
            photo_label = "Ảnh của phiếu đang mở" if original else "Ảnh của dòng hàng đầu tiên"
            photos = files.file_uploader(photo_label, type=["png", "jpg", "jpeg", "webp"],
                                      accept_multiple_files=True, key="repair_grid_photos_" + batch_key)
            if actions.button("Lưu phiếu", type="primary", key="repair_grid_save_" + batch_key):
                try:
                    existing, additions = parse_grid_rows(edited, original, project, batch_key, fields)
                    if len(photos) > 4 or any(photo.size > 5 * 1024 * 1024 for photo in photos):
                        raise ValueError("Mỗi lần tối đa 4 ảnh, mỗi ảnh không quá 5 MB.")
                    target = existing if existing is not None else additions[0]
                    saved_images = list(images)
                    selected_hashes = set()
                    for photo in photos:
                        data = photo.getvalue()
                        digest = hashlib.sha256(data).hexdigest()
                        selected_hashes.add(digest)
                        if any(item.get("sha256") == digest for item in saved_images):
                            continue
                        image = Image.open(io.BytesIO(data)).convert("RGB")
                        image.thumbnail((1600, 1600))
                        out = io.BytesIO()
                        image.save(out, format="JPEG", quality=88)
                        out.seek(0)
                        folders = ["GIAO_NHAN", target["received_on"][:4], safe_fname(project["customer"]), target["job_key"]]
                        _, file_id = upload_to_drive_structured(out, folders, digest[:12] + ".jpg", public=False)
                        if not file_id:
                            raise ValueError("Ảnh chưa lưu được lên Drive.")
                        saved_images.append(dict(file_id=file_id, file_name=photo.name, sha256=digest))
                    target["images"] = saved_images
                    save_repair_grid(dict(
                        p_project_key=project["project_key"], p_job_key=original.get("job_key"),
                        p_expected_updated_at=original.get("updated_at"), p_item=existing, p_new_items=additions,
                    ))
                except Exception as exc:
                    for error in str(exc).splitlines():
                        st.error(error)
                else:
                    st.session_state.pop(slot, None)
                    if photos:
                        receipt_images = [ref for ref in saved_images if ref.get("sha256") in selected_hashes]
                        remember_repair_saved_files(st, project["project_key"], CURRENT_USER["username"], receipt_images, [target["job_key"]])
                    st.toast(f"Đã lưu {len(additions) + int(existing is not None)} phiếu.")
                    return target["job_key"]
        if images and st.toggle(f"Xem ảnh hàng ({len(images)})", key="repair_show_photos_" + batch_key):
            for photo in images:
                try:
                    data = repair_image_bytes(photo["file_id"])
                    if data:
                        st.image(data, caption=photo.get("file_name", ""), width=240)
                except Exception:
                    st.caption("Chưa tải được ảnh. Kiểm tra kết nối Google Drive.")
        return None

    def repair_rows():
        projects = fetch_all_rows("crm_repair_projects")
        archived = {p.get("project_key") for p in projects if is_true(p.get("archived"))}
        return [r for r in fetch_all_rows("crm_repair_jobs")
                if not is_true(r.get("archived")) and r.get("project_key") not in archived]

    def repair_archive_controls(records, key_field, prefix, *, project_key="", restore=False, single=False):
        # Callers check archive capability from the database, not copy-mode UI.
        if not can("danger") or not records:
            return
        want_archive = not restore
        kind = "job" if project_key else "project"
        by_id = {r[key_field]: r for r in records}
        def label(key):
            r = by_id[key]
            return f'{safe_str(r.get("project_name") or r.get("item_name"))} · {safe_str(r.get("customer"))} · {key}'
        scope = tuple(by_id)
        import hashlib
        stamp = hashlib.sha256(repr(scope).encode("utf-8")).hexdigest()[:14]
        key = f"{prefix}_{stamp}_{int(restore)}"
        verb = "Khôi phục" if restore else "Xóa khỏi danh sách"
        picked = scope if single else st.multiselect(
            "Chọn các dòng", list(scope), key=key+"_rows", format_func=label,
            help="Chọn một hoặc nhiều dòng, không cần liền nhau.",
        )
        if not picked:
            return
        import json as _json
        sig = hashlib.sha256(_json.dumps(sorted(picked)).encode()).hexdigest()[:14]
        if not restore:
            st.caption("Mục đã chọn chuyển vào Lưu trữ, không xóa phiếu, tệp hay lịch sử.")
        confirmed = st.checkbox(f"Tôi xác nhận {verb.lower()} {len(picked)} mục", key=key+"_ok_"+sig)
        if st.button(f"{verb} · {len(picked)} mục", key=key+"_submit_"+sig, disabled=not confirmed):
            try:
                payload = archive_payload(tuple(by_id.values()), picked, key_field)
                result = supabase.rpc("crm_repair_set_archived", dict(p_kind=kind, p_project=project_key or None,
                                      p_rows=payload, p_archived=want_archive)).execute()
                if result.data != len(payload):
                    raise RuntimeError("Không xác nhận được kết quả. Tải lại danh sách trước khi thử lại.")
            except Exception as e:
                st.error(f"Chưa hoàn tất: {e}")
                return
            for table in ("crm_repair_projects", "crm_repair_jobs"):
                _RUN_CACHE.pop(table, None)
                if bump_table is not None:
                    bump_table(table)
            for widget in ("repair_project_tbl", "repair_tbl"):
                st.session_state[widget+"__pick"] = None
                st.session_state[widget+"__v"] = st.session_state.get(widget+"__v", 0)+1
            st.session_state.pop("_repair_active_project", None)
            st.session_state.pop("_repair_edit_base", None)
            st.session_state["_repair_archive_msg"] = f"Đã {verb.lower()} {len(payload)} mục."
            rerun_local(st)

    def create_project():
        import uuid
        st.markdown("""
        <style>
        .st-key-repair_projpick {
            background:#0a1626;border:1px solid #284466;border-radius:12px;padding:14px;
        }
        .st-key-repair_create_sheet {max-width: 960px; margin-inline: auto;}
        @media (min-width: 900px) {
            @supports (anchor-name: --repair-create) {
                body:has(.st-key-repair_create_submit) .st-key-crm_bar_repair_warranty_carryout {
                    anchor-name: --repair-create; padding-inline-end: 130px;
                }
                .st-key-repair_create_sheet .st-key-repair_create_submit {
                    position: absolute; position-anchor: --repair-create;
                    top: anchor(center); right: anchor(right);
                    transform: translateY(-50%); width: max-content !important; z-index: 2;
                }
            }
        }
        </style>
        """, unsafe_allow_html=True)
        with st.container(key="repair_create_sheet"), st.form("repair_project_create_form"):
            left, right = grid_row(2, 2)
            title=left.text_input("Tên dự án *")
            customers=[""]+sorted({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers") if safe_str(r.get("short_name"))})
            cust=right.selectbox("Khách hàng *",customers)
            submitted=st.form_submit_button("Tạo dự án", key="repair_create_submit", type="primary")
        if submitted:
            if not title.strip() or not cust: st.error("Nhập tên dự án và khách hàng.")
            else:
                try:
                    pid="RP-"+uuid.uuid4().hex
                    db_insert("crm_repair_projects",[dict(project_key=pid,project_name=title.strip(),customer=cust,created_by=CURRENT_USER["username"])])
                    st.session_state["repair_project_tbl__pick"]=pid; st.session_state["repair_project_tbl__v"]=st.session_state.get("repair_project_tbl__v",0)+1
                    st.session_state["_repair_new_close"]=True
                    st.session_state.repair_view_mode = "list"
                    st.toast("Đã tạo dự án."); st.rerun()
                except Exception as e: st.error(f"Chưa tạo được dự án: {e}")

    def render_repair_jobs(mode):
        import uuid
        st.markdown("""
        <style>
        .st-key-repair_overview [data-testid=stMetric],
        .st-key-repair_project_identity,
        .st-key-repair_sheet_title,
        .st-key-repair_sheet_files {
            background:#152740;border:1px solid #2b4562;border-radius:8px;
            padding:12px 15px;color:#dbe8f8;
        }
        .st-key-repair_overview [data-testid=stMetricValue] {font-size:23px;font-weight:650;color:#f0f6ff;}
        .st-key-repair_project_identity {border-inline-start:3px solid #2f9bff;}
        .st-key-repair_project_identity strong {display:block;font-size:20px;color:#f0f6ff;}
        .st-key-repair_project_identity span {display:block;font-size:13px;color:#adc2da;}
        .st-key-repair_sheet_title .repair-sheet-heading {display:grid;gap:4px;min-width:0;padding-block:2px 4px;}
        .st-key-repair_sheet_title .repair-section-title {
            display:block;font-size:15px;font-weight:650;line-height:22px!important;padding:0!important;margin:0!important;
        }
        .st-key-repair_sheet_title .repair-sheet-heading p {
            margin:0!important;padding:0!important;font-size:13px;line-height:18px!important;color:#adc2da;
            white-space:normal;overflow-wrap:anywhere;
        }
        .st-key-repair_sheet_files {background:#122439;}
        .st-key-repair_sheet_files:empty {display:none;}
        .st-key-repair_split_list,.st-key-repair_split_detail {
            background:#152740;border:1px solid #2b4562;border-radius:8px;padding:12px;
        }
        .st-key-repair_split_list {background:#162033;}
        .st-key-repair_split_list [data-testid=stMarkdown] {margin-bottom:8px!important;}
        </style>
        """, unsafe_allow_html=True)
        title = "Tạo hồ sơ" if mode == "create" else "Danh sách hồ sơ"
        _rp_l, _rp_r = page_head("GIAO NHẬN & SỬA CHỮA", title, key="repair_warranty_carryout", both=True, back="repair")
        if st.session_state.pop("_repair_new_close", False): st.session_state["repair_new_open"] = False; st.session_state["repair_search"] = ""; st.session_state["repair_create_project"] = False
        editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
        if mode == "create":
            create_project()
            return
        # 22/11 anh Alex: đang mở 1 phiếu thì ẩn hết mục khác (ô tìm, nút dự án, mục dự án). Widget vẫn vẽ để giữ key/state, chỉ ẩn bằng CSS.
        if st.session_state.get("repair_tbl__pick"):
            st.markdown("<style>.st-key-repair_srch,.st-key-repair_projpick{display:none!important}</style>", unsafe_allow_html=True)
        with _rp_l, st.container(key="repair_srch"): search = open_or_new("repair_search", "Tìm dự án / khách hàng / serial / tên hàng")
        rows = repair_rows()
        all_projects = fetch_all_rows("crm_repair_projects")
        if _RUN_CACHE.get("_err_crm_repair_projects"): return
        archive_ready = any("archived" in p for p in all_projects)
        if state_msg := st.session_state.pop("_repair_archive_msg", ""):
            st.success(state_msg)
        if can("danger"):
            with _rp_r.popover("Lưu trữ", help="Xem và khôi phục dự án đã lưu trữ"):
                if not archive_ready:
                    st.info("Lưu trữ chưa được bật trong cơ sở dữ liệu Offline.")
                else:
                    stored = [p for p in all_projects if is_true(p.get("archived"))]
                    if stored:
                        repair_archive_controls(stored, "project_key", "repair_restore_projects", restore=True)
                    else:
                        st.caption("Chưa có dự án lưu trữ.")
        projects = [p for p in all_projects if not is_true(p.get("archived"))]
        from erp_expenses import _picked
        groups={}
        for r in rows: groups.setdefault(r.get("project_key"),[]).append(r)
        matches=[]
        q=norm_key(search)
        for p in projects:
            items=groups.get(p["project_key"],[])
            text=" ".join(safe_str(p.get(k)) for k in ("project_name","customer","project_key"))
            text+=" "+" ".join(safe_str(r.get(c)) for r in items for c in ("job_key","item_name","specs","serial_no"))
            if q and q not in norm_key(text): continue
            due=[parse_date(r.get("return_due_on")) for r in items if not r.get("delivered_on") and parse_date(r.get("return_due_on"))]
            matches.append({"ID":p["project_key"],"Tên dự án":p["project_name"],"Khách hàng":p["customer"],"Số phiếu":len(items),"Đã trả":sum(bool(r.get("delivered_on")) for r in items),"Hạn gần nhất":min(due).isoformat() if due else ""})
        with st.container(key="repair_projpick"):
            if not st.session_state.get("repair_project_tbl__pick"):
                with st.container(key="repair_overview"):
                    projects_metric, active_metric, returned_metric = st.columns(3)
                    projects_metric.metric("Dự án trong danh sách", len(matches))
                    returned = sum(row["Đã trả"] for row in matches)
                    active_metric.metric("Phiếu đang xử lý", sum(row["Số phiếu"] for row in matches) - returned)
                    returned_metric.metric("Phiếu đã trả", returned)
            i=_picked(st,pd,pd.DataFrame(matches),"repair_project_tbl",[],"Chọn 1 dự án để mở hồ sơ.",cfg={"ID":None},back="Quay lại danh sách dự án") if matches else None
        if i is None:
            if matches and can("danger"):
                with _rp_r.popover("Chọn nhiều hồ sơ"):
                    if not archive_ready:
                        st.info("Cần bật cập nhật Lưu trữ trong cơ sở dữ liệu Offline; chưa thay đổi dữ liệu.")
                    else:
                        visible_ids = {m["ID"] for m in matches}
                        repair_archive_controls([p for p in projects if p["project_key"] in visible_ids],
                                                "project_key", "repair_archive_projects")
            if editable and st.toggle("＋ Tạo dự án mới",key="repair_create_project"):
                st.session_state.repair_view_mode = "create"
                st.rerun()
            return
        project_key=matches[i]["ID"]
        project=next(p for p in projects if p["project_key"]==project_key)
        if st.session_state.get("_repair_active_project")!=project_key:
            st.session_state["_repair_active_project"]=project_key
            st.session_state.pop("_repair_edit_base",None)
            st.session_state["repair_tbl__pick"]=None
            st.session_state["repair_new_open"]=False
        show=groups.get(project_key,[])
        render_repair_saved_files(st, get_drive_service, project, show, CURRENT_USER["username"], st.session_state.get("repair_tbl__pick"))
        _active=[r for r in show if not r.get("delivered_on")]
        _due=[parse_date(r.get("return_due_on")) for r in _active if parse_date(r.get("return_due_on"))]
        _sub=f"{safe_str(project.get('customer'))} · {len(show)} phiếu" + (f" · hạn {min(_due).strftime('%d/%m')}" if _due else "")
        if not st.session_state.get("repair_tbl__pick"):
            project_tools = _rp_r.container(key="repair_projtools", width="content")
            with project_tools.container(horizontal=True, width="content", gap="small"):
                if editable and not st.session_state.get("repair_new_open") and _rp_r.button("＋ Nhận hàng", key="repair_bar_new", type="primary"):
                    st.session_state["repair_new_open"]=True; rerun_local(st)
                if editable:
                    with st.popover("✏️ Sửa tên"):
                        with st.form("repair_project_rename_"+project_key):
                            title=st.text_input("Tên dự án",value=project["project_name"])
                            renamed=st.form_submit_button("Lưu tên")
                        if renamed:
                            if not title.strip(): st.error("Tên dự án không được trống.")
                            else:
                                try:
                                    res=supabase.table("crm_repair_projects").update(dict(project_name=title.strip(),updated_at=datetime.utcnow().isoformat()+"Z")).eq("project_key",project_key).eq("updated_at",project["updated_at"]).execute()
                                    if not res.data: raise ValueError("Dự án đã được cập nhật từ phiên khác; tải lại.")
                                    st.toast("Đã đổi tên."); rerun_local(st)
                                except Exception as e: st.error(str(e))
                with st.popover("📎 Chứng từ"):
                    import hashlib
                    docs=project.get("documents") or []
                    if not isinstance(docs,list): docs=[]
                    known={d.get("file_id"):d for d in docs if d.get("file_id")}
                    for item in show:
                        old=item.get("images") or []
                        if isinstance(old,str):
                            try: old=json.loads(old)
                            except Exception: old=[]
                        for d in old:
                            if d.get("file_id"): known.setdefault(d["file_id"],d)
                    render_repair_file_links(st, list(known.values()))
                    qa_status = repair_qa_drive_preflight(project_key, *repair_drive_target)
                    if qa_status == "ok":
                        st.caption("QA: đã xác nhận đích Drive TEST và DB Staging.")
                    elif qa_status:
                        st.warning("QA: chưa xác nhận đích Drive TEST và DB Staging. Không lưu tệp.")
                    if editable:
                        with st.form("repair_project_docs_"+project_key):
                            uploads = st.file_uploader(
                                "Tải chứng từ (PDF, Excel, Word hoặc ảnh)",
                                type=["pdf", "xlsx", "xls", "docx", "doc", "png", "jpg", "jpeg", "webp", "heic", "heif"],
                                accept_multiple_files=True,
                            )
                            do_upload=st.form_submit_button("Lưu chứng từ dự án", disabled=qa_status == "blocked")
                        if do_upload:
                            try:
                                if qa_status == "blocked": raise ValueError("Đích QA không hợp lệ.")
                                if not uploads: raise ValueError("Chọn file.")
                                if len(uploads)>10 or any(f.size>20*1024*1024 for f in uploads): raise ValueError("Tối đa 10 file, mỗi file 20 MB.")
                                new=list(docs); saved=[]; by_hash={d.get("sha256"): d for d in known.values()}
                                for f in uploads:
                                    data=f.getvalue(); digest=hashlib.sha256(data).hexdigest()
                                    if digest in by_hash:
                                        saved.append(by_hash[digest]); continue
                                    ext=f.name.rsplit(".",1)[-1].lower()
                                    _,fid=upload_to_drive_structured(io.BytesIO(data),["GIAO_NHAN","PROJECTS",project_key],digest[:20]+"."+ext,public=False)
                                    if not fid: raise ValueError("File chưa lưu được lên Drive.")
                                    attachment = dict(file_id=fid, file_name=f.name, sha256=digest)
                                    new.append(attachment); saved.append(attachment); by_hash[digest] = attachment
                                result=supabase.table("crm_repair_projects").update(dict(documents=new,updated_at=datetime.utcnow().isoformat()+"Z")).eq("project_key",project_key).eq("updated_at",project["updated_at"]).execute()
                                if not result.data: raise ValueError("Dự án đã được cập nhật từ phiên khác; tải lại.")
                                _RUN_CACHE.pop("crm_repair_projects", None)
                                # Direct PostgREST writes do not bump the shared table cache.
                                if bump_table is not None:
                                    bump_table("crm_repair_projects")
                                remember_repair_saved_files(st, project_key, CURRENT_USER["username"], saved)
                                st.toast("Đã lưu chứng từ."); rerun_local(st)
                            except Exception as e: st.error(str(e))
                if os.environ.get("APL_COPY_MODE") == "1":
                    project_dir = Path(__file__).resolve().parent.parent
                    render_project_folder_menu(
                        st, st, get_drive_service, project, show, project_dir,
                        project_folder_settings(project_dir, project_key),
                    )
                if st.button("↻ Tải lại", key="repair_bar_reload", help="Làm mới đúng hồ sơ này"):
                    for _t in ("crm_repair_projects","crm_repair_jobs"): _RUN_CACHE.pop(_t, None)
                    rerun_local(st)
                if can("danger"):
                    with st.popover("Xóa hồ sơ", help="Chuyển vào Lưu trữ, có thể khôi phục"):
                        if not archive_ready:
                            st.info("Môi trường này chưa bật lưu trữ hồ sơ.")
                        elif _active:
                            st.caption(f"Còn {len(_active)} phiếu chưa trả khách. Chưa thể lưu trữ dự án.")
                        else:
                            repair_archive_controls([project], "project_key", "repair_archive_project", single=True)
        with st.container(key="repair_project_identity"):
            st.markdown(
                f'<strong>{escape(safe_str(project.get("project_name")))}</strong><span>{escape(_sub)}</span>',
                unsafe_allow_html=True,
            )
        labels = {"job_key":"Phiếu","item_name":"Tên hàng","specs":"Quy cách","serial_no":"Số sê-ri","qty":"Số lượng","unit":"ĐVT","customer":"Khách hàng","supplier":"NCC",
                  "received_on":"Nhận từ khách","planned_sent_on":"Dự kiến gửi sửa","sent_on":"Gửi sửa","expected_return_on":"Hẹn nhận về","returned_on":"Nhận về","return_due_on":"Hạn trả khách","repair_cost":"Giá sửa","delivered_on":"Trả khách","delivery_method":"Cách trả"}
        display=[]
        for r in show:
            record={label:r.get(c) for c,label in labels.items() if c != "repair_cost" or can("see_cost")}
            warranty=repair_warranty(r)
            due=parse_date(r.get("return_due_on"))
            if due and not r.get("delivered_on"):
                left=(due-vn_now().date()).days
                record["Hạn trả còn"] = f"Quá {abs(left)} ngày" if left<0 else ("Hôm nay" if left==0 else f"{left} ngày")
            record.update({"Trạng thái":repair_stage(r),"Kết quả":"Chưa có" if r.get("repair_success") is None else ("Thành công" if is_true(r.get("repair_success")) else "Không sửa được"),
                           "BH đến":warranty["end"].isoformat() if warranty["end"] else "", "BH còn ngày":warranty["days"],"Yêu cầu BH":r.get("warranty_claim_on")})
            display.append(record)
        lookup={r["job_key"]:r for r in show}
        # 15/11 (anh Alex): 1 ô gõ – có thì tick phiếu để mở, chưa có thì tạo phiếu mới ngay (điền sẵn serial vừa gõ); chưa tick thì không mở form.
        from erp_expenses import _picked
        detail = st
        list_panel = st
        if st.session_state.get("repair_tbl__pick"):
            left_column, right_column = st.columns([3, 2], gap="small")
            list_panel = left_column.container(key="repair_split_list")
            detail = right_column.container(key="repair_split_detail")
        elif st.session_state.get("repair_new_open"):
            st.markdown("<style>.st-key-repair_items_list{display:none!important}</style>", unsafe_allow_html=True)
        with list_panel.container(key="repair_items_list"):
            _i = _picked(st, pd, pd.DataFrame(display), "repair_tbl", ["Giá sửa"], "Chọn một phiếu để cập nhật.", back="Quay lại danh sách phiếu") if display else None
            if _i is not None:
                st.markdown("**Phiếu đang chọn**")
                st.container(key="repair_selected_record").dataframe(
                    pd.DataFrame([display[_i]])[["Phiếu", "Tên hàng", "Số lượng", "Trạng thái"]],
                    hide_index=True, width="stretch", height="auto",
                )
        selected = display[_i]["Phiếu"] if _i is not None else ""
        if archive_ready and can("danger"):
            if selected:
                with _rp_r.popover("Xóa phiếu"):
                    repair_archive_controls([lookup[selected]], "job_key", "repair_archive_job",
                                            project_key=project_key, single=True)
            elif not st.session_state.get("repair_new_open"):
                if show:
                    with _rp_r.popover("Chọn nhiều phiếu"):
                        repair_archive_controls(show, "job_key", "repair_archive_jobs", project_key=project_key)
                with _rp_r.popover("Phiếu đã lưu trữ"):
                    stored_jobs = [r for r in fetch_all_rows("crm_repair_jobs")
                                   if r.get("project_key") == project_key and is_true(r.get("archived"))]
                    if stored_jobs:
                        repair_archive_controls(stored_jobs, "job_key", "repair_restore_jobs",
                                                project_key=project_key, restore=True)
                    else:
                        st.caption("Chưa có phiếu lưu trữ.")
        _q = ""
        _exact = False
        if not selected:
            if _q and not _exact:
                st.info(f"Chưa có phiếu cho «{_q}» → điền phiếu nhận hàng mới bên dưới (đã điền sẵn Serial).")
            elif not detail.toggle("＋ Nhận hàng mới", key="repair_new_open", help="Hoặc gõ serial ở ô tìm: chưa có thì tự mở phiếu mới"):
                if not display: st.caption("Chưa có phiếu phù hợp.")
                return
        with (detail if detail is not st else nullcontext()):
            edit_slot="_repair_edit_base"
            if st.session_state.get("_repair_edit_selected") != selected or edit_slot not in st.session_state:
                st.session_state[edit_slot]=dict(lookup.get(selected,{})); st.session_state["_repair_edit_selected"]=selected
                st.session_state["_repair_new_key"]="SC-"+vn_now().strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:6].upper()
            original=st.session_state[edit_slot]; key=selected or st.session_state["_repair_new_key"]
            if selected and st.button("↻ Tải lại phiếu",key="repair_reload"):
                st.session_state.pop(edit_slot,None); rerun_local(st)
            if selected:
                render_attachment_menu(st, st, get_drive_service or (lambda: None), lookup[selected], project.get("documents"))
            warranty=repair_warranty(original)
            if selected:   # 22/11 khung tiến độ (anh Alex chọn): đọc đúng các ngày đã lưu trên phiếu, cùng mốc với repair_stage
                import erp_ui_kit as UIK
                _rs=[("Nhận hàng từ khách","received_on"),("Gửi NCC sửa","sent_on"),("Nhận hàng sửa về","returned_on"),("Trả khách","delivered_on")]
                _rd=[parse_date(original.get(k)) for _,k in _rs]
                _plan = {"sent_on": parse_date(original.get("planned_sent_on")), "returned_on": parse_date(original.get("expected_return_on"))}
                _rn=next((i for i,d in enumerate(_rd) if not d),len(_rs))
                UIK.timeline(st,f"Tiến độ phiếu {selected}",[(n,(f"{d:%d/%m/%Y}" if d else (f"Dự kiến {_plan[k]:%d/%m/%Y}" if _plan.get(k) else "")),
                                                              "done" if d else "doing" if i==_rn else "todo") for i,((n,k),d) in enumerate(zip(_rs,_rd))],horizontal=True)
            if warranty["end"]:
                (st.success if warranty["days"]>=0 else st.warning)(f"Bảo hành từ {warranty['start']:%d/%m/%Y} đến {warranty['end']:%d/%m/%Y} · " + (f"còn {warranty['days']} ngày" if warranty["days"]>=0 else f"đã hết {-warranty['days']} ngày"))
            elif original.get("warranty_required"): ihint(st, "Bảo hành bắt đầu từ ngày thực tế nhận hàng sửa về, sau khi xác nhận sửa thành công.")
            if original.get("expected_return_on") and not original.get("returned_on") and days_left(original["expected_return_on"]) < 0:
                st.warning("Phiếu đã quá ngày dự kiến nhận về; cần kiểm tra với NCC.")
            if original.get("return_due_on") and not original.get("delivered_on") and days_left(original["return_due_on"]) <= 0:
                st.warning("Đến / quá hạn cam kết trả hàng cho khách.")
            editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
            if not editable: ihint(st, "Tài khoản này xem thông tin; Sales/Admin/Giám đốc cập nhật phiếu.")
            ocr_mode = False
            if not selected and editable:
                ocr_mode = st.radio(
                    "Nguồn nhập", ["Bảng Repair", "Ảnh Carry Out"], horizontal=True, key="repair_input_mode_" + key,
                ) == "Ảnh Carry Out"
            if ocr_mode:
                with st.expander("📷 Nhập hàng loạt từ ảnh Carry Out", expanded=True):
                    from carryout_ocr import parse_grid, valid_quantity, sparse_table, extract_deadline
                    import hashlib
                    from PIL import Image
                    pics=st.file_uploader("Ảnh chứng từ (tối đa 4 ảnh, 5 MB/ảnh)",type=["png","jpg","jpeg","webp"],accept_multiple_files=True,key="repair_ocr_files_"+key)
                    sig=tuple(hashlib.sha256(p.getvalue()).hexdigest() for p in (pics or []))
                    slot="_repair_ocr_"+key
                    draft=st.session_state.get(slot)
                    if draft and draft["sig"] != sig:
                        st.session_state.pop(slot,None); draft=None
                    if st.button("🔎 Đọc ảnh",key="repair_ocr_read_"+key,disabled=not pics):
                        try:
                            if len(pics)>4 or any(p.size>5*1024*1024 for p in pics): raise ValueError("Tối đa 4 ảnh, 5 MB/ảnh.")
                            import pytesseract
                            cmd=find_tesseract()
                            if not cmd: raise ValueError("Chưa cài Tesseract.")
                            pytesseract.pytesseract.tesseract_cmd=cmd
                            langs=_ocr_langs()
                            if not {"vie","eng","chi_sim"}.issubset(langs): raise ValueError("Thiếu gói OCR Việt/Anh/Trung.")
                            out=[]
                            with st.spinner("Đang đọc chứng từ..."):
                                for i,p in enumerate(pics):
                                    img=Image.open(io.BytesIO(p.getvalue())).convert("RGB")
                                    img.thumbnail((3000,3000))
                                    found=sparse_table(img,"vie+eng+chi_sim")
                                    if not found:
                                        words,hl,vl,H,W=_ocr_words(img,"vie+eng+chi_sim")
                                        found=parse_grid(_ocr_grid(words,hl,vl,H,W))
                                        due=extract_deadline(pytesseract.image_to_string(img,lang="vie+eng+chi_sim",config="--psm 11").splitlines())
                                        for row in found: row["return_due_on"]=due.isoformat() if due else ""
                                    if not found: raise ValueError(f"Ảnh {p.name}: chưa nhận ra bảng có tên, SL và serial/quy cách. Chụp rõ tiêu đề và thử lại.")
                                    for row in found:
                                        row["Ảnh nguồn"]=i+1; row.setdefault("ocr_warning",""); row.setdefault("unit","")
                                        out.append(row)
                            draft={"sig":sig,"rows":out,"version":uuid.uuid4().hex,"uploaded":{}}
                            st.session_state[slot]=draft
                        except Exception as e:
                            st.session_state.pop(slot,None); draft=None; st.error(str(e))
                    if draft:
                        ihint(st, "Kiểm tra đủ dòng, số lượng và serial theo ảnh gốc; ô chưa đọc được để trống. Mỗi dòng tạo một phiếu riêng.")
                        with st.form("repair_ocr_confirm_"+draft["version"]):
                            edited=st.data_editor(pd.DataFrame(draft["rows"]).astype({"qty":"float64"}),hide_index=True,use_container_width=True,num_rows="fixed",disabled=["Ảnh nguồn","ocr_warning"],column_config={
                                "item_name":st.column_config.TextColumn("Tên hàng"),"qty":st.column_config.NumberColumn("Số lượng",min_value=0.001),
                                "serial_no":st.column_config.TextColumn("Số sê-ri"),"specs":st.column_config.TextColumn("Quy cách"),"unit":st.column_config.TextColumn("ĐVT"),"return_due_on":st.column_config.TextColumn("Hạn trả khách (YYYY-MM-DD)"),"ocr_warning":st.column_config.TextColumn("Cần kiểm tra")})
                            options=[""]+sorted({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers") if safe_str(r.get("short_name"))})
                            cust=project["customer"]; st.caption("Khách hàng: "+cust)
                            day=st.date_input("Ngày nhận hàng",value=vn_now().date(),format="DD/MM/YYYY")
                            confirmed=st.checkbox("Đã đối chiếu từng dòng với chứng từ gốc")
                            batch_save=st.form_submit_button("💾 Lưu toàn bộ phiếu",type="primary")
                        if batch_save:
                            try:
                                if not confirmed: raise ValueError("Cần xác nhận đã đối chiếu ảnh gốc.")
                                payloads=[]
                                for i,row in enumerate(edited.to_dict("records")):
                                    name=safe_str(row.get("item_name")).strip()
                                    serial=safe_str(row.get("serial_no")).strip()
                                    specs=safe_str(row.get("specs")).strip()
                                    q=row.get("qty")
                                    if not name or not (serial or specs) or not valid_quantity(q): raise ValueError(f"Dòng {i+1}: thiếu tên, số lượng hợp lệ hoặc serial/quy cách.")
                                    due_text=safe_str(row.get("return_due_on")).strip(); due=parse_date(due_text)
                                    if due_text and (not due or due<day): raise ValueError(f"Dòng {i+1}: hạn trả không hợp lệ hoặc trước ngày nhận.")
                                    payload=dict(project_key=project_key,job_key=key+"-"+str(i+1).zfill(3),item_name=name,serial_no=serial,specs=specs,qty=float(q),unit=safe_str(row.get("unit")) or "EA",customer=cust,supplier="",received_on=day.isoformat(),return_due_on=due.isoformat() if due else None,repair_cost=0,warranty_required=False,warranty_months=0,created_by=CURRENT_USER["username"],updated_at=datetime.utcnow().isoformat()+"Z")
                                    errors=validate_repair(payload)
                                    if errors: raise ValueError(f"Dòng {i+1}: "+" ".join(errors))
                                    payloads.append((payload,int(row["Ảnh nguồn"])-1))
                                if not payloads: raise ValueError("Không có dòng hàng.")
                                # Upload photo once per source document, reuse immutable reference for its rows.
                                for i in sorted({i for _,i in payloads}):
                                    p=pics[i]
                                    cache_key=(cust,day.year,i)
                                    if cache_key not in draft["uploaded"]:
                                        image=Image.open(io.BytesIO(p.getvalue())).convert("RGB")
                                        image.thumbnail((1600,1600))
                                        buf=io.BytesIO(); image.save(buf,format="JPEG",quality=88); buf.seek(0)
                                        _,fid=upload_to_drive_structured(buf,["GIAO_NHAN",str(day.year),safe_fname(cust),key],sig[i][:12]+".jpg",public=False)
                                        if not fid: raise ValueError("Ảnh chưa lưu được lên Drive; chưa ghi phiếu.")
                                        draft["uploaded"][cache_key]=dict(file_id=fid,file_name=p.name,sha256=sig[i])
                                for payload,i in payloads: payload["images"]=[draft["uploaded"][(cust,day.year,i)]]
                                db_insert("crm_repair_jobs",[p for p,_ in payloads])
                                remember_repair_saved_files(st, project_key, CURRENT_USER["username"],
                                    [a for payload, _ in payloads for a in payload["images"]], [payload["job_key"] for payload, _ in payloads])
                                st.session_state.pop(slot,None); st.session_state.pop(edit_slot,None)
                                st.session_state["_repair_new_close"]=True
                                st.session_state["repair_tbl__v"]=st.session_state.get("repair_tbl__v",0)+1
                                st.toast(f"Đã lưu {len(payloads)} phiếu giao nhận.")
                                rerun_local(st)
                            except Exception as e: st.error(f"Chưa xác nhận lưu lô: {e}. Kiểm tra danh sách trước khi thử lại.")
                    return
            saved_key = show_repair_grid(project, original, st.session_state["_repair_new_key"], editable, _rp_r)
            if saved_key:
                st.session_state.pop(edit_slot, None)
                st.session_state["repair_tbl__pick"] = saved_key
                st.session_state["repair_tbl__v"] = st.session_state.get("repair_tbl__v", 0) + 1
                st.session_state["_repair_new_close"] = True
                rerun_local(st)

    from erp_web_grid_embed import render as render_web_grid   # LOCAL SERVER: Web Grid (FastAPI :8000); "Bản cũ" = tab Streamlit gốc
    if render_web_grid(st, 'repair', 'repair'):
        return
    state = st.session_state
    previous = state.setdefault("repair_view_mode", "hub")
    if state.pop("_repair_list_next", False):
        previous = "list"
    editable = CURRENT_USER.get("role") in ("Giám đốc", "Sales", "Admin")
    if previous != state.get("_repair_view_seen", "hub"):
        hub_go("repair", previous if previous == "list" or (previous == "create" and editable) else None)

    active, recent = None, []
    if state.get("hub_repair") in (None, "recent"):
        jobs = repair_rows()
        completed = [(parse_date(job.get("delivered_on")), job) for job in jobs]
        active = sum(day is None for day, _ in completed)
        recent = sorted(
            ((day, job) for day, job in completed if day and job.get("job_key")),
            key=lambda item: (item[0], safe_str(item[1].get("job_key"))),
            reverse=True,
        )[:5]
    mode = entry_hub(
        "repair", "REPAIR / WARRANTY / CARRYOUT", "Hồ sơ sửa chữa và bảo hành",
        new=dict(id="create", label="Tạo hồ sơ") if editable else None,
        tiles=[
            dict(id="list", icon="🧰", label="Danh sách hồ sơ đang xử lý", hint="Tiếp nhận, sửa chữa và trả khách", count=active),
            dict(id="recent", icon="🕒", label="Gần đây", hint="Phiếu vừa trả khách", count=len(recent)),
        ],
    )
    state.repair_view_mode = state["_repair_view_seen"] = mode or "hub"
    if mode == "recent":
        controls, _ = page_head("GIAO NHẬN & SỬA CHỮA", "Gần đây", back="repair", both=True)
        if not recent:
            st.caption("Chưa có phiếu đã trả khách.")
            return
        selected = next((item for item in recent if item[1]["job_key"] == state.get("_repair_recent_pick")), None)
        table = st
        if selected:
            table, detail = st.columns([3, 2], gap="small")
            day, job = selected
            with detail.container(border=True):
                st.markdown("**Chi tiết phiếu đã trả khách**")
                st.text(job["job_key"])
                st.caption(f"Khách hàng · {safe_str(job.get('customer')) or '—'}")
                st.caption(f"Tên hàng · {safe_str(job.get('item_name')) or '—'}")
                st.caption(f"Số sê-ri · {safe_str(job.get('serial_no')) or '—'}")
                st.caption(f"Ngày trả khách · {day:%d/%m/%Y}")

            def clear_recent():
                state.pop("_repair_recent_pick", None)
                state["_repair_recent_version"] = state.get("_repair_recent_version", 0) + 1

            controls.button("← Danh sách gần đây", on_click=clear_recent)
        rows = [
            {"Số phiếu": job["job_key"], "Tên hàng": job.get("item_name"),
             "Khách hàng": job.get("customer"), "Ngày trả khách": day.strftime("%d/%m/%Y")}
            for day, job in ([selected] if selected else recent)
        ]
        with table.container(key="repair_recent_table"):
            if selected:
                st.dataframe(pd.DataFrame(rows), hide_index=True, height=110)
            else:
                grid_key = f"repair_recent_grid_{state.get('_repair_recent_version', 0)}"

                def select_recent():
                    index = sel_row(state.get(grid_key))
                    if index is not None and 0 <= index < len(recent):
                        state["_repair_recent_pick"] = recent[index][1]["job_key"]

                st.dataframe(pd.DataFrame(rows), hide_index=True, key=grid_key,
                             selection_mode=ROW_PICK, on_select=select_recent)
        return
    if mode is not None:
        return render_repair_jobs(mode)
