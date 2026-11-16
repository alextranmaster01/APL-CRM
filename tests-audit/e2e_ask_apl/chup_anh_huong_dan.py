"""Robot chụp ảnh hướng dẫn cho ✨ How to use (không dùng AI). Dữ liệu GIẢ (serve.py), khoanh đỏ + số bước đúng chỗ cần bấm.
Chạy: server tests-audit/e2e_ask_apl/serve.py cổng 8596 → python tests-audit/e2e_ask_apl/chup_anh_huong_dan.py
Ảnh ra static/huong_dan/<tên>.jpg (vùng nội dung, không menu trái, JPEG 70). Đổi giao diện → chạy lại. Ảnh nào không chụp được thì báo FAIL, giữ ảnh cũ."""
import os, io, sys
from playwright.sync_api import sync_playwright
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(R, "static", "huong_dan"); os.makedirs(OUT, exist_ok=True)
U = os.environ.get("URL", "http://localhost:8596") + "/?s=tok-audit_gd"
ONLY = set(sys.argv[1:]); bad = []
MARK = """([sel, n]) => { for (const [i, el] of sel.entries()) { const r = el.getBoundingClientRect();
  const d = document.createElement('div'); d.className = 'hd-mark';
  d.style.cssText = `position:fixed;left:${r.left-5}px;top:${r.top-5}px;width:${r.width+10}px;height:${r.height+10}px;border:3px solid #ff3b30;border-radius:10px;z-index:99999;pointer-events:none;box-shadow:0 0 0 4px rgba(255,59,48,.25)`;
  const b = document.createElement('div'); b.textContent = n[i]; b.style.cssText = 'position:absolute;left:-14px;top:-14px;width:26px;height:26px;border-radius:50%;background:#ff3b30;color:#fff;font:700 15px/26px sans-serif;text-align:center';
  d.appendChild(b); document.body.appendChild(d); } }"""

def wait(p, ms=1500):
    p.wait_for_timeout(300)
    try: p.wait_for_function("!document.querySelector('[data-testid=stStatusWidget]')", timeout=60000)
    except Exception: pass
    p.wait_for_timeout(ms)

def main_(p): return p.locator("[data-testid=stMain]")
def nav(p, page): p.locator("[data-testid=stSidebar]").get_by_role("button", name=page, exact=True).first.click(); wait(p, 2500)
def btn(p, name, exact=False): return main_(p).get_by_role("button", name=name, exact=exact).first
def tab(p, name): return main_(p).get_by_role("tab", name=name).first
def tick(p, row=0, grid=0):
    df = main_(p).locator("[data-testid=stDataFrame]:visible").nth(grid); df.scroll_into_view_if_needed(); bx = df.bounding_box()
    p.mouse.click(bx["x"] + 18, bx["y"] + 35 + 17 + 34 * row); wait(p, 2500)
def grid_box(p, row=0, grid=0):
    """Dòng thứ row của bảng thứ grid (tính lúc khoanh, sau khi cuộn tới bảng)."""
    return {"grid": grid, "row": row}

def shot(p, name, marks=()):
    """marks: list of Locator hoặc dict box {x,y,w,h}; đánh số 1,2,3 theo thứ tự."""
    p.evaluate("document.querySelectorAll('.hd-mark').forEach(e=>e.remove())")
    # bản giả không có Google Drive: ẩn báo lỗi Drive để ảnh giống app thật
    p.evaluate("""document.querySelectorAll('[data-testid=stAlert],[data-testid=stExpander]').forEach(e=>{const t=e.innerText||'';
      if(/Google Drive/.test(t)&&t.length<900)e.closest('[data-testid=stElementContainer],[data-testid=stExpander]').style.display='none'})""")
    els = []   # 1) kiểm tra đủ chỗ khoanh (cuộn tới từng chỗ cho Streamlit vẽ xong)
    for i, m in enumerate(marks, 1):
        loc = main_(p).locator("[data-testid=stDataFrame]:visible").nth(m["grid"]) if isinstance(m, dict) else m
        try: loc.scroll_into_view_if_needed(timeout=6000); p.wait_for_timeout(200)
        except Exception: raise RuntimeError(f"không thấy chỗ khoanh số {i}")
        els.append((loc, m))
    if els:   # 2) đưa chỗ số 1 vào giữa màn rồi khoanh tất cả theo vị trí lúc đó (khung cố định, không lệch khi cuộn)
        els[0][0].evaluate("e=>e.scrollIntoView({block:'center'})"); p.wait_for_timeout(400)
    for i, (loc, m) in enumerate(els, 1):
        if isinstance(m, dict):
            bx = loc.bounding_box(); b = {"x": bx["x"] + 4, "y": bx["y"] + 36 + 34 * m["row"], "w": min(bx["width"] - 8, 700), "h": 32}
            p.evaluate("""([b,n])=>{const d=document.createElement('div');d.className='hd-mark';d.style.cssText=`position:fixed;left:${b.x-5}px;top:${b.y-5}px;width:${b.w+10}px;height:${b.h+10}px;border:3px solid #ff3b30;border-radius:10px;z-index:99999;pointer-events:none;box-shadow:0 0 0 4px rgba(255,59,48,.25)`;
              const c=document.createElement('div');c.textContent=n;c.style.cssText='position:absolute;left:-14px;top:-14px;width:26px;height:26px;border-radius:50%;background:#ff3b30;color:#fff;font:700 15px/26px sans-serif;text-align:center';d.appendChild(c);document.body.appendChild(d)}""", [b, str(i)])
        else:
            loc.evaluate("(el,n)=>{(" + MARK + ")([[el],[n]])}", str(i))
    p.mouse.move(2, 2); p.wait_for_timeout(200)
    sb = p.locator("[data-testid=stSidebar]").bounding_box()   # bỏ menu trái cho ảnh gọn, chữ to hơn
    x0 = int(sb["x"] + sb["width"]) if sb and sb["width"] > 50 else 0
    im = Image.open(io.BytesIO(p.screenshot(clip={"x": x0, "y": 0, "width": 1280 - x0, "height": 760}))).convert("RGB")
    im = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS) if im.width > 1000 else im
    im.save(os.path.join(OUT, name + ".jpg"), quality=70, optimize=True)
    p.evaluate("document.querySelectorAll('.hd-mark').forEach(e=>e.remove())")
    print("OK  ", name)

def S(name):
    def deco(f): SHOTS.append((name, f)); return f
    return deco
SHOTS = []

@S("thanh_dau")
def _(p):
    nav(p, "Việc của tôi"); h = p.locator(".st-key-crm_header")
    shot(p, "thanh_dau", [h.get_by_role("button", name="↻"), h.get_by_role("button", name="🔍"), h.get_by_role("button", name="🔔").first,
                          h.get_by_role("button", name="👤").first, p.locator(".st-key-crm_ask_fab button")])
@S("viec_cua_toi_1")
def _(p):
    nav(p, "Việc của tôi"); shot(p, "viec_cua_toi_1", [main_(p).locator(".st-key-subtab_today_queue, [class*=st-key-subtab_today]").first, grid_box(p)])
@S("trung_tam")
def _(p):
    nav(p, "Trung tâm công việc"); shot(p, "trung_tam", [main_(p).locator("[data-testid=stExpander]:visible").first])
@S("dashboard")
def _(p):
    nav(p, "Dashboard"); shot(p, "dashboard", [btn(p, "Tháng này"), btn(p, "Xuất Excel")])
@S("bao_gia_1")
def _(p):
    nav(p, "Báo giá"); shot(p, "bao_gia_1", [btn(p, "KH mới"), btn(p, "Lịch sử báo giá")])
@S("bao_gia_2")
def _(p):
    nav(p, "Báo giá"); shot(p, "bao_gia_2", [btn(p, "Matching & tính giá")])
@S("po_khach_1")
def _(p):
    nav(p, "Quản lý PO"); shot(p, "po_khach_1", [main_(p).locator(".st-key-subtab_po_register_mode"), btn(p, "Nhập PO mới")])
@S("po_khach_2")
def _(p):
    nav(p, "Quản lý PO"); tick(p); shot(p, "po_khach_2", [grid_box(p), main_(p).locator(".st-key-flow_reg")])
@S("dat_ncc_1")
def _(p):
    nav(p, "Quản lý PO"); tick(p); shot(p, "dat_ncc_1", [main_(p).locator(".st-key-flow_reg"), btn(p, "Sửa PO khách")])
@S("dat_ncc_2")
def _(p):
    nav(p, "Quản lý PO"); tick(p); btn(p, "Sửa PO khách").click(); wait(p, 3000)
    shot(p, "dat_ncc_2", [btn(p, "Đặt hàng NCC")])
@S("tracking_theo_doi")
def _(p):
    nav(p, "Tracking"); tab(p, "THEO DÕI").click(); wait(p); shot(p, "tracking_theo_doi", [tab(p, "THEO DÕI"), grid_box(p)])
@S("giao_hang_1")
def _(p):
    nav(p, "Tracking"); tab(p, "ĐẾM NGƯỢC").click(); wait(p)
    shot(p, "giao_hang_1", [tab(p, "ĐẾM NGƯỢC"), btn(p, "PO đến hạn")])
@S("giao_hang_2")
def _(p):
    nav(p, "Tracking"); tab(p, "ĐẾM NGƯỢC").click(); wait(p); b = btn(p, "Biên bản giao"); b.click(); wait(p, 3000)
    shot(p, "giao_hang_2", [b])
@S("hai_quan")
def _(p):
    nav(p, "Tracking"); tab(p, "KIỆN HÀNG").click(); wait(p); shot(p, "hai_quan", [tab(p, "KIỆN HÀNG"), main_(p).locator(".st-key-crm_folds_tracking_ship")])
@S("sua_chua")
def _(p):
    nav(p, "Sửa chữa & bảo hành"); b = main_(p).get_by_role("button", name="Nhận hàng mới")
    shot(p, "sua_chua", [b.first] if b.count() else [])
@S("hoa_don_1")
def _(p):
    nav(p, "Hóa đơn & Chứng từ"); tab(p, "Thanh toán & xuất HĐ").click(); wait(p); shot(p, "hoa_don_1", [tab(p, "Thanh toán & xuất HĐ"), main_(p).locator("input[placeholder^='Nhập PO']:visible").first])
@S("hoa_don_2")
def _(p):
    nav(p, "Hóa đơn & Chứng từ"); tab(p, "Thanh toán & xuất HĐ").click(); wait(p)
    q = main_(p).locator("input[placeholder^='Nhập PO']:visible").first; q.click(); p.keyboard.type("AN-1"); wait(p, 800); p.keyboard.press("Enter"); wait(p, 2500)
    shot(p, "hoa_don_2", [q, btn(p, "AN-1 · KH AN")])
    btn(p, "AN-1 · KH AN").click(); wait(p, 3000)
    shot(p, "hoa_don_3", [btn(p, "LƯU & CẬP NHẬT")])
@S("chung_tu")
def _(p):
    nav(p, "Hóa đơn & Chứng từ"); tab(p, "Theo PO").click(); wait(p); shot(p, "chung_tu", [tab(p, "Theo PO"), tab(p, "Chứng từ (")])
@S("tra_ncc_1")
def _(p):
    nav(p, "Hóa đơn & Chứng từ"); tab(p, "Trả NCC").click(); wait(p); shot(p, "tra_ncc_1", [tab(p, "Trả NCC"), btn(p, "Tạo lịch trả")])
@S("chi_phi_1")
def _(p):
    nav(p, "Chi phí"); shot(p, "chi_phi_1", [tab(p, "Chi phí theo khách hàng"), tab(p, "Thực chi"), tab(p, "Nhập chi phí")])
@S("chi_phi_2")
def _(p):
    nav(p, "Chi phí"); tab(p, "Nhập chi phí").click(); wait(p); shot(p, "chi_phi_2", [tab(p, "Nhập chi phí")])
@S("doi_soat")
def _(p):
    nav(p, "Chi phí"); tab(p, "Thực chi").click(); wait(p); shot(p, "doi_soat", [tab(p, "Thực chi")])
@S("kho")
def _(p):
    nav(p, "Kho hàng"); shot(p, "kho", [btn(p, "Công cụ")])
@S("master")
def _(p):
    nav(p, "Master data"); shot(p, "master", [tab(p, "KHÁCH HÀNG"), tab(p, "MÃ HÀNG")])
@S("nguoi_dung")
def _(p):
    nav(p, "Người dùng"); shot(p, "nguoi_dung", [tab(p, "Tài khoản"), tab(p, "Phân quyền"), tab(p, "Nhật ký")])
@S("du_an")
def _(p):
    nav(p, "Dự án"); shot(p, "du_an", [main_(p).get_by_role("button", name="Tạo dự án").first if main_(p).get_by_role("button", name="Tạo dự án").count() else main_(p).locator("h1,h2,h3").first])

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    p = b.new_page(viewport={"width": 1280, "height": 760})
    p.set_default_timeout(10000); p.goto(U); wait(p, 8000)
    for name, f in SHOTS:
        if ONLY and name not in ONLY: continue
        for lan in (1, 2):   # Streamlit đôi khi vẽ chậm: thử lại 1 lần từ đầu trang
            try: f(p); break
            except Exception as e:
                if lan == 1: p.goto(U); wait(p, 6000); continue
                bad.append(name); print("FAIL", name, str(e).split("\n")[0][:160]); p.goto(U); wait(p, 6000)
    b.close()
print("ALL OK" if not bad else f"{len(bad)} FAIL: {bad}")
