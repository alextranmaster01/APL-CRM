"""Tabular item search and purchase/sales history. No writes or financial recalculation."""
from datetime import date, datetime
import json
import math
import re
from erp_global_search import key, match, CODE_FIELDS, NESTED

JUNK = {'', 'na', 'none', 'null', 'nan', '0'}

def number(value):
    if value is None or str(value).strip() == '': return None
    try:
        out = float(value)
        return out if math.isfinite(out) else None
    except (ValueError, TypeError): return None


def day(value):
    if isinstance(value, datetime): return value.date()
    if isinstance(value, date): return value
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try: return datetime.strptime(str(value or '')[:10], fmt).date()
        except ValueError: pass
    return None


def item_lines(row):
    """Read item rows from saved editor JSON as well as ordinary table rows."""
    normalized = {re.sub(r'[^a-z0-9]+', '_', str(k).lower()).strip('_'): v for k,v in row.items()}
    if normalized.get('item_name') or normalized.get('item_code') or normalized.get('sku'):
        yield normalized
    for field in NESTED:
        value = normalized.get(field)
        if isinstance(value, str):
            try: value=json.loads(value)
            except (ValueError, TypeError): continue
        if isinstance(value, dict): yield from item_lines(value)
        elif isinstance(value, list):
            for child in value:
                if isinstance(child, dict): yield from item_lines(child)


def tables(query, groups, purchases=(), masters=(), aliases=(), quotations=(), *,
           see_cost=True, see_price=True, parse_day=day, parse_number=number):
    """One result row per matching item + sale line; unsold items remain visible.

    The latest purchase price is explicitly a reference, not the cost of a sale.
    Alias collisions across SKUs are never merged. Missing amounts stay blank.
    """
    if not key(query): return [], [], []
    targets={}
    for row in aliases:
        alias, sku = key(row.get('alias_code')), key(row.get('sku'))
        if alias not in JUNK and sku not in JUNK: targets.setdefault(alias,set()).add(sku)
    def identity(row):
        code=next((key(row.get(f)) for f in CODE_FIELDS if key(row.get(f)) not in JUNK),'')
        if code:
            destinations=targets.get(code,set())
            return 'code:'+(next(iter(destinations)) if len(destinations)==1 else code)
        name, specs=key(row.get('item_name')),key(row.get('specs'))
        return ('name:'+name+'|'+specs+'|'+key(row.get('brand'))) if name else ''
    catalog, hits, sales, buys={},set(),[],[]
    def register(row):
        ident=identity(row)
        if not ident:return ''
        item=catalog.setdefault(ident,{'Mã item':'','Tên item':'','Specs':''})
        for title, field in (('Mã item','sku'),('Mã item','item_code'),('Tên item','item_name'),('Specs','specs')):
            if not item[title] and key(row.get(field)) not in JUNK: item[title]=str(row[field])
        if match(query,row):hits.add(ident)
        return ident
    for row in masters:register(row)
    for row in quotations:
        for line in item_lines(row):register(line)
    for row in purchases:
        ident=register(row)
        if not ident or not see_cost:continue
        rmb, rate=parse_number(row.get('buying_price_rmb')),parse_number(row.get('exchange_rate'))
        price=round(rmb*rate) if rmb is not None and rate is not None and rmb>0 and rate>0 else parse_number(row.get('buying_price_vnd'))
        if price is not None:
            buys.append({'_item':ident,'Ngày mua':parse_day(row.get('po_date') or row.get('created_at')),
                         'NCC':row.get('supplier_name') or '', 'PO NCC':'', 'PO khách':row.get('po_no') or '',
                         'Giá mua (VND)':price,'Nguồn giá':'Kho hàng'})
    for group in groups:
        for row in group.get('rows') or []:
            context=dict(row,customer=group.get('customer'),po_number=group.get('number'))
            ident=register(context)
            if ident:
                sale={'_item':ident,'PO khách':group.get('number') or '', 'Khách hàng':group.get('customer') or '',
                      'Ngày bán':parse_day(row.get('order_date')) or parse_day(group.get('date')),
                      'SL':parse_number(row.get('qty'))}
                if see_price:sale['Giá bán (VND)']=parse_number(row.get('unit_price'))
                sales.append(sale)
        for row in group.get('suppliers') or []:
            ident=register(dict(row,customer=group.get('customer'),customer_po=group.get('number')))
            if ident and see_cost:
                buys.append({'_item':ident,'Ngày mua':parse_day(row.get('order_date')),
                             'NCC':row.get('supplier') or '', 'PO NCC':row.get('po_number') or '',
                             'PO khách':group.get('number') or '', 'Giá mua (VND)':parse_number(row.get('buying_price_vnd')),
                             'Nguồn giá':'PO NCC'})
    # A query matching an alias should find all rows of its unambiguous SKU.
    for row in aliases:
        if match(query,row):
            ident=identity({'sku':row.get('sku')})
            if ident in catalog:hits.add(ident)
    sales=[r for r in sales if r['_item'] in hits]
    buys=[r for r in buys if r['_item'] in hits]
    for rows, field in ((sales,'Ngày bán'),(buys,'Ngày mua')):
        rows.sort(key=lambda r:r[field] or date.min,reverse=True)
    latest={}
    for buy in buys:
        if buy['Giá mua (VND)'] is not None and buy['Ngày mua'] is not None:
            latest.setdefault(buy['_item'],buy)
    result=[]
    sold=set()
    for sale in sales:
        ident=sale['_item'];sold.add(ident)
        result.append(dict(catalog[ident],**{k:v for k,v in sale.items() if k!='_item'}))
    for ident,item in catalog.items():
        if ident in hits and ident not in sold:
            result.append(dict(item,**{'PO khách':'','Khách hàng':'','Ngày bán':None,'SL':None,
                                      **({'Giá bán (VND)':None} if see_price else {})}))
    def enrich(record, ident):
        if see_cost:
            buy=latest.get(ident,{})
            record.update({'Giá mua gần nhất (VND)':buy.get('Giá mua (VND)'),
                           'Ngày mua tham chiếu':buy.get('Ngày mua'),'NCC tham chiếu':buy.get('NCC','')})
    # Result order mirrors the sales list, followed by items without sales.
    ids=[r['_item'] for r in sales]+[i for i in catalog if i in hits and i not in sold]
    for row,ident in zip(result,ids):
        row["_item"]=ident
        enrich(row,ident)
    buy_view=[dict(catalog[r['_item']],**r) for r in buys]
    items=[dict(catalog[i],_item=i) for i in catalog if i in hits]
    return items,result,buy_view


def summaries(items, sales, buys, *, see_cost=True):
    """Compact first screen: one item, counts of distinct customer/PO pairs."""
    out=[]
    histories, prices={},{}
    for row in sales:
        if row['PO khách']:histories.setdefault(row['_item'],[]).append(row)
    for row in buys:
        if row['Ngày mua'] and row['Giá mua (VND)'] is not None:
            prices.setdefault(row['_item'],[]).append(row)
    for item in items:
        ident=item['_item']
        history=histories.get(ident,[])
        row=dict(item)
        row.update({'Số PO bán':len({(key(r['Khách hàng']),key(r['PO khách'])) for r in history}),
                    'Số khách':len({key(r['Khách hàng']) for r in history if key(r['Khách hàng'])}),
                    'Ngày PO gần nhất':max((r['Ngày bán'] for r in history if r['Ngày bán']),default=None)})
        if see_cost:
            dated=prices.get(ident,[])
            latest=max(dated,key=lambda r:r['Ngày mua'],default={})
            row['Giá mua gần nhất (VND)']=latest.get('Giá mua (VND)')
        out.append(row)
    return out
