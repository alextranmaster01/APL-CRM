import pandas as pd

from crm_grid_scroll import GUTTER_PX, grid_with_scrollbar_room, with_scrollbar_room


def test_narrow_repair_grid_keeps_all_of_its_single_row():
    frame = pd.DataFrame([{"Phiếu": "SC05", "Tên hàng": "Servo", "Quy cách": "Test", "Số sê-ri":"SN5"}])
    assert grid_with_scrollbar_room(frame, {"height":"auto"})["height"] == 64 + GUTTER_PX
    assert grid_with_scrollbar_room(frame, {"height":70})["height"] == 70 + GUTTER_PX
    assert len(frame) == 1


def test_empty_and_single_nonwide_tables_keep_their_existing_viewport():
    for frame in (pd.DataFrame({"a":[],"b":[]}), pd.DataFrame({"a":[1]})):
        assert grid_with_scrollbar_room(frame, {"height":64}) == {"height":64}
    assert grid_with_scrollbar_room(pd.DataFrame({"a":[1],"b":[2]}), {"height":"stretch"}) == {"height":"stretch"}


def test_same_gutter_for_root_and_container_controls_without_creating_rows():
    data = pd.DataFrame({"a":[1],"b":[2]})
    edit = with_scrollbar_room(lambda d, **kw: (len(d), kw["height"]))
    group = with_scrollbar_room(lambda self, data, **kw: (len(data), kw["height"]), method=True)
    assert edit(data, height="content") == group(object(), data=data, height="content") == (1, 82)
    assert edit(data, height=70, num_rows="dynamic") == (1, 88)


def test_dict_rows_and_dynamic_empty_editors_get_scrollbar_space():
    assert grid_with_scrollbar_room({"a":[1], "b":[2]}, {"height":"auto"})["height"] == 82
    blank = pd.DataFrame({"a":[], "b":[]})
    assert grid_with_scrollbar_room(blank, {"height":"auto", "num_rows":"dynamic"})["height"] == 82
