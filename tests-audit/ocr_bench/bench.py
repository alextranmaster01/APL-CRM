"""Chấm OCR trên bộ ảnh: python bench.py BENCH_DIR [LOG.md]. Gọi đúng hàm app read_po_file (đường của Báo giá/Quản lý PO).
ĐẠT = đủ số dòng + từng dòng đúng SL + đúng đơn giá + tên giống >= 90% (bỏ dấu cách thừa)."""
import io, json, sys, time, difflib, pathlib, re, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import logging; logging.disable(logging.WARNING)
from _load import app
D = pathlib.Path(sys.argv[1]); LOG = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
A = app(); cases = json.load(open(D / "expected.json", encoding="utf-8"))
only = os.environ.get("ONLY")
import unicodedata
def nz(s): return re.sub(r"\s+", " ", str(s or "")).strip().lower()
def na(s): return "".join(ch for ch in unicodedata.normalize("NFD", nz(s).replace("đ", "d")) if unicodedata.category(ch) != "Mn")
def run(c):
    f = io.BytesIO((D / c["file"]).read_bytes()); f.name = c["file"]
    t = time.time(); df, msg = A.read_po_file(f); return df, msg, time.time() - t
todo = [c for c in cases if not only or c["file"] in only.split(",")]
from concurrent.futures import ProcessPoolExecutor
os.environ["OMP_THREAD_LIMIT"] = "1"
ex = ProcessPoolExecutor(int(os.environ.get("JOBS", "1")))
res = []
for c, (df, msg, dt) in zip(todo, ex.map(run, todo)):
    got = df.to_dict("records") if not df.empty else []
    exp = c["expected"]; errs = []
    if len(got) != len(exp): errs.append(f"số dòng {len(got)}/{len(exp)}")
    name_ok = name_exact = 0
    for k, e in enumerate(exp):
        if k >= len(got): break
        g = got[k]
        if abs(float(g.get("qty") or 0) - e["qty"]) > 1e-6: errs.append(f"d{k+1} SL {g.get('qty')}≠{e['qty']}")
        if abs(float(g.get("unit_price") or 0) - e["price"]) > 0.005: errs.append(f"d{k+1} giá {g.get('unit_price')}≠{e['price']}")
        full = na(f"{g.get('name','')} {g.get('code','')}")
        sim = max(difflib.SequenceMatcher(None, na(e["name"]), na(g.get("name"))).ratio(), 1.0 if na(e["name"]) in full else 0)
        if nz(e["name"]) == nz(g.get("name")) or nz(e["name"]) in nz(f"{g.get('name','')} {g.get('code','')}"): name_exact += 1
        if sim >= 0.9: name_ok += 1
        else: errs.append(f"d{k+1} tên '{g.get('name')}'≠'{e['name']}'")
    res.append({"file": c["file"], "style": (f"{c['style']['font']} {c['style']['size']}px border={c['style']['border']} header={c['style']['header']} scale={c['style']['scale']} {c['style']['fmt']}{' blur' if c['style']['blur'] else ''}{' USD' if c['usd'] else ''} số={c['numfmt']} cột={'-'.join(c['layout'])}"
              if "layout" in c else (f"dpi {c.get('dpi','gốc')} {c.get('style',{}).get('fmt','')}{' mờ' if c.get('style',{}).get('blur') else ''}{' nghiêng' if c.get('style',{}).get('rot') else ''}")),
                "src": c.get("source", "ảnh tạo (gen.py)") + (" – " + c["note"] if c.get("note") else ""), "exp": len(exp), "got": len(got), "ok": not errs, "exact": f"{name_exact}/{len(exp)}", "sec": round(dt, 1), "err": "; ".join(errs[:4]), "msg": msg})
    print(("PASS " if not errs else "FAIL ") + c["file"], len(got), "/", len(exp), round(dt,1), "s", res[-1]["err"][:160], flush=True)
n = len(res); p = sum(r["ok"] for r in res); rows_ok = sum(min(r["got"], r["exp"]) for r in res if r["ok"])
print(f"TỔNG: {p}/{n} ảnh ĐẠT ({p*100//max(n,1)}%)")
if LOG:
    L = [f"# Log test OCR – {time.strftime('%Y-%m-%d %H:%M')} (giờ máy)\n", f"**Kết quả: {p}/{n} ảnh ĐẠT ({p*100/max(n,1):.0f}%)**\n",
         "ĐẠT = đủ số dòng, mọi dòng đúng SL + đúng đơn giá, tên giống ≥ 90% (so không dấu). Cột 'Tên đúng nguyên dấu' = số dòng tên khớp 100% cả dấu tiếng Việt.\n",
         f"Thời gian trung bình: {sum(r['sec'] for r in res)/max(n,1):.2f} giây/ảnh (đo trên máy test, 4 ảnh chạy song song, OMP_THREAD_LIMIT=1).\n",
         "| # | Ảnh | Nguồn | Kiểu ảnh | Dòng đúng | OCR đọc | Tên đúng nguyên dấu | Kết quả | Giây | Lỗi |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(res, 1):
        L.append(f"| {i} | {r['file']} | {r['src']} | {r['style']} | {r['exp']} | {r['got']} | {r['exact']} | {'✅ ĐẠT' if r['ok'] else '❌ LỖI'} | {r['sec']} | {r['err'].replace('|','/')} |")
    LOG.write_text("\n".join(L) + "\n", encoding="utf-8")
