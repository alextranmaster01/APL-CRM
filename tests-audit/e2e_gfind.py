"""15/11: ô tìm riêng từng tab đã gộp vào 1 ô 🔍 chung thanh đầu. e2e gõ tìm qua hàm này."""
def gfind(p, kw, wait=None):
    p.locator(".st-key-crm_hdr_tools [data-testid=stPopover] button").first.click(); p.wait_for_timeout(500)
    box = p.get_by_placeholder("PO, khách", exact=False).first; box.fill(kw); box.press("Enter")
    (wait or (lambda p: p.wait_for_timeout(2500)))(p)
    p.keyboard.press("Escape"); p.wait_for_timeout(400)
