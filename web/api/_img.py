# TỰ SINH: python web/api/_extract.py streamlit_app.py find_item_image fetch_image_jpeg item_image_name is_standard_item row_part_numbers loose_image_candidates image_search _pn_norm > (thân file) – KHÔNG sửa tay phần dưới stub.
import os, time
class st:  # stub: secrets [image_search] lấy từ env IMAGE_SEARCH_PROVIDER / IMAGE_SEARCH_API_KEY / IMAGE_SEARCH_CX (trống = miễn phí qua ddgs)
    secrets = {"image_search": {k: v for k, v in (("provider", os.environ.get("IMAGE_SEARCH_PROVIDER", "")), ("api_key", os.environ.get("IMAGE_SEARCH_API_KEY", "")), ("cx", os.environ.get("IMAGE_SEARCH_CX", ""))) if v}}
import re, io, math
from datetime import datetime, date, timedelta
from openpyxl import load_workbook
class np:  # không cần numpy trên Vercel
    integer = floating = ()

STANDARD_ITEM_WORDS = ["driver", "servo", "motor", "dong co", "inverter", "bien tan", "sensor", "cam bien", "encoder", "plc", "hmi",
                       "relay", "ro le", "contactor", "khoi dong tu", "aptomat", "mcb", "mccb", "power supply", "bo nguon", "timer",
                       "counter", "bo dem", "van dien tu", "solenoid", "valve", "xi lanh", "xylanh", "cylinder", "num hut", "vacuum pad",
                       "cong tac", "switch", "fiber", "photoelectric", "proximity", "laser", "reducer", "hop so", "gear head", "bearing",
                       "vong bi", "ac servo", "stepping", "step motor", "touch panel", "module", "regulator", "filter", "cam bien quang"]

OFFICIAL_IMG_DOMAINS = ["smcworld", "smc.", "mitsubishielectric", "autonics", "omron", "keyence", "panasonic", "yaskawa", "orientalmotor",
                        "misumi", "siemens", "schneider", "festo", "deltaww", "fujielectric", "abb.", "sick.", "ifm.", "bannerengineering",
                        "idec", "ckd.", "koganei", "thk.", "nsk.", "skf.", "hiwin", "lsis", "ls-electric",
                        "smcpneumatics", "rs-online", "misumi-ec", "digikey", "mouser", "automation24", "farnell", "element14"]

def _pn_norm(s): return re.sub(r"[^A-Z0-9]", "", str(s).upper())

_UNIT = r"(?:VDC|VCD|VAC|DC|AC|KVA|KW|W|V|MA|A|HZ|KHZ|MM|CM|M|PINS|PIN|KG|BAR|MPA|KPA|PSI|RPM|NM|ML|INCH|PCS|PC|EA|SET|PH|UF|NF|PF|OHM|DEG)"

_SPEC_RE = re.compile(rf"(?:{_UNIT})?\d+(?:[.,]\d+)?(?:{_UNIT})+(?:\d+(?:[.,]\d+)?(?:{_UNIT})+)*|(?:{_UNIT})+\d{{1,4}}(?:[.,]\d+)?(?:{_UNIT})*")

def is_spec_value(tok):
    """'24VDC', 'DC24V', '4.8W', '8PIN', '220VAC', '10MM', 'M8X1.25' kiểu thông số -> True (không dùng làm mã tìm ảnh)."""
    n = re.sub(r"[^A-Z0-9.,]", "", str(tok).upper())
    return bool(_SPEC_RE.fullmatch(n)) or bool(re.fullmatch(r"M\d+(?:X\d+(?:[.,]\d+)?)?", n)) \
        or bool(re.fullmatch(rf"\d+(?:[.,]\d+)?(?:X\d+(?:[.,]\d+)?)+(?:{_UNIT})?", n)) \
        or bool(re.fullmatch(r"\d+(?:AXES|AXIS|AX|CH|CHANNEL|PHASE|WAY|WAYS|PORT|PORTS|POLE|POLES|CORE|CORES|LINE|STEP|SPEED)", n))

def part_numbers(text):
    """Mã hàng dạng chuẩn trong tên/specs: có cả chữ và số, ≥5 ký tự; bỏ kích thước (1700*7*1mm) và thông số (24VDC, DC24V, 4.8W, 8PIN)."""
    out = []
    for tok in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-./]{3,}[A-Za-z0-9]", str(text or "")):
        n = _pn_norm(tok)
        if len(n) >= 5 and re.search(r"[A-Z]", n) and re.search(r"\d", n) and "*" not in tok and n not in [_pn_norm(o) for o in out]:
            if not re.fullmatch(r"\d+(MM|CM|M|V|W|KW|A|HZ|MA)?", n) and not is_spec_value(tok): out.append(tok.upper())
    return out

STRONG_PN_LEN = 8

_MACHINE_CODE_RE = re.compile(r"(?i)\b(?:s\s*/\s*n|sn|serial(?:\s*(?:no|number))?|seri(?:al)?|số\s*seri|so\s*seri|model\s*máy|model\s*may|"
                              r"máy\s*model|may\s*model|machine(?:\s*model)?|mã\s*máy|ma\s*may|lot(?:\s*no)?|date\s*code)\b\.?\s*[:#.\-]?\s*"
                              r"[A-Za-z0-9][A-Za-z0-9\-./]*"
                              # 'nozzle FOR HM520 MOUNTER', 'of MOUNTER YAMAHA YSM20R', 'dùng cho máy mounter yamaha ys12f' -> mã MÁY
                              r"|\b(?:for|of|cho\s*máy|của\s*máy|cua\s*may|cho\s*may|dùng\s*cho|dung\s*cho|mounter|machine|máy|may)"
                              r"(?:\s+(?:the|máy|may|mounter|machine|smt|chip|router|printer|[A-Za-z]{3,}(?=\s+[A-Za-z0-9\-]*\d)))"
                              r"{0,2}\s+(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-./]*")

CUSTOM_ITEM_WORDS = ["oem rieng", "cai tien", "khao sat", "gia cong", "che tao", "ban ve", "theo mau", "dat lam", "custom made",
                     "drawing", "lam moi theo", "thiet ke rieng"]

def strip_machine_codes(text):
    return _MACHINE_CODE_RE.sub(" ", str(text or ""))

def is_custom_item(row):
    """Linh kiện riêng của 1 máy / hàng gia công: mã trong dòng là mã MÁY hoặc mã bản vẽ, tìm mạng chỉ ra ảnh sai."""
    t = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/.]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))) + " "
    return any(f" {w} " in t for w in CUSTOM_ITEM_WORDS)

def row_part_numbers(row, cust_codes_all=None):
    """Mã hàng để tìm ảnh: từ Specs + tên hàng (+ Code nếu Code KHÔNG phải mã nội bộ của khách); mã dài/đặc trưng trước.
    Bỏ mã máy / số serial; hàng gia công – linh kiện riêng của máy -> [] (không tự tìm ảnh)."""
    if is_custom_item(row): return []
    cust_codes = {_pn_norm(row.get(k)) for k in ("hev_code", "imv_code") if safe_str(row.get(k))} | set(cust_codes_all or ())
    txt = strip_machine_codes(" ".join(safe_str(row.get(c)) for c in ("specs", "item_name")))
    if _pn_norm(row.get("item_code")) not in cust_codes: txt += " " + safe_str(row.get("item_code"))
    pns = [p for p in part_numbers(txt) if _pn_norm(p) not in cust_codes]
    return sorted(pns, key=lambda p: -min(len(_pn_norm(p)), STRONG_PN_LEN))

def row_context_words(row):
    """Từ khóa xác nhận (tên hãng, loại hàng tiếng Anh…) lấy từ tên hàng / specs: chữ cái La-tinh ≥ 4 ký tự."""
    return {w.lower() for w in re.findall(r"(?<![^\W\d_])[A-Za-z]{4,}(?![^\W\d_])", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))}

def is_standard_item(row):
    txt = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs", "item_code", "type")))) + " "
    return bool(part_numbers(" ".join(safe_str(row.get(c)) for c in ("specs", "item_name", "item_code")))) and \
        any(re.search(rf"(^|[^a-z]){re.escape(w)}([^a-z]|$)", txt) for w in STANDARD_ITEM_WORDS)

def image_search_cfg():
    """Mặc định 'free' = thư viện ddgs (tìm ảnh qua máy tìm kiếm công khai, MIỄN PHÍ, không cần khóa).
    Tùy chọn: secrets [image_search] provider = serpapi | brave + api_key; google (+ api_key, cx) chỉ cho tài khoản Google Custom Search
    CŨ – Google đã ngừng nhận khách mới (2026) và tắt hẳn 01/01/2027. Bing Search API chính thức đã đóng 11/08/2025."""
    try: c = dict(st.secrets.get("image_search", {})) if hasattr(st, "secrets") else {}
    except Exception: c = {}
    key = safe_str(c.get("api_key"))
    prov = (safe_str(c.get("provider")) or ("serpapi" if key else "free")).lower()
    return (prov if key or prov == "free" else "free"), key

def image_search(q, n=15):
    """Tìm ảnh. Trả về [{img, title, page, w, h}]. 'free' bị giới hạn tốc độ -> gọi cách nhau ~1-2 giây."""
    import httpx
    prov, key = image_search_cfg()
    if prov == "free":
        try: from ddgs import DDGS
        except ImportError: raise RuntimeError("Thiếu thư viện tìm ảnh miễn phí – chạy: pip install ddgs")
        # Bing (qua ddgs, miễn phí, không cần khóa) ra ảnh linh kiện tốt hơn hẳn DuckDuckGo (đo 24/10: 7/33 vs 0/33) -> Bing trước
        res = []
        for be in ("bing", "duckduckgo"):
            try:
                with DDGS() as d: res = list(d.images(q, max_results=n, backend=be))
            except Exception:
                if be == "duckduckgo": raise
            if res: break
        return [{"img": safe_str(x.get("image")), "title": safe_str(x.get("title")), "page": safe_str(x.get("url")),
                 "w": to_float(x.get("width")), "h": to_float(x.get("height"))} for x in res]
    if prov == "google":           # Google Programmable Search (JSON API): Google có ảnh Taobao / 1688 tốt hơn hẳn Bing (user 24/10)
        try: cx = safe_str(dict(st.secrets.get("image_search", {})).get("cx"))
        except Exception: cx = ""
        r = httpx.get("https://www.googleapis.com/customsearch/v1",
                      params={"key": key, "cx": cx, "q": q, "searchType": "image", "num": min(n, 10), "safe": "active"}, timeout=20)
        r.raise_for_status()
        return [{"img": safe_str(x.get("link")), "title": safe_str(x.get("title")), "page": safe_str((x.get("image") or {}).get("contextLink")),
                 "w": to_float((x.get("image") or {}).get("width")), "h": to_float((x.get("image") or {}).get("height"))}
                for x in r.json().get("items", [])]
    if prov == "brave":
        r = httpx.get("https://api.search.brave.com/res/v1/images/search", params={"q": q, "count": n, "safesearch": "strict"},
                      headers={"X-Subscription-Token": key, "Accept": "application/json"}, timeout=20)
        r.raise_for_status()
        return [{"img": safe_str((x.get("properties") or {}).get("url")), "title": safe_str(x.get("title")), "page": safe_str(x.get("url")),
                 "w": to_float((x.get("properties") or {}).get("width")), "h": to_float((x.get("properties") or {}).get("height"))}
                for x in r.json().get("results", [])][:n]
    r = httpx.get("https://serpapi.com/search.json", params={"engine": "google_images", "q": q, "api_key": key}, timeout=30)
    r.raise_for_status()
    return [{"img": safe_str(x.get("original")), "title": safe_str(x.get("title")), "page": safe_str(x.get("link")),
             "w": to_float(x.get("original_width")), "h": to_float(x.get("original_height"))} for x in r.json().get("images_results", [])][:n]

def _exact_token(pn, text):
    p = _pn_norm(pn)
    return any(_pn_norm(t) == p for t in re.split(r"[\s,;:|()\[\]{}_/?=&#+]+|\.(?=[A-Za-z]{2,4}\b)", str(text or "")) if t)

OFFTOPIC_IMG_WORDS = {
    "dvd", "bluray", "guitar", "bass", "piano", "music", "musical", "album", "vinyl", "song", "songs", "lyrics",
    "concert", "karaoke", "ukulele", "violin", "lesson", "lessons", "lick", "book", "books", "novel", "ebook", "paperback", "hardcover",
    "isbn", "magazine", "comic", "comics", "manga", "anime", "movie", "movies", "film", "films", "poster", "posters", "sticker", "stickers",
    "toy", "toys", "lego", "doll", "dolls", "figurine", "plush", "puzzle", "games", "gaming", "playstation", "xbox",
    "nintendo", "fishing", "lure", "lures", "bait", "hunting", "shirt", "tshirt", "dress", "shoe", "shoes", "sneaker",
    "sneakers", "jeans", "jacket", "hoodie", "fashion", "clothing", "apparel", "handbag", "wallet", "jewelry", "jewellery", "necklace",
    "earring", "earrings", "bracelet", "perfume", "cosmetic", "cosmetics", "makeup", "lipstick", "skincare", "shampoo", "recipe",
    "recipes", "snack", "wine", "beer", "coffee", "candy", "aquarium", "wedding",
    "bike", "bicycle", "golf", "tennis", "football", "soccer", "basketball", "yoga", "fitness", "tattoo", "wallpaper", "painting",
    "artwork", "craft", "crafts", "knitting", "sewing", "quilt", "pokemon", "tarot", "horoscope",
    "gold", "diamond", "gemstone", "gem", "sapphire", "ruby", "emerald", "restaurant", "cafe", "interior", "decor",
    "hotel", "travel", "realestate", "apartment", "furniture", "sofa", "mattress", "bedding", "kitchen", "cookware"}

OFFTOPIC_IMG_DOMAINS = ["music", "guitar", "dvd", "book", "imdb", "spotify", "discogs", "goodreads", "pinterest", "etsy", "fashion",
                        "shoe", "toy", "fishing", "tackle", "game", "steam", "wattpad", "fandom", "genius.com", "lyrics", "recipe",
                        "youtube", "tiktok", "instagram", "facebook"]

INDUSTRIAL_IMG_WORDS = {
    "automation", "industrial", "industry", "electric", "electrical", "electronic", "electronics", "pneumatic", "pneumatics",
    "hydraulic", "semiconductor", "wafer", "chip", "pcb", "smt", "cnc", "machine", "machinery", "spare", "parts", "part", "plc", "hmi",
    "servo", "motor", "drive", "driver", "inverter", "sensor", "encoder", "relay", "contactor", "breaker", "switch", "valve", "solenoid",
    "cylinder", "actuator", "gripper", "vacuum", "pump", "bearing", "linear", "guide", "rail", "ballscrew", "screw", "gear", "reducer",
    "gearbox", "coupling", "nozzle", "fitting", "regulator", "filter", "controller", "module", "power", "supply", "transformer", "cable",
    "connector", "terminal", "fiber", "laser", "photoelectric", "proximity", "camera", "vision", "robot", "spindle", "heater",
    "thermocouple", "probe", "gauge", "meter", "pressure", "flow", "temperature", "transistor", "diode", "capacitor", "resistor", "ic",
    "mosfet", "igbt", "thyristor", "fuse", "board", "unit", "amplifier", "timer", "counter", "stepping", "stepper", "brake", "clutch",
    "seal", "oring", "bushing", "shaft", "pulley", "belt", "chain", "sprocket", "tool", "tooling", "jig", "fixture", "mold", "mould",
    "equipment", "factory", "electrode", "magnet", "coil", "lamp", "led", "panel", "touch", "display", "datasheet", "catalog",
    "automatic", "plant", "mro", "component", "components", "assy", "assembly", "kit", "ac", "dc",
    # tiếng Nhật / Trung / Việt hay gặp trên trang bán linh kiện
    "モーター", "センサー", "センサ", "シリンダ", "シリンダー", "リレー", "電磁弁", "バルブ", "サーボ", "インバータ", "ドライバ", "ユニット",
    "部品", "制御", "工業", "産業", "機械", "ボールねじ", "ねじ", "リニアガイド", "空圧", "エアー", "電機", "電子", "基板", "ノズル", "吸着",
    "ヘッド", "機器", "装置", "工具", "ギア", "減速機", "エンコーダ", "フィルタ", "コネクタ", "ケーブル", "半導体", "ベアリング", "ポンプ", "スイッチ", "電源", "コントローラ", "传感器", "电机", "气缸", "继电器",
    "贴片机", "吸嘴", "过滤", "滤芯", "飞达", "螢光", "荧光", "配件", "富士", "松下", "雅马哈", "欧姆龙", "韩华",
    # hãng máy SMT / tự động hoá (tên hãng trên trang Taobao / NPP linh kiện)
    "fuji", "nxt", "panasonic", "yamaha", "hanwha", "juki", "omron", "smc", "keyence", "mitsubishi", "heller", "mpm", "dek",
    "electrovert", "koganei", "ckd", "festo", "sick", "autonics", "oriental", "yaskawa", "thk", "hiwin", "misumi",
    "电磁阀", "伺服", "变频器", "驱动器", "轴承", "开关", "电源", "控制器", "模块", "工业", "机械", "配件", "cam bien", "dong co", "linh kien",
    "thiet bi", "cong nghiep", "tu dong hoa"}

ITEM_TYPES = {   # loại: (từ nhận ra trong tên hàng – đã bỏ dấu, từ phải có trên trang nguồn)
    "belt": (["belt", "day curoa", "bang tai", "day dai", "curoa"], ["belt", "ベルト", "皮带", "同步带"]),
    "nozzle": (["nozzle", "voi hut", "voi phun", "dau hut"], ["nozzle", "ノズル", "吸嘴"]),
    "pad": (["vacuum pad", "vaccum pad", "vacum pad", "tool hut", "num hut", "num cao su", "giac hut", "suction cup", "suction pad"], ["pad", "vacuum", "suction", "吸盘", "パッド"]),
    "sensor": (["sensor", "cam bien"], ["sensor", "photoelectric", "proximity", "fiber", "switch", "autoswitch", "photomicrosensor", "amplifier", "センサ", "传感器", "光电", "开关"]),
    "filter": (["filter", "loc"], ["filter", "element", "フィルタ", "过滤", "滤芯", "滤"]),
    "spring": (["spring", "lo xo", "gas spring"], ["spring", "damper", "スプリング", "ばね", "弹簧"]),
    "valve": (["valve", "van dien tu", "van khi", "van"], ["valve", "solenoid", "バルブ", "電磁弁", "阀"]),
    "board": (["board", "ban mach", "bo mach", "pcb", "card"], ["board", "pcb", "card", "amp", "amplifier", "基板", "板卡", "主板", "电路板"]),
    "motor": (["motor", "dong co", "servo motor"], ["motor", "servo", "モーター", "モータ", "电机", "马达"]),
    "drive": (["driver", "servo drive", "amplifier", "servo amplifier", "driver unit"], ["drive", "driver", "amplifier", "servo", "ドライバ", "アンプ", "驱动"]),
    "cylinder": (["cylinder", "xi lanh", "xylanh"], ["cylinder", "シリンダ", "气缸"]),
    "screw": (["screw", "oc", "vit", "bulong", "bolt"], ["screw", "bolt", "ねじ", "ネジ", "螺丝", "螺钉"]),
    "pulley": (["pulley", "puly", "buli", "pully"], ["pulley", "プーリ", "皮带轮", "带轮"]),
    "relay": (["relay", "ro le"], ["relay", "リレー", "继电器"]),
    "battery": (["battery", "pin nuoi", "pin lithium", "pin"], ["battery", "lithium", "バッテリ", "电池"]),
    "pump": (["pump", "bom"], ["pump", "ポンプ", "泵"]),
    "bearing": (["bearing", "vong bi", "bac dan"], ["bearing", "ベアリング", "轴承"]),
    "switch": (["button", "nut nhan", "cong tac", "switch"], ["switch", "button", "スイッチ", "开关", "按钮"]),
    "memory": (["memory", "bo nho", "ram"], ["memory", "ram", "ddr", "dimm", "内存"]),
    "feeder": (["feeder", "bo cap linh kien"], ["feeder", "フィーダ", "飞达", "供料器"]),
    "cable": (["cable", "day cap", "day dien"], ["cable", "harness", "ケーブル", "电缆", "线"]),
    "rail": (["lm guide", "linear guide", "sliding rail", "slide rail", "guide rail", "rail", "ray truot", "thanh truot", "thanh ray", "con truot"],
             ["guide", "rail", "linear", "slide", "ガイド", "导轨", "滑轨"]),
    "seal": (["packing", "gasket", "seal", "oring", "o ring", "gioang", "ron"], ["packing", "gasket", "seal", "oring", "パッキン", "シール", "密封", "垫片"]),
}

IMG_DOC_RE = re.compile(r"(?i)\b(?:datasheet|data\s*sheet|manual|instruction|user\s*guide|\.pdf)\b|\.pdf(?:$|[?#\s])")

def row_item_types(row):
    """Loại hàng nhận ra từ tên hàng / specs (bỏ dấu): {'belt', 'sensor', …}."""
    t = " " + " ".join(norm_key(w) for w in re.split(r"[\s,;:()\[\]/.|\-]+", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))) + " "
    return {k for k, (vi, _) in ITEM_TYPES.items() if any(f" {w} " in t for w in vi)}

def page_types(x):
    """Loại hàng mà trang nguồn nhắc tới (tiêu đề + đường dẫn)."""
    low = f"{x.get('title', '')} {x.get('page', '')}".lower()
    words = set(re.findall(r"[a-z]+", low))
    return {k for k, (_, en) in ITEM_TYPES.items() if any((w in words) if w.isascii() else (w in low) for w in en)}

def _img_dom(page): return (re.findall(r"https?://([^/]+)", str(page or "")) or [""])[0].lower()

def img_page_on_topic(x, context=()):
    """Trang nguồn thuộc chuyên ngành máy móc – kỹ thuật – bán dẫn? Loại trang chủ đề khác (trừ khi hàng tự nhắc từ đó);
    phải có web hãng / NPP, hoặc từ khóa công nghiệp, hoặc tên hãng của hàng trong tiêu đề / đường dẫn."""
    blob = f"{x.get('title', '')} {x.get('page', '')}"
    low = blob.lower()
    words = set(re.findall(r"[a-z]+", low))
    dom = _img_dom(x.get("page"))
    ctx = {str(c).lower() for c in context}
    if (words & OFFTOPIC_IMG_WORDS) - ctx: return False
    if any(d in dom for d in OFFTOPIC_IMG_DOMAINS) and not any(d in dom for d in OFFICIAL_IMG_DOMAINS): return False
    if any(d in dom for d in OFFICIAL_IMG_DOMAINS): return True
    if words & INDUSTRIAL_IMG_WORDS or any(w in low for w in INDUSTRIAL_IMG_WORDS if not w.isascii() or " " in w): return True
    return bool((ctx - GENERIC_IMG_WORDS) & words)

def rank_images(pn, results, others=(), context=(), types=()):
    """Các ảnh KHỚP ĐÚNG MÃ (mã là 1 từ trong tiêu đề hoặc đường dẫn trang), ảnh ≥ 300px; xếp: web hãng > mã trong tiêu đề > ảnh to.
    Mã ngắn (< STRONG_PN_LEN): trang phải có thêm 1 mã khác của hàng (others) hoặc 1 từ khóa của hàng (context, vd tên hãng).
    Mọi trang phải đúng chuyên ngành máy móc / kỹ thuật / bán dẫn (img_page_on_topic)."""
    ok = []
    weak = len(_pn_norm(pn)) < STRONG_PN_LEN
    allp = list(dict.fromkeys([pn] + [o for o in others if o]))
    for x in results:
        if not x.get("img", "").startswith("http"): continue
        blob = f"{x.get('title', '')} {x.get('page', '')}"
        if not (_exact_token(pn, x.get("title")) or _exact_token(pn, x.get("page"))): continue
        if not img_page_on_topic(x, context): continue
        if types:                                                   # loại hàng: mã ngắn phải khớp loại; mã dài không được trái loại
            pt = page_types(x)
            if weak and not (pt & set(types)): continue             # web hãng cũng vậy (24/10: 'BELT NPM-W2' -> trang MÁY NPM-W2 của Panasonic)
            if pt and not (pt & set(types)): continue
        if IMG_DOC_RE.search(f"{x.get('title', '')} {x.get('page', '')}"): continue    # trang tài liệu (datasheet / manual / pdf) -> không phải ảnh SP
        # Hàng có nhiều mã (mã chính + mã phụ): trang phải chứa ĐỦ TẤT CẢ các mã, khớp tuyệt đối (user 24/10)
        if len({_pn_norm(o) for o in allp}) >= 2 and not all(_exact_token(o, blob) for o in allp): continue
        if weak and len(allp) < 2:                                  # 1 mã ngắn: phải có thêm tên hãng của hàng, hoặc trang của HÃNG / NPP lớn
            words = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", blob)}
            dom0 = (re.findall(r"https?://([^/]+)", x.get("page", "")) or [""])[0].lower()
            if not ((set(context) - GENERIC_IMG_WORDS) & words or any(d in dom0 for d in OFFICIAL_IMG_DOMAINS)): continue
        if (x.get("w") and x["w"] < 300) or (x.get("h") and x["h"] < 300): continue
        dom = (re.findall(r"https?://([^/]+)", x.get("page", "")) or [""])[0].lower()
        ok.append(((3 if any(d in dom for d in OFFICIAL_IMG_DOMAINS) else 0) + (1 if _exact_token(pn, x.get("title")) else 0)
                   + min((x.get("w") or 0), 2000) / 2000, x))
    return [x for _, x in sorted(ok, key=lambda t: -t[0])]

def pick_image(pn, results, others=(), context=(), types=()):
    """Ảnh tốt nhất khớp đúng mã (kèm 'alts' = ảnh dự phòng khi trang chặn tải ảnh) hoặc None."""
    r = rank_images(pn, results, others, context, types)
    return dict(r[0], alts=[a["img"] for a in r[1:4]]) if r else None

GENERIC_IMG_WORDS = {w for p in STANDARD_ITEM_WORDS for w in p.split()} | {
    "handle", "sensor", "motor", "switch", "valve", "cylinder", "bearing", "module", "filter", "cable", "plastic", "rubber", "spare",
    "part", "parts", "replacement", "repair", "service", "with", "type", "model", "size", "relay", "safety", "power", "supply", "electric",
    "electronic", "industrial", "original", "used", "japan", "china", "coil", "pump", "belt", "nozzle", "vacuum", "ring", "seal",
    "connector", "board", "card", "controller", "amplifier", "unit", "assy", "assembly", "kit", "set", "pack", "black", "white", "blue",
    "green", "yellow", "steel", "metal", "brass", "copper", "glass", "machine", "spring", "screw", "bolt", "washer", "gear", "shaft",
    "copy", "tool", "head", "base", "cover", "plate", "holder", "block", "button", "lamp", "light", "heater", "fuse", "breaker", "camera"}

def image_queries(row, cust_codes_all=None):
    """Câu tìm ảnh, giống người tìm Google: (1) ghép các mã của hàng, (2) mã dài nhất + tên hãng, (3) từng mã (tối đa 3 câu),
    (4) dự phòng '<mã> 淘宝' (chỉ chạy khi 3 câu đầu không ra ảnh đúng)."""
    pns = row_part_numbers(row, cust_codes_all)
    if not pns: return []
    brand = [w for w in re.findall(r"(?<![^\W\d_])[A-Za-z]{4,}(?![^\W\d_])", " ".join(safe_str(row.get(c)) for c in ("item_name", "specs")))
             if w.lower() not in GENERIC_IMG_WORDS]
    qs = []
    if len(pns) >= 2: qs.append(" ".join(pns[:3]))
    if brand: qs.append(f"{pns[0]} {brand[0]}")
    qs += pns[:2]
    # Câu dự phòng (user 24/10: tìm kèm Taobao): '<mã> 淘宝' kéo về trang Taobao / 1688 / JD / NPP linh kiện TQ.
    # 'taobao' viết Latin ra toàn rác (Taobao chặn máy tìm kiếm) -> dùng chữ Trung. Kết quả vẫn qua đủ luật khớp mã / chuyên ngành / loại hàng.
    return list(dict.fromkeys(qs))[:3] + [f"{pns[0]} 淘宝"]

def loose_image_candidates(row, results, n=4):
    """GỢI Ý CHỌN TAY (không bao giờ tự gắn): trang đúng chuyên ngành + đúng LOẠI hàng nhưng tiêu đề không có mã
    (vd Taobao 'FUJI H24頭螢光圈' – Google khớp mã trong nội dung trang). Người dùng nhìn ảnh rồi tự tick."""
    typ, ctx, out, seen = row_item_types(row), row_context_words(row), [], set()
    for x in results:
        if not x.get("img", "").startswith("http") or x["img"] in seen: continue
        if (x.get("w") and x["w"] < 300) or (x.get("h") and x["h"] < 300): continue
        if not img_page_on_topic(x, ctx) or IMG_DOC_RE.search(f"{x.get('title', '')} {x.get('page', '')}"): continue
        if typ and not (page_types(x) & typ): continue
        seen.add(x["img"]); out.append(x)
        if len(out) >= n: break
    return out

def find_item_image(row, search, delay=0.0, cust_codes_all=None, collect=None):
    """Tìm ảnh cho 1 dòng kho: thử lần lượt các câu tìm; mỗi kết quả phải KHỚP ĐÚNG MÃ (mã ngắn cần thêm bằng chứng).
    Trả hit (có 'pn') hoặc None. Lỗi máy tìm kiếm -> ném lỗi cho bên gọi (dừng vòng, thử lại sau).
    collect: list nhận mọi kết quả đã thấy (để gợi ý chọn tay khi không có ảnh chắc chắn)."""
    pns, ctx, typ = row_part_numbers(row, cust_codes_all), row_context_words(row), row_item_types(row)
    for q in image_queries(row, cust_codes_all):
        res = search(q) or []
        if collect is not None: collect.extend(res)
        if delay: time.sleep(delay)
        for pn in pns:
            hit = pick_image(pn, res, pns, ctx, typ)
            if hit: hit["pn"] = pn; hit["query"] = q; return hit
    return None

def fetch_image_jpeg(url, max_side=1200):
    """Tải ảnh (≤ 8 MB, đúng loại ảnh), chuyển JPEG nét (cạnh dài ≤ 1200px). Ảnh quá nhỏ (< 250px) → None."""
    import httpx
    from PIL import Image as _Image
    if not str(url).lower().startswith(("http://", "https://")): return None
    with httpx.stream("GET", url, timeout=20, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (CRM image fetch)"}) as r:
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"): return None
        data = b""
        for chunk in r.iter_bytes():
            data += chunk
            if len(data) > 8_000_000: return None
    im = _Image.open(io.BytesIO(data)); im.load()
    if min(im.size) < 250: return None
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = _Image.new("RGB", im.size, (255, 255, 255)); bg.paste(im, mask=im.split()[-1]); im = bg
    else: im = im.convert("RGB")
    im.thumbnail((max_side, max_side))
    out = io.BytesIO(); im.save(out, "JPEG", quality=90); return out.getvalue()

def item_image_name(row, pn=""):
    """Tên file ảnh = MÃ HÀNG (part) - SPECS -> trên Google Drive gõ part hoặc specs là tìm ra ảnh. Vd 'MR-J4-20A - Dong co MR-J4-20A.jpg'."""
    pn = safe_str(pn) or (row_part_numbers(row) or [""])[0]
    specs = safe_str(row.get("specs")) or safe_str(row.get("item_name")) or safe_str(row.get("item_code"))
    name = " - ".join(x for x in dict.fromkeys([pn, specs]) if x) or f"ITEM {row.get('id')}"
    return re.sub(r"\s+", " ", re.sub(r'[\\/*?:"<>|\r\n\t]+', " ", name)).strip()[:120] + ".jpg"

_NULL_STR = frozenset(("nan", "none", "null", "nat", ""))

def safe_str(val):
    if val is None: return ""
    s = (val if val.__class__ is str else str(val)).strip()
    if len(s) <= 4 and s.lower() in _NULL_STR: return ""
    return s

def parse_number(val, default=0.0):
    """Đọc số theo cách người Việt gõ: '500.000' = 500 nghìn, '1.234.567,5', '12,5' = 12.5, '1,000' = 1000,
    '500k', '1,5tr', '2 tỷ', '10 pcs', '¥1,200', '(5,000)' = -5000. Số thật (int/float) giữ nguyên."""
    if val is None: return default
    if isinstance(val, bool): return float(val)
    if isinstance(val, (int, float, np.integer, np.floating)):
        f = float(val); return default if (f != f or f in (float("inf"), float("-inf"))) else f
    s = str(val).strip().lower()
    if not s or s in ("nan", "none", "null", "-", "n/a"): return default
    m = re.search(r"([-(]?)\s*(\d[\d.,\s]*\d|\d)\s*(k|nghìn|ngàn|tr|triệu|trieu|tỷ|ty)?(?![a-zà-ỹ])", s)
    if not m: return default
    neg = m.group(1) in ("-", "("); ns = re.sub(r"\s", "", m.group(2)); suf = m.group(3) or ""
    if "." in ns and "," in ns:          # dấu xuất hiện sau cùng là dấu thập phân
        dec = "." if ns.rfind(".") > ns.rfind(",") else ","
        ns = ns.replace("," if dec == "." else ".", "").replace(",", ".")
    elif "," in ns:
        ns = ns.replace(",", "") if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", ns) else ns.replace(",", ".")
    elif "." in ns:
        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", ns): ns = ns.replace(".", "")   # 500.000 / 1.234.567
    try: f = float(ns)
    except ValueError:
        try: f = float(ns.replace(".", "", ns.count(".") - 1))
        except ValueError: return default
    f *= {"k": 1e3, "nghìn": 1e3, "ngàn": 1e3, "tr": 1e6, "triệu": 1e6, "trieu": 1e6, "tỷ": 1e9, "ty": 1e9}.get(suf, 1)
    return -f if neg else f

def to_float(val):
    return parse_number(val, 0.0)

_NORM_KEY_MEMO = {}

def norm_key(val):
    """Khóa so khớp: bỏ dấu tiếng Việt, chữ thường, chỉ giữ a-z0-9 ('Dây quay-01' == 'day quay 01')."""
    raw = safe_str(val); out = _NORM_KEY_MEMO.get(raw)
    if out is None:
        import unicodedata
        s = raw.lower().replace("đ", "d")
        s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
        out = re.sub(r"[^a-z0-9]", "", s)
        if len(_NORM_KEY_MEMO) < 200_000: _NORM_KEY_MEMO[raw] = out
    return out

