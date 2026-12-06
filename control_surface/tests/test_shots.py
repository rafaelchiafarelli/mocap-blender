from control_surface import shots

M = [(1, "CAM_01"), (72, "CAM_03"), (168, "CAM_02")]


def build(markers=M, start=1, end=250):
    return shots.build(markers, start, end)


def test_shots_run_from_marker_to_the_frame_before_the_next():
    ss = build()
    assert [(s.start, s.end, s.camera) for s in ss] == [(1, 71, "CAM_01"), (72, 167, "CAM_03"), (168, 250, "CAM_02")]
    assert [s.index for s in ss] == [0, 1, 2]


def test_order_does_not_matter_and_a_frame_counts_once():
    ss = build([(168, "B"), (1, "A"), (168, "C")])
    assert [(s.start, s.end, s.camera) for s in ss] == [(1, 167, "A"), (168, 250, "B")]


def test_the_first_shot_starts_at_the_scene_start_like_blender_shows_it():
    ss = build([(50, "A"), (100, "B")], start=1)
    assert (ss[0].start, ss[0].marker) == (1, 50)
    assert shots.index_at(ss, 10) == 0


def test_no_markers_no_shots():
    ss = build([])
    assert ss == [] and shots.index_at(ss, 5) is None and shots.label(ss, 5) == "—"
    assert shots.step(ss, 5, 1) is None and shots.loop_range(ss, 5) is None
    assert shots.start_here(ss, 5) is None and shots.end_here(ss, 5) is None


def test_current_shot_at_the_edges():
    ss = build()
    assert shots.index_at(ss, 71) == 0 and shots.index_at(ss, 72) == 1
    assert shots.index_at(ss, 250) == 2 and shots.index_at(ss, 400) == 2  # past the end: the last
    assert shots.label(ss, 100) == "2 / 3"


def test_step_goes_to_the_neighbours_start_and_stops_at_the_ends():
    ss = build()
    assert shots.step(ss, 100, 1) == 168 and shots.step(ss, 100, -1) == 1
    assert shots.step(ss, 200, 1) is None and shots.step(ss, 10, -1) is None


def test_start_here_moves_the_shots_marker_between_its_neighbours():
    ss = build()
    assert shots.start_here(ss, 100) == (72, 100)
    assert shots.start_here(ss, 72) is None  # already there
    # the frame is always inside the current shot, so the previous marker is never reached
    assert shots.start_here(build([(10, "A"), (20, "B")]), 5) == (10, 5)


def test_end_here_moves_the_next_marker_or_the_scene_end():
    ss = build()
    assert shots.end_here(ss, 100) == ("marker", 168, 101)
    assert shots.end_here(ss, 200) == ("scene_end", 200)
    assert shots.end_here(ss, 167) is None  # the next cut is already on 168
    assert shots.end_here(build([(50, "A"), (100, "B")]), 10) is None  # before the first marker


def test_loop_range_is_the_current_shot():
    ss = build()
    assert shots.loop_range(ss, 100) == (72, 167) and shots.loop_range(ss, 5) == (1, 71)


def test_pulses_make_steps_and_keep_the_rest():
    p = shots.Pulses(4)
    assert [p.add(1) for _ in range(8)] == [0, 0, 0, 1, 0, 0, 0, 1]
    assert p.add(10) == 2 and p.rest == 2
    assert p.add(-1) == 0 and p.rest == -1  # the other way starts over
    assert p.add(-3) == -1


def test_crossfade_cuts_only_when_the_middle_is_crossed():
    x = shots.Crossfade()
    assert x.feed(10) is False            # first position: only the side
    assert [x.feed(v) for v in (20, 63, 64, 65, 63, 64)] == [False] * 6  # jitter / dead band
    assert x.feed(80) is True             # crossed to the other side
    assert x.feed(127) is False and x.feed(60) is False
    assert x.feed(0) is True


def test_crossfade_starting_in_the_middle_waits_for_a_side():
    x = shots.Crossfade()
    assert x.feed(64) is False and x.side is None
    assert x.feed(100) is False and x.feed(0) is True

