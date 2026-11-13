"""Báo cáo giao dịch theo kỳ (Dashboard 08/11): kỳ, nối PO khách↔PO NCC, Kho cũ, trả NCC, lọc, Excel."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import date, datetime
from erp_period_report import period_range, period_trade_report
pd_=lambda v: datetime.strptime(v,"%d/%m/%Y").date() if v else None
num=lambda v: float(v or 0); s=lambda v: "" if v is None else str(v)
cm=lambda a,b: s(a).lower()==s(b).lower()


def test_period_range():
    assert period_range("Tháng trước",date(2026,1,5))==(date(2025,12,1),date(2025,12,31),"Tháng 12/2025")
    assert period_range("Chọn",date(2026,11,8),2025,2)[:2]==(date(2025,2,1),date(2025,2,28))
    assert period_range("Năm nay",date(2026,11,8))[2]=="Năm 2026"


def test_report_numbers():
    sales=[{"po_number":"P1","customer":"A","order_date":"03/11/2026","item_code":"X","qty":2,"unit_price":100,"total_price":200,"line_key":"k1"},
           {"po_number":"P1","customer":"A","order_date":"03/11/2026","item_code":"Y","qty":1,"unit_price":50,"total_price":50},
           {"po_number":"OLD","customer":"B","order_date":"10/11/2026","item_code":"Z","qty":3,"unit_price":10,"total_price":30,"source":"KHO","_stock_id":7},
           {"po_number":"P0","customer":"A","order_date":"03/10/2026","item_code":"X","qty":1,"unit_price":1,"total_price":1}]
    sup=[{"po_number":"N1","supplier":"S1","customer_po":"p1","customer":"A","item_code":"x","qty":2,"total_vnd":120,"order_date":"04/11/2026","line_key":"k1"},
         {"po_number":"N1","supplier":"S1","customer_po":"P1","customer":"A","item_code":"FREIGHT","qty":1,"total_vnd":5,"order_date":"04/11/2026"}]
    pays=[{"supplier_po":"N1","supplier":"S1","status":"Đã trả","paid_date":"05/11/2026","amount_vnd_paid":60,"amount_vnd_est":60,"due_date":"05/11/2026"},
          {"supplier_po":"N1","supplier":"S1","status":"Chờ trả","due_date":"30/11/2026","amount_vnd_est":60},
          {"supplier_po":"N1","supplier":"S1","status":"Chờ trả","due_date":"30/12/2026","amount_vnd_est":5}]
    r=period_trade_report(sales,sup,pays,{"7":{"supplier_name":"S2","buying_price_vnd":4}},date(2026,11,1),date(2026,11,30),pdate=pd_,num=num,s=s,cmatch=cm)
    S=r["summary"]
    assert S["Số PO khách"]==2 and S["Doanh số"]==280 and S["Giá mua NCC"]==120+5+12
    assert S["Đã trả NCC"]==60 and S["Chờ trả đến hạn"]==60 and S["Đặt mua NCC"]==125
    x=[i for i in r["items"] if i["Mã hàng"]=="X"][0]; assert x["PO NCC"]=="N1" and x["Lãi gộp"]==80 and S["Lãi gộp"]==93
    assert {b["NCC"]:b["Đã trả trong kỳ"] for b in r["by_supplier"]}["S1"]==60
    r2=period_trade_report(sales,sup,pays,{"7":{"supplier_name":"S2","buying_price_vnd":4}},date(2026,11,1),date(2026,11,30),pdate=pd_,num=num,s=s,cmatch=cm,supplier="S2")
    assert r2["summary"]["Số PO khách"]==1 and not r2["pays"]
    r3=period_trade_report(sales,sup,pays,{},date(2026,11,1),date(2026,11,30),pdate=pd_,num=num,s=s,cmatch=cm,text="freight")
    assert len(r3["items"])==1



def test_same_po_two_customers_and_line_key():
    """Audit main 13/11: 2 khách trùng số PO -> dòng PO NCC lẻ của khách thứ 2 vẫn vào giá mua;
    dòng NCC mang line_key của dòng khác không bị dòng cùng mã hàng 'ôm' theo mã."""
    sales=[{"po_number":"P1","customer":"A","order_date":"03/11/2026","item_code":"X","qty":1,"unit_price":100,"total_price":100,"line_key":"a1"},
           {"po_number":"P1","customer":"B","order_date":"03/11/2026","item_code":"Y","qty":1,"unit_price":100,"total_price":100,"line_key":"b1"},
           {"po_number":"P2","customer":"A","order_date":"03/11/2026","item_code":"X","qty":1,"unit_price":100,"total_price":100,"line_key":"c1"},
           {"po_number":"P2","customer":"A","order_date":"03/11/2026","item_code":"X","qty":1,"unit_price":90,"total_price":90,"line_key":"c2"}]
    sup=[{"po_number":"N1","supplier":"S","customer_po":"P1","customer":"B","item_code":"FREIGHT","qty":1,"total_vnd":7,"order_date":"04/11/2026"},
         {"po_number":"N2","supplier":"S","customer_po":"P2","customer":"A","item_code":"X","qty":1,"total_vnd":60,"order_date":"04/11/2026","line_key":"c2"},
         {"po_number":"N2","supplier":"S","customer_po":"P2","customer":"A","item_code":"X","qty":1,"total_vnd":50,"order_date":"04/11/2026","line_key":"c1"}]
    r=period_trade_report(sales,sup,[],{},date(2026,11,1),date(2026,11,30),pdate=pd_,num=num,s=s,cmatch=cm)
    S=r["summary"]
    assert S["Giá mua NCC"]==117 and S["Doanh số"]==390
    by={(i["PO khách"],i["Khách hàng"],i["Mã hàng"],i["Thành tiền bán"]):i["Thành tiền mua"] for i in r["items"]}
    assert by[("P1","B","FREIGHT",0.0)]==7 and by[("P2","A","X",100)]==50 and by[("P2","A","X",90)]==60
    assert S["Lãi gộp"]==(100-50)+(90-60)-7


# test_xlsx_export cần pandas -> tests-audit/test_period_report_xlsx.py (bước CI sau khi cài requirements)
