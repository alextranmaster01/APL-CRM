"""01/12: Item name song ngữ ở Báo giá – dòng trên tiếng Việt, dòng dưới tiếng Anh.
Không dùng dịch vụ trả phí. Nguồn tên tiếng Anh theo thứ tự:
 1) cùng mã hàng đã có tên tiếng Anh (Kho / Lịch sử BG, kiểu 'Cảm biến. Sensor', 'Cảm biến/Sensor' hoặc 2 dòng)
 2) English name for customs (bảng gốc crm_customs_names)
 3) học từ dữ liệu công ty: cụm tiếng Việt đầu tên -> tiếng Anh đã từng ghi
 4) từ điển sẵn ngành tự động hoá / SMT / bán dẫn.
Chỉ thêm khi ô chưa có tiếng Anh, không ghi đè."""
import re, unicodedata
from collections import Counter

_VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
_EN = re.compile(r"[A-Za-z]{3,}")
_SEP = re.compile(r"\s*(?:\.\s+|\.(?=[A-Za-z])|\s*/\s*|\s+-\s+|\s*\|\s*)")


def has_vi(s):
    return bool(_VI.search(s or ""))


def _key(s):
    """Chữ thường, giữ dấu, bỏ ký tự lạ: khoá tra cụm tiếng Việt / mã hàng."""
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", (s or "").lower())))


def split_bi(name):
    """'Cảm biến quang. Sensor' / 'Cảm biến/Sensor' / 2 dòng -> ('Cảm biến quang', 'Sensor'). Không có tiếng Anh -> (name, '')."""
    name = (name or "").strip()
    lines = [x.strip() for x in name.splitlines() if x.strip()]
    if len(lines) > 1:
        vi = [x for x in lines if has_vi(x)]; en = [x for x in lines if not has_vi(x) and re.search(r"[A-Za-z]{3}", x)]
        if vi and en: return " ".join(vi), " ".join(en).strip(" ()")
        return name, ""
    parts = [p.strip(" .,") for p in _SEP.split(name) if p.strip(" .,")]
    vi = [p for p in parts if has_vi(p)]; en = [p for p in parts if not has_vi(p) and _EN.search(p)]
    if len(parts) > 1 and vi and en and len(vi) + len(en) == len(parts):
        return " ".join(vi), " / ".join(en)
    par = [x for x in re.findall(r"\(([^()]*)\)", name) if not has_vi(x) and len(_EN.findall(x)) >= 2]
    if has_vi(name) and par:                                            # 'Van tiết lưu (Throttle valve D4)'
        return name, par[0].strip()
    return name, ""


# Cụm đầu tên (giữ dấu, chữ thường) -> tiếng Anh. Thêm/sửa ở đây là đủ, cụm dài khớp trước. Giữ dấu để 'đầu' (head) ≠ 'dầu' (oil).
GLOSSARY = {
    "cảm biến quang": "Photoelectric sensor", "cảm biến tiệm cận": "Proximity sensor", "cảm biến nhiệt độ": "Temperature sensor",
    "cảm biến áp suất": "Pressure sensor", "cảm biến mức": "Level sensor", "cảm biến lưu lượng": "Flow sensor",
    "cảm biến độ ẩm": "Humidity sensor", "cảm biến sợi quang": "Fiber optic sensor", "cảm biến từ": "Magnetic sensor", "cảm biến": "Sensor",
    "bộ khuếch đại sợi quang": "Fiber amplifier", "bộ khuếch đại": "Amplifier", "sợi quang": "Optical fiber",
    "van điện từ": "Solenoid valve", "van tiết lưu": "Flow control valve", "van một chiều": "Check valve", "van an toàn": "Safety valve",
    "van khí nén": "Pneumatic valve", "van bi": "Ball valve", "van": "Valve",
    "xi lanh khí nén": "Pneumatic cylinder", "xi lanh khí": "Pneumatic cylinder", "xi lanh": "Cylinder", "xylanh": "Cylinder",
    "động cơ bước": "Stepping motor", "động cơ servo": "Servo motor", "động cơ giảm tốc": "Gear motor", "động cơ quạt": "Fan motor", "động cơ": "Motor",
    "hộp số": "Gearbox", "hộp giảm tốc": "Gear reducer", "biến tần": "Inverter", "bộ điều khiển servo": "Servo driver",
    "bộ điều khiển nhiệt độ": "Temperature controller", "bộ điều khiển": "Controller",
    "bản mạch điều khiển": "Control board", "bo mạch điều khiển": "Control board", "bảng mạch điều khiển": "Control board",
    "bản mạch nguồn": "Power board", "bo mạch nguồn": "Power board", "bản mạch": "PCB board", "bo mạch": "PCB board", "bảng mạch": "PCB board",
    "vi mạch": "Integrated circuit", "bộ nguồn": "Power supply", "bộ chuyển đổi nguồn": "Power adapter", "bộ chuyển đổi": "Converter",
    "nguồn": "Power supply", "ắc quy": "Battery", "pin": "Battery",
    "rơ le an toàn": "Safety relay", "rơ le nhiệt": "Thermal relay", "rơ le": "Relay", "rơle": "Relay", "khởi động từ": "Contactor",
    "cầu dao": "Circuit breaker", "aptomat": "Circuit breaker", "cầu chì": "Fuse", "công tắc hành trình": "Limit switch",
    "công tắc": "Switch", "nút nhấn": "Push button", "nút dừng khẩn cấp": "Emergency stop button", "đèn báo": "Indicator lamp",
    "đèn tháp": "Signal tower", "đèn chiếu sáng": "Lighting", "đèn": "Lamp", "màn hình cảm ứng": "Touch panel", "màn hình": "Display",
    "đồng hồ đo áp suất": "Pressure gauge", "đồng hồ vạn năng": "Multimeter", "đồng hồ": "Gauge",
    "vòng bi": "Bearing", "bạc đạn": "Bearing", "ổ bi": "Bearing", "gối đỡ": "Bearing housing",
    "trục vít me bi": "Ball screw", "trục vít": "Ball screw", "trục xoắn": "Ball screw", "trục dẫn hướng": "Linear guide shaft",
    "ray dẫn hướng": "Linear guide", "thanh trượt": "Linear guide", "con trượt": "Slider block", "thanh dẫn hướng": "Guide rail",
    "trục truyền chuyển động": "Transmission shaft", "trục truyền động": "Transmission shaft", "trục": "Shaft", "khớp nối": "Coupling",
    "bánh răng": "Gear", "puly": "Pulley", "pu li": "Pulley", "dây curoa": "Timing belt", "dây đai băng tải": "Conveyor belt",
    "dây đai": "Belt", "dây belt": "Belt", "dây băng tải": "Conveyor belt", "băng tải": "Conveyor", "con lăn": "Roller", "bánh xe": "Wheel",
    "lò xo khí": "Gas spring", "lò xo": "Spring", "gioăng cao su": "Rubber gasket", "bộ gioăng": "Gasket kit", "gioăng": "Gasket",
    "zoăng": "Gasket", "phớt": "Oil seal", "vòng cao su": "O-ring", "vòng đệm cao su": "Rubber washer", "vòng đệm": "Washer",
    "miếng đệm": "Pad", "miếng chặn": "Stopper", "núm cao su": "Rubber pad", "cần gạt": "Lever",
    "ốc vít": "Screw", "ốc": "Screw", "vít": "Screw", "bu lông": "Bolt", "đai ốc": "Nut", "chốt": "Pin", "chân pin": "Pin",
    "kim test mạch": "Test probe", "kim test": "Test probe", "kim vệ sinh": "Cleaning needle", "kim": "Needle",
    "đầu hút linh kiện": "Pick-up nozzle", "đầu hút": "Nozzle", "vòi phun": "Nozzle", "đầu phun": "Nozzle",
    "đầu bôi keo": "Dispensing head", "đầu bơm keo": "Glue pump head", "bơm keo": "Glue pump", "bơm chân không": "Vacuum pump", "bơm": "Pump",
    "quạt lò": "Oven fan", "quạt tản nhiệt": "Cooling fan", "quạt làm mát": "Cooling fan", "quạt": "Fan",
    "bộ gia nhiệt": "Heater", "điện trở nhiệt": "Heater", "thanh nhiệt": "Heater",
    "điện trở": "Resistor", "tụ điện": "Capacitor", "cuộn cảm": "Inductor", "cuộn dây": "Coil", "biến áp": "Transformer", "biến dòng": "Current transformer",
    "dây cáp tín hiệu": "Signal cable", "dây cáp nguồn": "Power cable", "dây cáp": "Cable", "cáp": "Cable", "dây điện": "Wire",
    "dây hàn": "Solder wire", "đầu nối": "Connector", "giắc cắm": "Connector", "jack cắm": "Connector", "rắc cắm": "Connector",
    "cầu đấu": "Terminal block", "ống lọc khí": "Air filter", "lọc khí": "Air filter", "bộ lọc": "Filter", "lõi lọc": "Filter element",
    "ống hơi": "Air hose", "ống khí": "Air tube", "ống": "Tube", "đầu nối nhanh": "Quick fitting", "cút nối": "Fitting",
    "bộ điều áp": "Pressure regulator", "giác hút": "Vacuum pad", "lưỡi dao quét thiếc": "Squeegee blade", "lưỡi dao": "Blade",
    "dao cắt": "Cutter", "khay": "Tray", "giá đỡ": "Bracket", "thanh gá": "Bracket", "đồ gá": "Fixture", "khung": "Frame",
    "nắp đậy": "Cover", "nắp che": "Cover", "nắp": "Cover", "vỏ": "Housing", "tay nắm cửa": "Door handle", "tay nắm": "Handle", "bản lề": "Hinge",
    "bộ cấp liệu": "Feeder", "thanh dẫn": "Guide", "camera": "Camera", "ống kính": "Lens", "mô đun": "Module", "module": "Module",
    "thẻ nhớ": "Memory card", "ổ cứng": "Hard disk", "chuột": "Mouse", "bàn phím": "Keyboard", "máy tính": "Computer",
    "máy nén khí": "Air compressor", "máy cắt băng dính": "Tape cutter", "máy khò nhiệt": "Hot air station", "máy hàn": "Soldering station",
    "dầu bôi trơn": "Lubricant oil", "dầu": "Oil", "mỡ bôi trơn": "Grease", "mỡ": "Grease", "keo": "Adhesive",
    "kem thiếc": "Solder paste", "thiếc": "Solder", "cồn": "Alcohol", "bút cồn": "Alcohol pen", "băng dính": "Tape", "băng keo": "Tape",
    "găng tay chịu nhiệt": "Heat resistant gloves", "găng tay": "Gloves", "chổi vệ sinh": "Cleaning brush", "chổi": "Brush",
    "giấy lau": "Wiper paper", "cuộn lau": "Wiper roll", "khăn lau": "Wiper", "bộ dụng cụ": "Tool kit", "dụng cụ": "Tool",
    "cờ lê": "Wrench", "tua vít": "Screwdriver", "thiết bị": "Device", "linh kiện": "Component", "phụ kiện": "Accessory",
    "dịch vụ cài đặt": "Installation service", "dịch vụ bảo trì": "Maintenance service", "bảo trì": "Maintenance",
    "phí vận chuyển": "Shipping fee", "dịch vụ": "Service",
}
REPAIR = ("dịch vụ sửa chữa", "sửa chữa")


def _prefix_lookup(vi, table, min_words=1):
    k = _key(vi).split()
    for n in range(len(k), min_words - 1, -1):
        hit = table.get(" ".join(k[:n]))
        if hit: return hit, n
    return "", 0


def _codes_tail(vi, used_words):
    """Model/mã ngay sau cụm đã dịch (trước dấu phẩy / ngoặc đầu tiên): chữ + số không dấu, vd MR-J4 400W, H4218K."""
    head = re.split(r"[,;(]", vi, 1)[0]
    words = re.findall(r"\w+", unicodedata.normalize("NFC", head))
    rest = head.split()
    # bỏ đúng số từ đã dịch ở đầu (đếm theo từ chữ)
    out, seen = [], 0
    for w in rest:
        if seen < used_words: seen += len(re.findall(r"\w+", w)); continue
        t = w.strip(".,:;")
        if t and not has_vi(t) and re.search(r"\d", t) and re.search(r"[A-Za-z0-9]{2}", t): out.append(t)
    return " ".join(dict.fromkeys(out))


def learn_pairs(names):
    """Học từ tên đã có 2 thứ tiếng trong dữ liệu công ty: {cụm tiếng Việt (không dấu): tiếng Anh hay dùng nhất}."""
    c = {}
    for n in names:
        vi, en = split_bi(n)
        if en and has_vi(vi):
            c.setdefault(_key(vi), Counter())[en.strip()] += 1
    return {k: v.most_common(1)[0][0] for k, v in c.items() if k}


def _cap(s):
    return s[:1].upper() + s[1:] if s else s


def translate(vi, learned=None):
    """Tiếng Việt -> tiếng Anh: dữ liệu công ty (khớp cả cụm, rồi cụm đầu ≥2 từ) -> từ điển sẵn. Không dịch được -> ''."""
    learned = learned or {}
    k = _key(vi)
    for rp in REPAIR:
        if k.startswith(rp + " ") or k == rp:
            obj = translate(vi.split(None, len(rp.split()))[-1] if k != rp else "", learned) if k != rp else ""
            return f"Repair service for {obj[:1].lower() + obj[1:] if obj[1:2].islower() else obj}" if obj else "Repair service"
    hit, n = _prefix_lookup(vi, GLOSSARY, 1)                       # từ điển chuẩn trước (dữ liệu cũ có chỗ ghi lệch, vd 'van điện từ. cylinder')
    if not hit and k in learned: return _cap(learned[k])
    if not hit: hit, n = _prefix_lookup(vi, learned, 2)
    if not hit: return ""
    hit = _cap(hit)
    tail = _codes_tail(vi, n)
    return f"{hit} {tail}".strip() if tail and tail.lower() not in hit.lower() else hit


def bilingual(name, en):
    name, en = (name or "").strip(), (en or "").strip()
    return f"{name}\n{en}" if en and en.lower() not in name.lower() else name


def bilingual_fill(df, rows=(), customs_of=None, done=None, learned=None, by_code=None,
                   code_col="Item code", name_col="Item name", id_col="__row_id"):
    """Ô Item name chỉ có tiếng Việt (có mã hàng) -> thêm dòng tiếng Anh. Không ghi đè, mỗi dòng chỉ thêm 1 lần
    (done: tập __row_id đã xử lý -> người dùng xoá dòng tiếng Anh thì không tự thêm lại). Trả số dòng đã thêm."""
    if df is None or df.empty or name_col not in df.columns or code_col not in df.columns: return 0
    if learned is None or by_code is None:
        learned2, by_code2 = index_names(rows)
        learned = learned2 if learned is None else learned; by_code = by_code2 if by_code is None else by_code
    done = set() if done is None else done
    n = 0
    for i, r in enumerate(df.to_dict("records")):
        rid = str(r.get(id_col) or i)
        if rid in done: continue
        name, code = str(r.get(name_col) or "").strip(), str(r.get(code_col) or "").strip()
        if code.lower() in ("nan", "none"): code = ""
        if not name or not code or not has_vi(name): continue          # ô trống / đã tiếng Anh / không mã -> bỏ (khoá item theo tên)
        done.add(rid)
        vi, en = split_bi(name)
        if en: continue                                                 # đã song ngữ
        en = by_code.get(_key(code)) or (customs_of(code, name) if customs_of else "") or translate(vi, learned)
        if en and not has_vi(en):
            df.at[df.index[i], name_col] = bilingual(name, en); n += 1
    return n


def index_names(rows):
    """rows: [{'item_code' | 'sku','item_name'}] từ Kho (crm_purchases) / Lịch sử BG / Master (crm_items) -> (cụm đã học, {mã: tiếng Anh})."""
    names, by_code = [], {}
    for r in rows or ():
        nm = str(r.get("item_name") or ""); names.append(nm)
        en = split_bi(nm)[1]
        k = _key(str(r.get("item_code") or r.get("sku") or ""))
        if en and k and k not in by_code: by_code[k] = en
    return learn_pairs(names), by_code
