"""Read-only tariff preview. Never writes ERP records or calculates landed cost."""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from collections import defaultdict
from io import BytesIO
from zipfile import ZipFile

SOURCE_VERSION = "2026-04-05"
SOURCE_SHA256 = "2b55f20eed3f913ed4952a339f19629edbc50aab5efab4913f0012edeed0418f"
MAX_BYTES = 40 * 1024 * 1024
MAX_UNPACKED = 650 * 1024 * 1024


def hs8(value):
    if not isinstance(value, str):
        return None  # avoid inventing lost leading zeros
    value = value.strip()
    if not re.fullmatch(r"\d{8}|\d{4}\.\d{2}\.\d{2}", value):
        return None
    return value.replace(".", "")


def raw(value):
    return "" if value is None else str(value).strip()


def rate(value):
    s = raw(value).replace(",", ".")
    if not re.fullmatch(r"\d+(?:\.\d+)?%?", s):
        return None
    v = float(s.rstrip("%"))
    return v if 0 <= v <= 100 else None


def effective(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(raw(value), "%d/%m/%Y").date()
    except ValueError:
        return None


def record(sheet, row, col, value, legal, start, condition=""):
    return dict(sheet=sheet, row=row, column=col, raw=raw(value),
                rate=rate(value), legal=raw(legal), effective=effective(start),
                condition=raw(condition))


def load_tariffs(data):
    """Fixed audited 2026.04.05 layout; reject other layouts instead of guessing."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Tệp rỗng hoặc vượt 40 MiB")
    checksum = hashlib.sha256(data).hexdigest()
    if checksum != SOURCE_SHA256:
        raise ValueError("Bản nháp chỉ nhận file nguồn 05/04/2026 đã kiểm tra SHA256")
    with ZipFile(BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise ValueError("Tệp giải nén quá lớn")
    from openpyxl import load_workbook
    w = load_workbook(BytesIO(data), read_only=True, data_only=True, keep_links=False)
    try:
        s = w["BT2026"]
        hdr = next(s.iter_rows(min_row=3, max_row=3, max_col=104, values_only=True))
        if [raw(hdr[j]).replace("\n", " ") for j in (5,13,16,19,103)] != ["Mã hàng","NK ưu đãi","VAT","ACFTA","Giảm VAT"]:
            raise ValueError("Sai cấu trúc biểu BT2026")
        rows = defaultdict(list)
        for i, r in enumerate(s.iter_rows(min_row=8, max_row=25000, max_col=104, values_only=True), 8):
            code = hs8(r[5])
            if not code:
                continue
            rows[code].append(dict(hs=code, vi=raw(r[6]), en=raw(r[7]),
                mfn=record("BT2026",i,"N",r[13],r[14],r[15]),
                vat=record("BT2026",i,"Q",r[16],r[17],r[18],r[103])))
        if not rows:
            raise ValueError("Không tìm thấy mã HS 8 số")
        ac = w["AC"]
        header = next(ac.iter_rows(min_row=6,max_row=6,max_col=6,values_only=True))
        if raw(header[2]) != "Mã hàng" or "ACFTA" not in raw(header[4]):
            raise ValueError("Sai cấu trúc ACFTA")
        china = w["C"]
        h = next(china.iter_rows(min_row=7,max_row=7,max_col=9,values_only=True))
        if raw(h[7]) != "2026":
            raise ValueError("Không tìm thấy cột RCEP 2026")
        fta = defaultdict(lambda: defaultdict(list))
        for i,r in enumerate(ac.iter_rows(min_row=7,max_row=25000,max_col=6,values_only=True),7):
            code = hs8(r[2])
            if code:
                fta[code]["ACFTA"].append(record("AC",i,"E",r[4],"118/2022/NĐ-CP",date(2022,12,30),r[5]))
        for i,r in enumerate(china.iter_rows(min_row=8,max_row=25000,max_col=9,values_only=True),8):
            code = hs8(r[1])
            if code:
                fta[code]["RCEP China 2026"].append(record("C",i,"H",r[7],"129/2022/NĐ-CP",date(2026,1,1)))
        return {"sha256":checksum,"rows":dict(rows),
                "fta":{k:dict(v) for k,v in fta.items()}}
    finally:
        w.close()


def lookup(db, code):
    code=hs8(code)
    rows=db["rows"].get(code,[])
    result=[]
    for r in rows:
        result.extend([("MFN",r["mfn"]),("VAT",r["vat"])])
    for name, records in db["fta"].get(code,{}).items():
        result.extend((name,r) for r in records)
    # Even a single numeric rate is not a confirmed applicable rate.
    return rows, result


def _translate_public_text(text):
    """Translate public search snippets only; no ERP records or API key."""
    import httpx
    from html.parser import HTMLParser
    class TranslationParser(HTMLParser):
        def __init__(self):
            super().__init__(); self.depth=0; self.parts=[]
        def handle_starttag(self, tag, attrs):
            if self.depth: self.depth+=1
            elif tag=='div' and set(dict(attrs).get('class','').split()) & {'result-container','t0'}: self.depth=1
        def handle_endtag(self, tag):
            if self.depth: self.depth-=1
        def handle_data(self, data):
            if self.depth: self.parts.append(data)
    response=httpx.get('https://translate.google.com/m',params={'sl':'auto','tl':'vi','q':text},timeout=httpx.Timeout(5.0,connect=3.0))
    response.raise_for_status()
    parser=TranslationParser(); parser.feed(response.text)
    translated=''.join(parser.parts).strip()
    if not translated: raise ValueError('Không có bản dịch')
    return translated


from functools import lru_cache

@lru_cache(maxsize=512)
def _catalogue_vi(text):
    if not text: return ''
    # Mask technical identifiers and numeric values, then require every marker back.
    tokens=[]
    def mask(m):
        tokens.append(m.group()); return f'ZXQ{len(tokens)-1}QXZ'
    protected=re.sub(r'(?<!\w)(?:[A-Za-z0-9]+(?:[-./][A-Za-z0-9]+)*)(?!\w)',lambda m:mask(m) if any(c.isdigit() for c in m.group()) or (len(m.group())>1 and m.group().isupper()) else m.group(),text)
    translated=_translate_public_text(protected)
    for i,token in enumerate(tokens):
        marker=f'ZXQ{i}QXZ'
        if translated.count(marker)!=1: raise ValueError('Không bảo toàn thông số')
        translated=translated.replace(marker,token)
    return translated


def catalogue_vi(entries):
    """Vietnamese display rows; preserve links and explicitly label failed fields."""
    from concurrent.futures import ThreadPoolExecutor
    def translate(text):
        try: return _catalogue_vi(text)
        except Exception: return 'Chưa dịch được — bản gốc: '+text if text else ''
    entries=list(entries)[:5]
    texts=[raw(r.get(k)) for r in entries for k in ('title','description')]
    with ThreadPoolExecutor(max_workers=5) as pool:
        translated=list(pool.map(translate,texts))
    return [{'Tiêu đề':translated[2*i],'Mô tả':translated[2*i+1],'Nguồn':r['url']} for i,r in enumerate(entries)]


def search_products(query):
    """On-demand discovery only; results are evidence, not classifications."""
    from ddgs import DDGS
    q = " ".join(str(query).split())[:200]
    if not q:
        return []
    with DDGS(timeout=8) as d:
        entries=d.text(q+" datasheet manufacturer specification",max_results=5)
        results=[{"title":raw(x.get("title")),"url":raw(x.get("href")),
                 "description":raw(x.get("body"))[:500]} for x in entries
                if raw(x.get("href")).startswith(("https://","http://"))][:5]
    return catalogue_vi(results)


def render(st):
    """Session-only prototype: zero writes, separate from existing HS workflow."""
    with st.expander("Tra cứu biểu thuế 2026 (bản nháp)", expanded=False):
        st.caption("Bản tham khảo 05/04/2026; chưa đối chiếu văn bản ban hành sau ngày này. Không tự áp dụng thuế hoặc ghi dữ liệu ERP.")
        uploaded=st.file_uploader("Import Excel biểu thuế",type=["xlsx"],key="tariff_v2_upload")
        if st.button("Đọc & kiểm tra biểu thuế",key="tariff_v2_load",disabled=uploaded is None):
            st.session_state.pop("tariff_v2_db",None)
            try:
                with st.spinner("Đang đọc biểu thuế…"):
                    st.session_state["tariff_v2_db"]=load_tariffs(uploaded.getvalue())
            except Exception as e:
                st.error("Không thể đọc biểu thuế: "+str(e)[:160])
        db=st.session_state.get("tariff_v2_db")
        if db:
            st.caption(f"{len(db['rows']):,} mã HS · SHA256 {db['sha256'][:12]} · dữ liệu phiên hiện tại")
            if st.button("Xóa bản import khỏi phiên",key="tariff_v2_clear"):
                st.session_state.pop("tariff_v2_db",None)
                st.rerun()
            code=st.text_input("Mã HS 8 số",key="tariff_v2_code")
            if code:
                rows, rates=lookup(db,code)
                if not rows:
                    st.warning("UNKNOWN: chưa có mã HS chính xác trong biểu.")
                else:
                    st.write(rows[0]["vi"])
                    if len(rows)>1:
                        st.warning("Nhiều dòng cùng mã HS; cần kiểm tra điều kiện từng dòng.")
                    st.dataframe([{"Biểu":name,"Thuế gốc":r["raw"] or "UNKNOWN",
                        "Văn bản":r["legal"],"Hiệu lực / mốc năm":str(r["effective"] or "UNKNOWN"),
                        "Điều kiện":r["condition"],"Nguồn":f"{r['sheet']}!{r['column']}{r['row']}"}
                        for name,r in rates],hide_index=True)
                    st.caption("FTA chỉ áp dụng nếu đủ điều kiện xuất xứ; VAT có thể phụ thuộc chính sách và mặt hàng.")
        query=st.text_input("Tìm catalogue theo mã hàng / hãng",key="tariff_v2_query")
        if st.button("Tìm Internet (DDGS)",key="tariff_v2_search",disabled=not query.strip()):
            try:
                with st.spinner("Đang tìm catalogue…"):
                    st.session_state["tariff_v2_results"]=(query,search_products(query))
            except Exception:
                st.session_state.pop("tariff_v2_results",None)
                st.warning("Tìm kiếm chưa khả dụng. Có thể tra biểu thuế và ECUS bình thường.")
        saved=st.session_state.get("tariff_v2_results")
        if saved and saved[0]==query:
            st.dataframe(saved[1],hide_index=True)

