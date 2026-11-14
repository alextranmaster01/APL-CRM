"""Nạp dữ liệu mẫu TEST-S (staging_seed_issues.py) vào tests-audit/realdb/*.json cho DB giả (không ra mạng). Xoá realdb sau khi test."""
# Chạy seed TEST-S nhưng ghi vào JSON (tests-audit/realdb) thay vì staging
import json, os, sys, types, urllib.request, io, itertools
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); out=R+"/tests-audit/realdb"; os.makedirs(out,exist_ok=True)
open(os.path.join(out,"_f.toml"),"w").write('[supabase]\nurl="https://qxmmqwrnbfibhvdimusl.supabase.co"\nkey="x"\n')
os.environ["SEED_SECRETS"]=os.path.join(out,"_f.toml")
DB={}; ids=itertools.count(10000)
sys.argv=["x","--noop"]
src=open(R+"/tests-audit/staging_seed_issues.py").read().replace('if __name__ == "__main__":','if False:')
g={"__name__":"seed"}; exec(compile(src,"seed","exec"),g)
def req(method,path,body=None,prefer=None):
    t=path.split("?")[0]
    if method=="POST":
        rows=[dict(r) for r in body]
        for r in rows: r.setdefault("id",next(ids))
        DB.setdefault(t,[]).extend(rows); return rows
    return []
g["req"]=req
print(g["seed"]())
for t,rows in DB.items(): json.dump(rows,open(f"{out}/{t}.json","w"),ensure_ascii=False,default=str)
print({t:len(r) for t,r in DB.items()})
