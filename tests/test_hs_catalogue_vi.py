import unittest
from unittest.mock import patch
import erp_hs_tariff as T

class CatalogueTests(unittest.TestCase):
    def setUp(self): T._catalogue_vi.cache_clear()
    def test_translation_preserves_identifiers(self):
        with patch.object(T,'_translate_public_text',side_effect=lambda s:s.replace('Nozzle','Vòi phun')):
            rows=T.catalogue_vi([{'title':'Nozzle ABC-123','description':'Nozzle 0.6 mm','url':'https://example.com/item'}])
        self.assertEqual(rows,[{'Tiêu đề':'Vòi phun ABC-123','Mô tả':'Vòi phun 0.6 mm','Nguồn':'https://example.com/item'}])
    def test_failure_preserves_original(self):
        with patch.object(T,'_translate_public_text',return_value='Vòi phun'):
            self.assertTrue(T.catalogue_vi([{'title':'Nozzle ABC-123','description':'','url':'https://example.com'}])[0]['Tiêu đề'].startswith('Chưa dịch được'))
