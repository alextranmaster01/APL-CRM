"""Isolated in-memory transport for UI interaction tests. Never connects to a service."""
from copy import deepcopy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'tests-audit'))
from _ramdb import Client,Res
from crm_recovery import TABLES

class RecoveryClient(Client):
    def __init__(self):
        super().__init__();self.calls=[];self.db.update({t:[] for t in TABLES})
        self.db['db_customer_orders']=[dict(id=1,customer='TEST-UI',po_number='P-1'),dict(id=2,customer='OTHER',po_number='P-1')]
        self.db['crm_documents']=[dict(id=3,customer='TEST-UI',po_no='P-1',deleted=False)]
        self.db['crm_data_backups']=[]
    def rpc(self,name,args):
        client=self
        class Request:
            def execute(self):
                if name=='crm_recovery_locked_documents':return Res([])
                if name=='crm_recovery_generation':
                    return Res(str([(b['id'],b.get('restored_at')) for b in client.db['crm_data_backups']]))
                client.calls.append((name,deepcopy(args)))
                if args['p_action']=='delete':
                    plan=args['p_plan'];before=deepcopy(client.db)
                    for table,rows in plan['deletes'].items():client.db[table]=[r for r in client.db[table] if r not in rows]
                    for table,rows in plan['updates'].items():
                        for update in rows:
                            index=client.db[table].index(update['before']);client.db[table][index]=deepcopy(update['after'])
                    client.db['crm_data_backups'].append(dict(id=args['p_id'],created_at='2026-11-10',actor='audit_gd',scope=plan['scope'],restored_at=None,before=before))
                    return Res(dict(id=args['p_id']))
                backup=next(b for b in client.db['crm_data_backups'] if b['id']==args['p_id'])
                for table in TABLES:client.db[table]=deepcopy(backup['before'][table])
                backup['restored_at']='now'
                return Res(dict(id=args['p_id'],restored=True))
        return Request()
client=RecoveryClient()

