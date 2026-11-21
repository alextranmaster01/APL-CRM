"""21/11 Chi phí ↔ Trả NCC: 1 dữ liệu gốc (crm_supplier_payments). PO 2 NCC tách riêng, PO 1 NCC trả 1 lần."""
import erp_supplier_settle as SS

ORD = [{"po_number": "N1", "supplier": "SUP A", "customer": "KH", "customer_po": "P2", "total_vnd": 600},
       {"po_number": "N1", "supplier": "SUP A", "customer": "KH", "customer_po": "P2", "total_vnd": 400},
       {"po_number": "N2", "supplier": "SUP B", "customer": "KH", "customer_po": "P2", "total_vnd": 1000},
       {"po_number": "N3", "supplier": "SUP C", "customer": "KH", "customer_po": "P1", "total_vnd": 500}]
PAY = [{"id": 1, "supplier_po": "N1", "stage": "Cọc 30%", "percent": 30, "amount_vnd_est": 300, "status": "Chờ trả", "due_date": "01/11/2026"},
       {"id": 2, "supplier_po": "N1", "stage": "Còn lại 70%", "percent": 70, "amount_vnd_est": 700, "status": "Chờ trả", "due_date": "20/11/2026"},
       {"id": 3, "supplier_po": "N2", "stage": "Trả 100%", "percent": 100, "amount_vnd_est": 1000, "status": "Chờ trả", "due_date": "05/11/2026"}]


def test_po_2_ncc_tach_rieng():
    g = SS.po_suppliers("KH", "p2", ORD, PAY)
    assert [x["supplier_po"] for x in g] == ["N1", "N2"]
    assert g[0]["total_vnd"] == 1000 and len(g[0]["pending"]) == 2 and g[0]["pct"] == 0
    assert SS.po_paid_summary(g) == {"pct": 0.0, "done": 0, "n": 2}


def test_tra_xong_1_nha_con_1_nha():
    pays = [dict(r) for r in PAY]
    g = SS.po_suppliers("KH", "P2", ORD, pays)[1]
    for rid, pl in SS.pay_payloads(g["pending"], 1020, "21/11/2026", "UNC9", "u"):
        next(r for r in pays if r["id"] == rid).update(pl)
    g = SS.po_suppliers("KH", "P2", ORD, pays)
    assert g[1]["pct"] == 100 and not g[1]["pending"] and g[1]["paid_vnd"] == 1020
    assert g[0]["pct"] == 0 and len(g[0]["pending"]) == 2
    assert SS.po_paid_summary(g) == {"pct": 50.0, "done": 1, "n": 2}


def test_chia_tien_dung_tung_dong():
    g = SS.po_suppliers("KH", "P2", ORD, PAY)[0]
    al = SS.allocate(g["pending"], 1001)
    assert sum(v for _, v in al) == 1001 and dict(al)[1] == 300
    pl = SS.pay_payloads(g["pending"][:1], 333, "21/11/2026", "", "u")
    assert pl[0][1]["status"] == "Đã trả" and pl[0][1]["amount_vnd_paid"] == 333


def test_po_1_ncc_chua_co_lich():
    g = SS.po_suppliers("KH", "P1", ORD, PAY)
    assert len(g) == 1 and g[0]["stages"] == [] and g[0]["pct"] == 0
    assert SS.po_suppliers("KH", "KHONG", ORD, PAY) == []
    assert SS.po_paid_summary([]) ["pct"] is None


def test_paid_pct_nhieu_po_theo_tien():
    pays = [dict(PAY[0], status="Đã trả"), PAY[1], dict(PAY[2], status="Đã trả")]
    assert SS.paid_pct(pays) == 65.0


def test_customer_pos_lists_unpaid_first():
    so = [{"po_number": "N1", "customer_po": "P-3", "customer": "KH", "supplier": "A", "total_vnd": 100},
          {"po_number": "N2", "customer_po": "P-3", "customer": "KH", "supplier": "B", "total_vnd": 100},
          {"po_number": "N3", "customer_po": "P-3", "customer": "KH", "supplier": "C", "total_vnd": 200},
          {"po_number": "N4", "customer_po": "P-1", "customer": "KH", "supplier": "A", "total_vnd": 50}]
    pays = [{"id": 1, "supplier_po": "N1", "status": SS.DONE, "amount_vnd_est": 100},
            {"id": 2, "supplier_po": "N4", "status": SS.DONE, "amount_vnd_est": 50}]
    r = SS.customer_pos(so, pays)
    assert [x["customer_po"] for x in r] == ["P-3", "P-1"]
    assert (r[0]["n"], r[0]["done"], r[0]["pct"]) == (3, 1, 25.0)
