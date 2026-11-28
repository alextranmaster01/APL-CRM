"""Chạy: python tests-audit/e2e_mua_bu_20261128/run.py — người dùng nhập tay: chọn khoản "Mua bù hàng thiếu/mất" khi đang ở
"Khách hàng" -> tự chuyển "Đơn hàng", chọn khách + PO, nhập tiền, Lưu -> ghi đúng PO, Chi bổ sung, trừ lãi PO."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R); os.chdir(R)
from streamlit.testing.v1 import AppTest
APP = '''
import streamlit as st, io, base64, datetime as dt, erp_expenses as E
saved = st.session_state.setdefault('saved', [])
class C:
    def rpc(self, *a, **k): raise AssertionError('khong goi rpc')
E._manual_entry(st, C(), lambda t, rows: saved.extend(rows), lambda: None, 'tester', dt.date(2026, 11, 28), io, base64,
                ['AJAX', 'LOTES'], {'ajax': ['VTN00001854', 'VTN00001900']}, lambda v: str(v or '').strip().casefold())
'''
bad = []
def check(n, ok, info=''): print(('PASS ' if ok else 'FAIL ') + n, info); ok or bad.append(n)
at = AppTest.from_string(APP, default_timeout=60).run()
at.radio(key='exp_level').set_value('Khách hàng').run()
at.selectbox(key='exp_cat').set_value('Mua bù hàng thiếu/mất').run()
check('Chọn Mua bù -> tự chuyển Chi phí cho = Đơn hàng', at.radio(key='exp_level').value == 'Đơn hàng', at.radio(key='exp_level').value)
at.selectbox(key='exp_cus').set_value('AJAX').run()
at.selectbox(key='exp_po_ajax').set_value('VTN00001900').run()
check('Hạch toán mặc định Chi bổ sung', at.selectbox(key='exp_scope_Mua bù hàng thiếu/mất_True').value == 'Chi bổ sung')
at.number_input(key='exp_price').set_value(750000).run()
at.text_input(key='exp_detail').set_value('Mua bù 2 sensor bị mất khi giao').run()
at.button(key='exp_save').click().run()
s = at.session_state['saved']
check('Lưu 1 dòng gắn đúng PO', len(s) == 1 and s[0]['customer_po'] == 'VTN00001900' and s[0]['customer'] == 'AJAX', s)
check('Phân loại + hạch toán đúng', s and (s[0]['category'], s[0]['scope']) == ('Mua bù hàng thiếu/mất', 'Chi bổ sung'))
check('Không lỗi', not at.exception and not at.error, [e.value for e in at.error])
print('KẾT QUẢ:', 'OK' if not bad else f'{len(bad)} FAIL {bad}'); sys.exit(1 if bad else 0)
