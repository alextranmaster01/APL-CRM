"""Browser recovery and optimistic, debounced writes for quotation drafts."""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from time import monotonic

import pandas as pd
from streamlit.components.v1 import declare_component


browser = declare_component("crm_quote_browser", path=str(Path(__file__).with_name("crm_quote_browser")))


def edit_digest(key, delta):
    if not isinstance(delta, dict):
        return None
    encoded = json.dumps([key, delta], sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def recovery_status(entry, database):
    if not database:
        return "restore" if not entry.get("revision") else "conflict"
    try:
        marker = json.loads(database["data"]).get("_grid") or {}
    except (ValueError, TypeError, KeyError):
        return "conflict"
    if marker.get("writer") == entry["writer"]:
        if marker.get("edit") == edit_digest(entry["widget"], entry["delta"]):
            return "saved"
        return "restore"
    return "restore" if database.get("updated_at") == entry.get("revision") else "conflict"


def apply_grid_edits(frame, delta, editable, dynamic):
    """Apply native data-editor changes against the same ordered base rows."""
    result = frame.astype(object).reset_index(drop=True)
    columns = set(result.columns) & set(editable)
    try:
        for position, changes in delta["edited_rows"].items():
            row = int(position)
            if 0 <= row < len(result):
                for column in columns.intersection(changes):
                    result.at[row, column] = changes[column]
        if dynamic:
            result = result.drop(index=delta["deleted_rows"], errors="ignore").reset_index(drop=True)
            if delta["added_rows"]:
                added = [{c: row[c] for c in columns.intersection(row)} for row in delta["added_rows"]]
                result = pd.concat([result, pd.DataFrame(added, columns=result.columns)], ignore_index=True)
    except (KeyError, ValueError, AttributeError, TypeError):
        raise ValueError("Invalid quotation editor changes") from None
    return result


class DraftQueue:
    def __init__(self):
        self.pending = {}
        self.saved = {}
        self.revisions = {}
        self.errors = {}

    def queue(self, key, payload, marker=None, *, already_saved=False):
        if marker:
            payload = {**payload, "_grid": marker}
        data = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        if already_saved or self.saved.get(key) == data:
            self.pending.pop(key, None)
            if already_saved:
                self.saved[key] = data
            return
        if key not in self.pending or self.pending[key][1] != data:
            self.pending[key] = (monotonic() + 4, data)

    def forget(self, key):
        for state in (self.pending, self.saved, self.revisions, self.errors):
            state.pop(key, None)

    def flush(self, client, bump):
        for key, (due, data) in list(self.pending.items()):
            if due > monotonic():
                continue
            if not self._write(client, key, data):
                continue
            self.saved[key] = data
            self.pending.pop(key, None)
            self.errors.pop(key, None)
            bump("crm_quote_drafts")

    def _write(self, client, key, data):
        payload = json.loads(data)
        rec = {
            "draft_key": key, "customer": payload["customer"], "quote_no": payload["quote_no"],
            "quote_mode": payload["mode"], "data": data,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
        }
        revision = self.revisions.get(key)
        try:
            table = client.table("crm_quote_drafts")
            if key in self.revisions:
                match = table.update(rec).eq("draft_key", key)
                match = match.is_("updated_at", "null") if revision is None else match.eq("updated_at", revision)
                rows = match.execute().data
            else:
                rows = table.upsert(rec, on_conflict="draft_key", ignore_duplicates=True).execute().data
            if not rows:
                # A lost response can mean our previous write already succeeded.
                current = client.table("crm_quote_drafts").select("data,updated_at").eq("draft_key", key).execute().data
                if not current or current[0].get("data") != data:
                    self.errors[key] = "Bản nháp trên máy chủ đã thay đổi ở phiên khác."
                    self.pending[key] = (float("inf"), data)
                    return False
                rows = current
            self.revisions[key] = rows[0]["updated_at"]
            return True
        except Exception:
            self.errors[key] = "Chưa đồng bộ được bản nháp. Đang thử lại."
            self.pending[key] = (monotonic() + 8, data)
            return False
