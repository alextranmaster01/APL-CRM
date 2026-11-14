from playwright.sync_api import sync_playwright
def w(p,ms=1500): p.wait_for_timeout(ms)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"); p=b.new_page(viewport={"width":1400,"height":900})
    p.goto("http://localhost:8597"); w(p,4000)
    p.get_by_text("Trả lại hàng / giảm giá").click(); w(p)
    r={"chua_tick_khong_nut": p.get_by_role("button", name="🗑 Xóa 1 phiếu").count()==0 and p.get_by_text("Tick phiếu để xóa").count()>0}
    g=p.locator("[data-testid=stDataFrame]").first; bb=g.bounding_box(); p.mouse.click(bb["x"]+18, bb["y"]+55); w(p)
    r["tick_hien_nut"]=p.get_by_role("button", name="🗑 Xóa 1 phiếu").count()==1
    p.get_by_role("button", name="🗑 Xóa 1 phiếu").click(); w(p,700)
    p.get_by_label("Mật khẩu của bạn").fill("sai"); p.get_by_label("Mật khẩu của bạn").press("Enter"); w(p,700)
    p.get_by_role("button", name="🗑 Xóa", exact=True).click(); w(p)
    r["sai_mk"]=p.get_by_text("Sai mật khẩu").count()>0 and "upd" not in p.inner_text("body")
    p.get_by_label("Mật khẩu của bạn").fill("pw"); p.get_by_label("Mật khẩu của bạn").press("Enter"); w(p,700)
    p.get_by_role("button", name="🗑 Xóa", exact=True).click(); w(p,2500)
    t=p.inner_text("body"); r["dung_mk_xoa_mem_id1"]=("upd" in t and "true" in t.lower()); print(r); p.screenshot(path="ret.png"); b.close()
