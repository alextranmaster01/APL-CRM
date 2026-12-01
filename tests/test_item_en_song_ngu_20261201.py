import pandas as pd
import erp_item_en as m


def test_split_bi():
    assert m.split_bi("Cảm biến. Sensor") == ("Cảm biến", "Sensor")
    assert m.split_bi("Cảm biến quang/Photo sensor") == ("Cảm biến quang", "Photo sensor")
    assert m.split_bi("Gioăng\nGasket") == ("Gioăng", "Gasket")
    assert m.split_bi("Dầu 1/2 lít")[1] == ""


def test_translate_glossary_keeps_model():
    assert m.translate("Động cơ servo MR-J4 400W") == "Servo motor MR-J4 400W"
    assert m.translate("Van điện từ SY5120") == "Solenoid valve SY5120"
    assert m.translate("Thứ gì đó lạ") == ""


def test_fill_order_no_overwrite_once():
    df = pd.DataFrame([
        {"Item code": "B2", "Item name": "Gioăng cao su", "__row_id": "a"},          # cùng mã đã có tiếng Anh ở Kho
        {"Item code": "C3", "Item name": "Cảm biến tiệm cận", "__row_id": "b"},      # tên HQ
        {"Item code": "D4", "Item name": "Vòng bi 6202", "__row_id": "c"},            # từ điển
        {"Item code": "", "Item name": "Cảm biến", "__row_id": "d"},                 # không mã -> bỏ
        {"Item code": "E5", "Item name": "Cảm biến. Sensor", "__row_id": "e"},       # đã song ngữ
        {"Item code": "F6", "Item name": "Proximity sensor", "__row_id": "f"},       # đã tiếng Anh
    ])
    done = set()
    n = m.bilingual_fill(df, [{"item_code": "B2", "item_name": "Gioăng cao su. V-ring"}],
                         customs_of=lambda c, n: "Proximity switch" if c == "C3" else "", done=done)
    assert n == 3
    assert df["Item name"].tolist() == ["Gioăng cao su\nV-ring", "Cảm biến tiệm cận\nProximity switch", "Vòng bi 6202\nBearing 6202",
                                        "Cảm biến", "Cảm biến. Sensor", "Proximity sensor"]
    df.at[2, "Item name"] = "Vòng bi 6202"                                           # người dùng xoá dòng tiếng Anh -> không tự thêm lại
    assert m.bilingual_fill(df, [], done=done) == 0 and df.at[2, "Item name"] == "Vòng bi 6202"
