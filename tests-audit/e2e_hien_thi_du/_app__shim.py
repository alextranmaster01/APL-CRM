import os, runpy, _ramdb as fake
_o = fake.RPC.execute
if not getattr(_o, "_wrapped", False):
    def rpc(self):
        try: return _o(self)
        except Exception as e:
            if "bản giả" in str(e): return fake.Res([])
            raise
    rpc._wrapped = True; fake.RPC.execute = rpc
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
runpy.run_path(R + "/streamlit_app.py", run_name="__main__")
