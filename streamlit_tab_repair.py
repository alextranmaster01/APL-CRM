from crm_tab_fragment import crm_tab_fragment, rerun_local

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
    st,
    supabase,
    to_float,
    upload_to_drive_structured,
    vn_now,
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
        dates = {k:parse_date(row.get(k)) for k in ("received_on","sent_on","expected_return_on","returned_on","delivered_on","warranty_claim_on")}
        if not dates["received_on"]: errors.append("Chọn ngày nhận hàng từ khách.")
        if dates["sent_on"] and not safe_str(row.get("supplier")): errors.append("Chọn NCC trước khi ghi ngày gửi sửa.")
        for later,earlier in (("sent_on","received_on"),("expected_return_on","sent_on"),("returned_on","sent_on"),("returned_on","received_on"),("delivered_on","returned_on")):
            if dates[later] and dates[earlier] and dates[later] < dates[earlier]: errors.append(f"Ngày {later} không được trước {earlier}.")
        if dates["delivered_on"] and not dates["returned_on"]: errors.append("Ghi ngày nhận về trước khi trả khách.")
        if dates["delivered_on"] and not safe_str(row.get("delivery_method")): errors.append("Chọn phương thức gửi trả khách.")
        for key in ("received_on","sent_on","returned_on","delivered_on","warranty_claim_on"):
            if dates[key] and dates[key] > today: errors.append("Ngày thực tế không được ở tương lai; dùng ngày dự kiến nhận về để lập kế hoạch.")
        if is_true(row.get("warranty_required")) and int(to_float(row.get("warranty_months"))) <= 0: errors.append("Nhập số tháng bảo hành lớn hơn 0.")
        return list(dict.fromkeys(errors))

    def save_repair_job(payload, original=None):
        errors = validate_repair(payload)
        if errors: raise ValueError(" ".join(errors))
        payload = dict(payload,updated_at=datetime.utcnow().isoformat()+"Z")
        if original:
            query = supabase.table("crm_repair_jobs").update(payload).eq("job_key",payload["job_key"]).eq("updated_at",original["updated_at"])
            result = query.execute()
            if not result.data: raise ValueError("Phiếu đã được người khác sửa. Tải lại phiếu trước khi lưu để không ghi đè.")
        else: db_insert("crm_repair_jobs",[payload])

    @st.cache_data(ttl=300,max_entries=12,show_spinner=False)
    def repair_image_bytes(file_id):
        from PIL import Image
        data = download_from_drive(file_id)
        if data is None: return None
        image = Image.open(data).convert("RGB"); image.thumbnail((1400,1400))
        output=io.BytesIO(); image.save(output,format="JPEG",quality=85)
        return output.getvalue()

    REPAIR_BATCH_COLUMNS = {
        "item_name": ("Tên hàng", "Name", "Item Name", "Sản phẩm"),
        "specs": ("Model", "Specs", "Quy cách"),
        "serial_no": ("Serial No", "Serial", "Serial Number", "S/N"),
        "qty": ("Số lượng", "SL", "Qty", "Quantity"),
        "unit": ("ĐVT", "Đơn vị tính", "Unit"),
        "repair_cost": ("Giá sửa (VND)", "Giá sửa", "Repair Cost"),
        "note": ("Ghi chú", "Note", "Notes"),
    }


    def read_repair_batch_excel(data, columns):
        aliases = {
            norm_key(label): field
            for field, labels in REPAIR_BATCH_COLUMNS.items()
            for label in (field, *labels)
        }
        sheet = pd.read_excel(io.BytesIO(data), header=None, dtype=str, keep_default_na=False)
        if sheet.empty:
            raise ValueError("File Excel trống.")
        mapped = {}
        for index, label in enumerate(sheet.iloc[0]):
            field = aliases.get(norm_key(label))
            if field in mapped:
                raise ValueError(f"File Excel có nhiều cột cho {REPAIR_BATCH_COLUMNS[field][0]}.")
            if field:
                mapped[field] = index
        if "item_name" not in mapped:
            raise ValueError("Dòng đầu tiên của sheet đầu phải có cột Tên hàng hoặc Name.")
        if "repair_cost" not in columns and "repair_cost" in mapped:
            if sheet.iloc[1:, mapped["repair_cost"]].str.strip().ne("").any():
                raise ValueError("Tài khoản này không có quyền nhập giá sửa.")
        return pd.DataFrame({
            field: sheet.iloc[1:, mapped[field]].reset_index(drop=True) if field in mapped else ""
            for field in columns
        }).replace(r"^\s*$", None, regex=True).dropna(how="all").fillna("").reset_index(drop=True)


    def repair_batch_payloads(items, common, batch_key):
        import math

        payloads = []
        errors = []
        for index, row in enumerate(items.to_dict("records"), 1):
            values = {field: str(value).strip() for field, value in row.items() if pd.notna(value)}
            if not any(values.values()):
                continue
            try:
                qty = float((values.get("qty") or "1").replace(",", "."))
                cost = float((values.get("repair_cost") or "0").replace(",", "."))
                if not math.isfinite(qty) or qty <= 0:
                    raise ValueError("Số lượng phải lớn hơn 0.")
                if not math.isfinite(cost) or cost < 0:
                    raise ValueError("Giá sửa phải là số không âm.")
            except ValueError:
                errors.append(f"Dòng {index}: Số lượng phải lớn hơn 0 và giá sửa phải là số không âm. Không dùng dấu phân cách hàng nghìn.")
                continue
            payload = dict(
                common, job_key=f"{batch_key}-{index:03d}",
                item_name=values.get("item_name", ""), specs=values.get("specs", ""),
                serial_no=values.get("serial_no", ""), qty=qty, unit=values.get("unit") or "EA",
                repair_cost=cost, note=values.get("note", ""),
            )
            row_errors = validate_repair(payload)
            if row_errors:
                errors.append(f"Dòng {index}: " + " ".join(row_errors))
            payloads.append(payload)
        if errors:
            raise ValueError("\n".join(errors))
        if not payloads:
            raise ValueError("Nhập ít nhất một dòng hàng.")
        return payloads


    def render_repair_batch(project, key):
        import hashlib

        columns = [field for field in REPAIR_BATCH_COLUMNS if field != "repair_cost" or can("see_cost")]
        st.caption("Mỗi dòng tạo một phiếu trong dự án này. Có thể thêm hoặc sửa dòng trong bảng trước khi lưu.")
        st.caption("Excel: dùng sheet đầu tiên, đặt tiêu đề ở dòng 1 theo tên cột trong bảng. Định dạng cột Serial No là Text để giữ số 0 đầu.")
        upload = st.file_uploader("Tải danh sách Excel", type=["xlsx"], key="repair_batch_upload_" + key)
        editor_version = "manual"
        items = pd.DataFrame([dict.fromkeys(columns, "")])
        if upload:
            data = upload.getvalue()
            try:
                items = read_repair_batch_excel(data, columns)
                if items.empty:
                    raise ValueError("File Excel chưa có dòng hàng.")
            except Exception as exc:
                st.error(f"Không đọc được danh sách Excel: {exc}")
                return False
            editor_version = hashlib.sha256(data).hexdigest()[:16]

        suppliers = [""] + sorted({safe_str(row.get("short_name")) for row in fetch_all_rows("crm_suppliers")} - {""})
        with st.form("repair_batch_form_" + key):
            st.caption("Khách hàng: " + project["customer"])
            left, right = grid_row(1, 1)
            supplier = left.selectbox("Nhà cung cấp sửa (chung)", suppliers)
            received = right.date_input("Ngày nhận từ khách (chung)", value=vn_now().date(), format="DD/MM/YYYY")
            edited = st.data_editor(
                items, key=f"repair_batch_items_{key}_{editor_version}", hide_index=True,
                num_rows="dynamic", use_container_width=True,
                column_config={field: st.column_config.TextColumn(REPAIR_BATCH_COLUMNS[field][0]) for field in columns},
            )
            st.caption("Bỏ trống số lượng để dùng 1, đơn vị để dùng EA. Nhập giá bằng số, ví dụ 1500000.")
            saved = st.form_submit_button("💾 Lưu toàn bộ danh sách", type="primary")
        if not saved:
            return False
        try:
            common = dict(
                project_key=project["project_key"], customer=project["customer"], supplier=supplier,
                received_on=received.isoformat(), warranty_required=False, warranty_months=0,
                created_by=CURRENT_USER["username"], updated_at=datetime.utcnow().isoformat() + "Z",
            )
            payloads = repair_batch_payloads(edited[columns], common, key)
            db_insert("crm_repair_jobs", payloads)
        except Exception as exc:
            for error in str(exc).splitlines():
                st.error(error)
            return False
        st.toast(f"Đã lưu {len(payloads)} phiếu giao nhận.")
        return True


    def render_repair_jobs():
        import uuid
        _rp_l, _rp_r = page_head("", "Repair/Warranty/Carryout", key="repair_warranty_carryout", both=True, page=True)
        if st.session_state.pop("_repair_new_close", False): st.session_state["repair_new_open"] = False; st.session_state["repair_search"] = ""
        editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
        # 22/11 anh Alex: đang mở 1 phiếu thì ẩn hết mục khác (ô tìm, nút dự án, mục dự án). Widget vẫn vẽ để giữ key/state, chỉ ẩn bằng CSS.
        if st.session_state.get("repair_tbl__pick"):
            st.markdown("<style>.st-key-repair_srch,.st-key-repair_projpick,.st-key-repair_projtools{display:none!important}</style>", unsafe_allow_html=True)
        with _rp_l, st.container(key="repair_srch"): search = open_or_new("repair_search", "Tìm dự án / khách hàng / serial / tên hàng")
        rows = [r for r in fetch_all_rows("crm_repair_jobs") if not r.get("archived")]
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
                            st.session_state["_repair_new_close"]=True; st.toast("Đã tạo dự án."); st.rerun()
                        except Exception as e: st.error(f"Chưa tạo được dự án: {e}")
            return
        project_key=matches[i]["ID"]
        project=next(p for p in projects if p["project_key"]==project_key)
        if st.session_state.get("_repair_active_project")!=project_key:
            st.session_state["_repair_active_project"]=project_key
            st.session_state.pop("_repair_edit_base",None)
            st.session_state["repair_tbl__pick"]=None
            st.session_state["repair_new_open"]=False
        show=groups.get(project_key,[])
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
                for fid,d in known.items():
                    st.link_button("📄 "+safe_str(d.get("file_name") or fid),"https://drive.google.com/file/d/"+fid+"/view")
                if editable:
                    with st.form("repair_project_docs_"+project_key):
                        uploads=st.file_uploader("Tải ảnh hoặc PDF",type=["png","jpg","jpeg","webp","pdf"],accept_multiple_files=True)
                        do_upload=st.form_submit_button("Lưu chứng từ dự án")
                    if do_upload:
                        try:
                            if not uploads: raise ValueError("Chọn file.")
                            if len(uploads)>10 or any(f.size>20*1024*1024 for f in uploads): raise ValueError("Tối đa 10 file, mỗi file 20 MB.")
                            new=list(docs); hashes={d.get("sha256") for d in known.values()}
                            for f in uploads:
                                data=f.getvalue(); digest=hashlib.sha256(data).hexdigest()
                                if digest in hashes: continue
                                ext=f.name.rsplit(".",1)[-1].lower()
                                _,fid=upload_to_drive_structured(io.BytesIO(data),["GIAO_NHAN","PROJECTS",project_key],digest[:20]+"."+ext,public=False)
                                if not fid: raise ValueError("File chưa lưu được lên Drive.")
                                new.append(dict(file_id=fid,file_name=f.name,sha256=digest)); hashes.add(digest)
                            result=supabase.table("crm_repair_projects").update(dict(documents=new,updated_at=datetime.utcnow().isoformat()+"Z")).eq("project_key",project_key).eq("updated_at",project["updated_at"]).execute()
                            if not result.data: raise ValueError("Dự án đã được cập nhật từ phiên khác; tải lại.")
                            st.toast("Đã lưu chứng từ."); rerun_local(st)
                        except Exception as e: st.error(str(e))
        if not st.session_state.get("repair_tbl__pick"): st.markdown("**Danh sách item**")   # 22/11: đang mở phiếu -> danh sách ẩn, bỏ luôn tiêu đề
        labels = {"job_key":"Phiếu","item_name":"Name","specs":"Specs","serial_no":"Serial No","qty":"SL","unit":"ĐVT","customer":"Khách hàng","supplier":"NCC",
                  "received_on":"Nhận từ khách","sent_on":"Gửi sửa","expected_return_on":"Hẹn nhận về","returned_on":"Nhận về","return_due_on":"Hạn trả khách","repair_cost":"Giá sửa","delivered_on":"Trả khách","delivery_method":"Cách trả"}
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
        warranty=repair_warranty(original)
        if selected:   # 22/11 khung tiến độ (anh Alex chọn): đọc đúng các ngày đã lưu trên phiếu, cùng mốc với repair_stage
            import erp_ui_kit as UIK
            _rs=[("Nhận hàng từ khách","received_on"),("Gửi NCC sửa","sent_on"),("Nhận hàng sửa về","returned_on"),("Trả khách","delivered_on")]
            _rd=[parse_date(original.get(k)) for _,k in _rs]
            _rn=next((i for i,d in enumerate(_rd) if not d),len(_rs))
            UIK.timeline(st,f"Tiến độ phiếu {selected}",[(n,(f"{d:%d/%m/%Y}" if d else (f"Dự kiến {safe_str(original.get('expected_return_on'))}" if k=="returned_on" and original.get("expected_return_on") else "")),
                                                          "done" if d else "doing" if i==_rn else "todo") for i,((n,k),d) in enumerate(zip(_rs,_rd))],horizontal=True)
        if warranty["end"]:
            (st.success if warranty["days"]>=0 else st.warning)(f"Bảo hành từ {warranty['start']:%d/%m/%Y} đến {warranty['end']:%d/%m/%Y} · " + (f"còn {warranty['days']} ngày" if warranty["days"]>=0 else f"đã hết {-warranty['days']} ngày"))
        elif original.get("warranty_required"): st.caption("Bảo hành bắt đầu từ ngày thực tế nhận hàng sửa về, sau khi xác nhận sửa thành công.")
        if original.get("expected_return_on") and not original.get("returned_on") and days_left(original["expected_return_on"]) < 0:
            st.warning("Phiếu đã quá ngày dự kiến nhận về; cần kiểm tra với NCC.")
        if original.get("return_due_on") and not original.get("delivered_on") and days_left(original["return_due_on"]) <= 0:
            st.warning("Đến / quá hạn cam kết trả hàng cho khách.")
        editable=CURRENT_USER.get("role") in ("Giám đốc","Sales","Admin")
        if not editable: st.caption("Tài khoản này xem thông tin; Sales/Admin/Giám đốc cập nhật phiếu.")
        if selected and editable:
            with st.expander("＋ Thêm nhiều item vào dự án (nhập tay / Excel)", expanded=True):
                st.caption("Lưu danh sách để tạo các phiếu mới. Dùng nút lưu ở form bên dưới để cập nhật phiếu đang mở.")
                if render_repair_batch(project, st.session_state["_repair_new_key"]):
                    st.session_state["_repair_new_key"] = "SC-" + vn_now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()
                    st.session_state["repair_tbl__v"] = st.session_state.get("repair_tbl__v", 0) + 1
                    rerun_local(st)
        if not selected and editable:
            mode = st.radio(
                "Cách nhập hàng", ["Danh sách (nhập tay / Excel)", "Một sản phẩm", "Ảnh Carry Out"],
                horizontal=True, key="repair_input_mode_" + key,
            )
            if mode == "Danh sách (nhập tay / Excel)":
                if render_repair_batch(project, key):
                    st.session_state.pop(edit_slot, None)
                    st.session_state["_repair_new_close"] = True
                    st.session_state["repair_tbl__v"] = st.session_state.get("repair_tbl__v", 0) + 1
                    rerun_local(st)
                return
        if not selected and editable and mode == "Ảnh Carry Out":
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
                    st.caption("Kiểm tra đủ dòng, số lượng và serial theo ảnh gốc; ô chưa đọc được để trống. Mỗi dòng tạo một phiếu riêng.")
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
                            st.session_state.pop(slot,None); st.session_state.pop(edit_slot,None)
                            st.session_state["_repair_new_close"]=True
                            st.session_state["repair_tbl__v"]=st.session_state.get("repair_tbl__v",0)+1
                            st.toast(f"Đã lưu {len(payloads)} phiếu giao nhận.")
                            rerun_local(st)
                        except Exception as e: st.error(f"Chưa xác nhận lưu lô: {e}. Kiểm tra danh sách trước khi thử lại.")
                return
        with st.form("repair_form_"+key):   # 16/11: lưới chuẩn 4 cột đều (grid_row) -> mọi ô thẳng hàng
            customers=[project["customer"]]
            suppliers=[""]+sorted(({safe_str(r.get("short_name")) for r in fetch_all_rows("crm_suppliers")} | {safe_str(original.get("supplier"))}) - {""})
            a,b,c,d=grid_row()
            name=a.text_input("Name",value=safe_str(original.get("item_name")))
            specs=b.text_input("Specs",value=safe_str(original.get("specs")))
            serial=c.text_input("Serial No",value=safe_str(original.get("serial_no")) or ("" if selected or _exact else _q))
            qty=d.number_input("Số lượng",min_value=0.001,value=to_float(original.get("qty")) or 1.0,step=1.0)
            a,b,c,d=grid_row()
            unit=a.text_input("Đơn vị tính",value=safe_str(original.get("unit")) or "EA")
            customer=b.selectbox("Khách hàng",customers,index=0,disabled=True)
            supplier=c.selectbox("Nhà cung cấp sửa",suppliers,index=suppliers.index(safe_str(original.get("supplier"))))
            received=d.date_input("Ngày nhận từ khách",value=parse_date(original.get("received_on")) or vn_now().date(),format="DD/MM/YYYY")
            a,b,c,d=grid_row()
            sent=a.date_input("Ngày gửi đi sửa",value=parse_date(original.get("sent_on")),format="DD/MM/YYYY")
            expected=b.date_input("Ngày dự kiến nhận về",value=parse_date(original.get("expected_return_on")),format="DD/MM/YYYY")
            returned=c.date_input("Ngày thực tế nhận về",value=parse_date(original.get("returned_on")),format="DD/MM/YYYY")
            result_opts=["Chưa có kết quả","Sửa thành công","Không sửa được"]
            result=d.selectbox("Kết quả sửa",result_opts,index=0 if original.get("repair_success") is None else (1 if is_true(original.get("repair_success")) else 2))
            a,b,c,d=grid_row(valign="bottom")
            cost=to_float(original.get("repair_cost"))
            if can("see_cost"): cost=a.number_input("Giá sửa (VND)",min_value=0.0,value=cost,step=1000.0)
            else: a.caption("🔒 Giá sửa chỉ hiển thị cho người có quyền xem chi phí.")
            required=b.checkbox("Có bảo hành",value=is_true(original.get("warranty_required")))
            months=c.number_input("Bảo hành (tháng)",min_value=0,max_value=120,value=int(to_float(original.get("warranty_months"))),step=1)
            claim=d.date_input("Ngày yêu cầu bảo hành",value=parse_date(original.get("warranty_claim_on")),format="DD/MM/YYYY")
            a,b=grid_row(1,1)
            delivered=a.date_input("Ngày gửi trả khách",value=parse_date(original.get("delivered_on")),format="DD/MM/YYYY")
            return_due=st.date_input("Hạn cam kết trả khách",value=parse_date(original.get("return_due_on")),format="DD/MM/YYYY")
            methods=["","Taxi","Xe ghép","CPN","Giao tận nơi","Lái xe công ty","Khác"]
            method=b.selectbox("Phương thức gửi khách",methods,index=methods.index(safe_str(original.get("delivery_method"))) if original.get("delivery_method") in methods else 0)
            repair_note=st.text_area("Ghi chú",value=safe_str(original.get("note")))
            # Mỗi serial là một phiếu riêng, cùng dự án và thông tin giao nhận.
            extra_serials = pd.DataFrame(columns=["Serial No", "Số lượng"])
            if not selected:
                st.caption("Có nhiều serial? Thêm từng dòng Serial No + Số lượng bên dưới. Dòng đầu sử dụng hai ô Serial No / Số lượng phía trên.")
                extra_serials = st.data_editor(extra_serials, num_rows="dynamic", hide_index=True,
                    key="repair_extra_serials_"+key, width="stretch",
                    column_config={"Serial No": st.column_config.TextColumn("Serial No", required=True),
                                   "Số lượng": st.column_config.NumberColumn("Số lượng", min_value=0.001, step=1, required=True)})
            photos=st.file_uploader("Ảnh hàng (tối đa 4 ảnh mỗi lần, 5 MB/ảnh)",type=["png","jpg","jpeg","webp"],accept_multiple_files=True,key="repair_photos_"+key)
            saved=st.form_submit_button("💾 Lưu phiếu giao nhận",disabled=not editable,type="primary")
        images=original.get("images") or []
        if isinstance(images,str):
            try: images=json.loads(images)
            except Exception: images=[]
        if saved:
            payload=dict(project_key=project_key,job_key=key,item_name=name.strip(),specs=specs.strip(),serial_no=serial.strip(),qty=qty,unit=unit.strip(),customer=customer,supplier=supplier,
                         received_on=received,sent_on=sent,expected_return_on=expected,returned_on=returned,repair_success=None if result==result_opts[0] else result==result_opts[1],
                         repair_cost=cost,warranty_required=required,warranty_months=int(months),warranty_claim_on=claim,delivered_on=delivered,delivery_method=method,note=repair_note)
            payload["return_due_on"]=return_due.isoformat() if return_due else None
            errors=validate_repair(payload)
            extra_rows=[]
            if not selected:
                for idx, extra in enumerate(extra_serials.to_dict("records"), start=2):
                    extra_sn=safe_str(extra.get("Serial No")).strip()
                    extra_qty=to_float(extra.get("Số lượng"))
                    if not extra_sn or extra_qty <= 0:
                        errors.append(f"Serial dòng {idx}: cần điền Serial No và số lượng hợp lệ.")
                    else:
                        extra_rows.append((extra_sn, extra_qty))
                serials=[serial.strip(), *(sn for sn, _ in extra_rows)]
                if len([sn.casefold() for sn in serials if sn]) != len(set(sn.casefold() for sn in serials if sn)):
                    errors.append("Không được nhập trùng Serial No trong cùng một lần nhận hàng.")
            if return_due and return_due<received: errors.append("Hạn trả khách không được trước ngày nhận.")
            if len(photos or [])>4 or any(getattr(p,"size",len(p.getvalue()))>5*1024*1024 for p in photos or []): errors.append("Mỗi lần tối đa 4 ảnh, mỗi ảnh không quá 5 MB.")
            if errors: st.error(" ".join(errors))
            else:
                try:
                    import hashlib
                    from PIL import Image
                    images=list(images)
                    for photo in photos or []:
                        data=photo.getvalue(); digest=hashlib.sha256(data).hexdigest()
                        if any(i.get("sha256")==digest for i in images): continue
                        image=Image.open(io.BytesIO(data)).convert("RGB"); image.thumbnail((1600,1600))
                        out=io.BytesIO(); image.save(out,format="JPEG",quality=88); out.seek(0)
                        filename=digest[:12]+".jpg"
                        folder,fid=upload_to_drive_structured(out,["GIAO_NHAN",str(received.year),safe_fname(customer),key],filename,public=False)
                        if not fid: raise ValueError("Ảnh chưa lưu được lên Drive; phiếu chưa được cập nhật.")
                        images.append(dict(file_id=fid,file_name=photo.name,sha256=digest))
                    for c,v in list(payload.items()):
                        if hasattr(v,"isoformat"): payload[c]=v.isoformat()
                    payload["images"]=images
                    if not original: payload["created_by"]=CURRENT_USER["username"]
                    if extra_rows and not original:
                        # Validate toàn bộ trước khi ghi: không tạo phiếu đầu nếu serial khác thiếu dữ liệu.
                        payloads=[payload]
                        for idx, (extra_sn, extra_qty) in enumerate(extra_rows, start=2):
                            child=dict(payload, job_key=f"{key}-{idx:03d}", serial_no=extra_sn, qty=extra_qty)
                            child_errors=validate_repair(child)
                            if child_errors: raise ValueError(f"Serial dòng {idx}: "+" ".join(child_errors))
                            payloads.append(child)
                        db_insert("crm_repair_jobs",payloads)
                    else:
                        save_repair_job(payload,original or None)
                    st.session_state.pop(edit_slot,None); st.session_state["repair_tbl__pick"]=key; st.session_state["repair_tbl__v"]=st.session_state.get("repair_tbl__v",0)+1
                    st.session_state["_repair_new_close"]=True
                    st.toast("Đã lưu phiếu giao nhận."); rerun_local(st)
                except Exception as e: st.error(f"Chưa lưu phiếu: {e}")
        if images and st.toggle(f"Xem ảnh hàng ({len(images)})",key="repair_show_photos_"+key):
            for photo in images:
                try:
                    data=repair_image_bytes(photo["file_id"])
                    if data: st.image(data,caption=photo.get("file_name",""),width=240)
                except Exception: st.caption("Chưa tải được ảnh. Kiểm tra kết nối Google Drive.")

    return render_repair_jobs()
