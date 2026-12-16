"""Write quote artifacts only inside one exact Drive dossier and verify its bytes."""
import hashlib
import json
import re

_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_PDF = "application/pdf"


def confirm_overwrite_export(rows, customer, quote_no, history_id, business_day, saved_at):
    selected = [r for r in rows if r.get("customer") == customer and r.get("quote_no") == quote_no
                and not str(r.get("history_id") or "").startswith("IMP-")]
    def matches(r):
        cfg = r.get("config_data")
        try:
            if isinstance(cfg, str):
                cfg = json.loads(cfg)
        except (TypeError, ValueError):
            return False
        return (r.get("history_id") == history_id and str(r.get("date")) == business_day
                and isinstance(cfg, dict) and cfg.get("quote_saved_at") == saved_at)
    if not selected or not saved_at or not all(map(matches, selected)):
        raise ValueError("Báo giá đã có bản lưu mới hơn hoặc chưa xác minh được. Mở lại Lịch sử trước khi xuất.")


class QuoteDriveWriter:
    def __init__(self, service, folder_id, *, escape_query, make_media):
        self.service, self.folder_id = service, folder_id
        self.escape, self.make_media = escape_query, make_media

    def _find(self, test, *, mime, query_filter):
        files = self.service.files()
        result, token = [], None
        while True:
            args = dict(q=f"'{self.escape(self.folder_id)}' in parents and trashed=false and {query_filter}",
                        fields="nextPageToken,files(id,name,parents,trashed,mimeType)", pageSize=100)
            if token:
                args["pageToken"] = token
            page = files.list(**args).execute()
            for f in page.get("files", ()):
                if self.folder_id in f.get("parents", ()) and not f.get("trashed") and test(f.get("name", "")):
                    result.append(f)
            if len(result) > 1:
                raise ValueError("Có tệp Drive trùng tên; chưa ghi đè bất kỳ tệp trùng nào.")
            token = page.get("nextPageToken")
            if not token:
                break
        if result and (result[0].get("mimeType") != mime or not result[0].get("id")):
            raise ValueError("Tệp trùng tên không đúng loại Excel/PDF; chưa thay tệp.")
        return result[0] if result else None

    def _put(self, found, name, payload, mime):
        files = self.service.files()
        media = self.make_media(payload, mime)
        if found:
            file_id, name = found["id"], found["name"]
            files.update(fileId=file_id, media_body=media, fields="id").execute()
        else:
            file_id = files.create(body={"name": name, "parents": [self.folder_id]},
                                   media_body=media, fields="id").execute()["id"]
        check = files.get(fileId=file_id, fields="id,name,parents,trashed,mimeType,sha256Checksum").execute()
        expected = hashlib.sha256(payload).hexdigest()
        actual = check.get("sha256Checksum")
        if not actual:
            content = files.get_media(fileId=file_id).execute()
            actual = hashlib.sha256(content).hexdigest()
        if (check.get("id") != file_id or check.get("name") != name or check.get("trashed")
                or self.folder_id not in check.get("parents", ()) or check.get("mimeType") != mime
                or actual != expected):
            raise ValueError("Tệp Drive chưa khớp dữ liệu vừa xuất; chưa xác nhận đồng bộ.")
        return file_id

    def restore_history(self, prefix, fallback_name, payload):
        pattern = re.compile(re.escape(prefix) + r"\d{9,12}\.xlsx")
        if not pattern.fullmatch(fallback_name):
            raise ValueError("Tên tệp lịch sử không hợp lệ.")
        found = self._find(pattern.fullmatch, mime=_XLSX, query_filter=f"name contains '{self.escape(prefix)}'")
        return self._put(found, fallback_name, payload, _XLSX)

    def publish_pair(self, xlsx_name, xlsx, pdf_name, pdf):
        if not xlsx or not pdf or not xlsx_name.endswith(".xlsx") or pdf_name != xlsx_name[:-5] + ".pdf":
            raise ValueError("Chưa tạo đủ cặp Excel/PDF đúng phiên bản.")
        candidates = [(xlsx_name, xlsx, _XLSX), (pdf_name, pdf, _PDF)]
        # Check for conflicts in both names before writing either file.
        jobs = [(self._find(lambda n: n == name, mime=mime, query_filter=f"name='{self.escape(name)}'"),
                 name, payload, mime) for name, payload, mime in candidates]
        return tuple(self._put(*job) for job in jobs)
