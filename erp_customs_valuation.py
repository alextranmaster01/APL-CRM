"""APL CRM — customs import valuation worksheet (STAGING).
No alteration of supplier or customer PO values; proposal != customs declaration.
Server-side authenticated role context inherited from existing Streamlit app.
"""
from __future__ import annotations
from erp_hint import hint as ihint  # 23/11: chữ giải thích → nút ⓘ
from erp_origin import printed
import ast
import io
import operator
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timezone
from uuid import uuid4

BATCH = "crm_customs_valuation_batches"
LINES = "crm_customs_valuation_lines"
AUDIT = "crm_customs_valuation_audit"
_ALLOWED = {"BUY", "SALE", "RATE", "QTY", "FX", "FREIGHT", "INSURANCE"}
_OPS = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul, ast.Div:operator.truediv}
SAFE_FIELDS = ("item_code","item_name","part_number","model","brand","specs","material",
               "usage","origin","condition","hs_code","qty","uom","buy_unit","buy_currency",
               "sale_unit","sale_currency","formula","reference_unit","declaration_unit",
               "declaration_currency","fx_rate","net_kg","gross_kg","invoice_no","package_no","evidence")


def D(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        x=Decimal(str(value).replace(",",""))
        if not x.is_finite():
            raise ValueError("Non-finite numeric")
        return x
    except (InvalidOperation,ValueError) as e:
        raise ValueError(f"Số không hợp lệ: {value}") from e


def calc_formula(formula, values):
    """Tiny Excel-style AST interpreter. Never eval/exec, no arbitrary functions."""
    text=(formula or "").strip().upper()
    if not text.startswith("=") or len(text)>220:
        raise ValueError("Công thức phải bắt đầu bằng = và tối đa 220 ký tự")
    text=re.sub(r"(\d+(?:\.\d+)?)%",lambda m:"("+m.group(1)+"/100)",text[1:])
    try: tree=ast.parse(text,mode="eval")
    except SyntaxError as e: raise ValueError("Cú pháp công thức không hợp lệ") from e
    steps=[0]
    def walk(node,depth=0):
        steps[0]+=1
        if depth>15 or steps[0]>80:
            raise ValueError("Công thức quá phức tạp")
        if isinstance(node,ast.Expression): return walk(node.body,depth+1)
        if isinstance(node,ast.Constant) and type(node.value) in (float,int):
            return Decimal(str(node.value))
        if isinstance(node,ast.Name) and node.id in _ALLOWED:
            x=D(values.get(node.id))
            if x is None: raise ValueError(f"Thiếu giá trị {node.id}")
            return x
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            val=walk(node.operand,depth+1)
            return -val if isinstance(node.op,ast.USub) else val
        if isinstance(node,ast.BinOp) and type(node.op) in _OPS:
            a,b=walk(node.left,depth+1),walk(node.right,depth+1)
            if isinstance(node.op,ast.Div) and b==0: raise ValueError("Chia cho 0")
            return _OPS[type(node.op)](a,b)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
            name=node.func.id
            args=[walk(x,depth+1) for x in node.args]
            if name=="MIN" and args: return min(args)
            if name=="MAX" and args: return max(args)
            if name=="ROUND" and len(args)==2:
                places=int(args[1])
                if places<-6 or places>8: raise ValueError("ROUND: số chữ số ngoài giới hạn")
                return args[0].quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)
        raise ValueError("Công thức chứa hàm, tên hoặc thao tác không được phép")
    ans=walk(tree)
    if not ans.is_finite() or abs(ans)>Decimal("1e16"):
        raise ValueError("Kết quả nằm ngoài giới hạn")
    return ans


def values_for(row,rate,freight=0,insurance=0):
    return {"BUY":row.get("buy_unit"),"SALE":row.get("sale_unit"),"RATE":rate,
            "QTY":row.get("qty"),"FX":row.get("fx_rate"),
            "FREIGHT":freight,"INSURANCE":insurance}


def row_from_supplier(source):
    qty=D(source.get("qty")) or Decimal(0)
    buy=D(source.get("buying_price_rmb"))
    sale=None
    return dict(source_supplier_line_id=source.get("id"),supplier_po=str(source.get("po_number") or ""),
        customer_po=str(source.get("customer_po") or ""),customer=str(source.get("customer") or ""),
        supplier=str(source.get("supplier") or ""),item_code=str(source.get("item_code") or ""),
        item_name=printed(source.get("item_name")),specs=printed(source.get("specs")),   # khai HQ: không in nhãn Original/Copy nội bộ
        qty=float(qty),uom="PCS",buy_unit=float(buy) if buy is not None else None,
        buy_currency="RMB",sale_unit=sale,sale_currency="VND",
        formula="=BUY",review_status="UNVERIFIED",declaration_currency="RMB")


def spreadsheet_bytes(batch, rows, approved=False):
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active;ws.title="CUSTOMS DATA"
    cols=[("Supplier PO","supplier_po"),("Customer PO","customer_po"),("Supplier","supplier"),
      ("Item code","item_code"),("Item name","item_name"),("Part number","part_number"),
      ("Model","model"),("Brand","brand"),("Detailed specifications","specs"),
      ("Material","material"),("Function / Usage","usage"),("Condition","condition"),
      ("Country of Origin","origin"),("HS Code - verify","hs_code"),("Quantity","qty"),
      ("Unit","uom"),("Proposed declaration unit value","declaration_unit"),
      ("Declaration currency","declaration_currency"),("Invoice number","invoice_no"),
      ("AWB / Package","package_no"),("Net weight kg","net_kg"),("Gross weight kg","gross_kg"),
      ("Evidence","evidence")]
    ws.append([x[0] for x in cols]+["Declaration total"])
    for r in rows:
        line=[r.get(field) for _,field in cols]
        qty=D(r.get("qty"));price=D(r.get("declaration_unit"))
        total=qty*price if qty is not None and price is not None else None
        ws.append([clean_excel(v) for v in line]+[float(total) if total is not None else None])
    qa=wb.create_sheet("VALIDATION")
    qa.append(["Line","PO NCC","Item code","Needs review"])
    needed=("specs","origin","hs_code","qty","declaration_unit","declaration_currency")
    for i,r in enumerate(rows,2):
        missing=[k for k in needed if r.get(k) is None or str(r.get(k)).strip()==""]
        if missing or r.get("review_status")!="VERIFIED":
            qa.append([i,r.get("supplier_po"),r.get("item_code"),", ".join(missing or ["Status unverified"])])
    inf=wb.create_sheet("EXPORT INFO")
    for pair in (("Batch",batch.get("batch_code")),("Status",batch.get("status")),
                 ("Version",batch.get("version")),("Approved export",str(approved)),
                 ("Exported UTC",datetime.now(timezone.utc).isoformat()),
                 ("Note","DRAFT — NOT FOR FILING" if not approved else "APPROVED FOR BROKER REVIEW")):
        inf.append(pair)
    for sheet in wb:
        sheet.freeze_panes="A2";sheet.auto_filter.ref=sheet.dimensions
        for cell in sheet[1]:
            cell.fill=PatternFill("solid",fgColor="10355B")
            cell.font=Font(color="FFFFFF",bold=True)
            cell.alignment=Alignment(wrap_text=True,vertical="center")
        sheet.row_dimensions[1].height=34
        for col in sheet.columns:
            letter=get_column_letter(col[0].column)
            width=min(48,max(14,max(len(str(c.value or "")) for c in list(col)[:100])+3))
            sheet.column_dimensions[letter].width=width
            for c in col[1:]: c.alignment=Alignment(wrap_text=True,vertical="top")
    out=io.BytesIO();wb.save(out);return out.getvalue()


def clean_excel(value):
    # prevent spreadsheet formula injection in content coming from suppliers/POs
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
        return "'"+value
    return value


CUSTOMS_COLS=[("No.",None),("Supplier","supplier"),("Item code","item_code"),("Description","item_name"),("English name for customs","customs_name"),("Part number","part_number"),
    ("Model","model"),("Brand","brand"),("Specifications","specs"),("Material","material"),("Function / Usage","usage"),
    ("Condition","condition"),("Country of Origin","origin"),("HS Code","hs_code"),("Quantity","qty"),("Unit","uom"),
    ("Unit price (VND)","declaration_unit"),("Amount (VND)","_amount"),("Invoice number","invoice_no"),("AWB / Package","package_no"),
    ("Net weight kg","net_kg"),("Gross weight kg","gross_kg")]


def quick_rows(sources, po, pct, hist=(), taxes=None):
    """16/11 anh Alex: chọn PO (NCC hoặc PO khách) → item; giá khai VND/1 = (pct% × giá bán / (1 + thuế NK%)) / SL,
    lấy giá bán + thuế NK từ bảng chi phí PO khách (crm_shared_history.full_data) theo mã hàng. Thiếu bảng chi phí → None."""
    import erp_customs_profit as H
    k=lambda v:str(v or "").strip().casefold()
    r=Decimal(str(pct))/100;cost={}
    for h in hist or ():
        for i in H.full_data(h): cost.setdefault((k(h.get("customer")),k(h.get("quote_no")),k(i.get("Item code"))),i)
    out=[]
    for src in sources:
        if po not in (k(src.get("po_number")),k(src.get("customer_po"))):continue
        row=row_from_supplier(src)
        if row["qty"]<=0:continue
        vnd=D(src.get("buying_price_vnd"));it=cost.get((k(row["customer"]),k(row["customer_po"]),k(row["item_code"])))
        dv=tp=None;pc={}
        if it is not None and D(it.get("Q'ty")):
            ov=H._ov((taxes or {}).get(k(row["item_code"])));x=H.item_rates(it)
            x={kk:(x[kk] if ov[kk] is None else ov[kk]) for kk in H.OV_KEYS}   # 18/11: mặc định = báo giá, sửa được ở đây
            pc={kk:float((x[kk]*100).quantize(Decimal("0.01"),ROUND_HALF_UP)) for kk in H.OV_KEYS};tp=pc["t"]
            dv=float((H.declared(it,r,x["t"])[0]/D(it.get("Q'ty"))).quantize(Decimal("1"),ROUND_HALF_UP))
        ex="".join(f";{kk.upper()}={pc[kk]:g}%" for kk in "vgub") if pc else ""
        row.update(reference_unit=float(vnd) if vnd is not None else None,fx_rate=float(D(src.get("exchange_rate"))) if D(src.get("exchange_rate")) is not None else None,
                   declaration_unit=dv,declaration_currency="VND",tax_pct=tp,vat_pct=pc.get("v"),gap_pct=pc.get("g"),eu_pct=pc.get("u"),buyer_pct=pc.get("b"),
                   sale_unit=float(D(it.get("Total price(VND)"))/D(it.get("Q'ty"))) if dv is not None else None,
                   formula=(f"=SALE*(1-{100-float(pct):g}%)/(1+{tp:g}%)"+ex) if tp is not None else f"=SALE*(1-{100-float(pct):g}%)/(1+T)")
        out.append(row)
    return out


def customs_sheet_bytes(rows):
    """File gửi khai hải quan: chỉ thông tin hàng + giá khai VND, KHÔNG có giá mua nội bộ."""
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment
    wb=Workbook();ws=wb.active;ws.title="CUSTOMS DECLARATION"
    ws.append([c for c,_ in CUSTOMS_COLS])
    for n,r in enumerate(rows,1):
        amt=(D(r.get("declaration_unit")) or 0)*(D(r.get("qty")) or 0)
        ws.append([n if f is None else float(amt) if f=="_amount" else clean_excel(r.get(f)) for _,f in CUSTOMS_COLS])
    ai=[f for _,f in CUSTOMS_COLS].index("_amount");tot=[None]*len(CUSTOMS_COLS)
    tot[ai-1]="TOTAL";tot[ai]=sum(ws.cell(i,ai+1).value or 0 for i in range(2,ws.max_row+1));ws.append(tot)
    ws.freeze_panes="A2"
    for c in ws[1]:
        c.fill=PatternFill("solid",fgColor="10355B");c.font=Font(color="FFFFFF",bold=True);c.alignment=Alignment(wrap_text=True,vertical="center")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width=min(40,max(10,max(len(str(c.value or "")) for c in col)+2))
    out=io.BytesIO();wb.save(out);return out.getvalue()


SAVE_FIELDS=("source_supplier_line_id","supplier_po","customer_po","customer","supplier","item_code","item_name","specs","qty","uom",
             "buy_unit","buy_currency","reference_unit","fx_rate","declaration_unit","declaration_currency","formula")


def save_quick(fetch_rows, insert, update, actor, rows, pct):
    """Lưu giá khai 1 PO NCC vào crm_customs_valuation_* (lô 'HQ-<PO NCC>', ghi đè dòng cũ theo dòng PO NCC) + audit trước/sau.
    Net Profit mọi tab đọc lại tỉ lệ này (erp_customs_profit.saved_rates)."""
    po=rows[0]["supplier_po"];code="HQ-"+po
    batch=next((b for b in fetch_rows(BATCH) if str(b.get("batch_code"))==code),None)
    if batch is None:
        insert(BATCH,[{"batch_code":code,"status":"APPROVED","currency":"VND","supplier_po":po,"customer_po":rows[0]["customer_po"],
                       "supplier":rows[0]["supplier"],"notes":f"Giá khai = {pct}% giá mua VND","created_by":actor,"updated_by":actor}])
        batch=next(b for b in fetch_rows(BATCH) if str(b.get("batch_code"))==code)
    else:
        update(BATCH,{"status":"APPROVED","currency":"VND","notes":f"Giá khai = {pct}% giá mua VND","updated_by":actor,
                      "version":int(batch.get("version") or 1)+1},"id",batch["id"])
    old={str(x.get("source_supplier_line_id")):x for x in fetch_rows(LINES) if str(x.get("batch_id"))==str(batch["id"])}
    adds,before=[],[]
    for r in rows:
        data={f:r.get(f) for f in SAVE_FIELDS}
        o=old.get(str(r.get("source_supplier_line_id")))
        if o:
            before.append({"item_code":o.get("item_code"),"declaration_unit":o.get("declaration_unit"),"currency":o.get("declaration_currency")})
            update(LINES,data,"id",o["id"])
        else: adds.append(dict(data,batch_id=batch["id"]))
    if adds: insert(LINES,adds)
    insert(AUDIT,[{"batch_id":batch["id"],"actor":actor,"action":"SAVE_DECLARED_PRICE",
                   "details":{"pct":float(pct),"before":before,"after":[{"item_code":r["item_code"],"declaration_unit":r["declaration_unit"]} for r in rows]}}])
    return code


def _profit_preview(st, hist, rows, pct, taxes=None):
    """2 mức lãi của PO khách theo đúng % đang nhập (xem trước khi lưu)."""
    import erp_customs_profit as H
    r=Decimal(str(pct))/100
    for cus,cpo in sorted({(x["customer"],x["customer_po"]) for x in rows if x["customer_po"]}):
        _,t=H.po_view(hist,cus,cpo,rate=r,taxes=taxes)
        if not t or not any(t.values()):
            st.caption(f"PO khách {cpo}: chưa có bảng chi phí (báo giá → PO) nên chưa tính được lãi.");continue
        c=st.columns(4)
        c[0].metric(f"PO khách {cpo} · Doanh thu",f"{t['Trị giá bán']:,.0f}")
        c[1].metric(f"Giá nhập khai ({100-pct:g}% profit)",f"{t['Giá mua khai HQ']:,.0f}",f"Thuế NK theo giá khai {t['Thuế NK khai HQ']:,.0f}",delta_color="off",delta_arrow="off")
        c[2].metric("Lãi lý thuyết",f"{t['Lãi lý thuyết']:,.0f}")
        if t['Giá mua khai HQ']<t['Giá mua PO']:st.warning(f"PO khách {cpo}: giá khai {t['Giá mua khai HQ']:,.0f} thấp hơn giá mua {t['Giá mua PO']:,.0f}, dễ bị HQ hỏi. Giảm % profit hoặc kiểm thuế NK %.")
        c[3].metric("Net Profit",f"{t['Lãi theo HQ']:,.0f}",f"{t['Lãi theo HQ']-t['Lãi lý thuyết']:+,.0f} so lý thuyết",delta_arrow="off")
        mg=t['Lãi theo HQ']/t['Trị giá bán']*100 if t['Trị giá bán'] else 0
        rest=t['Trị giá bán']-t['Giá mua PO']-t['Thuế NK khai HQ']-t['VAT NK chi phí']-t['GAP']-t['End user']-t['Buyer']-t['Lãi theo HQ']
        st.caption(f"PO khách {cpo} · Net Profit = Doanh thu − Giá mua {t['Giá mua PO']:,.0f} − Thuế NK {t['Thuế NK khai HQ']:,.0f} − VAT NK {t['VAT NK chi phí']:,.0f}"
                   f" − GAP {t['GAP']:,.0f} − End user {t['End user']:,.0f} − Buyer {t['Buyer']:,.0f}"+(f" − Quản lý/vận chuyển {rest:,.0f}" if abs(rest)>=1 else "")+f" → {t['Lãi theo HQ']:,.0f} ({mg:.2f}%)")


def render_quick(st, pd, sources, fetch_rows=None, insert=None, update=None, actor="unknown", hist=(), customs_name=None, show_profit=None, hs_of=None):
    """Chọn PO → item tự hiện → gõ % → giá khai VND → 💾 Lưu (tính Net Profit) / ⬇ Xuất Excel gửi khai hải quan."""
    k=lambda v:str(v or "").strip().casefold()
    opts={}
    for s_ in sources:
        if not str(s_.get("po_number") or "").strip():continue
        opts.setdefault(k(s_.get("po_number")),f"{s_.get('po_number')} · {s_.get('supplier') or ''} · PO khách {s_.get('customer_po') or '—'} · {s_.get('customer') or ''}")
    saved={}
    if fetch_rows:
        bid={str(b.get("id")):b for b in fetch_rows(BATCH) if str(b.get("batch_code") or "").startswith("HQ-")}
        for l in fetch_rows(LINES):
            b=bid.get(str(l.get("batch_id")))
            if b: saved[k(l.get("supplier_po"))]=b
    c1,c2=st.columns([4,1])
    po=c1.selectbox("PO",sorted(opts,key=lambda x:opts[x],reverse=True),index=None,format_func=opts.get,key="cv_quick_po",
                    placeholder="Gõ số PO NCC / PO khách / tên khách…",label_visibility="collapsed")
    prof=c2.number_input("% profit",min_value=0.0,max_value=90.0,value=5.0,step=0.5,key="cv_quick_pct",format="%g",
                        help="Giá khai D = giá bán cuối × (1 − % profit) / (1 + thuế NK%). Thuế NK, VAT, GAP, End user, Buyer % sửa từng dòng trong bảng")
    pct=100-prof
    if not po:
        ihint(st, "Bước tiếp: chọn PO ▸ chỉnh % profit (giá khai = giá bán × (1 − % profit) / (1 + thuế NK%)) ▸ 💾 Lưu giá khai (Net Profit dùng số này) ▸ ⬇ Xuất Excel gửi khai hải quan.");return
    ed_key=f"cv_quick_ed_{po}"   # thuế NK % sửa từng dòng: đọc trước khi vẽ để giá khai tính ngay theo số mới
    import erp_customs_profit as H
    sv=H.saved_rates([l for l in (fetch_rows(LINES) if fetch_rows else []) if k(l.get("supplier_po"))==po or k(l.get("customer_po"))==po])
    taxes={key[2]:H._ov(t) for key,t in sv.items() if len(key)==3}   # tỷ lệ đã lưu lần trước làm mặc định
    base=quick_rows(sources,po,pct,hist,taxes)
    for i,ch in ((st.session_state.get(ed_key) or {}).get("edited_rows") or {}).items():   # 18/11: sửa Thuế NK/VAT/GAP/End user/Buyer % từng dòng
        if int(i)>=len(base):continue
        o=taxes.setdefault(k(base[int(i)]["item_code"]),H._ov(None))
        for kk,lab in H.OV_LABELS.items():
            if ch.get(lab) is not None: o[kk]=Decimal(str(ch[lab]))/100
    rows=quick_rows(sources,po,pct,hist,taxes)
    if not rows:st.info("PO này chưa có item có số lượng.");return
    for r in rows: r["customs_name"]=customs_name(r["item_code"],r["item_name"]) if customs_name else ""   # 16/11: tên khai HQ từ bảng gốc
    for r in rows: r["hs_code"]=hs_of(r["item_code"],r["item_name"]) if hs_of else ""   # 16/11: mã HS đã lưu theo mã hàng → bảng + Excel khai HQ
    df=pd.DataFrame([{"PO NCC":r["supplier_po"],"PO khách":r["customer_po"],"Mã hàng":r["item_code"],"Tên hàng":r["item_name"],"English name for customs":r["customs_name"],"Mã HS":r["hs_code"],"SL":r["qty"],"Giá bán unit (VND)":r.get("sale_unit"),"Thuế NK %":r.get("tax_pct"),
                      "Giá mua unit (RMB)":r["buy_unit"],"Total (RMB)":(r["buy_unit"] or 0)*r["qty"],
                      "Giá mua unit (VND)":r["reference_unit"],"Total (VND)":(r["reference_unit"] or 0)*r["qty"],
                      "Giá khai HQ unit (VND)":r["declaration_unit"],"Total khai HQ (VND)":(r["declaration_unit"] or 0)*r["qty"]} for r in rows])
    cfg={c:st.column_config.NumberColumn(format="localized") for c in df.columns if "Giá" in c or "Total" in c}
    st.dataframe(df,hide_index=True,width="stretch",column_config=cfg)
    # Ô sửa thuế NK % từng dòng: dữ liệu cố định (theo base) để Streamlit không xoá số vừa sửa khi giá khai tính lại
    if show_profit is None: show_profit=bool(hist)   # gọi trực tiếp có hist = được xem lãi
    # 18/11 anh Alex: Thuế NK, VAT, GAP, End user, Buyer % lấy từ báo giá, sửa được khi khai HQ -> Net Profit cập nhật ngay
    ecols=[("t","tax_pct")]+([("v","vat_pct"),("g","gap_pct"),("u","eu_pct"),("b","buyer_pct")] if show_profit else [])
    st.caption("✎ Sửa % từng dòng (mặc định theo báo giá / lần lưu trước): "+" · ".join(H.OV_LABELS[kk] for kk,_ in ecols))
    st.data_editor(pd.DataFrame([{"Mã hàng":r["item_code"],"Tên hàng":r["item_name"],**{H.OV_LABELS[kk]:r.get(f) for kk,f in ecols}} for r in base]),hide_index=True,width="stretch",
                   column_config={H.OV_LABELS[kk]:st.column_config.NumberColumn(H.OV_LABELS[kk]+" ✎",min_value=0.0,max_value=100.0,step=0.5,format="%g") for kk,_ in ecols},
                   disabled=["Mã hàng","Tên hàng"],key=ed_key)
    miss=sum(r["declaration_unit"] is None for r in rows)
    if miss: st.warning(f"{miss} item chưa có bảng chi phí PO khách (giá bán, thuế NK) nên chưa tính được giá khai. Lưu PO khách có bảng chi phí trước.")
    if show_profit: _profit_preview(st,hist,rows,pct,taxes)
    b=saved.get(k(rows[0]["supplier_po"]))
    st.caption(f"{len(rows)} item · Tổng khai {df['Total khai HQ (VND)'].sum():,.0f} VND · "
               +(f"Đã lưu ({b.get('notes')}, phiên bản {b.get('version')}) – Net Profit đang dùng số đã lưu." if b
                 else "Chưa lưu – Net Profit đang tạm tính 95%. Bấm 💾 Lưu giá khai để chốt."))
    a1,a2=st.columns(2)
    if insert and a1.button("💾 Lưu giá khai",key="cv_quick_save",type="primary",width="stretch",disabled=bool(miss)):
        try:
            code=save_quick(fetch_rows,insert,update,actor,rows,pct)
            st.toast(f"Đã lưu giá khai {code} · Net Profit các tab đã cập nhật");st.rerun()
        except Exception as e: st.error("Không lưu được giá khai: "+str(e)[:200])
    name=rows[0]["supplier_po"] or po
    a2.download_button("⬇ Xuất Excel",customs_sheet_bytes(rows),file_name=f"Khai_HQ_{re.sub(r'[^A-Za-z0-9_-]+','_',name)}.xlsx",
                       key="cv_quick_xlsx",width="stretch",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def render(st, fetch_rows, insert, update, user, show_profit=False, customs_name=None, hs_of=None):
    """Integrated inside the existing authorized Invoice(HQ)/Tracking tab."""
    import pandas as pd
    try:
        batches=fetch_rows(BATCH)
        sources=fetch_rows("db_supplier_orders")
        customer_sources=fetch_rows("db_customer_orders")
    except Exception as e:
        st.error("Không đọc được dữ liệu Hải quan: "+str(e)[:180]);return
    if not isinstance(batches,list) or not isinstance(sources,list):
        st.error("Nguồn dữ liệu chưa sẵn sàng.");return
    actor=str((user or {}).get("username") or (user or {}).get("full_name") or "unknown")
    render_quick(st,pd,sources,fetch_rows,insert,update,actor,hist=fetch_rows("crm_shared_history"),customs_name=customs_name,show_profit=show_profit,hs_of=hs_of)
    if not st.toggle("Lô đã lưu (lưu công thức, duyệt, phiên bản)",key="cv_show_batches"):return
    bleft,bright=st.columns([3,1])
    with bleft:
        choices={str(b.get("batch_code")):b for b in batches}
        selected=st.selectbox("Lô nhập khẩu đã lưu",["— Chọn lô —"]+sorted(choices,reverse=True),
                              key="customs_value_batch")
    with bright:
        if st.button("➕ Tạo lô mới",key="customs_value_new",width="stretch"):
            code="IMP-"+datetime.now(timezone.utc).strftime("%Y%m%d")+"-"+uuid4().hex[:6].upper()
            try:
                insert(BATCH,[{"batch_code":code,"created_by":actor,"updated_by":actor}])
                st.success(f"Đã tạo lô {code}. Chọn lô trong danh sách để tiếp tục.")
                st.rerun()
            except Exception as e:
                st.error("Không thể lưu lô mới: "+str(e)[:180])
    batch=choices.get(selected)
    if not batch:
        st.info("Tạo hoặc chọn một lô để lấy item từ PO NCC, lưu công thức và xuất Excel.")
        return
    status=batch.get("status") or "DRAFT"
    st.caption(f"Trạng thái: {status} · Phiên bản: {batch.get('version',1)} · "
               f"Mã lô: {batch.get('batch_code')}")
    editable=status in ("DRAFT","REVIEW")
    if editable:
        distinct=sorted({str(r.get("po_number") or "") for r in sources if r.get("po_number")})
        po=st.selectbox("Chọn PO NCC để lấy item",["— Chọn PO NCC —"]+distinct,
                         key="customs_value_po")
        if st.button("📥 Thêm tất cả item PO vào lô",key="customs_value_import",
                     disabled=po=="— Chọn PO NCC —"):
            existing=fetch_rows(LINES)
            keys={str(x.get("source_supplier_line_id")) for x in existing
                  if str(x.get("batch_id"))==str(batch["id"])}
            additions=[]
            for src in sources:
                if str(src.get("po_number"))!=po:continue
                if str(src.get("id")) in keys:continue
                try:
                    row=row_from_supplier(src)
                    # Sale price is verified only by customer + customer PO + item code.
                    candidates=[r for r in customer_sources if
                        str(r.get("customer") or "").strip().casefold()==row["customer"].strip().casefold()
                        and str(r.get("po_number") or "").strip().casefold()==row["customer_po"].strip().casefold()
                        and str(r.get("item_code") or "").strip().casefold()==row["item_code"].strip().casefold()]
                    if len(candidates)==1 and candidates[0].get("unit_price") is not None:
                        row["sale_unit"]=float(D(candidates[0]["unit_price"]))
                    if row["qty"]<=0:continue
                    row["batch_id"]=batch["id"];additions.append(row)
                except Exception as e:
                    st.warning(f"Bỏ dòng nguồn id={src.get('id')}: {str(e)[:100]}")
            if additions:
                try:
                    insert(LINES,additions)
                    insert(AUDIT,[{"batch_id":batch["id"],"actor":actor,
                                   "action":"IMPORT_PO_LINES","details":{"source_po":po,"count":len(additions)}}])
                    st.success(f"Đã lưu {len(additions)} item từ PO {po}")
                    st.rerun()
                except Exception as e:
                    st.error("Lỗi lưu dòng Hải quan: "+str(e)[:200])
            else:st.info("Không có item mới đủ số lượng hợp lệ.")
    try:
        all_lines=fetch_rows(LINES)
    except Exception as e:
        st.error("Không đọc được dòng Hải quan: "+str(e)[:200]);return
    lines=[x for x in all_lines if str(x.get("batch_id"))==str(batch["id"])]
    if not lines:
        st.info("Lô chưa có item. Hãy chọn PO NCC rồi thêm các dòng.");return
    st.markdown("**ƒx · Công thức áp dụng cột Giá tham chiếu**")
    f1,f2,f3=st.columns([5,1.5,1.5])
    formula=f1.text_input("Formula",value="=BUY",key="customs_value_formula",
                 help="Ví dụ =BUY, =BUY*95%, =SALE*90%, =ROUND(BUY*RATE,2)")
    rate=f2.number_input("RATE",min_value=0.,max_value=10.,value=0.95,step=0.01,
                         key="customs_value_rate")
    apply_scope=f3.selectbox("Phạm vi",["Toàn bộ dòng","Dòng đã tick"],key="customs_value_scope")
    st.caption("BUY (giá mua RMB), SALE (giá bán VND), QTY, RATE, FX; "
               "không trộn giá khác đồng tiền nếu chưa quy đổi.")
    edited_rows=[]
    for line in lines:
        edited_rows.append({"Chọn":False,"id":line["id"],"PO NCC":line.get("supplier_po") or "",
                            "Item code":line.get("item_code") or "",
                            "Tên hàng":line.get("item_name") or "",
                            "Specs":line.get("specs") or "",
                            "Part number":line.get("part_number") or "",
                            "Model":line.get("model") or "",
                            "Brand":line.get("brand") or "",
                            "Công dụng":line.get("usage") or "",
                            "Tình trạng":line.get("condition") or "NEW",
                            "SL":float(D(line.get("qty")) or 0),
                            "Giá mua":float(D(line.get("buy_unit")) or 0) if line.get("buy_unit") is not None else None,
                            "Giá bán":float(D(line.get("sale_unit"))) if line.get("sale_unit") is not None else None,
                            "Giá tham chiếu":float(D(line.get("reference_unit"))) if line.get("reference_unit") is not None else None,
                            "Đơn giá dự kiến khai":float(D(line.get("declaration_unit"))) if line.get("declaration_unit") is not None else None,
                            "HS Code":line.get("hs_code") or "",
                            "Xuất xứ":line.get("origin") or "",
                            "Trạng thái":line.get("review_status") or "UNVERIFIED"})
    frame=pd.DataFrame(edited_rows)
    edited=st.data_editor(frame,hide_index=True,width="stretch",
                          disabled=["id","PO NCC","Item code","Tên hàng","Giá mua","Giá bán","Giá tham chiếu"],
                          key="customs_value_editor",num_rows="fixed")
    updates={}
    if st.button("ƒx Apply → Preview",key="customs_value_apply",disabled=not editable):
        errors=[]
        for _,r in edited.iterrows():
            if apply_scope=="Dòng đã tick" and not bool(r["Chọn"]):continue
            row=next(x for x in lines if str(x["id"])==str(r["id"]))
            try:
                if "BUY" in formula.upper() and row.get("buy_unit") is None:
                    raise ValueError("Chưa có giá mua NCC")
                if "SALE" in formula.upper() and row.get("sale_unit") is None:
                    raise ValueError("Chưa có giá bán đã đối chiếu")
                calculated=calc_formula(formula,values_for(row,rate))
                updates[str(r["id"])]=str(calculated)
            except Exception as e:
                errors.append(f"{r['Item code']}: {e}")
        if errors:
            st.error("Không Apply vì có lỗi: "+"; ".join(errors[:5]))
        elif not updates:st.warning("Chưa có dòng nào được chọn.")
        else:
            st.session_state["customs_val_preview"]={"batch_id":str(batch["id"]),
                                                       "formula":formula,"values":updates}
            st.rerun()
    pending=st.session_state.get("customs_val_preview") or {}
    if pending.get("batch_id")==str(batch["id"]) and pending.get("values"):
        with st.container(border=True):
            st.markdown("**Preview trước khi ghi database**")
            st.dataframe(pd.DataFrame([{"Item":next((x.get("item_code") for x in lines
                        if str(x["id"])==key),""),
                        "Reference Unit":val,"Formula":pending["formula"]}
                        for key,val in pending["values"].items()]),
                         hide_index=True,width="stretch")
            if st.button("💾 Save công thức & giá tham chiếu",key="customs_value_save_formula",
                         disabled=not editable,type="primary"):
                try:
                    for lid,value in pending["values"].items():
                        update(LINES,{"formula":pending["formula"],"reference_unit":value,
                                      "updated_at":datetime.now(timezone.utc).isoformat()},"id",lid)
                    insert(AUDIT,[{"batch_id":batch["id"],"actor":actor,
                                   "action":"FORMULA_APPLY","details":pending}])
                    st.session_state.pop("customs_val_preview",None)
                    st.success("Đã lưu công thức và giá tham chiếu vào database.")
                    st.rerun()
                except Exception as e:
                    st.error("Lỗi Save; kiểm tra từng dòng trước khi thử lại: "+str(e)[:200])
    if st.button("💾 Lưu chỉnh sửa thông số / giá khai dự kiến",key="customs_value_save_rows",
                 disabled=not editable):
        try:
            for _,r in edited.iterrows():
                old=next(x for x in lines if str(x["id"])==str(r["id"]))
                new={"specs":str(r["Specs"] or ""),
                     "part_number":str(r["Part number"] or ""),
                     "model":str(r["Model"] or ""),
                     "brand":str(r["Brand"] or ""),
                     "usage":str(r["Công dụng"] or ""),
                     "condition":str(r["Tình trạng"] or "NEW"),
                     "origin":str(r["Xuất xứ"] or ""),
                     "hs_code":str(r["HS Code"] or ""),"review_status":str(r["Trạng thái"] or "UNVERIFIED"),
                     "declaration_unit":None if pd.isna(r["Đơn giá dự kiến khai"]) else float(r["Đơn giá dự kiến khai"]),
                     "qty":float(r["SL"])}
                if new["declaration_unit"] is not None and new["declaration_unit"]<0:
                    raise ValueError("Đơn giá khai không thể âm")
                if D(new["qty"]) is None or D(new["qty"])<=0:
                    raise ValueError("Số lượng khai phải lớn hơn 0")
                original=next((x for x in sources if str(x.get("id"))==
                               str(old.get("source_supplier_line_id"))),None)
                if original:
                    maximum=D(original.get("qty")) or Decimal(0)
                    others=sum((D(x.get("qty")) or Decimal(0)) for x in all_lines
                               if str(x.get("source_supplier_line_id"))==str(old.get("source_supplier_line_id"))
                               and str(x.get("id"))!=str(old["id"]))
                    if D(new["qty"])+others>maximum:
                        raise ValueError(f"Phân bổ vượt số lượng PO NCC cho {old.get('item_code')}")
                diff={k:v for k,v in new.items() if str(v)!=str(old.get(k))}
                if diff:
                    update(LINES,diff,"id",old["id"])
                    insert(AUDIT,[{"batch_id":batch["id"],"line_id":old["id"],
                        "actor":actor,"action":"EDIT_LINE",
                        "details":{"changed_fields":list(diff)}}])
            st.success("Đã lưu chỉnh sửa.");st.rerun()
        except Exception as e:
            st.error("Lưu chưa hoàn tất: "+str(e)[:180])
    # Approval is explicitly restricted to the director; no formula auto-approval.
    director=(user or {}).get("role")=="Giám đốc"
    if editable and director:
        if st.button("✅ Phê duyệt hồ sơ gửi khai thuê",key="customs_val_approve"):
            fresh=fetch_rows(LINES)
            relevant=[r for r in fresh if str(r.get("batch_id"))==str(batch["id"])]
            required=("specs","origin","hs_code","declaration_unit","declaration_currency","evidence")
            missing=[r.get("item_code") or r.get("id") for r in relevant
                     if any(r.get(k) is None or str(r.get(k)).strip()=="" for k in required)
                     or r.get("review_status")!="VERIFIED"]
            if missing:
                st.error("Chưa thể duyệt. Thiếu thông tin hoặc chưa xác minh: "+", ".join(map(str,missing[:8])))
            else:
                try:
                    update(BATCH,{"status":"APPROVED","updated_by":actor,
                                  "updated_at":datetime.now(timezone.utc).isoformat()},"id",batch["id"])
                    insert(AUDIT,[{"batch_id":batch["id"],"actor":actor,
                                   "action":"APPROVE_FOR_BROKER","details":{"line_count":len(relevant)}}])
                    st.success("Đã phê duyệt hồ sơ; xuất lại Excel sau khi làm mới dữ liệu.")
                    st.rerun()
                except Exception as e:
                    st.error("Chưa thể phê duyệt: "+str(e)[:180])
    st.divider()
    valid=all(r.get("review_status")=="VERIFIED" and r.get("declaration_unit") is not None
              and r.get("specs") and r.get("origin") and r.get("hs_code") for r in lines)
    st.caption("File khai thuê chỉ gồm thông tin hàng, kiểm tra thiếu và thông tin xuất. "
               "Không gửi giá mua, giá bán hay công thức nội bộ. Hồ sơ chưa duyệt có dấu DRAFT.")
    try:
        data=spreadsheet_bytes(batch,lines,approved=status=="APPROVED" and valid)
        st.download_button("⬇️ Xuất Excel · Hồ sơ Hải quan",data=data,
            file_name=f"APL_CUSTOMS_{batch['batch_code']}_v{batch.get('version',1)}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="customs_value_export")
    except Exception as e:
        st.error("Không thể tạo Excel: "+str(e)[:180])


def _find_batch_id(st,fetch_rows,code):
    rows=fetch_rows(BATCH)
    match=next((x for x in rows if x.get("batch_code")==code),None)
    if not match:
        raise RuntimeError("Chưa đọc được batch ID mới sau khi tạo")
    return match["id"]
