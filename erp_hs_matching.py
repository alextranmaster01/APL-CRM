"""Staging tariff reference matching. No paid API or ERP writes."""
from collections import defaultdict
from datetime import date, datetime
from functools import lru_cache
import re
import unicodedata

SOURCE = '2b55f20eed3f913ed4952a339f19629edbc50aab5efab4913f0012edeed0418f'
CODE_COUNT = 11871
RATE_NAMES = dict(zip([11]+list(range(20,72,3)), ['Thông thường','ACFTA','ATIGA','AJCEP','VJEPA','AKFTA','AANZFTA','AIFTA','VKFTA','VCFTA','VN-EAEU','CPTPP','AHKFTA','VNCU','EVFTA','UKVFTA','VN-LAO','VN-CAM','VIFTA']))
STOP = set('hang loai dung cho cua cac va mot nhung bang part parts other new moi item model the for and of with made'.split())

def normalize(value):
    s=unicodedata.normalize('NFD',str(value or '').lower().replace('đ','d'))
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in s if unicodedata.category(c)!='Mn')))

def code8(value):
    s=str(value or '').strip()
    return s.replace('.','') if re.fullmatch(r'\d{8}|\d{4}\.\d{2}\.\d{2}',s) else ''

@lru_cache(maxsize=25000)
def _words(value):
    return frozenset(x for x in normalize(value).split() if len(x)>1 and x not in STOP)

def words(value): return _words(str(value or ''))

def similarity(query, text):
    q=words(query); t=words(text)
    if not q or not t: return 0.0
    hit=len(q&t)
    if not hit: return 0.0
    return .75*hit/len(q)+.25*hit/len(t)

def part_token(value):
    """Strip a human-readable suffix, not meaningful model punctuation."""
    return str(value or '').split(' (',1)[0].strip()

def conflicting_use(query, desc):
    q=normalize(query); d=normalize(desc)
    wave=('wave solder','han song'); placement=('pick and place','smt placement','gan linh kien','hut linh kien','vacuum nozzle')
    return (any(x in q for x in wave) and any(x in d for x in placement)) or (any(x in q for x in placement) and any(x in d for x in wave))

def rank(query, part, saved, declarations, master, tariff, limit=8):
    """Exact part tokens outrank fuzzy descriptions; conflicting HS remain visible."""
    index={r['hs_code']:r for r in tariff if r.get('source_sha')==SOURCE and code8(r.get('hs_code'))}
    if len(index)!=CODE_COUNT: raise ValueError('Biểu thuế chưa đủ hoặc chưa được phát hành')
    evidence=defaultdict(list); scores={}
    part=normalize(part_token(part))
    if not part and re.fullmatch(r'[A-Za-z0-9._/-]+',query.strip()) and re.search(r'\d',query): part=normalize(query)
    def add(hs,score,source,desc,tax=None):
        hs=code8(hs)
        if not hs or score<=0: return
        evidence[hs].append({'source':source,'description':str(desc or '')[:300],'historical_tax':tax,'score':score})
        scores[hs]=max(scores.get(hs,0),score)
    if saved and part: add(saved.get('hs_code'),4,'Đã lưu đúng mã hàng',saved.get('hs_note'),saved.get('import_tax_pct'))
    for source,rows,cols,hskey,taxkey in [('ECUS',declarations,('description',),'hs_code','import_tax_rate'),('Master Data',master,('name_in_forwarder','name_in_supplier','name_in_customer','clearance_custom_info'),'hscode','import_tax_percent')]:
        for row in rows or []:
            desc=' | '.join(str(row.get(c) or '') for c in cols)
            norm=normalize(desc)
            exact=bool(part and re.search(r'(?<![a-z0-9])'+re.escape(part)+r'(?![a-z0-9])',norm))
            sim=similarity(query,desc)
            if conflicting_use(query,desc): continue
            if exact or sim>=.35: add(row.get(hskey),3+sim if exact else 1+sim,source,desc,row.get(taxkey))
    exact_hs=code8(query)
    for hs,row in ([(exact_hs,index[exact_hs])] if exact_hs in index else index.items()):
        sim=similarity(query,row.get('search_text'))
        if hs==exact_hs: add(hs,5,'Biểu thuế 2026',row.get('search_text'))
        elif sim>=.35: add(hs,sim,'Biểu thuế 2026',row.get('search_text'))
    ranked=sorted(scores,key=lambda hs:(-scores[hs],-len(evidence[hs]),hs))[:limit]
    return [{'hs':hs,'score':scores[hs],'evidence':sorted(evidence[hs],key=lambda e:-e['score'])[:5], 'payload':index.get(hs,{}).get('payload')} for hs in ranked]

def numeric(raw):
    s=str(raw if raw is not None else '').strip().replace(',','.')
    if not re.fullmatch(r'\d+(?:\.\d+)?%?',s): return None
    value=float(s.rstrip('%'))
    return value if 0<=value<=100 else None

def effective_now(value):
    if isinstance(value, date): return value<=date.today()
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try: return datetime.strptime(str(value),fmt).date()<=date.today()
        except ValueError: pass
    return False

def column_letter(n):
    out=''
    while n:
        n,r=divmod(n-1,26);out=chr(65+r)+out
    return out

def options(payload):
    """Every source row stays distinct; composite/special rates never coerced to zero."""
    if not payload: return []
    result=[]
    for row in payload.get('rows',[]):
        for name,key in [('MFN','mfn'),('VAT','vat')]:
            rate=row.get(key,{})
            result.append(dict(rate, name=name, description=row.get('vi','')))
    for name,rates in payload.get('fta',{}).items():
        result.extend(dict(r,name=name) for r in rates)
    for row in payload.get('supplement',[]):
        for col,values in row.get('rates',{}).items():
            name=RATE_NAMES.get(int(col))
            if not name or name=='ACFTA': continue # ACFTA detailed worksheet preferred
            raw,legal,effective=values
            result.append(dict(name=name,raw=raw,rate=numeric(raw),legal=legal,effective=effective,sheet='BT2026',row=row['row'],column=column_letter(int(col)),condition='Đối chiếu điều kiện xuất xứ/C/O nếu là FTA'))
    return result

def verified_release(fetch_rows):
    release=[r for r in fetch_rows('crm_tariff_release_v2') if r.get('source_sha')==SOURCE and r.get('code_count')==CODE_COUNT]
    if not release: raise ValueError('Biểu thuế chưa được đối soát và phát hành; không tự áp dụng thuế.')
    return fetch_rows('crm_tariff_reference_v2')

def render(st, fetch_rows, item, saved, en, specs, origin):
    """One search action; show results only until selected or dismissed."""
    query=' '.join(str(x) for x in (item.get('name',''),en,specs,item.get('brand','')) if x)
    fingerprint=(item.get('code',''),query,origin)
    if st.button('✨ Tìm mã HS & thuế NK',key='hs_match_run',type='primary'):
        for k in ('hs_match_selection','hs_match_result','hs_match_web_results'):
            st.session_state.pop(k,None)
        try:
            with st.spinner('Đang đối chiếu lịch sử và biểu thuế…'):
                release_ok=bool([r for r in fetch_rows('crm_tariff_release_v2') if r.get('source_sha')==SOURCE and r.get('code_count')==CODE_COUNT])
                result=rank(query,item.get('code'),saved,fetch_rows('crm_customs_lines'),fetch_rows('crm_import_data'),fetch_rows('crm_tariff_reference_v2'))
            st.session_state['hs_match_result']=(fingerprint,result,release_ok)
            if not result or result[0]['score']<3:
                try:
                    from erp_hs_tariff import search_products
                    with st.spinner('Đang tìm catalogue bổ sung…'):
                        web=search_products(item.get('code') or item.get('name') or '')
                    st.session_state['hs_match_web_results']=(fingerprint,web)
                except Exception:
                    st.caption('Catalogue chưa khả dụng; kết quả nội bộ vẫn dùng được.')
        except Exception as e:
            st.warning('Chưa tra cứu được: '+str(e)[:160])
    choice=st.session_state.get('hs_match_selection')
    if choice and choice[0]==fingerprint:
        return choice[1]
    state=st.session_state.get('hs_match_result')
    if not state or state[0]!=fingerprint:
        return None
    if st.button('Ẩn kết quả',key='hs_match_hide'):
        st.session_state.pop('hs_match_result',None)
        st.session_state.pop('hs_match_web_results',None)
        st.rerun()
    matches=state[1]
    release_ok=len(state)>2 and state[2]
    if not release_ok:
        st.caption('Biểu thuế chưa phát hành · chỉ tham khảo, chưa áp dụng thuế.')
    if not matches:
        st.warning('Chưa đủ căn cứ. Bổ sung thông số kỹ thuật.')
    else:
        if sum(r['score']>=3 for r in matches)>1:
            st.warning('Có mã lịch sử mâu thuẫn; cần kiểm tra.')
        labels={r['hs']:r for r in matches}
        hs=st.selectbox('Mã HS đề xuất (đổi để xem phương án khác)',list(labels),index=0,key='hs_match_hs_'+str(abs(hash(fingerprint))),format_func=lambda k:k+' · '+labels[k]['evidence'][0]['source'])
        if hs:
            r=labels[hs]; opts=options(r['payload'])
            evidence=r['evidence'][0]
            history=evidence.get('historical_tax')
            mfn=list(dict.fromkeys(str(v.get('raw')) for v in opts if v['name']=='MFN' and v.get('raw') not in (None,'')))
            st.markdown(f"**HS {hs}** · {evidence['source']}")
            st.caption('Thuế lịch sử: '+(str(history).rstrip('%')+'%' if history is not None else 'chưa rõ')+' · MFN 2026 tham khảo: '+(' / '.join(mfn) if mfn else 'chưa rõ'))
            st.write(evidence['description'])
            if r['score']<3: st.warning('Chỉ khớp mô tả gần giống; chưa xác minh đúng loại hàng hoặc model.')
            with st.expander('Căn cứ & biểu thuế chi tiết',expanded=False):
                st.dataframe([{'Nguồn':e['source'],'Mô tả':e['description'],'Thuế lịch sử':e['historical_tax']} for e in r['evidence']],hide_index=True)
                if opts:
                    st.dataframe([{'Biểu':v.get('name'),'Mức gốc':v.get('raw'),'Văn bản':v.get('legal'),'Hiệu lực':v.get('effective'),'Điều kiện':v.get('condition'),'Ô Excel':f"{v.get('sheet')}!{v.get('column')}{v.get('row')}"} for v in opts],hide_index=True)
            selectable=[v for v in opts if release_ok and v['name']!='VAT' and numeric(v.get('raw')) is not None and v.get('legal') and effective_now(v.get('effective'))]
            if selectable:
                p=st.selectbox('Mức thuế NK đã kiểm tra',list(range(len(selectable))),index=None,key='hs_match_rate_'+hs+str(abs(hash(fingerprint))),format_func=lambda i:f"{selectable[i]['name']} · {selectable[i]['raw']}% · {selectable[i]['sheet']}!{selectable[i]['column']}{selectable[i]['row']}")
                confirmed=st.checkbox('Đã kiểm tra mô tả, hiệu lực và điều kiện xuất xứ/C/O',key='hs_match_verify_'+hs+str(abs(hash((fingerprint,p)))))
            else:
                p=None; confirmed=False
                st.caption('Chưa có mức thuế đủ điều kiện áp dụng; cần nhập mức đã xác minh.')
            if st.button('Chọn mã HS'+(' & thuế' if selectable else ''),key='hs_match_apply',disabled=bool(selectable) and (p is None or not confirmed)):
                v=selectable[p] if p is not None else None
                draft={'hs_code':hs,'tax_pct':numeric(v['raw']) if v else None,'note':f"2026 | {v['name']} | {v['legal']} | {v['sheet']}!{v['column']}{v['row']}" if v else 'Mã đề xuất; thuế cần xác minh'}
                st.session_state['hs_match_selection']=(fingerprint,draft)
                st.session_state.pop('hs_match_result',None)
                st.session_state.pop('hs_match_web_results',None)
                st.rerun()
    web=st.session_state.get('hs_match_web_results')
    if web and web[0]==fingerprint and web[1]:
        with st.expander('Catalogue tham khảo',expanded=False):
            st.caption('Chứng cứ kỹ thuật, không phải kết luận HS.')
            st.dataframe(web[1],hide_index=True)
    return None

