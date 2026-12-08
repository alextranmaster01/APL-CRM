from datetime import date
from io import BytesIO
import pytest
from openpyxl import load_workbook
from erp_misa_offline import delivery_export_rows, build_delivery_handoff

def batch(uid="B1", proof="GH-1", day="2026-12-08", **kwargs):
    return dict(id=uid, customer="A", proof_doc=proof, delivered_on=day,
                details=[dict(id=10,po_no="P-1",item_code="H01",qty_before=0,qty_after=3)], **kwargs)

def test_partial_delivery_exports_delta_not_po_total_or_cumulative_quantity():
    first=batch()
    second=batch("B2","GH-2")
    second["details"][0].update(qty_before=3,qty_after=5)
    docs=[dict(doc_no="GH-1",doc_type="Biên bản giao hàng",customer="A",entity="OLP",file_id="F1"),
          dict(doc_no="GH-2",doc_type="Biên bản giao hàng",customer="A",entity="OLP",file_id="F2"),
          dict(doc_no="GH-2",doc_type="Biên bản giao hàng",customer="B",entity="STI",file_id="F3")]
    result=delivery_export_rows([first,second],docs,date(2026,12,8),date(2026,12,8),lambda item,cus:"MISA-H01")
    assert [r["SL giao đợt này"] for r in result] == [3,2]
    assert {r["Khóa dòng ERP"] for r in result} == {"B1/10","B2/10"}
    assert all(r["Mã kho MISA"]=="" and r["Số CT MISA"]=="" and r["Pháp nhân ERP"]=="OLP" for r in result)
    assert all(r["Mã MISA gợi ý"]=="MISA-H01" and r["Đối chiếu"]=="Chưa đối chiếu" for r in result)

def test_excludes_reversed_and_out_of_range_does_not_guess_entity():
    wrong=dict(doc_no="GH-1",doc_type="Biên bản giao hàng",customer="B",entity="OTHER",file_id="W")
    seq=[batch(),batch("B2",reversed_at="2026-12-08"),batch("B3",day="2026-12-07")]
    rows=delivery_export_rows(seq,[wrong],date(2026,12,8),date(2026,12,8))
    assert len(rows)==1 and rows[0]["Pháp nhân ERP"]==""
    assert "pháp nhân" in rows[0]["Lưu ý"]

def test_rejects_duplicate_source_and_bad_delta_before_producing_excel():
    first=batch()
    with pytest.raises(ValueError,match="trùng"):
        delivery_export_rows([first, first],[],date(2026,12,8),date(2026,12,8))
    first["details"][0]["qty_after"]=float("nan")
    with pytest.raises(ValueError,match="số lượng"):
        delivery_export_rows([first],[],date(2026,12,8),date(2026,12,8))

def test_written_sheet_is_literal_text_and_clearly_not_a_misa_import_template():
    first=batch()
    first["customer"]="=1+1"
    rows=delivery_export_rows([first],[],date(2026,12,8),date(2026,12,8))
    wb=load_workbook(BytesIO(build_delivery_handoff(rows)))
    sheet=wb["Doi chieu"]
    data=dict(zip([c.value for c in sheet[1]],sheet[2]))
    assert data["Khách hàng"].value=="=1+1" and data["Khách hàng"].data_type=="s"
    assert data["SL giao đợt này"].value==3 and data["Số CT MISA"].value is None
    assert "không" in wb["Huong dan"]["A2"].value.lower()

def test_sku_mapping_does_not_use_another_customers_alias_or_pick_first():
    from erp_misa_offline import misa_sku_suggestion
    codes=[("X1","A","ALIAS"),("X2","B","ALIAS"),("STD","","SKU")]
    assert misa_sku_suggestion(codes,{"X1","X2","STD"},"A")=="X1"
    assert misa_sku_suggestion(codes,{"X1","X2","STD"},"C")=="STD"
    assert misa_sku_suggestion(codes+[("X3","A","ALIAS")],{"X1","X2","STD"},"A")==""
    assert misa_sku_suggestion(codes,{"STD"},"A")==""

def test_offline_controls_do_not_read_context_or_write_without_opening():
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_string("""
from datetime import date
import pandas as pd
import streamlit as st
from erp_misa_offline import render_delivery_handoff
def context():
    st.session_state['read_count']=st.session_state.get('read_count',0)+1
    return [], lambda code, customer:''
b=dict(id="B1",customer="A",proof_doc="GH-1",delivered_on="2026-12-08",
       details=[dict(id=10,po_no="P1",item_code='H1',qty_before=2,qty_after=5)])
render_delivery_handoff(st,pd,[b],date(2026,12,8),context)
""").run()
    assert not at.exception and not at.dataframe
    at.toggle(key="misa_delivery_offline_show").set_value(True).run()
    assert not at.exception and at.session_state["read_count"] == 1
    assert at.dataframe[0].value.iloc[0]["SL giao đợt này"] == 3
    assert at.get("download_button")
