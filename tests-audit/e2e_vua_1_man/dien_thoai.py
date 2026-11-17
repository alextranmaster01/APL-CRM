"""Quét 13 tab trên điện thoại 393x852 (DSF 2): in phần tử tràn ngang màn (TRAN_NGANG) + chụp huy hiệu Running.
Chạy (cần serve_cham.py cổng 8598): OUT=/tmp/dt python3 tests-audit/e2e_vua_1_man/dien_thoai.py"""
import os
from playwright.sync_api import sync_playwright
out=os.environ["OUT"]; os.makedirs(out,exist_ok=True); W=393
navs=["Trung tâm công việc","Việc của tôi","Dashboard","Báo giá","Quản lý PO","Dự án","Tracking","Sửa chữa & bảo hành","Hóa đơn & Chứng từ","Chi phí","Kho hàng","Master data","Người dùng"]
JS="""(W)=>{const m=document.querySelector('[data-testid=stMain]');const r=[];
for(const e of m.querySelectorAll('[data-testid=stColumn],[data-testid=stElementContainer],[data-testid=stHorizontalBlock]')){
 if(e.closest('[data-testid=stDataFrame],[data-testid=stDataFrameResizable],.stDataFrame,[data-testid=stTable],[data-testid=stVegaLiteChart],[data-testid=stPlotlyChart]'))continue;
 const b=e.getBoundingClientRect(); if(b.width>0&&b.right>W+2) r.push((e.dataset.testid)+':'+Math.round(b.right)+':'+(e.innerText||'').trim().slice(0,30).replace(/\\n/g,' '));}
return r.slice(0,4)}"""
def nav(p,n):
    p.evaluate("(n)=>{const b=[...document.querySelectorAll('[data-testid=stSidebar] button')].find(x=>x.innerText.trim()==n);b&&b.click()}",n)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium"); p=b.new_page(viewport={"width":W,"height":852},device_scale_factor=2,is_mobile=True,has_touch=True)
    p.goto("http://localhost:8598/?s=tok-audit_gd"); p.wait_for_timeout(15000)
    for i,n in enumerate(navs):
        nav(p,n)
        if n=="Báo giá":
            try: p.wait_for_selector('[data-testid=stStatusWidgetRunningIcon]',timeout=6000); p.wait_for_timeout(300); p.screenshot(path=f"{out}/running.png")
            except Exception: print("no running icon")
        p.wait_for_timeout(6000)
        p.evaluate("()=>{const s=document.querySelector('[data-testid=stSidebar]');if(s&&s.getAttribute('aria-expanded')!=='false'){const c=s.querySelector('[data-testid=stSidebarCollapseButton] button')||s.querySelector('button[kind=headerNoPadding]');c&&c.click()}}"); p.wait_for_timeout(800)
        r=p.evaluate(JS,W); print(n, "OK" if not r else "TRAN_NGANG "+str(r))
        if n=="Báo giá":
            e=p.locator('summary:has-text("Cấu hình chi phí")').first
            if e.count(): e.evaluate("e=>e.scrollIntoView()"); p.wait_for_timeout(400)
            p.screenshot(path=f"{out}/bao_gia_cfg.png")
            p.screenshot(path=f"{out}/bao_gia_full.png",full_page=True)
    b.close()
