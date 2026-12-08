"""Read-only folder lookup for attachments already linked to a repair record."""
import json
import re

_VALID_ID = re.compile(r"[A-Za-z0-9_-]{1,160}\Z")
_FOLDER_MIME = "application/vnd.google-apps.folder"
_SHORTCUT_MIME = "application/vnd.google-apps.shortcut"


def _id(value):
    return value if isinstance(value, str) and _VALID_ID.fullmatch(value) else ""


def attachment_files(value):
    """Normalize legacy JSON/list metadata; never accept an external URL from a record."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return []
    if not isinstance(value, list):
        return []
    found = {}
    for row in value:
        if not isinstance(row, dict) or not (key := _id(row.get("file_id"))):
            continue
        found.setdefault(key, {"id": key, "name": str(row.get("file_name") or key),
                               "url": "https://drive.google.com/file/d/" + key + "/view"})
    return list(found.values())


def attachment_folders(service, refs, *, request_limit=24):
    """Return verified direct parent folders of exact stored attachments; never create or guess."""
    folders, checked, unresolved = {}, {}, 0
    pages = service.files()
    for index, ref in enumerate(refs):
        key = _id(ref.get("id"))
        if not key or index >= request_limit:
            unresolved += 1
            continue
        try:
            record = pages.get(fileId=key, fields="id,parents,trashed,mimeType", supportsAllDrives=True).execute()
            parents = record.get("parents") or []
            if (record.get("id") != key or record.get("trashed") or
                record.get("mimeType") in (_FOLDER_MIME, _SHORTCUT_MIME) or
                not isinstance(parents, list) or len(parents) != 1 or not (parent := _id(parents[0]))):
                unresolved += 1
                continue
            if parent not in checked:
                data = pages.get(fileId=parent, fields="id,name,trashed,mimeType", supportsAllDrives=True).execute()
                checked[parent] = data if data.get("id") == parent and data.get("mimeType") == _FOLDER_MIME and not data.get("trashed") else None
            folder = checked[parent]
            if not folder:
                unresolved += 1
                continue
            out = folders.setdefault(parent, {"id": parent, "name": folder.get("name") or parent,
                                              "url": "https://drive.google.com/drive/folders/" + parent, "count": 0})
            out["count"] += 1
        except Exception:
            unresolved += 1
    return list(folders.values()), unresolved


def render_attachment_menu(host, st, get_service, job, documents=()):
    """Keep the lookup on demand; cache results only for this exact row and set of files."""
    import hashlib
    groups = [("Ảnh / Carry Out của phiếu", attachment_files(job.get("images"))),
              ("Giấy tờ chung của dự án", attachment_files(documents))]
    widget = hashlib.sha256(repr((job.get("job_key"), tuple(tuple(f["id"] for f in refs) for _, refs in groups))).encode("utf-8")).hexdigest()[:20]
    slot = "_repair_attachment_folder_result"
    with host.popover("Mở thư mục ảnh & giấy tờ", help="Hiện thư mục đã xác minh của phiếu đang chọn"):
        if not any(refs for _, refs in groups):
            st.info("Phiếu này chưa có ảnh, Carry Out hoặc giấy tờ đính kèm.")
            return
        if st.button("Kiểm tra thư mục trên Drive", key="repair_folder_check_" + widget):
            try:
                service = get_service()
                result = [attachment_folders(service, refs) for _, refs in groups] if service else None
            except Exception:
                result = None
            st.session_state[slot] = (widget, result)
        saved = st.session_state.get(slot)
        result = saved[1] if saved and saved[0] == widget else None
        if saved and saved[0] == widget and result is None:
            st.info("Chưa kết nối được Drive để xác minh thư mục. Không ảnh hưởng dữ liệu Offline.")
        for i, (title, refs) in enumerate(groups):
            if not refs:
                continue
            st.caption(title)
            if result is not None:
                folders, unresolved = result[i]
                for folder in folders:
                    st.link_button(f'Mở thư mục · {folder["name"]} ({folder["count"]} tệp)', folder["url"])
                if unresolved:
                    st.caption(f"{unresolved} tệp chưa xác minh được thư mục. Có thể mở tệp đã gắn bên dưới.")
            for ref in refs:
                st.link_button("Mở tệp · " + ref["name"], ref["url"])


def repair_qa_drive_preflight(project_key, database_url, drive_root_id):
    """Fail closed before any Drive write for synthetic acceptance projects."""
    if not isinstance(project_key, str) or not project_key.startswith("QA-STG-DRIVE-REPAIR-"):
        return ""
    import hashlib
    from urllib.parse import urlsplit
    try:
        parsed = urlsplit(str(database_url or "").strip())
        if parsed.scheme != "https" or parsed.netloc != "qxmmqwrnbfibhvdimusl.supabase.co":
            return "blocked"
        root_digest = hashlib.sha256(str(drive_root_id or "").encode("utf-8")).hexdigest()
        return "ok" if root_digest == "93f17460fe3b72903c4e2ff98aa1b0af8db47c6a0bcc7f17ccec1fb7b44edc6d" else "blocked"
    except (TypeError, ValueError):
        return "blocked"
