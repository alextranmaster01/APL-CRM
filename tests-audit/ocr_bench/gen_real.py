"""Bộ ảnh từ TÀI LIỆU THẬT của APL: trích dòng thật trong file Excel thật (giữ font/kẻ ô/định dạng số gốc),
LibreOffice in ra PDF -> ảnh (giống chụp màn hình Excel / scan), có bản thu nhỏ, nén JPEG, mờ, nghiêng nhẹ.
Đáp án lấy thẳng từ ô Excel gốc (không qua OCR). python gen_real.py OUT_DIR"""
import json, random, sys, copy, subprocess, pathlib, tempfile, io
import openpyxl
from openpyxl.utils import get_column_letter
from PIL import Image, ImageFilter, ImageOps
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
import os, re as _re
R = random.Random(int(os.environ.get("SEED", 7112026)))
NKHO, NHQ, FORMS = int(os.environ.get("NKHO", 60)), int(os.environ.get("NHQ", 30)), os.environ.get("FORMS", "1") == "1"
PFX = os.environ.get("PFX", "real")
USED = {"KHO": set(), "HQ": set()}   # EXCLUDE=expected.json của bộ cũ: không lấy lại dòng Excel đã dùng
if os.environ.get("EXCLUDE"):
    for c in json.load(open(os.environ["EXCLUDE"], encoding="utf-8")):
        m = _re.search(r"dòng Excel (\d+)–(\d+)", c.get("note") or "")
        if m: USED["HQ" if "_hq_" in c["file"] else "KHO"].update(range(int(m[1]), int(m[2]) + 1))
def pick(key, good):
    for _ in range(500):
        st = R.randrange(0, len(good) - 15); rows = good[st:st + R.randint(2, 12)]
        if not os.environ.get("EXCLUDE"): return rows   # bộ 100 ảnh cũ: giữ nguyên như trước
        if not USED[key] & set(range(rows[0], rows[-1] + 1)): USED[key].update(range(rows[0], rows[-1] + 1)); return rows
    raise SystemExit("hết dòng chưa dùng")
SRC = {
  "KHO": ("/mnt/project-files/kho-export/KHO_HANG_20261025.xlsx", "Sheet1", 1),
  "HQ": ("/tmp/claude-0/ocr/up/809175a7-2660-422b-bd18-f06543beb0d0.xlsx", "all", 1),
  "NEXGA": ("/mnt/project-files/tests-shared/fixtures/QT-NOZZLE-NEXGA.xlsx", "INDRECT", None),
  "AJAX": ("/tmp/claude-0/ocr/up/04e71d6d-f0ce-4526-9ff4-9b5a7c677912.xlsx", "INDRECT", None),
}
WB = {k: (openpyxl.load_workbook(p), openpyxl.load_workbook(p, data_only=True)) for k, (p, s, h) in SRC.items()}
def hdr_index(ws, words):
    for r in range(1, 60):
        vals = [str(c.value or "").lower() for c in ws[r]]
        if all(any(w in v for v in vals) for w in words): return r
def col_of(ws, hr, *keys):
    for c in ws[hr]:
        v = str(c.value or "").lower().replace("\n", " ")
        if any(k in v for k in keys): return c.column
def build(key, rows, cols, hdr_rows, fname):
    wb, wv = WB[key]; ws = wb[SRC[key][1]]; vs = wv[SRC[key][1]]
    nb = openpyxl.Workbook(); nw = nb.active
    for j, c in enumerate(cols, 1):
        w = ws.column_dimensions[get_column_letter(c)].width or 10
        longest = max((len(str(vs.cell(r, c).value or "")) for r in hdr_rows[-1:] + rows), default=8)
        nw.column_dimensions[get_column_letter(j)].width = max(6, min(45, max(w, longest * 1.1 if longest <= 45 else 45)))
    for i, r in enumerate(hdr_rows + rows, 1):
        nw.row_dimensions[i].height = ws.row_dimensions[r].height
        for j, c in enumerate(cols, 1):
            src = ws.cell(r, c); dst = nw.cell(i, j); v = vs.cell(r, c).value
            dst.value = v
            if src.has_style:
                dst.font = copy.copy(src.font); dst.border = copy.copy(src.border); dst.fill = copy.copy(src.fill)
                dst.number_format = src.number_format; dst.alignment = copy.copy(src.alignment)
            if isinstance(v, str): dst.alignment = dst.alignment.copy(wrap_text=True, vertical="center")
    nw.page_setup.orientation = "landscape"; nw.page_setup.fitToWidth = 1; nw.page_setup.fitToHeight = 0
    nw.sheet_properties.pageSetUpPr.fitToPage = True
    with tempfile.TemporaryDirectory() as d:
        x = pathlib.Path(d) / "t.xlsx"; nb.save(x)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, str(x)], capture_output=True, timeout=120)
        import pdfplumber
        with pdfplumber.open(pathlib.Path(d) / "t.pdf") as pdf:
            dpi = R.choice([110, 130, 150, 200])
            pages = [pg.to_image(resolution=dpi).original.convert("RGB") for pg in pdf.pages]
    def crop(im):
        bb = ImageOps.invert(im.convert("L")).point(lambda p: 255 if p > 25 else 0).getbbox()
        return im.crop((max(0, bb[0] - 8), max(0, bb[1] - 8), min(im.width, bb[2] + 8), min(im.height, bb[3] + 8))) if bb else im
    pages = [crop(p) for p in pages]   # bảng dài sang trang 2: ghép các trang (như chụp màn hình cả bảng) để đáp án khớp ảnh
    im = Image.new("RGB", (max(p.width for p in pages), sum(p.height for p in pages)), "white"); y = 0
    for p in pages: im.paste(p, (0, y)); y += p.height
    return im, dpi
cases = []
def emit(src, name, im, dpi, exp, note):
    st = {"fmt": R.choice(["jpg", "jpg", "png"]), "q": R.choice([60, 75, 90]), "blur": R.random() < 0.12, "rot": R.random() < 0.12}
    if st["blur"]: im = im.filter(ImageFilter.GaussianBlur(0.6))
    if st["rot"]: im = im.rotate(R.choice([-0.8, -0.5, 0.5, 0.8]), expand=True, fillcolor="white")
    f = f"{name}.{st['fmt']}"
    im.save(OUT / f, quality=st["q"]) if st["fmt"] == "jpg" else im.save(OUT / f)
    cases.append({"file": f, "source": src, "note": note, "dpi": dpi, "style": st, "expected": exp, "real": True})
# 1) KHO: dòng PO thật của khách (Name / Specs / Q'ty / PO Unit Price / PO Total Price)
ws = WB["KHO"][1]["Sheet1"]; hr = 1
cN, cS, cQ, cU, cT, cNo, cHev = (col_of(ws, hr, "name"), col_of(ws, hr, "specs"), col_of(ws, hr, "q'ty"), col_of(ws, hr, "po unit"),
                                  col_of(ws, hr, "po total"), col_of(ws, hr, "no."), col_of(ws, hr, "hev"))
good = [r for r in range(2, ws.max_row + 1) if all(isinstance(ws.cell(r, c).value, (int, float)) for c in (cQ, cU, cT))
        and ws.cell(r, cQ).value > 0 and ws.cell(r, cU).value > 0 and abs(ws.cell(r, cQ).value * ws.cell(r, cU).value - ws.cell(r, cT).value) < 1
        and str(ws.cell(r, cN).value or "").strip()]
LAY = [[cNo, cN, cS, cQ, cU, cT], [cN, cQ, cU, cT], [cNo, cN, cQ, cU, cT], [cN, cS, cHev, cQ, cU, cT], [cNo, cS, cN, cQ, cU, cT]]
for i in range(NKHO):
    rows = pick("KHO", good)
    cols = [c for c in LAY[i % len(LAY)] if c]; hdr = [hr] if R.random() < 0.7 else []
    im, dpi = build("KHO", rows, cols, hdr, f"{PFX}_kho_{i+1:03d}")
    exp = [{"name": str(ws.cell(r, cN).value).strip(), "qty": ws.cell(r, cQ).value, "price": ws.cell(r, cU).value} for r in rows]
    emit("KHO_HANG_20261025.xlsx (PO khách thật)", f"{PFX}_kho_{i+1:03d}", im, dpi, exp, f"dòng Excel {rows[0]}–{rows[-1]}, cột {'/'.join(ws.cell(hr, c).value.split(chr(10))[0] for c in cols)}{'' if hdr else ', cắt mất tiêu đề'}")
# 2) HQ: danh sách hàng nhập khẩu thật (Name / Q'ty / UOM / Import price USD) – không có cột thành tiền
ws = WB["HQ"][1]["all"]; hr = 1
cNo, cN, cN2, cQ, cU, cP = (col_of(ws, hr, "no"), col_of(ws, hr, "forwarder"), col_of(ws, hr, "customer"), col_of(ws, hr, "q'ty"), col_of(ws, hr, "uom"), col_of(ws, hr, "import price"))
good = [r for r in range(2, ws.max_row + 1) if isinstance(ws.cell(r, cQ).value, (int, float)) and isinstance(ws.cell(r, cP).value, (int, float)) and ws.cell(r, cP).value > 0]
for i in range(NHQ):
    rows = pick("HQ", good)
    cols = [cNo, cN, cQ, cU, cP] if i % 2 else [cNo, cN, cN2, cQ, cU, cP]
    im, dpi = build("HQ", rows, cols, [hr], f"{PFX}_hq_{i+1:03d}")
    exp = [{"name": str(ws.cell(r, cN).value).strip(), "qty": ws.cell(r, cQ).value, "price": ws.cell(r, cP).value} for r in rows]
    emit("809175a7 danh sách hàng NK thật (USD)", f"{PFX}_hq_{i+1:03d}", im, dpi, exp, f"dòng Excel {rows[0]}–{rows[-1]}")
# 3) Form báo giá thật NEXGA / AJAX (nguyên trang: logo/tiêu đề trên, bảng dưới, ô nhiều dòng)
for key, fn in () if not FORMS else (("NEXGA", "QT-NOZZLE-NEXGA.xlsx"), ("AJAX", "04e71d6d báo giá AJAX")):
    ws = WB[key][1]["INDRECT"]; hr = hdr_index(ws, ["item", "uom", "qty"])
    cN, cQ, cP = col_of(ws, hr, "description"), col_of(ws, hr, "qty"), col_of(ws, hr, "unit price")
    rows = [r for r in range(hr + 1, ws.max_row + 1) if isinstance(ws.cell(r, cQ).value, (int, float)) and isinstance(ws.cell(r, cP).value, (int, float))]
    for k in range(4):
        cols = list(range(1, ws.max_column + 1))
        im, dpi = build(key, rows, cols, list(range(1, hr + 1)), f"real_{key.lower()}_{k+1}")
        exp = [{"name": str(ws.cell(r, cN).value).strip(), "qty": ws.cell(r, cQ).value, "price": ws.cell(r, cP).value} for r in rows]
        emit(fn + " (form báo giá thật, nguyên trang)", f"real_{key.lower()}_{k+1}", im, dpi, exp, f"{len(rows)} dòng, dpi {dpi}")
# 4) 2 ảnh anh Alex gửi
for f, src, exp in () if not FORMS else (("bao_gia_namuga.jpg", "Ảnh anh Alex gửi 07/11 (báo giá NAMUGA)",
                     [("Quạt làm mát IT-35240TSMB", 1, 32680000), ("Vòng bi 5203ZZ", 5, 295000), ("Vòng bi 6203ZZ", 5, 165000),
                      ("Van điện từ 3QB119-C2NAHV FL386376", 3, 4950000), ("Bản mạch AMP 40044535", 1, 18500000),
                      ("Bộ gioăng cao su bảo dưỡng máy bơm chân không", 1, 9500000), ("Van điện từ ARJ210-M5BG", 3, 1250000)]),
                    ("po_heangsung.jpg", "Ảnh anh Alex gửi 07/11 (PO HEANGSUNG)",
                     [("Head Socket", 8, 2850000), ("Cutter V-Cut", 3, 845000), ("Cutter V-Cut", 3, 845000), ("Pen pickup micom", 2, 750000),
                      ("CLINCH BASE", 4, 510000), ("COVER STEEL", 4, 204000), ("MTPA040862AA", 10, 250000)])):
    Image.open(pathlib.Path(__file__).parents[1] / "fixtures" / "ocr" / f).save(OUT / f)
    cases.append({"file": f, "source": src, "note": "ảnh gốc", "expected": [{"name": a, "qty": b, "price": c} for a, b, c in exp], "real": True})
json.dump(cases, open(OUT / "expected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("OK", len(cases))
