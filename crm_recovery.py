"""Plan recoverable deletions without performing writes or touching original files."""
from copy import deepcopy
import json
import re
from datetime import datetime, timezone

ROOTS = {
    'warehouse': ('crm_purchases',),
    'quotes': ('crm_quotations_log','crm_quote_drafts','crm_quote_archives','crm_quote_outcomes','crm_quotes'),
    'po': ('db_customer_orders','db_supplier_orders','crm_po_follow','crm_po_files','crm_po_registry','crm_po_tracking','crm_po_list'),
    'tracking': ('crm_tracking','crm_payments','crm_supplier_payments','crm_po_follow','crm_shipments','crm_customs_decl','crm_customs_valuation_batches','crm_progress_events'),
    'documents': ('crm_documents','crm_payments','crm_supplier_payments'),
    'projects': ('crm_projects',),
    'delivery': ('crm_repair_jobs','crm_delivery_logs'),
    'master': ('crm_customers','crm_suppliers','crm_items','crm_item_aliases','crm_misa_stock','crm_templates','crm_import_data','crm_target_prices'),
    'md_sku': ('crm_items','crm_item_aliases'), 'md_misa': ('crm_misa_stock',),
    'md_tmpl': ('crm_templates',), 'md_imp': ('crm_import_data',), 'md_gia': ('crm_quotations_log',), 'md_tgt': ('crm_target_prices',),
}
# (parent, child, paired fields, child-only discriminator). Names are literal,
# punctuation is significant, and customer/partner is always part of PO identity.
EDGES = [
 ('db_customer_orders','db_supplier_orders',(('customer','customer'),('po_number','customer_po')),{}),
 ('db_customer_orders','crm_purchases',(('customer','customer'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_tracking',(('customer','partner'),('po_number','po_no')),{'order_type':'KH'}),
 ('db_customer_orders','crm_payments',(('customer','partner'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_po_follow',(('customer','customer'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_documents',(('customer','customer'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_po_files',(('customer','customer'),('po_number','customer_po')),{}),
 ('db_customer_orders','crm_sales_history',(('customer','customer'),('po_number','po_number')),{}),
 ('db_customer_orders','crm_quote_outcomes',(('customer','customer'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_shared_history',(('customer','customer'),('po_number','quote_no')),{}),
 ('db_customer_orders','crm_delivery_logs',(('customer','customer_name'),('po_number','po_number')),{}),
 ('db_customer_orders','crm_po_registry',(('customer','customer_key'),('po_number','current_po')),{}),
 ('db_customer_orders','crm_po_tracking',(('customer','customer'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_po_list',(('customer','Customer'),('po_number','PO_no')),{}),
 ('db_customer_orders','crm_supplier_payments',(('customer','customer'),('po_number','customer_po')),{}),
 ('db_supplier_orders','crm_tracking',(('supplier','partner'),('po_number','po_no')),{'order_type':'NCC'}),
 ('db_supplier_orders','crm_payments',(('supplier','partner'),('po_number','po_no')),{}),
 ('db_supplier_orders','crm_documents',(('customer','customer'),('po_number','po_no')),{}),
 ('db_supplier_orders','crm_purchases',(('customer','customer'),('customer_po','po_no'),('supplier','supplier_name'),('item_code','item_code')),{}),
 ('db_supplier_orders','crm_shared_history',(('customer','customer'),('customer_po','quote_no')),{}),
 ('db_supplier_orders','crm_supplier_payments',(('supplier','supplier'),('po_number','supplier_po'),('customer','customer'),('customer_po','customer_po')),{}),
 ('db_supplier_orders','crm_po_files',(('supplier','supplier'),('po_number','supplier_po'),('customer','customer'),('customer_po','customer_po')),{}),
 ('db_supplier_orders','crm_shipment_lines',(('id','supplier_order_id'),),{}),
 ('db_supplier_orders','crm_customs_valuation_lines',(('id','source_supplier_line_id'),),{}),
 ('crm_po_registry','crm_po_aliases',(('po_uid','po_uid'),),{}),
 ('crm_po_registry','crm_po_quote_links',(('po_uid','po_uid'),),{}),
 ('crm_po_registry','crm_po_change_log',(('po_uid','po_uid'),),{}),
 ('crm_po_aliases','crm_purchases',(('customer_key','customer'),('alias_po','po_no')),{}),
 ('crm_quotations_log','crm_po_quote_links',(('customer','customer_key'),('history_id','history_id')),{}),
 ('crm_quotes','crm_quote_items',(('id','quote_id'),),{}),
 ('crm_projects','crm_project_items',(('project_code','project_code'),),{}),
 ('crm_projects','crm_project_logs',(('project_code','project_code'),),{}),
 ('crm_projects','crm_project_tasks',(('project_code','project_code'),),{}),
 ('crm_projects','crm_project_costs',(('project_code','project_code'),),{}),
 ('crm_shipments','crm_shipment_lines',(('id','shipment_id'),),{}),
 ('crm_customs_decl','crm_customs_lines',(('decl_no','decl_no'),),{}),
 ('crm_customs_valuation_batches','crm_customs_valuation_lines',(('id','batch_id'),),{}),
 ('crm_customs_valuation_batches','crm_customs_valuation_audit',(('id','batch_id'),),{}),
 ('crm_customs_valuation_lines','crm_customs_valuation_audit',(('id','line_id'),),{}),
 ('crm_items','crm_item_aliases',(('sku','sku'),),{}),
 ('crm_items','crm_misa_stock',(('sku','sku'),),{}),
 ('crm_customers','crm_sales_assignments',(('short_name','customer'),),{}),
 # 28/11 anh Alex: xoá PO phải xoá sạch dữ liệu liên quan -> Chi phí gắn PO (+ nhật ký), phiếu thu, trả hàng.
 ('db_customer_orders','crm_company_expenses',(('customer','customer'),('po_number','customer_po')),{}),
 ('crm_company_expenses','crm_company_expense_audit',(('id','expense_id'),),{}),
 ('crm_payments','crm_receipts',(('id','payment_id'),),{}),
 ('db_customer_orders','crm_receipts',(('customer','partner'),('po_number','po_no')),{}),
 ('db_customer_orders','crm_returns',(('customer','customer'),('po_number','customer_po')),{}),
]
# Bảng không được xoá hẳn (giữ vết kiểm toán): xoá PO = đánh dấu deleted trong cùng bản chụp, khôi phục được.
# Thứ tự xoá (cha sau con) + trigger crm_company_expense_parent_guard: Kho/lịch sử/PO khách chỉ xoá sau khi Chi phí gắn PO đã xoá.
DELETE_AFTER = {(p,c) for p,c,_,_ in EDGES} | {(t,'crm_company_expenses') for t in ('crm_purchases','crm_shared_history','db_customer_orders')}
SOFT_DELETE = {'crm_documents':('deleted_by','deleted_at'),'crm_receipts':(),'crm_returns':('deleted_by','deleted_at')}
# Tab được chọn trong nút Reset data dùng chung (multi). md_* chỉ dùng ở Master data.
TAB_SCOPES = ('warehouse','quotes','po','tracking','documents','projects','delivery','master')
TABLES = tuple(sorted(set(t for roots in ROOTS.values() for t in roots) | {t for e in EDGES for t in e[:2]} | {'crm_bill_inbox'}))

def norm(value): return str(value if value is not None else '').strip().casefold()
def canonical(row): return json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':'),default=str)
def key(row, fields):
    values=tuple(norm(row.get(f)) for f in fields)
    return values if all(values) else None

def plan_delete(read, scope, identity=None, actor=''):
    identity=identity or {}
    baseline={t:deepcopy(read(t)) for t in TABLES}  # errors must propagate; never assume an unread table is empty
    chosen={t:set() for t in TABLES}
    def choose(table,predicate):
        before=len(chosen[table]);chosen[table].update(i for i,r in enumerate(baseline[table]) if predicate(r));return len(chosen[table])-before
    if scope in ROOTS or scope=='multi':
        # 17/11 nút Reset data dùng chung: 'multi' = nhiều tab 1 lần (identity['scopes']), cùng 1 bản chụp
        parts=list(identity.get('scopes') or ()) if scope=='multi' else [scope]
        if scope=='multi' and (not parts or any(p not in TAB_SCOPES for p in parts)):raise ValueError('Chưa chọn tab hợp lệ để reset.')
        for part in parts:
            for table in ROOTS[part]:choose(table,lambda r:True)
        if 'master' in parts or scope=='md_gia':
            choose('crm_quotations_log',lambda r:str(r.get('history_id','')).startswith('IMP-'))
            if scope=='md_gia':chosen['crm_quotations_log']={i for i,r in enumerate(baseline['crm_quotations_log']) if str(r.get('history_id','')).startswith('IMP-')}
        if 'po' in parts:
            for table in ('crm_purchases','crm_tracking','crm_payments','crm_supplier_payments','crm_quote_outcomes','crm_shared_history'):
                field='quote_no' if table=='crm_shared_history' else 'supplier_po' if table=='crm_supplier_payments' else 'po_no'
                choose(table,lambda r:bool(norm(r.get(field))))
    elif scope in ('customer_po','supplier_po'):
        fields=('customer','po_number') if scope=='customer_po' else ('customer','customer_po','supplier','po_number')
        wanted={key(order,fields) for order in identity.get('orders',[identity])}
        if None in wanted or not wanted:raise ValueError('Chưa đủ khách / số PO / NCC để xác định chính xác đơn.')
        table='db_customer_orders' if scope=='customer_po' else 'db_supplier_orders'
        choose(table,lambda r:key(r,fields) in wanted)
        if not chosen[table]:raise ValueError('PO không còn tồn tại. Hãy chọn lại.')
    elif scope=='quote':
        # 20/11 xoá 1 phiên bản báo giá (khách + số BG [+ ngày]); bản -R khác giữ nguyên. Chặn khi đã gắn PO.
        quotes=[q for q in identity.get('quotes',[identity]) if isinstance(q,dict)]
        wanted={(norm(q.get('customer')),norm(q.get('quote_no'))):norm(q.get('date')) for q in quotes}
        if not wanted or any(not all(k) for k in wanted):raise ValueError('Chưa đủ khách / số báo giá để xác định chính xác báo giá.')
        def is_quote(r):
            k=(norm(r.get('customer')),norm(r.get('quote_no')))
            return k in wanted and not str(r.get('history_id','')).startswith('IMP-') and (not wanted[k] or norm(r.get('date'))==wanted[k])
        choose('crm_quotations_log',is_quote)
        if not chosen['crm_quotations_log']:raise ValueError('Báo giá không còn tồn tại. Hãy chọn lại.')
        rows=[baseline['crm_quotations_log'][i] for i in chosen['crm_quotations_log']]
        hist={(norm(r.get('customer')),norm(r.get('history_id'))) for r in rows if norm(r.get('history_id'))}
        linked=sorted({str(l.get('quote_no') or l.get('history_id')) for l in baseline['crm_po_quote_links']
                       if (norm(l.get('customer_key')),norm(l.get('history_id'))) in hist or (norm(l.get('customer_key')),norm(l.get('quote_no'))) in wanted})
        if linked:raise ValueError('Báo giá đã gắn PO ('+', '.join(linked)+'). Xoá / sửa PO ở Quản lý PO trước; chưa xoá dữ liệu.')
        base=lambda q:re.sub(r'-r\d+$','',norm(q))
        fams={(c,base(q)) for c,q in wanted}
        won=sorted({str(o.get('po_no') or '?') for o in baseline['crm_quote_outcomes'] if norm(o.get('status'))=='won'
                    and (norm(o.get('customer')),base(o.get('quote_no'))) in fams and (not norm(o.get('quote_rev')) or (norm(o.get('customer')),norm(o.get('quote_rev'))) in wanted)})
        if won:raise ValueError('Báo giá đã có item TRÚNG (PO '+', '.join(won)+'). Xoá / sửa PO ở Quản lý PO trước; chưa xoá dữ liệu.')
        # Kết quả trượt / chờ lưu theo SỐ BG GỐC (chung các bản -R): chỉ xoá khi không còn bản nào của báo giá đó.
        left={(norm(r.get('customer')),base(r.get('quote_no'))) for i,r in enumerate(baseline['crm_quotations_log'])
              if i not in chosen['crm_quotations_log'] and not str(r.get('history_id','')).startswith('IMP-')}
        gone=fams-left
        choose('crm_quote_outcomes',lambda r:(norm(r.get('customer')),base(r.get('quote_no'))) in gone and norm(r.get('status'))!='won')
    elif scope=='rows':
        table=identity.get('table');ids={str(x) for x in identity.get('ids',[]) if x is not None}
        if table not in ('crm_purchases','crm_projects'):raise ValueError('Bảng xoá dòng không hợp lệ.')
        if not ids:raise ValueError('Chưa chọn dòng.')
        choose(table,lambda r:str(r.get('id')) in ids)
    else:raise ValueError('Phạm vi xoá không hợp lệ.')
    # Selected PO numbers can also exist only in old stock. Include their children,
    # but never make deleting a stock row delete its parent PO.
    changed=True
    while changed:
        changed=0
        for parent,child,pairs,conditions in EDGES:
            keys={key(baseline[parent][i],[a for a,b in pairs]) for i in chosen[parent]}-{None}
            if keys:
                ambiguous={key(r,[a for a,b in pairs]) for i,r in enumerate(baseline[parent]) if i not in chosen[parent]} & keys
                if ambiguous and any(key(r,[b for a,b in pairs]) in ambiguous and all(norm(r.get(k))==norm(v) for k,v in conditions.items()) for r in baseline[child]):
                    raise ValueError('Liên kết '+child+' dùng chung nhiều đơn. Hãy chọn đủ nhóm PO liên quan; chưa xoá dữ liệu.')
                changed+=choose(child,lambda r:key(r,[b for a,b in pairs]) in keys and all(norm(r.get(k))==norm(v) for k,v in conditions.items()))
        # A shared document must be rebuilt in full; never silently delete only
        # this PO's lines and leave stale totals for the remaining orders.
        for header,lines,fk in [('crm_shipments','crm_shipment_lines','shipment_id'),('crm_customs_valuation_batches','crm_customs_valuation_lines','batch_id')]:
            affected={norm(baseline[lines][i].get(fk)) for i in chosen[lines]}
            untouched={norm(r.get(fk)) for i,r in enumerate(baseline[lines]) if i not in chosen[lines]}
            if affected & untouched:
                raise ValueError('Chứng từ / kiện hàng dùng chung nhiều PO ('+header+'). Hãy chọn đủ nhóm PO liên quan; chưa xoá dữ liệu.')
            changed+=choose(header,lambda r:norm(r.get('id')) in affected-untouched)
        for declaration in baseline['crm_customs_decl']:
            for field,source in [('supplier_pos','db_supplier_orders'),('customer_pos','db_customer_orders')]:
                numbers={norm(baseline[source][i].get('po_number')) for i in chosen[source]}
                linked={norm(x) for x in str(declaration.get(field) or '').split(',') if x.strip()}
                if linked & numbers:
                    if any(i not in chosen[source] and norm(r.get('po_number')) in linked & numbers for i,r in enumerate(baseline[source])):
                        raise ValueError('Số PO trên tờ khai trùng giữa nhiều đối tác. Hãy chọn đủ nhóm PO; chưa xoá dữ liệu.')
                    if linked-numbers:
                        raise ValueError('Tờ khai dùng chung nhiều PO. Hãy chọn đủ nhóm PO liên quan; chưa xoá dữ liệu.')
                    changed+=choose('crm_customs_decl',lambda r:r==declaration)
        # Supplier payment schedules are aggregated by supplier + PO number,
        # even if historical data has no Tracking row. Delete the whole group.
        supplier_groups={key(baseline['db_supplier_orders'][i],('supplier','po_number')) for i in chosen['db_supplier_orders']}
        if any(i not in chosen['db_supplier_orders'] and key(r,('supplier','po_number')) in supplier_groups for i,r in enumerate(baseline['db_supplier_orders'])):
            raise ValueError('PO NCC dùng chung nhiều PO khách. Hãy chọn đủ nhóm liên quan; chưa xoá dữ liệu.')
        for document in baseline['crm_documents']:
            if document.get('deleted'):continue
            linked={norm(x) for x in re.split(r'[;,]',str(document.get('po_no') or '')) if x.strip()}
            customer=norm(document.get('customer'))
            selected=set();existing=set()
            for source in ('db_customer_orders','db_supplier_orders'):
                for i,row in enumerate(baseline[source]):
                    if norm(row.get('customer'))==customer:
                        existing.add(norm(row.get('po_number')))
                        if i in chosen[source]:selected.add(norm(row.get('po_number')))
            if linked & selected:
                if linked-selected:
                    raise ValueError('Chứng từ dùng chung nhiều PO. Hãy chọn đủ nhóm PO trên chứng từ; chưa xoá dữ liệu.')
                changed+=choose('crm_documents',lambda r:r==document)
    # Tables without a partner field must never be matched to an ambiguous PO number.
    selected_supplier=[baseline['db_supplier_orders'][i] for i in chosen['db_supplier_orders']]
    selected_customer=[baseline['db_customer_orders'][i] for i in chosen['db_customer_orders']]
    for rows,table,field in [(selected_supplier,'crm_customs_lines','supplier_po'),(selected_customer,'crm_project_costs','ref_po'),(selected_supplier+selected_customer,'crm_bill_inbox','po_no')]:
        numbers={norm(r.get('po_number')) for r in rows}-{''}
        for number in numbers:
            identities={key(r,('customer','customer_po','supplier','po_number')) for r in baseline['db_supplier_orders'] if norm(r.get('po_number'))==number}
            identities|={key(r,('customer','po_number')) for r in baseline['db_customer_orders'] if norm(r.get('po_number'))==number}
            unselected=any(i not in chosen[src] and norm(r.get('po_number'))==number for src in ('db_customer_orders','db_supplier_orders') for i,r in enumerate(baseline[src]))
            if unselected and len(identities)>1 and any(norm(r.get(field))==number for r in baseline[table]):
                raise ValueError('Số PO trùng giữa nhiều đối tác ở bảng '+table+'. Cần làm rõ liên kết trước khi xoá.')
        choose(table,lambda r:norm(r.get(field)) in numbers)
    # Deleting lines selected by an old natural key must still close over dependants.
    # Progress events carry target IDs and cannot be removed by a PO number alone.
    for target,kind in [('crm_tracking','tracking'),('crm_payments','payment'),('crm_po_follow','follow'),('db_supplier_orders','supplier')]:
        ids={str(baseline[target][i].get('id')) for i in chosen[target]}
        choose('crm_progress_events',lambda r:norm(r.get('target_kind'))==kind and str(r.get('target_id')) in ids)
    updates={}
    stock_ids={str(baseline['crm_purchases'][i].get('id')) for i in chosen['crm_purchases']}
    customer_keys={key(r,('customer','po_number')) for r in selected_customer}
    quote_keys={(norm(baseline['crm_quotations_log'][i].get('customer')),norm(baseline['crm_quotations_log'][i].get('quote_no'))) for i in chosen['crm_quotations_log']}
    for table in ('crm_po_quote_links','crm_projects','crm_customs_decl'):
        for i,row in enumerate(baseline[table]):
            if i in chosen[table]:continue
            after=deepcopy(row)
            if table=='crm_po_quote_links' and isinstance(row.get('stock_ids'),list):
                after['stock_ids']=[x for x in row['stock_ids'] if str(x) not in stock_ids]
            if table=='crm_projects':
                for field,keys in [('po_refs',customer_keys),('quote_refs',quote_keys)]:
                    if isinstance(row.get(field),str) and any((norm(row.get('customer_name')),norm(x)) in keys for x in row[field].split(',')):
                        after[field]=', '.join(x.strip() for x in row[field].split(',') if (norm(row.get('customer_name')),norm(x)) not in keys and x.strip())
            if table=='crm_customs_decl':
                for field,rows in [('supplier_pos',selected_supplier),('customer_pos',selected_customer)]:
                    numbers={norm(r.get('po_number')) for r in rows}
                    if isinstance(row.get(field),str):
                        parts=[x.strip() for x in row[field].split(',') if x.strip()]
                        removed=[x for x in parts if norm(x) in numbers]
                        if removed:
                            # A declaration can cover multiple POs: preserve other links and header.
                            after[field]=', '.join(x for x in parts if norm(x) not in numbers)
            if after!=row:updates.setdefault(table,[]).append({'before':row,'after':after})
    deletes={t:[baseline[t][i] for i in sorted(ids)] for t,ids in chosen.items() if ids}
    # The database intentionally forbids physically deleting documents. Moving
    # their complete records to the existing trash removes them from operation
    # while preserving the original files and allowing exact snapshot recovery.
    for table,extra in SOFT_DELETE.items():
        for row in deletes.pop(table,[]):
            if not row.get('deleted'):
                after=deepcopy(row);after['deleted']=True
                if extra:after.update(zip(extra,(actor,datetime.now(timezone.utc).isoformat())))
                updates.setdefault(table,[]).append({'before':row,'after':after})
    # Known dependency graph is used for deletion and reversed for restore.
    pending=set(deletes);order=[]
    while pending:
        leaves=sorted(t for t in pending if not any(p==t and c in pending for p,c in DELETE_AFTER))
        if not leaves:raise ValueError('Liên kết vòng; chưa xoá dữ liệu.')
        order+=leaves;pending.difference_update(leaves)
    # 21/11: chỉ gửi đối chiếu (baseline) các bảng bị xoá/sửa + bảng liên kết trực tiếp. Gửi cả 47 bảng (~10MB)
    # làm RPC crm_recover_data quá 8s (statement timeout) -> xoá báo giá/PO trên dữ liệu thật báo lỗi.
    touched=set(deletes)|set(updates)
    keep=touched|{a for a,b,_,_ in EDGES if b in touched}|{b for a,b,_,_ in EDGES if a in touched}
    if scope=='quote':keep|={'crm_quote_outcomes','crm_po_quote_links','crm_projects'}
    baseline={t:baseline[t] for t in sorted(keep)}
    return {'version':1,'scope':scope,'identity':identity,'baseline':baseline,'deletes':deletes,'updates':updates,'order':order,
            'counts':{t:len(rows) for t,rows in deletes.items()},'updated_counts':{t:len(rows) for t,rows in updates.items()}}

