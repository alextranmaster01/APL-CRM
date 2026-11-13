"""Attach a session's recovery generation to each independent write request.
No shared client/session headers are changed, so concurrent users stay isolated.
"""
from crm_recovery import TABLES

class RecoveryQuery:
    def __init__(self,owner,inner,write=False):self.owner,self.inner,self.write=owner,inner,write
    def __getattr__(self,name):
        attr=getattr(self.inner,name)
        if name=='execute':
            def execute(*args,**kwargs):
                if self.write:
                    generation=self.owner.generation()
                    if not isinstance(generation,str):raise ValueError('Không xác minh được phiên dữ liệu; chưa ghi.')
                    request=getattr(self.inner,'request',None)
                    target=request if request is not None else self.inner
                    headers=dict(getattr(target,'headers',{}));headers['x-crm-recovery-generation']=generation
                    target.headers=headers
                return attr(*args,**kwargs)
            return execute
        if not callable(attr):
            return RecoveryQuery(self.owner,attr,self.write) if hasattr(attr,'execute') else attr
        def call(*args,**kwargs):
            result=attr(*args,**kwargs)
            return RecoveryQuery(self.owner,result,self.write or name in ('insert','update','upsert','delete')) if hasattr(result,'execute') else result
        return call

class RecoveryClient:
    def __init__(self,inner,session_generation):self.inner,self.session_generation=inner,session_generation
    def generation(self):
        value=self.session_generation()
        return value if value is not None else self.inner.rpc('crm_recovery_generation',{}).execute().data
    def table(self,name):
        query=self.inner.table(name)
        return RecoveryQuery(self,query) if name in TABLES else query
    def rpc(self,name,params=None,**kwargs):
        query=self.inner.rpc(name,params or {},**kwargs)
        return RecoveryQuery(self,query,name not in ('crm_recovery_generation','crm_recovery_locked_documents'))
    def __getattr__(self,name):return getattr(self.inner,name)

