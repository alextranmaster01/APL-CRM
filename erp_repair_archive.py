"""Build exact, scoped bulk repair archive requests; persistence is atomic in SQL."""
def archive_payload(rows, selected, key_field):
    keys = tuple(selected)
    if not keys or len(keys) > 100 or len(set(keys)) != len(keys):
        raise ValueError("Chọn từ 1 đến 100 mục khác nhau.")
    by_id = {}
    for row in rows:
        key = row.get(key_field)
        if not key or key in by_id:
            raise ValueError("Không xác minh được mã hồ sơ duy nhất.")
        by_id[key] = row
    if any(k not in by_id or not by_id[k].get("updated_at") for k in keys):
        raise ValueError("Có dòng đã đổi hoặc không còn trong danh sách. Tải lại rồi chọn lại.")
    return [{"key": k, "version": str(by_id[k]["updated_at"])} for k in keys]
