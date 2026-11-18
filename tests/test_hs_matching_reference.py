import unittest
import ast
from pathlib import Path
from unittest.mock import patch
import erp_hs_matching as M

def tariff(code,text): return {'source_sha':M.SOURCE,'hs_code':code,'search_text':text,'payload':{'rows':[],'fta':{}}}

class MatchingTests(unittest.TestCase):
    def test_ui_uses_matching_not_gemini(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'erp_hs_suggest.py').read_text(encoding='utf-8'))
        render=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render')
        calls={n.func.id for n in ast.walk(render) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
        self.assertIn('render_matching',calls)
        self.assertNotIn('ask',calls)
    def test_1000_exact_code_queries(self):
        rates=[tariff(f'{i:08d}',f'motor model {i}') for i in range(1000,2000)]
        with patch.object(M,'CODE_COUNT',len(rates)):
            for row in rates:
                self.assertEqual(M.rank(row['hs_code'],'',{},[],[],rates)[0]['hs'],row['hs_code'])
    def test_exact_part_conflict(self):
        rates=[tariff('84828000','linear guide'),tariff('84821000','ball bearing'),tariff('84822000','roller bearing')]
        history=[{'name_in_supplier':'Linear guide H15R','hscode':'84828000','import_tax_percent':'0'}, {'name_in_customer':'H15R linear guide','hscode':'84821000','import_tax_percent':'5'}, {'name_in_forwarder':'H15R2','hscode':'84822000'}]
        with patch.object(M,'CODE_COUNT',3):
            result=M.rank('linear guide','H15R',{},[],history,rates)
            self.assertEqual({r['hs'] for r in result if r['score']>=3},{'84828000','84821000'})
            self.assertEqual(M.rank('84821000','',{},[],[],rates)[0]['hs'],'84821000')
    def test_missing_is_not_zero(self):
        for s in ('','*','*/8/10','10-20','None'): self.assertIsNone(M.numeric(s))
        self.assertEqual(M.numeric('0'),0)
        self.assertFalse(M.effective_now('31/12/2999'))
        self.assertFalse(M.effective_now(''))
        self.assertEqual(M.code8('0101.21.00'),'01012100')
    def test_incomplete_release(self):
        with self.assertRaises(ValueError): M.verified_release(lambda _:[])
        with self.assertRaises(ValueError): M.rank('motor','',{},[],[],[])
    def test_rate_source(self):
        payload={'rows':[{'mfn':{'raw':'0','rate':0,'sheet':'BT2026'},'vat':{'raw':'*/8/10','rate':None}}], 'fta':{}, 'supplement':[{'row':22,'rates':{'11':['5','15/2023/QĐ-TTg','15/07/2023'],'32':['0','119/2022/NĐ-CP','30/12/2022']}}]}
        o=M.options(payload)
        self.assertEqual({r['name'] for r in o},{'MFN','VAT','Thông thường','AKFTA'})
        self.assertEqual(next(r for r in o if r['name']=='MFN')['rate'],0)

if __name__=='__main__': unittest.main()

