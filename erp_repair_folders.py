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


def offline_project_folder(project_dir, key, relative=None):
    """Return an existing local directory, without resolving an unapproved path."""
    from pathlib import Path, PureWindowsPath
    if not _id(key):
        return None
    root = Path(project_dir).resolve()
    rel = PureWindowsPath(relative) if isinstance(relative, str) and relative else PureWindowsPath(
        "CHUNG_TU_OFFLINE", "GIAO_NHAN", "PROJECTS", key)
    if not rel.parts or rel.anchor or any(
        p in (".", "..") or re.search(r'[<>:"|?*\x00-\x1f]', p) or p.endswith((".", " "))
        or PureWindowsPath(p).is_reserved() for p in rel.parts
    ):
        return None
    folder = root.joinpath(*rel.parts)
    try:
        # Refuse links/junctions, including aliases to another project.
        if folder.resolve(strict=True) == folder and folder.is_dir():
            return folder
    except (ValueError, OSError, RuntimeError):
        pass
    return None


def project_folder_settings(project_dir, key):
    """Read the operator-maintained map keyed by immutable repair project ID."""
    from pathlib import Path
    root = Path(project_dir).resolve()
    source = root / "REPAIR_PROJECT_FOLDERS.json"
    try:
        if source.resolve(strict=True) != source or source.stat().st_size > 256_000:
            return {}
        config = json.loads(source.read_text(encoding="utf-8-sig"))
        entry = config.get(key) if _id(key) and isinstance(config, dict) else None
        return entry if isinstance(entry, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return {}


def render_project_folder_menu(host, st, get_service, project, jobs, project_dir, settings):
    """Folder access at project level; does not change attachments or database."""
    import hashlib
    import os
    key = project["project_key"]
    refs = {}
    for source in [project.get("documents"), *(j.get("images") for j in jobs if j.get("project_key") == key)]:
        refs.update({f["id"]: f for f in attachment_files(source)})
    assigned = _id(settings.get("drive_folder_id"))
    widget = hashlib.sha256(repr((key, assigned, tuple(refs))).encode()).hexdigest()[:20]
    with host.popover("Mở thư mục", help="Mở hồ sơ của dự án đang xem", icon=":material/folder_open:"):
        folder = offline_project_folder(project_dir, key, settings.get("local_relative"))
        browser_host = st.context.headers.get("Host", "").lower().partition(":")[0]
        can_open_local = folder is not None and os.name == "nt" and browser_host in {"127.0.0.1", "localhost"}
        slot = "_repair_project_folder_result"
        with st.container(horizontal=True, gap="small"):
            if assigned:
                st.link_button("Google Drive", "https://drive.google.com/drive/folders/" + assigned,
                               help="Mở thư mục Google Drive của dự án", icon=":material/cloud:")
            elif refs and get_service:
                if st.button("Google Drive", key="repair_project_drive_" + widget,
                             help="Tra thư mục từ tệp đã gắn", icon=":material/cloud:"):
                    try:
                        service = get_service()
                        result = attachment_folders(service, list(refs.values())) if service else None
                    except Exception:
                        result = None
                    st.session_state[slot] = (widget, result)
            else:
                st.button("Google Drive", disabled=True, key="repair_project_no_drive_" + widget,
                          help="Chưa gắn thư mục Drive", icon=":material/cloud:")
            if st.button("Thư mục trên máy", key="repair_project_explorer_" + widget,
                         disabled=not can_open_local, icon=":material/folder_open:",
                         help="Mở trong File Explorer trên máy chạy ERP"):
                try:
                    verified = offline_project_folder(project_dir, key, settings.get("local_relative"))
                    if verified is None or verified != folder:
                        raise OSError("Thư mục đã thay đổi")
                    os.startfile(str(verified), "explore")
                except OSError:
                    st.error("Không mở được File Explorer. Kiểm tra thư mục trên máy rồi thử lại.")
        if refs:
            saved = st.session_state.get(slot)
            if saved and saved[0] == widget:
                if saved[1] is None:
                    st.info("ERP Offline không kết nối được Drive để tra thư mục. Có thể mở tệp đã gắn.")
                else:
                    folders, unresolved = saved[1]
                    for folder in folders:
                        if folder["id"] != assigned:
                            st.link_button("Mở trên Drive · " + folder["name"], folder["url"])
                    if unresolved:
                        st.caption(f"{unresolved} tệp chưa xác minh được thư mục.")
            with st.expander("Tệp đã gắn"):
                for ref in refs.values():
                    _render_repair_file_link(st, ref, location="Tệp đã gắn")
        elif not assigned:
            st.caption("Chưa gắn thư mục Google Drive cho dự án này.")
        if folder is None:
            st.caption("Chưa có thư mục trên máy cho dự án này.")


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
