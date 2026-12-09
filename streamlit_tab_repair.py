from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from crm_action_hub import hub_back, set_view, show_hub
from crm_tab_fragment import crm_tab_fragment, rerun_local
from erp_repair_folders import render_attachment_menu, render_repair_saved_files, remember_repair_saved_files, render_repair_file_links

@crm_tab_fragment
def render(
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
    fetch_all_rows,
    find_tesseract,
    grid_row,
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

    def show_repair_grid(project, original, batch_key, editable):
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
        st.caption(f"Khách hàng: {project['customer']} · Ngày nhận của dòng mới để trống sẽ dùng hôm nay.")
        if editable:
            excel = st.file_uploader("Thêm dòng từ Excel (.xlsx)", type=["xlsx"], key="repair_grid_excel_" + batch_key)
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
            ihint(st, "Thêm dòng trực tiếp hoặc dùng sheet đầu của Excel với tiêu đề ở dòng 1. Đặt cột Serial No ở dạng Text để giữ số 0 đầu.")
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
        config["job_key"] = st.column_config.TextColumn("Phiếu đã lưu")
        # Dropdowns retain historical and Excel values so they can be corrected in place.
        def options(field, defaults):
            return list(dict.fromkeys([*defaults, *draft["base"][field].dropna().tolist()]))
        suppliers = sorted({safe_str(row.get("short_name")) for row in fetch_all_rows("crm_suppliers")} - {""})
        config["supplier"] = st.column_config.SelectboxColumn("Nhà cung cấp sửa", options=options("supplier", ["", *suppliers]))
        config["repair_success"] = st.column_config.SelectboxColumn("Kết quả sửa", options=options("repair_success", ["", *results.values()]))
        config["warranty_required"] = st.column_config.SelectboxColumn("Có bảo hành", options=options("warranty_required", ["", "Có", "Không"]))
        config["delivery_method"] = st.column_config.SelectboxColumn("Phương thức gửi khách", options=options("delivery_method", methods))
        edited = st.data_editor(
            draft["base"], key=f"repair_grid_{batch_key}_{draft['version']}", hide_index=True,
            num_rows="dynamic" if editable else "fixed", width="stretch",
            disabled=["job_key", "customer"] if editable else True, column_config=config,
        )
        draft["edited"] = edited
        if editable:
            photo_label = "Ảnh của phiếu đang mở" if original else "Ảnh của dòng hàng đầu tiên"
            photos = st.file_uploader(photo_label, type=["png", "jpg", "jpeg", "webp"],
                                      accept_multiple_files=True, key="repair_grid_photos_" + batch_key)
            if st.button("💾 Lưu bảng Repair", type="primary", key="repair_grid_save_" + batch_key):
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
        return [r for r in fetch_all_rows("crm_repair_jobs") if not r.get("archived")]

    def create_project():
        import uuid
        with st.form("repair_project_create_form"):
            title=st.text_input("Tên dự án")
            customers=[""]+sorted({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_customers") if safe_str(r.get("short_name"))})
            cust=st.selectbox("Khách hàng",customers)
            submitted=st.form_submit_button("Tạo dự án",type="primary")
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
        _rp_l, _rp_r = page_head("", "Repair/Warranty/Carryout", key="repair_warranty_carryout", both=True, page=True)
        if st.session_state.pop("_repair_new_close", False): st.session_state["repair_new_open"] = False; st.session_state["repair_search"] = ""; st.session_state["repair_create_project"] = False
        editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
        if mode == "create":
            create_project()
            return
        # 22/11 anh Alex: đang mở 1 phiếu thì ẩn hết mục khác (ô tìm, nút dự án, mục dự án). Widget vẫn vẽ để giữ key/state, chỉ ẩn bằng CSS.
        if st.session_state.get("repair_tbl__pick"):
            st.markdown("<style>.st-key-repair_srch,.st-key-repair_projpick,.st-key-repair_projtools{display:none!important}</style>", unsafe_allow_html=True)
        with _rp_l, st.container(key="repair_srch"): search = open_or_new("repair_search", "Tìm dự án / khách hàng / serial / tên hàng")
        rows = repair_rows()
        projects=fetch_all_rows("crm_repair_projects")
        if _RUN_CACHE.get("_err_crm_repair_projects"): return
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
            matches.append({"ID":p["project_key"],"Tên dự án":p["project_name"],"Khách hàng":p["customer"],"Số item":len(items),"Đã trả":sum(bool(r.get("delivered_on")) for r in items),"Hạn gần nhất":min(due).isoformat() if due else ""})
        with st.container(key="repair_projpick"):
            i=_picked(st,pd,pd.DataFrame(matches),"repair_project_tbl",[],"Chọn 1 dự án để mở hồ sơ.",cfg={"ID":None},back="Quay lại danh sách dự án") if matches else None
        if i is None:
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
        _ptools = st.container(key="repair_projtools")
        with _ptools:
            if editable:
                with st.expander("✏️ Đổi tên dự án",expanded=False):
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
            with st.expander("📎 Chứng từ dự án · ảnh/PDF",expanded=False):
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
                if editable:
                    with st.form("repair_project_docs_"+project_key):
                        uploads=st.file_uploader("Tải ảnh hoặc PDF",type=["png","jpg","jpeg","webp","heic","heif","pdf"],accept_multiple_files=True)
                        do_upload=st.form_submit_button("Lưu chứng từ dự án")
                    if do_upload:
                        try:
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
                            remember_repair_saved_files(st, project_key, CURRENT_USER["username"], saved)
                            st.toast("Đã lưu chứng từ."); rerun_local(st)
                        except Exception as e: st.error(str(e))
        if not st.session_state.get("repair_tbl__pick"): st.markdown("**Danh sách item**")   # 22/11: đang mở phiếu -> danh sách ẩn, bỏ luôn tiêu đề
        labels = {"job_key":"Phiếu","item_name":"Name","specs":"Specs","serial_no":"Serial No","qty":"SL","unit":"ĐVT","customer":"Khách hàng","supplier":"NCC",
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
        _i = _picked(st, pd, pd.DataFrame(display), "repair_tbl", ["Giá sửa"], "Tick 1 phiếu để mở / cập nhật (bỏ tick ẩn form).", back="Quay lại danh sách phiếu") if display else None
        selected = display[_i]["Phiếu"] if _i is not None else ""
        _q = ""
        _exact = False
        if not selected:
            if _q and not _exact:
                st.info(f"Chưa có phiếu cho «{_q}» → điền phiếu nhận hàng mới bên dưới (đã điền sẵn Serial).")
            elif not st.toggle("＋ Nhận hàng mới", key="repair_new_open", help="Hoặc gõ serial ở ô tìm: chưa có thì tự mở phiếu mới"):
                if not display: st.caption("Chưa có phiếu phù hợp.")
                return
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
                            "serial_no":st.column_config.TextColumn("Serial No"),"specs":st.column_config.TextColumn("Quy cách / Model"),"unit":st.column_config.TextColumn("ĐVT"),"return_due_on":st.column_config.TextColumn("Hạn trả khách (YYYY-MM-DD)"),"ocr_warning":st.column_config.TextColumn("Cần kiểm tra")})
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
        saved_key = show_repair_grid(project, original, st.session_state["_repair_new_key"], editable)
        if saved_key:
            st.session_state.pop(edit_slot, None)
            st.session_state["repair_tbl__pick"] = saved_key
            st.session_state["repair_tbl__v"] = st.session_state.get("repair_tbl__v", 0) + 1
            st.session_state["_repair_new_close"] = True
            rerun_local(st)

    state = st.session_state
    mode = state.setdefault("repair_view_mode", "hub")
    if state.pop("_repair_list_next", False):
        mode = state.repair_view_mode = "list"
    editable = CURRENT_USER.get("role") in ("Giám đốc", "Sales", "Admin")
    if mode == "hub":
        active = sum(repair_stage(row) != "Đã trả khách" for row in repair_rows())
        cards = [("list", f"Danh sách hồ sơ đang xử lý · `{active} hồ sơ`", False)]
        if editable:
            cards.insert(0, ("create", "＋ Tạo hồ sơ Repair / Warranty / Carryout", True))
        show_hub(st, "repair_view_mode", cards)
        return
    hub_back(st, "repair_back_to_hub", set_view, (st, "repair_view_mode", "hub"))
    if mode != "create" or editable:
        return render_repair_jobs(mode)
