"""Carry-out OCR independent of quotation/price parsing."""
import re
import math
import unicodedata
from datetime import date
from difflib import SequenceMatcher


def normalize(value):
    text = unicodedata.normalize('NFKD', str(value).lower()).replace('đ', 'd')
    return ''.join(c for c in text if c.isalnum() and not unicodedata.combining(c))


HEADERS = {k: {normalize(x) for x in v.split('|')} for k, v in {
    'item_name': 'Name|Item name|Item description|Description|Product name|Tên|Tên hàng|Tên sản phẩm|Tên thiết bị|品名|产品名称|物料名称|名称|设备名称|货物名称|品名名称',
    'qty': 'Qty|Q’ty|Quantity|SL|Số lượng|数量|数目|件数|数量pcs',
    'serial_no': 'Serial|Serial no|Serial number|S/N|SN|Số serial|Số sê ri|Số máy|序列号|序号编码|机身号|出厂编号|序列號',
    'specs': 'Specs|Specification|Specifications|Model|Model no|Part number|P/N|PN|Part no|Quy cách|Thông số|Mã hàng|Mã sản phẩm|型号|规格|规格型号|料号|物料编码|型號|規格',
}.items()}
HEADERS['item_name'].update({'tenhanghoa','tenhanghea'})
HEADERS['qty'].update({'6lugng','solugng','selugng'})
HEADERS['serial_no'].add('serialt')
HEADERS['unit'] = {normalize(x) for x in ('Unit','UOM','Đơn vị','ĐVT','单位','Bon vi')}


def extract_deadline(lines):
    labels = ('ngaycamketho antra','hạn trả khách','ngày phải trả','ngày cam kết hoàn trả','return due date','committed return date','expected return date','return deadline','归还日期','承诺归还日期','返还日期','预计归还日期')
    keys = [normalize(x) for x in labels]
    found = set()
    for i, line in enumerate(lines):
        key = normalize(line)
        if not any(k in key or SequenceMatcher(None,k,key).ratio() >= .84 for k in keys):
            continue
        for text in lines[i:i+2]:
            for a,b,c in re.findall(r'(?<!\d)(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})(?!\d)',text):
                try: found.add(date(int(a),int(b),int(c)))
                except ValueError: pass
            for a,b,c in re.findall(r'\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b',text):
                try: found.add(date(int(c),int(b),int(a)))
                except ValueError: pass
    return next(iter(found)) if len(found)==1 else None


def _sparse_table_once(image, lang):
    """Recover table from full-page photos with sparse OCR and slanted rows."""
    import pytesseract
    from PIL import ImageOps
    from collections import defaultdict
    d=pytesseract.image_to_data(image,lang=lang,config='--psm 11',output_type=pytesseract.Output.DICT)
    groups=defaultdict(list)
    for i,t in enumerate(d['text']):
        if str(t).strip(): groups[(d['block_num'][i],d['par_num'][i],d['line_num'][i])].append(i)
    lines=[]
    for ids in groups.values():
        x0=min(d['left'][i] for i in ids); y0=min(d['top'][i] for i in ids)
        x1=max(d['left'][i]+d['width'][i] for i in ids); y1=max(d['top'][i]+d['height'][i] for i in ids)
        lines.append(dict(t=' '.join(d['text'][i] for i in ids),x=(x0+x1)/2,y=(y0+y1)/2,h=y1-y0,box=(x0,y0,x1,y1)))
    # Dates must be tied to an explicit label, not workflow history timestamps.
    deadline=extract_deadline([r['t'] for r in lines])
    if deadline is None:
        for r in lines:
            below=sorted((v for v in lines if 0<v['y']-r['y']<4*r['h'] and abs(v['box'][0]-r['box'][0])<2*r['h']),key=lambda v:v['y'])
            deadline=extract_deadline([r['t']]+[v['t'] for v in below[:1]])
            if deadline: break
    def field(t):
        norm=normalize(t)
        for f,keys in HEADERS.items():
            if norm in keys or (f=='specs' and norm.startswith(('quycach','quycech','specification'))):return f
        return None
    # Sparse OCR sometimes joins adjacent header cells in one line.
    for ids in groups.values():
        for j,i in enumerate(ids):
            for end in range(j+1,min(len(ids),j+4)+1):
                subset=ids[j:end]; t=' '.join(d['text'][k] for k in subset)
                if not field(t):continue
                x0=min(d['left'][k] for k in subset); y0=min(d['top'][k] for k in subset)
                x1=max(d['left'][k]+d['width'][k] for k in subset); y1=max(d['top'][k]+d['height'][k] for k in subset)
                if not any(r['box']==(x0,y0,x1,y1) for r in lines):lines.append(dict(t=t,x=(x0+x1)/2,y=(y0+y1)/2,h=y1-y0,box=(x0,y0,x1,y1),header_only=True))
    anchors=[r for r in lines if field(r['t'])=='item_name']
    for anchor in anchors:
        h=max(anchor['h'],8); hdr={'item_name':anchor}
        for r in sorted(lines,key=lambda r:abs(r['y']-anchor['y'])):
            f=field(r['t'])
            if f and f not in hdr and abs(r['y']-anchor['y'])<4*h:hdr[f]=r
        if 'qty' not in hdr or not ('serial_no' in hdr or 'specs' in hdr):continue
        a,b=hdr['item_name'],hdr['qty']; slope=(b['y']-a['y'])/(b['x']-a['x']) if b['x']!=a['x'] else 0
        if abs(slope)>.15:continue
        y=lambda r:r['y']-slope*(r['x']-a['x'])
        hy=y(a); columns=sorted(hdr,key=lambda f:hdr[f]['x'])
        # Nearest column center, with generous bounds around outer columns only.
        def col(r):return min(columns,key=lambda f:abs(r['x']-hdr[f]['x']))
        # Anchor on item names rather than qty: a damaged digit must not drop a row.
        qtys=sorted([r for r in lines if not r.get('header_only') and col(r)=='item_name' and y(r)>hy+h and any(ch.isalpha() for ch in r['t'])],key=y)
        out=[]; last=hy
        for q in qtys:
            if y(q)-last>max(8*h,100):break
            row={f:'' for f in HEADERS}; row['qty']=None; evidence={'item_name':[q]}
            for r in lines:
                if r.get('header_only') or abs(y(r)-y(q))>1.2*h or r is q:continue
                f=col(r)
                if f=='qty' or abs(r['x']-hdr[f]['x'])>max(8*h,100):continue
                if r['x']<min(v['x'] for v in hdr.values())-4*h:continue
                if r['x']>max(v['x'] for v in hdr.values())+3*h:continue
                evidence.setdefault(f,[]).append(r)
            for f,rs in evidence.items(): row[f]=' '.join(r['t'] for r in sorted(rs,key=lambda r:r['x']))
            if not row['item_name'] or not(row['serial_no'] or row['specs']):break
            # Read quantity again in the column cell, without inferring a default.
            cx=b['x']; cy=y(q)+slope*(cx-a['x']); half=max(h*1.4,18)
            cell=ImageOps.autocontrast(image.crop((int(max(0,cx-half)),int(max(0,cy-h*0.8)),int(min(image.width,cx+half)),int(min(image.height,cy+h*0.8)))).convert('L'))
            cell=cell.resize((cell.width*5,cell.height*5))
            qt=pytesseract.image_to_string(cell,lang='eng',config='--psm 7 -c tessedit_char_whitelist=0123456789.,').strip()
            if re.fullmatch(r'\d+(?:[.,]\d{1,2})?',qt) and valid_quantity(qt.replace(',','.')):row['qty']=float(qt.replace(',','.'))
            if row['qty'] is None:
                raw=[r for r in lines if not r.get('header_only') and col(r)=='qty' and abs(r['x']-cx)<half and abs(y(r)-y(q))<=h and re.fullmatch(r'\d+(?:[.,]\d{1,2})?',r['t'])]
                if len(raw)==1 and valid_quantity(raw[0]['t'].replace(',','.')):row['qty']=float(raw[0]['t'].replace(',','.'))
            # Re-read serial crops; disagreement is explicit, not silently corrected.
            for f in ('serial_no','item_name'):
                rs=evidence.get(f,[])
                if not rs:continue
                x0=min(r['box'][0] for r in rs);y0=min(r['box'][1] for r in rs);x1=max(r['box'][2] for r in rs);y1=max(r['box'][3] for r in rs)
                c=ImageOps.autocontrast(image.crop((max(0,x0-4),max(0,y0-4),min(image.width,x1+4),min(image.height,y1+4))).convert('L'))
                c=c.resize((c.width*4,c.height*4))
                candidates=[pytesseract.image_to_string(c.rotate(angle,expand=True,fillcolor=255),lang='eng' if f=='serial_no' else lang,config='--psm 7').strip() for angle in (0,2,-2)]
                if f=='serial_no':
                    tight=ImageOps.autocontrast(image.crop((max(0,x0-3),max(0,y0-3),min(image.width,x1+3),min(image.height,y1+3))).convert('L'))
                    tight=tight.resize((tight.width*8,tight.height*8))
                    candidates.append(pytesseract.image_to_string(tight.rotate(2,expand=True,fillcolor=255),lang='eng',config='--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/').strip())
                candidates=[t for t in candidates if t]
                if candidates:
                    row[f]=max(candidates,key=candidates.count)
                    if f=='serial_no' and (len(set(candidates))>1 or row[f].startswith(('0','O','D'))):row['ocr_warning']='Kiểm tra serial: '+' / '.join(dict.fromkeys(candidates))
            row['return_due_on']=deadline.isoformat() if deadline else ''
            out.append(row);last=y(q)
        if out:return out
    return []


def sparse_table(image, lang):
    rows = _sparse_table_once(image, lang)
    if lang == 'eng' or (rows and all(valid_quantity(r.get('qty')) for r in rows)):
        return rows
    # Mixed language OCR can corrupt Latin headers; retry English independently.
    other = _sparse_table_once(image, 'eng')
    score = lambda rs: (sum(valid_quantity(r.get('qty')) for r in rs), len(rs))
    return other if score(other) > score(rows) else rows


def parse_grid(grid):
    """Read explicit headings only; never invent quantity or split serials."""
    rows, mapping = [], None
    for cells in grid:
        cells = [str(c).strip() for c in cells]
        found = {}
        for i, cell in enumerate(cells):
            for field, names in HEADERS.items():
                if any(normalize(part) in names for part in [cell, *re.split(r'[/()\n]', cell)]) and field not in found:
                    found[field] = i
        if 'item_name' in found and 'qty' in found and ('serial_no' in found or 'specs' in found):
            mapping = found
            continue
        if mapping is None:
            continue
        row = {f: cells[mapping[f]] if f in mapping and mapping[f] < len(cells) else '' for f in HEADERS}
        if not any(row.values()):
            continue
        if normalize(row['item_name']) in {'total', 'subtotal', 'tong', 'tongcong', '合计', '总计', '合計'}:
            break
        q = row['qty'].strip()
        # Preserve ambiguity of thousands separators; user verifies before saving.
        row['qty'] = float(q.replace(',', '.')) if re.fullmatch(r'\d+(?:[.,]\d{1,2})?', q) else None
        rows.append(row)
    return rows


def valid_quantity(value):
    try:
        return math.isfinite(float(value)) and float(value) > 0
    except (TypeError, ValueError):
        return False
