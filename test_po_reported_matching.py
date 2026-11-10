import unittest
from po_quote_identity import match_quote_line
class ReportedPOMatching(unittest.TestCase):
    def test_ajax_history_embedded_part_number_matches_loaded_po(self):
        record=dict(customer='AJAX',item_code='Cleaning brush for nozzles, diameter 2.5 mm code:258787 / Chổi vệ sinh 2.5mm',
                    item_name='Cleaning brush for nozzles, diameter 2.5 mm code:258787 / Chổi vệ sinh 2.5mm',specs='diameter\n  2.5 mm',
                    history_id='AJAX-HISTORY',quote_no='AJAX ERSA CLEANING PARTS',unit_price=560000,buying_price_vnd=280000,supplier_name='WAVE ERSA PARTS')
        matched,status=match_quote_line([record],'258787',record['item_name'],'258787')
        self.assertEqual(status,'matched')
        self.assertEqual(matched['supplier_name'],'WAVE ERSA PARTS')
    def test_five_reported_ajax_codes_restore_prices_and_supplier(self):
        products=[('258787','Cleaning brush for nozzles, diameter 2.5 mm','diameter 2.5 mm',280000,560000),
                  ('247811','Cleaning brush for nozzles, diameter 6 mm','diameter 6 mm',140000,280000),
                  ('47703','Brush for tube ø 10 mm','Diameter Ø10 mm',140000,320000),
                  ('317115','Brush flat 25 mm x 7 mm, China-bristle','25 mm x 7 mm; China-bristle',60000,120000),
                  ('317116','Brush flat 35 mm x 12 mm, China-bristle','35 mm x 12 mm; China-bristle',64000,128000)]
        for code,name,specs,buy,sale in products:
            with self.subTest(code=code):
                record=dict(item_code=name+' code:'+code,item_name=name+' code:'+code,specs=specs,
                            supplier_name='WAVE ERSA PARTS',buying_price_vnd=buy,unit_price=sale,history_id='AJAX-H',quote_no='AJAX-Q')
                match,status=match_quote_line([record],code,record['item_name'],code)
                self.assertEqual(status,'matched');self.assertEqual(match['buying_price_vnd'],buy);self.assertEqual(match['unit_price'],sale)
    def test_different_explicit_part_number_still_rejected(self):
        record=dict(item_code='Brush code:258787',item_name='Brush 6 mm',specs='6mm')
        self.assertEqual(match_quote_line([record],'258788','Brush 6 mm','6mm')[1],'missing')
    def test_same_part_conflicting_dimensions_still_rejected(self):
        record=dict(item_code='Brush code:258787',item_name='Brush diameter 2.5 mm',specs='2.5mm')
        self.assertEqual(match_quote_line([record],'258787','Brush diameter 6 mm','6mm')[1],'missing')
    def test_glove_model_in_name_corroborates_visibly_truncated_code(self):
        record=dict(item_code='6HDSGLGEW-289',item_name='Heat resistant gloves (pair)',specs='Heat resistant gloves (pair)')
        self.assertEqual(match_quote_line([record],'6HDSGLGEW-','Heat resistant gloves (pair) code: 6HDSGLGEW-289 / Găng tay chịu nhiệt','6HDSGLGEW-')[1],'matched')
    def test_unknown_part_is_not_invented(self):
        record=dict(item_code='258787',item_name='Brush',specs='')
        self.assertEqual(match_quote_line([record],'999999','Unrelated motor','')[1],'missing')
    def test_matching_has_no_side_effects(self):
        from copy import deepcopy
        rows=[dict(item_code='Brush code:258787',item_name='Brush 6 mm',specs='6mm')];before=deepcopy(rows)
        match_quote_line(rows,'258787','Brush 6 mm','258787');self.assertEqual(rows,before)

    def test_descriptive_code_dimensions_cannot_be_discarded(self):
        record=dict(item_code='Bolt 258787 12mm',item_name='Bolt',specs='')
        self.assertEqual(match_quote_line([record],'Bolt 258787 10mm','Bolt','')[1],'missing')
        self.assertEqual(match_quote_line([record],'258787','Bolt','10mm')[1],'missing')
    def test_truncated_prefix_needs_complete_compatible_model_in_input(self):
        record=dict(item_code='XYZ-123',item_name='Safety glove',specs='')
        self.assertEqual(match_quote_line([record],'ABC-','Safety glove','')[1],'missing')
        self.assertEqual(match_quote_line([record],'XYZ-','Safety glove','')[1],'missing')
        self.assertEqual(match_quote_line([record],'XYZ-','Safety glove XYZ-123','')[1],'matched')
    def test_repeated_warehouse_purchases_are_not_one_quote_snapshot(self):
        from po_quote_identity import match_stock_line
        rows=[dict(id=i,item_code='6HDSGLGEW-289',item_name='Heat resistant gloves (pair)',specs='',buying_price_vnd=price) for i,price in [(2,320000),(1,300000)]]
        match,status=match_stock_line(rows,'6HDSGLGEW-','Heat resistant gloves (pair) code:6HDSGLGEW-289','')
        self.assertEqual(status,'matched');self.assertEqual(match['id'],2)
    def test_warehouse_conflicting_variants_remain_ambiguous(self):
        from po_quote_identity import match_stock_line
        rows=[dict(item_code='Bolt 258787 12mm',item_name='Bolt',specs=''),dict(item_code='Bolt 258787 10mm',item_name='Bolt',specs='')]
        self.assertEqual(match_stock_line(rows,'258787','Bolt','')[1],'ambiguous')

if __name__=='__main__':unittest.main()

