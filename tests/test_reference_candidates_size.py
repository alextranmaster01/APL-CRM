"""11/12 anh Alex: gợi ý giá tham khảo (Báo giá › Matching) không được lấy giá khác cỡ.
Dòng thật: 'Nozzle 2.4/5.0' bị gợi ý giá 'Nozzle 2.0/4.5' (76.9%), Kho cũ 'Nozzle 2.0/4.5 (213510) …' bị mất."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
import erp_price_history as PH


def _row(i, src, code, name, specs, d):
    return {"src": src, "id": i, "ref": "", "date": d, "texts": [code, name, specs], "buy_rmb": 330.0, "rate": 4000.0, "buy_vnd": 1320000.0}


ROWS = [_row(21999, "Kho", "Nozzle 2.0/4.5", "Nozzle 2.0/4.5", "Nozzle 2.0/4.5", date(2026, 11, 21)),
        _row(129, "PO NCC", "213510\n (Vòi phun 3510)", "213510\n (Vòi phun 3510)", "Nozzle 2.0/4.5", date(2026, 11, 1)),
        _row(21882, "Kho", "", "Nozzle 2.0/4.5 (213510) Carbon steel material", "Nozzle 2.0/4.5 (213510) Carbon steel material", date(2026, 9, 23)),
        _row(22000, "Kho", "Nozzle 2.4/5.0", "Nozzle 2.4/5.0", "Nozzle 2.4/5.0", date(2026, 11, 21))]


def test_khac_co_khong_goi_y():
    ids = [r["id"] for r in PH.reference_candidates("Nozzle 2.4/5.0", "Nozzle 2.4/5.0", "Nozzle 2.4/5.0", ROWS)]
    assert ids == [22000]


def test_cung_hang_ten_dai_van_giu():
    ids = [r["id"] for r in PH.reference_candidates("Nozzle 2.0/4.5", "Nozzle 2.0/4.5", "Nozzle 2.0/4.5", ROWS)]
    assert ids == [21999, 129, 21882]


def test_khong_trung_nguon():
    ids = [r["id"] for r in PH.reference_candidates("Nozzle 2.0/4.5", "Nozzle 2.0/4.5", "Nozzle 2.0/4.5", ROWS + ROWS)]
    assert len(ids) == len(set(ids))


def test_khong_so_nhan_dang_van_dung_ty_le_chu():
    rows = [_row(1, "Kho", "", "Bearing housing", "Bearing housing cast iron", date(2026, 1, 1))]
    assert PH.reference_candidates("", "Bearing housing", "Bearing housing cast iron", rows)
    assert not PH.reference_candidates("", "Gear", "Spur gear module", rows)
