import unittest
import ast
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
import erp_hs_matching as M

def tariff(code,text): return {'source_sha':M.SOURCE,'hs_code':code,'search_text':text,'payload':{'rows':[],'fta':{}}}

class MatchingTests(unittest.TestCase):
    def test_compact_search_and_selection(self):
        class Rerun(Exception): pass
        class UI:
            def __init__(self): self.session_state={}; self.click=None; self.selected=None; self.buttons=[]
            def button(self,label,key=None,**kw):
                self.buttons.append(key); return self.click==key and not kw.get('disabled',False)
            def spinner(self,*a): return nullcontext()
            def expander(self,*a,**kw): return nullcontext()
            def caption(self,*a): pass
            def warning(self,*a): pass
            def dataframe(self,*a,**kw): pass
            def markdown(self,*a): pass
            def write(self,*a): pass
            def selectbox(self,*a,**kw): return self.selected
            def rerun(self): raise Rerun()
        ui=UI(); item={'name':'motor','code':'M1'}
        tables={'crm_tariff_reference_v2':[tariff('85011090','motor')], 'crm_tariff_release_v2':[], 'crm_customs_lines':[], 'crm_import_data':[{'name_in_supplier':'M1 motor','hscode':'85011090','import_tax_percent':'10'}]}
        def run(): return M.render(ui,tables.__getitem__,item,{},'','','China')
        with patch.object(M,'CODE_COUNT',1):
            self.assertIsNone(run()); self.assertEqual(ui.buttons,['hs_match_run'])
            ui.click='hs_match_run'; self.assertIsNone(run())
            ui.click='hs_match_apply'; ui.selected='85011090'
            with self.assertRaises(Rerun): run()
            self.assertNotIn('hs_match_result',ui.session_state)
            ui.click=None; ui.buttons=[]
            self.assertEqual(run(),{'hs_code':'85011090','tax_pct':None,'note':'Mã đề xuất; thuế cần xác minh'})
            self.assertEqual(ui.buttons,['hs_match_run'])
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
    def test_conflicting_nozzle_application(self):
        self.assertTrue(M.conflicting_use('nozzle for wave soldering','vòi hút dùng cho máy gắn linh kiện'))
        self.assertEqual(M.part_token('114609 (Vòi phun 4609)'),'114609')
        rates=[tariff('73269099','steel articles'),tariff('85159090','soldering machine parts')]
        history=[{'name_in_supplier':'114609 vòi hút dùng cho máy gắn linh kiện','hscode':'73269099'}]
        with patch.object(M,'CODE_COUNT',2):
            result=M.rank('nozzle for wave soldering','114609 (Vòi phun 4609)',{},[],history,rates)
            self.assertFalse(any(any(e['source']=='Master Data' for e in r['evidence']) for r in result))
    def test_incomplete_release(self):
        with self.assertRaises(ValueError): M.verified_release(lambda _:[])
        with self.assertRaises(ValueError): M.rank('motor','',{},[],[],[])
    def test_rate_source(self):
        payload={'rows':[{'mfn':{'raw':'0','rate':0,'sheet':'BT2026'},'vat':{'raw':'*/8/10','rate':None}}], 'fta':{}, 'supplement':[{'row':22,'rates':{'11':['5','15/2023/QĐ-TTg','15/07/2023'],'32':['0','119/2022/NĐ-CP','30/12/2022']}}]}
        o=M.options(payload)
        self.assertEqual({r['name'] for r in o},{'MFN','VAT','Thông thường','AKFTA'})
        self.assertEqual(next(r for r in o if r['name']=='MFN')['rate'],0)

if __name__=='__main__': unittest.main()

