"""Kiểm sql/*.sql đã chạy trên Supabase STAGING chưa: so bảng / cột / RPC trong file với REST schema (chỉ đọc)."""
import os, re, glob, tomllib, requests
s = tomllib.load(open(os.path.expanduser("~/.streamlit/secrets.toml"), "rb"))["supabase"]
spec = requests.get(s["url"] + "/rest/v1/", headers={"apikey": s["key"], "Authorization": "Bearer " + s["key"]}, timeout=30).json()
defs = {k: set(v.get("properties", {})) for k, v in spec.get("definitions", {}).items()}
rpcs = {p[5:] for p in spec.get("paths", {}) if p.startswith("/rpc/")}
for f in sorted(glob.glob("sql/*.sql")):
    txt = re.sub(r"--[^\n]*", "", open(f, encoding="utf-8").read()).lower()
    miss = []
    for st in re.split(r";\s*\n", txt):
        m = re.search(r"alter table (?:if exists )?(?:only )?(?:public\.)?([a-z_]+)", st)
        if m:
            miss += [f"{m[1]}.{c}" for c in re.findall(r"add column (?:if not exists )?([a-z_0-9]+)", st) if c not in defs.get(m[1], set())]
        m = re.search(r"create table (?:if not exists )?(?:public\.)?([a-z_]+)", st)
        if m and m[1] not in defs: miss.append(f"bảng {m[1]}")
        for fn in re.findall(r"create (?:or replace )?function (?:public\.)?([a-z_]+)\s*\([^)]*\)\s*returns (?!trigger)", st):
            if fn not in rpcs: miss.append(f"rpc {fn}")
    print(("CHƯA CHẠY  " if miss else "OK         ") + f, ", ".join(dict.fromkeys(miss))[:300])
