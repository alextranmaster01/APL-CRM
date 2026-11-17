"""Đo chiều cao nội dung khi vừa mở 13 tab (cần serve.py e2e_hien_thi_du cổng 8598). Màn anh Alex: W=1280 H=577 DSF=1.5 (1920x1080, Windows 150%).
Chạy: W=1280 H=577 DSF=1.5 OUT=/tmp/vua python3 tests-audit/e2e_vua_1_man/do_cao.py  -> in TRAN nếu > H, CAT nếu chữ bị cắt."""
import os, json
from playwright.sync_api import sync_playwright
W=int(os.environ.get("W",1920)); H=int(os.environ.get("H",866)); out=os.environ["OUT"]; os.makedirs(out,exist_ok=True)
def wait(p, ms=1500):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
JS0="""()=>{const m=document.querySelector('[data-testid=stMain]')||document.querySelector('.stMain');
 let b=0; for(const e of m.querySelectorAll('[data-testid=stElementContainer],[data-testid=stExpander],[data-testid=stVerticalBlock] > div')){const r=e.getBoundingClientRect(); if(r.height>0&&r.width>0) b=Math.max(b,r.bottom+m.scrollTop);} return Math.round(b);}"""
JS="""()=>{const m=document.querySelector('[data-testid=stMain]');const c=m.querySelector('[data-testid=stMainBlockContainer]')||m.firstElementChild;return Math.round(c.getBoundingClientRect().bottom+m.scrollTop)}"""
navs=["Trung tâm công việc","Việc của tôi","Dashboard","Báo giá","Quản lý PO","Dự án","Tracking","Sửa chữa & bảo hành","Hóa đơn & Chứng từ","Chi phí","Kho hàng","Master data","Người dùng"]
res={}; cuts={}
CUT=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","e2e_hien_thi_du","quet_chu_bi_cat.py")).read().split('JS="""')[1].split('"""')[0]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium"); p=b.new_page(viewport={"width":W,"height":H},device_scale_factor=float(os.environ.get("DSF",1)))
    css=os.environ.get("CSS")
    if css: p.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.id='simcss';s.textContent="+json.dumps(open(css).read())+";document.head.appendChild(s)})")
    p.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const d=document.createElement('div');d.textContent='Share  ☆  ✏';d.style.cssText='position:fixed;top:0;right:0;width:140px;height:40px;z-index:999999;background:rgba(0,0,0,.25);color:#fff;font:14px sans-serif;display:flex;align-items:center;justify-content:center;pointer-events:none;border:1px dashed #f80';document.body.appendChild(d)})")
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p,6000)
    only=os.environ.get("ONLY")
    for i,n in enumerate(navs):
        if only and only not in n: continue
        bt=p.get_by_role("button",name=n,exact=True)
        if not bt.count(): res[n]="no-btn"; continue
        bt.first.click(); wait(p)
        if n=='Báo giá' and os.environ.get('COLLAPSE','1')=='1':
            sm=p.locator('.stMain details[open] > summary:has-text("Cấu hình chi phí")')
            if sm.count(): sm.first.click(); wait(p,800)
        h=p.evaluate(JS); cut=p.evaluate(CUT); res[n]=h; cuts[n]=cut
        p.screenshot(path=f"{out}/{W}_{i:02d}.png"); p.screenshot(path=f"{out}/full_{W}_{i:02d}.png",full_page=True)
    b.close()
for k,v in res.items(): print(f"{v}\t{k}" + ("  TRAN" if isinstance(v,int) and v>H else "") + (f"  CAT:{cuts.get(k)}" if cuts.get(k) else ""))
json.dump(res,open(out+"/h.json","w"),ensure_ascii=False)
