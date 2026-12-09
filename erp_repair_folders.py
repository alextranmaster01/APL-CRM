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
                _render_repair_file_link(st, ref, location=title)


def _render_repair_file_link(st, ref, *, location):
    with st.container(horizontal=True, gap="small"):
        st.link_button("Mở tệp · " + ref["name"], ref["url"], help=location)
        st.link_button("Tải xuống", "https://drive.google.com/uc?export=download&id=" + ref["id"],
                       help=location + " · Tải " + ref["name"] + " qua Google Drive.")


def render_repair_file_links(st, files):
    for ref in attachment_files(files):
        _render_repair_file_link(st, ref, location="Chứng từ dự án")


def remember_repair_saved_files(st, project_key, actor, files, jobs=()):
    ids = tuple(ref["id"] for ref in attachment_files(files))
    if ids:
        st.session_state["_repair_recent_save"] = (project_key, actor, ids, tuple(jobs))
        st.session_state.pop("_repair_recent_save_folders", None)


def render_repair_saved_files(st, get_service, project, jobs, actor, selected):
    receipt = st.session_state.get("_repair_recent_save")
    if not receipt or receipt[:2] != (project.get("project_key"), actor):
        return
    _, _, ids, job_keys = receipt
    if selected and selected not in job_keys:
        return
    sources = [] if job_keys else [project.get("documents")]
    sources.extend(job.get("images") for job in jobs if (not job_keys or job.get("job_key") in job_keys)
                   and job.get("project_key") == project.get("project_key")
                   and (not selected or job.get("job_key") == selected))
    found = {ref["id"]: ref for source in sources for ref in attachment_files(source)}
    refs = [found[key] for key in ids if key in found]
    if not refs:
        return
    slot = "_repair_recent_save_folders"
    scope = (receipt, selected)
    cached = st.session_state.get(slot)
    if not cached or cached[0] != scope:
        try:
            service = get_service() if get_service else None
            checked = attachment_folders(service, refs) if service else ([], len(refs))
        except Exception:
            checked = ([], len(refs))
        cached = st.session_state[slot] = (scope, checked)
    st.success("Đã lưu ảnh hoặc chứng từ.")
    folders, unresolved = cached[1]
    for folder in folders:
        label = "Mở thư mục" if len(folders) == 1 else "Mở thư mục · " + folder["name"]
        st.link_button(label, folder["url"])
    if unresolved:
        st.caption("Một số thư mục chưa xác minh được. Vẫn có thể mở hoặc tải các tệp đã lưu.")
    for ref in refs:
        _render_repair_file_link(st, ref, location="Tệp vừa lưu")
