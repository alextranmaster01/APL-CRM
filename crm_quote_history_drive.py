"""Read-only lookup of saved quote exports; no Streamlit or database dependency."""


def find_history_files(customer, number, *, get_service, root_folder_id, escape_query, sanitize_name, export_stem, expected_day=None):
    """Return customer folders, exact revision exports, error text and exact folder ID."""
    import re
    srv = get_service()
    if not srv:
        return None, [], "Chưa kết nối Google Drive.", None
    def list_all(query, fields):
        result, token = [], None
        while True:
            args = {"q": query, "fields": f"nextPageToken,files({fields})", "pageSize": 100}
            if token:
                args["pageToken"] = token
            page = srv.files().list(**args).execute()
            result.extend(page.get("files", []))
            token = page.get("nextPageToken")
            if not token:
                return result
    def child(parent, name):
        return list_all(f"'{escape_query(parent)}' in parents and name='{escape_query(name)}' "
                        "and mimeType='application/vnd.google-apps.folder' and trashed=false", "id")
    try:
        roots = child(root_folder_id, "QUOTATION_HISTORY")
        customers = {x["id"] for root in roots for x in child(root["id"], customer)}
        prefix = f"QUOTE_{sanitize_name(number)}_{sanitize_name(customer)}"
        pattern = re.compile(re.escape(prefix) + r"(?:_[0-9]+)?[.](xlsx|pdf)$", re.IGNORECASE)
        current_pattern = re.compile(re.escape(export_stem(customer, number)) + r"[.](xlsx|pdf)$", re.IGNORECASE)
        related = re.compile(r"(?:QUOTE|HIST|CONFIG)_" + re.escape(f"{sanitize_name(number)}_{sanitize_name(customer)}") + r"(?:_[0-9]+)?[.][^.]+$", re.IGNORECASE)
        exact_folders = set()
        matched = []
        def folders(parent):
            return list_all(f"'{escape_query(parent)}' in parents and "
                            "mimeType='application/vnd.google-apps.folder' and trashed=false", "id,name")
        if expected_day is not None:
            from crm_quote_business_date import quote_history_path
            _, _, year_name, month_name, _ = quote_history_path(customer, sanitize_name(number), expected_day)
        for customer_id in customers:
            years = folders(customer_id) if expected_day is None else child(customer_id, year_name)
            for year in years:
                months = folders(year["id"]) if expected_day is None else child(year["id"], month_name)
                for month in months:
                    # Only exact quotation folders may be opened, never a month.
                    parents = [f["id"] for f in child(month["id"], sanitize_name(number))]
                    for parent in parents:
                        files = list_all(f"'{escape_query(parent)}' in parents and trashed=false",
                                         "id,name,webViewLink")
                        for file in files:
                            if related.fullmatch(file.get("name", "")):
                                exact_folders.add(parent)
                            if current_pattern.fullmatch(file.get("name", "")) or pattern.fullmatch(file.get("name", "")):
                                exact_folders.add(parent)
                                matched.append((parent, file))
        if len(exact_folders) > 1:
            return customers, [], "Có nhiều folder chứa cùng số báo giá. Cần đối soát trước khi mở.", None
        return customers, matched, "", next(iter(exact_folders), None)
    except Exception as exc:
        import logging
        logging.getLogger(__name__).exception("Quotation history Drive lookup failed")
        status = getattr(getattr(exc, "resp", None), "status", None)
        detail = f"HTTP {status}" if status else type(exc).__name__
        return None, [], f"Không đọc được Google Drive ({detail}). Kiểm tra kết nối rồi thử lại.", None
