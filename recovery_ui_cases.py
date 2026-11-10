import unittest
import recovery_ui_fixture as fixture
from streamlit.testing.v1 import AppTest

SOURCE='''
import streamlit as st
import recovery_ui_fixture as fixture
from crm_recovery_ui import render_box
render_box(st,fixture.client,'audit_gd',lambda pw:pw=='test-only-correct',lambda:None,
           'ui','customer_po','PO thử',{'customer':'TEST-UI','po_number':'P-1'})
'''
class RecoveryUITests(unittest.TestCase):
    def setUp(self):fixture.client=fixture.RecoveryClient()
    def preview(self):
        at=AppTest.from_string(SOURCE,default_timeout=40).run()
        self.assertFalse(at.exception)
        at.button(key='ui_preview').click().run();self.assertFalse(at.exception)
        self.assertTrue(any('làm lại từ đầu' in x.value for x in at.warning))
        return at
    def test_wrong_password_blocks_rpc(self):
        at=self.preview();at.checkbox(key='ui_confirm').check();at.text_input(key='ui_password').input('wrong');at.button(key='ui_delete').click().run()
        self.assertEqual(fixture.client.calls,[]);self.assertTrue(at.error)
    def test_missing_confirmation_blocks_rpc(self):
        at=self.preview();at.text_input(key='ui_password').input('test-only-correct');at.button(key='ui_delete').click().run()
        self.assertEqual(fixture.client.calls,[])
    def test_delete_and_one_button_restore_with_password(self):
        at=self.preview();at.checkbox(key='ui_confirm').check();at.text_input(key='ui_password').input('test-only-correct');at.button(key='ui_delete').click().run()
        self.assertFalse(at.exception)
        self.assertEqual([r['customer'] for r in fixture.client.db['db_customer_orders']],['OTHER'])
        self.assertTrue(fixture.client.db['crm_documents'][0]['deleted'])
        self.assertEqual(len(fixture.client.calls),1)
        at=AppTest.from_string(SOURCE,default_timeout=40).run()  # reopen the saved-backup view
        at.text_input(key='ui_restore_password').input('wrong');at.button(key='ui_restore').click().run()
        self.assertEqual(len(fixture.client.calls),1)
        at.text_input(key='ui_restore_password').input('test-only-correct');at.button(key='ui_restore').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(fixture.client.db['db_customer_orders']),2)
        self.assertFalse(fixture.client.db['crm_documents'][0]['deleted'])
        self.assertEqual(fixture.client.calls[-1][1]['p_action'],'restore')
if __name__=='__main__':unittest.main()

