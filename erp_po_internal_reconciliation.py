"""Private, read-only evidence and estimate comparison for one exact customer PO."""
from collections import defaultdict
from decimal import InvalidOperation
from hashlib import sha256
import json

from erp_quote_internal_profit import _num, line, money

def _key(value):
    return str(value or "").strip().casefold()

def _scope(customer, po):
    return _key(customer), _key(po)

def _false(raw):
    return _key(raw) in ("","false","0","no")

def _config(row):
    raw = row.get("config_data")
    if isinstance(raw, dict):
        return raw
    try:
        val = json.loads(raw or "{}")
        return val if isinstance(val, dict) else {}
    except (ValueError,TypeError):
        return {}

def baseline(orders, logs, hang_g=None):
    if not orders or not all(x.get("quote_ref") and x.get("customer") for x in orders):
        return None
    by_ref = defaultdict(list)
    for q in logs:
        by_ref[_scope(q.get("customer"), q.get("quote_no"))].append(q)
    used, entities, revs, forecasts = defaultdict(int), set(), set(), []
    try:
        for order in orders:
            ref = _scope(order.get("customer"),order.get("quote_ref"))
            matches = by_ref[ref]
            ids = {_key(q.get("history_id")) for q in matches}
            cfgs = [c for q in matches if isinstance((c:=_config(q)).get("full_data"),list)]
            if len(ids)!=1 or not next(iter(ids)) or len(cfgs)!=1:
                return None
            cfg = cfgs[0]
            entity = str(cfg.get("entity") or "").strip().upper()
            if not entity or _key(cfg.get("quote_type")) in ("service","repair"):
                return None
            entities.add(entity)
            revs.add(order["quote_ref"])
            ident = tuple(_key(order.get(k)) for k in ("item_code","item_name","specs"))
            candidates = [r for r in cfg["full_data"] if isinstance(r,dict) and ident==tuple(_key(r.get(k)) for k in ("Item code","Item name","Specs"))]
            if not any(ident) or len(candidates)!=1:
                return None
            row=candidates[0]
            source_qty, qty = _num(row.get("Q'ty")), _num(order.get("qty"))
            if qty<=0 or source_qty<=0:
                return None
            used[(ref,ident)] += qty
            if used[(ref,ident)] > source_qty:
                return None
            amounts = line(row,cfg.get("params") or {},hang_g(row) if hang_g else (False,None,""))
            if amounts is None:
                return None
            share=qty/source_qty
            forecasts.append((amounts["excel"]*share,amounts["sales"]*share))
    except (ValueError,InvalidOperation,TypeError):
        return None
    if len(entities)!=1:
        return None
    return dict(entity=next(iter(entities)),profit=sum(f[0] for f in forecasts),
                sales=sum(f[1] for f in forecasts),revs=tuple(sorted(revs)))

def receipts(customer, po, entity, payments, entries, docs):
    if entries is None or not entity:
        return None
    dest = _scope(customer,po)
    p = [x for x in payments if _scope(x.get("partner"),x.get("po_no"))==dest and _key(x.get("invoice_no"))]
    if not p or len({_key(x.get("invoice_no")) for x in p})!=len(p):
        return None
    ids = {_key(x.get("id")) for x in p}
    if "" in ids or len(ids)!=len(p):
        return None
    for x in p:
        docs_for_invoice=[d for d in docs if _key(d.get("doc_no"))==_key(x.get("invoice_no"))
                          and _key(d.get("doc_type")) in ("hd","hóa đơn gtgt")
                          and _scope(d.get("customer"),d.get("po_no"))==dest
                          and _false(d.get("deleted")) and _false(d.get("purged"))]
        if {_key(d.get("entity")) for d in docs_for_invoice}!={_key(entity)}:
            return None
    seen={}
    try:
        for r in entries:
            if _key(r.get("payment_id")) not in ids or not _false(r.get("deleted")):
                continue
            if _scope(r.get("partner"),r.get("po_no"))!=dest or not r.get("receipt_date") or not r.get("id"):
                return None
            rid=_key(r["id"])
            fact=(_key(r.get("payment_id")),_num(r.get("amount_vnd")))
            if rid in seen and seen[rid]!=fact:
                return None
            seen[rid]=fact
        amt=sum(v[1] for v in seen.values())
        billed=sum(_num(x.get("amount")) for x in p)
        return dict(received=amt if seen else None,invoice_balance=billed-amt if seen else None)
    except (ValueError,InvalidOperation,TypeError):
        return None

def paid_ncc(customer,po,orders,payments):
    dest = _scope(customer,po)
    by_po=defaultdict(set)
    for o in orders:
        by_po[_key(o.get("po_number"))].add((*_scope(o.get("customer"),o.get("customer_po")),_key(o.get("supplier"))))
    sent = set()
    if not any(dest==x[:2] for v in by_po.values() for x in v):
        return None
    seen={}
    try:
        for row in payments:
            spo=_key(row.get("supplier_po"))
            if not any(dest==x[:2] for x in by_po[spo]):
                continue
            if not spo or by_po[spo]!={(*dest,_key(row.get("supplier")))} or _scope(row.get("customer"),row.get("customer_po"))!=dest:
                return None
            if _key(row.get("status"))!="đã trả":
                continue
            if not row.get("id") or not row.get("paid_date"):
                return None
            rid=_key(row["id"]); amount=_num(row.get("amount_vnd_paid"))
            if rid in seen and seen[rid]!=amount:
                return None
            seen[rid]=amount
    except (ValueError,InvalidOperation,TypeError):
        return None
    return sum(seen.values()) if seen else None

def result(sales,cost,overhead,confirmed,received,paid,payback_received):
    def calc(fn,*args):
        try:
            return fn(*map(_num,args))
        except (ValueError,InvalidOperation,TypeError):
            return None
    return {"actual":calc(lambda a,b,c,d:a-b-c+d,sales,cost,overhead,confirmed),
            "cash":calc(lambda a,b,c:a+b-c,received,payback_received,paid)}

def render(st,get_evidence,*,allowed,key="po_internal_reconciliation"):
    if not allowed:
        return False
    if not st.toggle("Đối soát nội bộ",key=key,help="Giữ nguyên Profit ERP, chỉ xem lãi và thu chi của PO khách."):
        return False
    try:
        d=get_evidence()
    except Exception:
        st.info("Chưa đọc đủ chứng từ để đối soát. Không dùng dữ liệu dự kiến thay số thực tế.")
        return True
    base=d.get("baseline")
    if base is None:
        st.info("Chưa đối soát: chưa xác minh được pháp nhân và phiên bản báo giá của các dòng PO.")
        return True
    st.caption("Pháp nhân "+base["entity"]+" · Dự kiến cố định theo "+", ".join(base["revs"])+" · Trước TNDN.")
    rec=d.get("receipts") or {}
    show=lambda v: "Chưa đối soát" if v is None else money(_num(v))
    confirmed={}
    if st.toggle("Tính từ số đã đối chiếu chứng từ",key=key+"_verify"):
        st.caption("Chỉ tính thử cho PO này; không ghi sổ. Nhập 0 khi đã xác nhận không phát sinh. Tổng chi phí phải loại các khoản trùng.")
        cols=st.columns(2)
        for i,(k,title) in enumerate([
            ("sales","Doanh thu thực tế chưa VAT đầu ra"),("received","Tổng tiền đã thu khách"),
            ("cost","Chi phí thực đã xác nhận, chưa gồm phân bổ"),("paid","Tổng tiền đã chi thực tế"),
            ("overhead","Chi phí quản lý phân bổ"),("payback_received","Payback thực đã nhận"),
            ("confirmed","Payback xác nhận được hưởng"),("due","Còn phải trả đã đối chiếu"),
        ]):
            confirmed[k]=cols[i%2].number_input(title,min_value=0,value=None,step=1,key=key+"_value_"+k)
    received=confirmed.get("received")
    if received is None:
        received=rec.get("received")
    r=result(confirmed.get("sales"),confirmed.get("cost"),confirmed.get("overhead"),confirmed.get("confirmed"),
             received,confirmed.get("paid"),confirmed.get("payback_received"))
    col=st.columns(3)
    col[0].metric("Lãi dự kiến · Excel",show(base["profit"]))
    col[1].metric("Lãi thực tế",show(r["actual"]))
    col[2].metric("Tiền ròng đã thu / chi",show(r["cash"]))
    st.dataframe([{"Khoản": title,"Giá trị":show(v),"Nguồn":src} for title,v,src in [
        ("Đã thu khách theo phiếu",rec.get("received"),"Phiếu thu gắn hóa đơn đúng PO và pháp nhân"),
        ("Còn phải thu theo hóa đơn",rec.get("invoice_balance"),"Công nợ hóa đơn đã xác minh"),
        ("Đã trả NCC đã khớp",d.get("paid_ncc"),"Khoản đã trả; không phải tổng đã chi của cả PO"),
        ("Payback đã nhận",confirmed.get("payback_received"),"Số đối chiếu nhập ở phiên này"),
        ("Còn phải trả",confirmed.get("due"),"Số đối chiếu nhập ở phiên này"),
    ]],hide_index=True,width="stretch")
    st.caption("Tờ khai và phí phân bổ không tự biến thành tiền đã chi; Payback dự kiến không tự biến thành tiền đã nhận.")
    return True
