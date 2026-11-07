"""07/11: sau khi sửa đọc điều khoản NCC ('T/T 50/50', cọc theo ngày đặt thật, ETA xa nhất): xoá lịch trả CHƯA TRẢ của mẫu TEST-R rồi
tạo lại bằng NÚT THẬT '🗓 Tạo lịch trả cho <PO NCC>' (đi từ cảnh báo 'PO NCC chưa có lịch thanh toán')."""
import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "tests-audit"))
import staging_full_chain as g
from staging_full_chain_advance import page, btn, check, LOG
sp = g.get("crm_supplier_payments", "customer_po=like.TEST-R-PO*&select=id,supplier_po,status")
paid = {r["supplier_po"] for r in sp if r["status"] == "Đã trả"}   # PO đã trả đợt nào thì giữ nguyên (không xoá tiền đã ghi)
pns = sorted({r["supplier_po"] for r in sp} - paid)
for pn in pns: g.delete("crm_supplier_payments", f"supplier_po=eq.{pn}")
for pn in pns:
    a = page("Hóa đơn & Chứng từ", _workflow_focus={"po": pn, "customer": "", "kind": "supplier_payment", "group": "", "next": "Tạo lịch trả"})
    a = btn(a, "suppay_gen_one")
    check(pn, "tạo lại lịch trả", g.get("crm_supplier_payments", f"supplier_po=eq.{pn}"), a)
print("XONG", len(pns), "lỗi", sum(not x[2] for x in LOG))
