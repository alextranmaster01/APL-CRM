from copy import deepcopy
from decimal import Decimal

from erp_quote_internal_profit import line, summary, render

DEMO = {
    "Total price(VND)": 7000000, "Total buying price(VND)": 3000000,
    "AP total price(VND)": 6000000, "Thuế NK %": 10, "VAT %": 8, "Payback %": 50,
    "Transportation": 0, "Profit(VND)": 933454.545, "TNDN(VND)": 80000,
    "Import tax(%)": 604545.455, "VAT": 532000,
}

def test_workbook_rows():
    for p,a,t,v,pay,want in [(6000000,6000000,20,0,40,1200000),
                             (14000000,14000000,20,0,40,7600000),
                             (7000000,6000000,10,8,50,1290000)]:
        row=dict(DEMO, **{"Total price(VND)":p,"AP total price(VND)":a,"Thuế NK %":t,"VAT %":v,"Payback %":pay})
        assert line(row,{})["excel"]==want

def test_erp_comparison_is_before_cit_and_no_writes():
    row=deepcopy(DEMO)
    out=line(row,{})
    assert row==DEMO
    assert out["erp"]==Decimal("1013454.545")
    assert out["variance"]==Decimal("276545.455")

def test_hang_g_only_changes_purchase_cost_even_when_zero():
    base=line(DEMO,{})
    zero=line(DEMO,{},(True,0,""))
    other=line(DEMO,{},(True,10000,""))
    assert zero["excel"]-base["excel"]==3000000
    assert other["excel"]-base["excel"]==2990000
    assert zero["duty"]==base["duty"]==300000
    assert zero["vat"]==base["vat"]==560000

def test_missing_rate_or_price_not_treated_as_zero():
    for k in ("VAT %","Thuế NK %","Payback %","AP total price(VND)"):
        assert line({**DEMO,k:""},{}) is None
    assert line(DEMO,{},(True,None,"Chưa nhập chi phí")) is None
    assert line({**DEMO,"VAT %":0},{"vat":8})["vat"]==0

def test_aggregate_margin_is_weighted_and_incomplete_stays_unknown():
    second=line({**DEMO,"Total price(VND)":14000000},{})
    a=summary([line(DEMO,{}), second])
    assert a["margin"] == (a["excel"]/21000000)*100
    assert summary([line(DEMO,{}),None]) is None

def test_render_permission_short_circuits_before_touching_data():
    class NoRender:
        def __getattr__(self, key): raise AssertionError(key)
    def forbidden(*a): raise AssertionError("unauthorized source access")
    assert not render(NoRender(), forbidden, {}, allowed=False)
