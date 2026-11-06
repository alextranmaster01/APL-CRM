import json,sys
b={(x['vong'],x['trang']):x for x in json.load(open(sys.argv[1]))}
a=json.load(open(sys.argv[2]))
T={}
for x in a:
    y=b[(x['vong'],x['trang'])]
    for k,v in (("mo",(y['mo_s'],x['mo_s'])),("bam",(min(y['rerun_s'] or [0]),min(x['rerun_s'] or [0])))):
        T.setdefault((x['vong'],k),[0,0]); T[(x['vong'],k)][0]+=v[0]; T[(x['vong'],k)][1]+=v[1]
    print(f"{x['vong']:7s} {x['trang'][:22]:22s} mo {y['mo_s']:5.2f}->{x['mo_s']:5.2f}s q{y['mo_q']:3d}->{x['mo_q']:3d} | bam {min(y['rerun_s'] or [0]):.2f}->{min(x['rerun_s'] or [0]):.2f}s q{(y['rerun_q'] or [0])[0]}->{(x['rerun_q'] or [0])[0]} {x['loi'][:1]}")
for k,v in T.items():
    if v[0]: print(k, f"{v[0]:.2f}s -> {v[1]:.2f}s  x{v[0]/max(v[1],0.01):.1f}")
