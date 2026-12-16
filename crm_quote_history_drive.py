"""Read-only lookup of saved quote exports; no Streamlit or database dependency."""


def find_history_files(customer, number, *, get_service, root_folder_id, escape_query, sanitize_name, export_stem, expected_day=None, expected_saved_at=None):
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
                        exact_folders.add(parent)
                        files = list_all(f"'{escape_query(parent)}' in parents and trashed=false",
                                         "id,name,webViewLink,modifiedTime")
                        for file in files:
                            name = file.get("name", "")
                            if ((current_pattern.fullmatch(name) or pattern.fullmatch(name))
                                    and export_is_current(file.get("modifiedTime"), expected_saved_at)):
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


def _time(value, *, vietnam=False):
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp.replace(tzinfo=stamp.tzinfo or (ZoneInfo("Asia/Ho_Chi_Minh") if vietnam else timezone.utc)).timestamp()
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def export_is_current(modified_time, saved_at):
    if not saved_at:
        return True  # Legacy quote without a committed save timestamp.
    source, file = _time(saved_at, vietnam=True), _time(modified_time)
    return source is not None and file is not None and file >= source


def latest_export_batch(matched):
    """Choose one batch by actual Drive modification time; never pair across batches."""
    batches = {}
    for parent, doc in matched:
        stem, ext = doc["name"].rsplit(".", 1)
        batches.setdefault((parent, stem), {}).setdefault(ext.casefold(), []).append(doc)
    def rank(key):
        stamps = [_time(d.get("modifiedTime")) or 0 for docs in batches[key].values() for d in docs]
        suffix = key[1].rsplit("_", 1)[-1]
        return (max(stamps), int(suffix) if suffix.isdigit() else 0, key)
    if not batches:
        return {}
    picked = batches[max(batches, key=rank)]
    return {ext: docs[0] for ext, docs in picked.items() if len(docs) == 1}
