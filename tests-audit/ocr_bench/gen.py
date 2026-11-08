"""Sinh 100 ảnh bảng PO/báo giá đủ kiểu (HTML -> Chromium chụp -> nén/thu phóng/mờ) + đáp án expected.json.
Chạy: python gen.py OUT_DIR  (cần node + playwright có sẵn)."""
import json, random, sys, os, subprocess, html, pathlib
from PIL import Image, ImageFilter
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "out"); OUT.mkdir(parents=True, exist_ok=True)
R = random.Random(20261107)
NAMES = ["Vòng bi", "Cảm biến tiệm cận", "Xi lanh khí nén", "Van điện từ", "Bộ lọc khí", "Dây curoa", "Đầu hút nozzle",
         "Bản mạch điều khiển", "Quạt làm mát", "Rơ le trung gian", "Công tắc hành trình", "Động cơ servo", "Bộ nguồn",
         "Ống dẫn khí", "Khớp nối nhanh", "Cầu chì", "Head Socket", "Cutter V-Cut", "Pen pickup micom", "CLINCH BASE",
         "COVER STEEL", "Bearing", "Proximity sensor", "Solenoid valve", "Timing belt", "Air filter", "Gasket kit",
         "Bộ gioăng cao su", "Lò xo hồi vị", "Tay gắp robot", "Thước quang", "Encoder", "Màn hình HMI", "Biến tần"]
BRANDS = ["SMC", "Omron", "Apollo", "Misumi", "Festo", "Panasonic", "Keyence", "NSK", "Mitsubishi", "THK", ""]
UNITS = ["EA", "PCS", "SET", "Cái", "Bộ", "ea", "pcs", "Chiếc"]
FONTS = ["Liberation Sans", "Liberation Serif", "Carlito", "Caladea", "DejaVu Sans", "Inter", "FreeSans", "DejaVu Serif"]
def code():
    p = R.choice(["{A}{A}{A}{d}{d}{d}-{A}{d}{A}{A}", "{A}{A}-{d}{d}{d}{d}{d}", "N2101{d}{d}{d}{d}{d}AA", "{d}{d}{d}{d}ZZ",
                  "{A}{A}{A}{d}{d}{d}-{d}{d}", "{A}{d}{d}{d}{d}{A}", "{A}{A}{d}{d}{d}-{A}{A}{d}{d}-{d}"])
    return "".join(R.choice("ABCDEFGHJKLMNPRSTUVWXYZ") if ch == "A" else str(R.randint(0, 9)) if ch == "d" else ch
                   for ch in p.replace("{A}", "A").replace("{d}", "d"))
def money(v, fmt, usd):
    if usd: return f"{v:,.2f}" if fmt == "comma" else f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{v:,.0f}" if fmt == "comma" else f"{v:,.0f}".replace(",", ".")
LAYOUTS = [  # thứ tự cột
    ["no", "name", "code", "qty", "unit", "price", "amount"],
    ["no", "code", "name", "unit", "qty", "price", "amount"],
    ["name", "code", "unit", "qty", "price", "amount", "brand", "note"],
    ["no", "name", "code", "qty", "price", "unit", "amount"],
    ["no", "name", "qty", "unit", "price", "amount"],
    ["no", "code", "name", "qty", "price", "amount", "brand"],
    ["no", "name", "unit", "qty", "price", "amount", "note"],
    ["no", "name", "qty", "unit"],                 # RFQ không giá
    ["no", "code", "name", "qty", "unit", "brand"],  # RFQ không giá
    ["no", "name", "code", "brand", "qty", "unit", "price", "amount"],
]
HDR = {"no": ["No", "STT", "No."], "name": ["Item Name", "Tên hàng", "Description"], "code": ["Item code", "Mã hàng", "Part No"],
       "qty": ["Qty", "SL", "Q'ty", "Số lượng"], "unit": ["Unit", "ĐVT"], "price": ["Unit Price", "Đơn giá"],
       "amount": ["Amount", "Thành tiền"], "brand": ["Hãng", "Maker"], "note": ["Ghi chú", "Remark"]}
cases = []
for i in range(100):
    lay = LAYOUTS[i % len(LAYOUTS)]
    usd = "price" in lay and R.random() < 0.15
    fmt = R.choice(["comma", "comma", "dot"])
    n = R.randint(2, 12)
    rows = []
    for k in range(n):
        name = R.choice(NAMES); c = code()
        if R.random() < 0.4 and "code" not in lay: name = f"{name} {c}"
        q = R.choice([1, 1, 2, 3, 4, 5, 8, 10, 12, 20, 50, 100])
        p = round(R.uniform(5, 900), 2) if usd else R.choice([1, 2, 5, 8, 12, 25, 45, 75, 120, 250, 845, 2850]) * 1000 + R.choice([0, 0, 500])
        rows.append({"no": k + 1, "name": name, "code": c, "qty": q, "unit": R.choice(UNITS), "price": p, "amount": round(q * p, 2),
                     "brand": R.choice(BRANDS), "note": R.choice(["", "Gấp", "7389 (C)PCBA<br>COMMON", "Giao trước", "Line 3"])})
    st = dict(font=R.choice(FONTS), size=R.choice([13, 14, 15, 16, 18]), header=R.random() < 0.75,
              border=R.choice(["full", "full", "full", "light", "hrule", "none"]), zebra=R.random() < 0.3,
              hdrfill=R.random() < 0.5, pad=R.choice([3, 5, 8]), scale=R.choice([0.8, 1, 1, 1.25, 1.5]),
              fmt="jpg" if R.random() < 0.6 else "png", q=R.choice([55, 70, 85, 95]), blur=R.random() < 0.15)
    bd = {"full": "1px solid #000", "light": "1px solid #bbb", "hrule": "none", "none": "none"}[st["border"]]
    cells = lambda tag, vals, extra="": "<tr>" + "".join(f"<{tag}{extra}>{v}</{tag}>" for v in vals) + "</tr>"
    def val(r, col):
        if col in ("price", "amount"): return money(r[col], fmt, usd)
        if col == "note": return r[col]
        return html.escape(str(r[col]))
    body = "".join(f"<tr style='background:{'#f2f2f2' if st['zebra'] and j % 2 else '#fff'}'>" +
                   "".join(f"<td class='{c}'>{val(r, c)}</td>" for c in lay) + "</tr>" for j, r in enumerate(rows))
    head = cells("th", [R.choice(HDR[c]) for c in lay]) if st["header"] else ""
    css = f"""body{{margin:12px;background:#fff;font-family:'{st['font']}';font-size:{st['size']}px}}
    table{{border-collapse:collapse}} td,th{{border:{bd};padding:{st['pad']}px {st['pad']+6}px;vertical-align:middle}}
    th{{background:{'#d9d9d9' if st['hdrfill'] else '#fff'};font-weight:bold}}
    {'tr{border-bottom:1px solid #888}' if st['border']=='hrule' else ''}
    td.qty,td.price,td.amount{{text-align:right}} td.unit,td.no{{text-align:center}}"""
    name = f"bench_{i+1:03d}"
    (OUT / f"{name}.html").write_text(f"<html><head><meta charset='utf-8'><style>{css}</style></head><body><table>{head}{body}</table></body></html>", encoding="utf-8")
    has_price = "price" in lay
    cases.append({"file": f"{name}.{st['fmt']}", "layout": lay, "style": st, "usd": usd, "numfmt": fmt,
                  "expected": [{"name": r["name"], "code": r["code"] if "code" in lay else "", "qty": r["qty"],
                                "price": r["price"] if has_price else 0} for r in rows]})
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:900}});
for(const f of process.argv.slice(2)){await p.goto('file://'+f);const t=await p.$('table');await t.screenshot({path:f.replace('.html','.raw.png')});}
await b.close();})();"""
(OUT / "shot.js").write_text(js)
subprocess.run(["node", str(OUT / "shot.js")] + [str((OUT / f"bench_{i+1:03d}.html").resolve()) for i in range(100)], check=True,
               env={**os.environ, "NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()})
for c in cases:
    st = c["style"]; raw = OUT / (c["file"].rsplit(".", 1)[0] + ".raw.png")
    im = Image.open(raw).convert("RGB")
    if st["scale"] != 1: im = im.resize((int(im.width * st["scale"]), int(im.height * st["scale"])), Image.LANCZOS)
    if st["blur"]: im = im.filter(ImageFilter.GaussianBlur(0.7))
    im.save(OUT / c["file"], quality=st["q"]) if st["fmt"] == "jpg" else im.save(OUT / c["file"])
    raw.unlink(); (OUT / (c["file"].rsplit(".", 1)[0] + ".html")).unlink()
(OUT / "shot.js").unlink()
json.dump(cases, open(OUT / "expected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK", len(cases))
