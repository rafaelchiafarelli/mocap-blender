from control_surface import monitor_view, shots


def test_strip_blocks_are_as_long_as_their_shots_and_mark_the_current_one():
    ss = shots.build([(1, "A"), (51, "B")], 1, 100)
    d = monitor_view.strip(ss, 1, 100, 60, 1000, loop=True)
    a, b = d["blocks"]
    assert (a["x"], a["w"]) == (0, 500) and (b["x"], b["w"]) == (500, 500)
    assert (a["on_air"], b["on_air"], b["loop"], a["loop"]) == (False, True, True, False)
    assert a["title"] == "1 · 1–50" and b["camera"] == "B"
    assert d["playhead"] == 595


def test_strip_without_shots_has_only_the_playhead():
    d = monitor_view.strip([], 1, 100, 1, 100, loop=False)
    assert d["blocks"] == [] and d["playhead"] == 0.5


def test_a_one_frame_shot_stays_visible():
    ss = shots.build([(1, "A"), (500, "B"), (501, "C")], 1, 1000)
    assert monitor_view.strip(ss, 1, 1000, 1, 100, False)["blocks"][1]["w"] == monitor_view.MIN_BLOCK


def test_camera_line():
    assert monitor_view.camera_line("CAM_02", 35.0, 2.8, 3.24) == "CAM_02 · 35 mm · f/2.8 · focus 3.2 m"
    assert monitor_view.camera_line("CAM_01", 50.0) == "CAM_01 · 50 mm"
    assert monitor_view.camera_line("TOP", None, ortho=True) == "TOP · ortho"
    assert monitor_view.camera_line("") == "—"


def test_thirds_and_frame_rect():
    assert monitor_view.thirds((0, 0, 90, 30)) == [(30, 0, 30, 30), (60, 0, 60, 30), (0, 10, 90, 10), (0, 20, 90, 20)]
    assert monitor_view.frame_rect([(10, 5), (110, 5), (110, 65), (10, 65)]) == (10, 5, 100, 60)
    assert monitor_view.frame_rect([(1, 1), None, (2, 2), (3, 3)]) is None
