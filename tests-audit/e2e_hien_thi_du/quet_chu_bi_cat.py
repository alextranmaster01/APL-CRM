"""Robot quet 12 tab tim chu bi cat. Can serve.py cong 8598. W=1100|1280|1536, OUT=thu muc anh."""
import os, sys, json
from playwright.sync_api import sync_playwright
W=int(os.environ.get("W",1280)); H=int(os.environ.get("H",720)); out=os.environ.get("OUT","/tmp/")
JS="""() => { const r=[]; for (const e of document.querySelectorAll('.stMain *')) { const cs=getComputedStyle(e);
 if (e.children.length>2) continue; const t=(e.innerText||'').trim(); if(!t||t.length>80) continue;
 if (e.closest('[data-testid=stDataFrame],[data-testid=stDataEditor],[data-testid=stSidebar]')) continue;
 if ((cs.textOverflow==='ellipsis'||cs.overflow==='hidden'||cs.overflowX==='hidden') && e.scrollWidth>e.clientWidth+2 && e.offsetParent) r.push((e.getAttribute('data-testid')||e.tagName)+': '+t.slice(0,50)); }
 return [...new Set(r)]; }"""
def wait(p, ms=2000):
    p.wait_for_timeout(400)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"); p=b.new_page(viewport={"width":W,"height":H})
    p.goto("http://localhost:8598/?s=tok-audit_gd"); wait(p,6000)
    navs=["Việc của tôi","Dashboard","Báo giá","Quản lý PO","Dự án","Tracking","Giao nhận & sửa chữa","Hóa đơn & Chứng từ","Chi phí","Kho hàng","Master data","Người dùng"]
    print("NAV",navs)
    only=os.environ.get("ONLY")
    for i,n in enumerate(navs):
        if only and only not in n: continue
        p.get_by_role("button",name=n,exact=True).first.click(); wait(p)
        for k in range(int(os.environ.get("EXP","1")) and 25):
            sm=p.locator(".stMain details:not([open]) > summary:visible")
            if not sm.count(): break
            try: sm.first.click(timeout=3000); wait(p,800)
            except Exception: break
        bad=p.evaluate(JS); print(f"== {n}: {len(bad)}"); [print("   ",x) for x in bad[:40]]
        p.screenshot(path=f"{out}{W}_{i}.png", full_page=True)
    b.close()
