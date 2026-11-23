import unittest
import httpx
from supabase import ClientOptions
from supabase._sync.client import create_client   # bản gốc: test khác (fragment_quote_flow) gán đè supabase.create_client = fake
from crm_recovery_transport import RecoveryClient
class TransportTests(unittest.TestCase):
    def test_write_headers_are_per_request_and_never_mutate_shared_client(self):
        captured=[]
        def handler(request):
            captured.append(request)
            return httpx.Response(200,json=[])
        native=create_client('https://test.invalid','test-only-key',options=ClientOptions(httpx_client=httpx.Client(transport=httpx.MockTransport(handler))))
        older=RecoveryClient(native,lambda:'generation-old');newer=RecoveryClient(native,lambda:'generation-new')
        older.table('db_customer_orders').insert({'customer':'TEST','po_number':'P1'}).execute()
        newer.table('db_customer_orders').update({'qty':1}).eq('id',1).execute()
        older.table('db_supplier_orders').delete().eq('id',2).execute()
        self.assertEqual([r.headers.get('x-crm-recovery-generation') for r in captured],['generation-old','generation-new','generation-old'])
        self.assertNotIn('x-crm-recovery-generation',native.options.headers)
    def test_reads_do_not_request_or_attach_generation(self):
        captured=[]
        native=create_client('https://test.invalid','test-only-key',options=ClientOptions(httpx_client=httpx.Client(transport=httpx.MockTransport(lambda r:(captured.append(r) or httpx.Response(200,json=[]))))))
        def forbidden():raise AssertionError('read requested generation')
        wrapped=RecoveryClient(native,forbidden)
        wrapped.table('crm_purchases').select('*').execute()
        self.assertNotIn('x-crm-recovery-generation',captured[0].headers)
if __name__=='__main__':unittest.main()

