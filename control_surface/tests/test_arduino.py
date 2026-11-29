"""Arduino Micro (multi-device task 1): profile, mapping and the engine's hardware filters
(contact bounce, noisy encoders, long press), on messages taken from the 2026-11-29 probe."""
from pathlib import Path

import pytest

from control_surface.engine import Engine, Mapping, MappingError
from control_surface.profile import CCW, CW, PRESS, RELEASE, Profile, ProfileError

ROOT = Path(__file__).resolve().parents[1]
PROFILE = Profile.load(ROOT / "devices" / "arduino_micro.json")
MAPPING = ROOT / "mappings" / "arduino_micro.json"
ACTIONS = {"second_step", "marker_step", "interpolation_cycle", "frame_step", "marker_add",
           "keyframe_step", "shading_cycle", "undo", "redo"}
STATES = {"frame", "marker", "playing", "shading", "xray", "key_interpolation"}


class Fake:
    def __init__(self):
        self.now = 0
        self.fired = []

    def run(self, op, args, call="EXEC_DEFAULT"):
        self.fired.append((op, args))

    def act(self, name, args):
        self.fired.append((name, args))


def Engine_for(mapping):
    return engine(mapping)


def engine(mapping=None):
    fb = Fake()
    m = mapping or Mapping.load(MAPPING)
    m.validate(PROFILE, STATES, ACTIONS)
    e = Engine(PROFILE, m, lambda *x: None, fb.run, lambda n: None, lambda: fb.now, fb.act)
    return e, fb


def feed(e, fb, timed):
    """[(ms, b0, b1, b2)] with update() every 20 ms in between, then 1 s more."""
    for ms, *m in timed:
        while fb.now + 20 < ms:
            fb.now += 20
            e.update()
        fb.now = ms
        e.handle(*m)
    for _ in range(50):
        fb.now += 20
        e.update()


def test_profile_decodes_the_probe():
    assert PROFILE.decode(0x90, 0x01, 0x40) == [("BTN 1", PRESS)]
    assert PROFILE.decode(0x90, 0x05, 0x7F) == [("BTN 5", PRESS)]  # several keys at once: 7F
    assert PROFILE.decode(0x80, 0x05, 0x00) == [("BTN 5", RELEASE)]
    assert PROFILE.decode(0x90, 0x06, 0x40) == [("ENC 1 push", PRESS)]
    assert PROFILE.decode(0x90, 0x00, 0x40) == [("ENC 2 push", PRESS)]
    assert PROFILE.decode(0x90, 0x07, 0x40) == [("ENC 3 push", PRESS)]
    assert PROFILE.decode(0x91, 0x01, 0x40) == [("ENC 1", CW)]
    assert PROFILE.decode(0x81, 0x01, 0x40) == [("ENC 1", CCW)]  # once, not again via 91 01
    assert PROFILE.decode(0x81, 0x00, 0x40) == [("ENC 2", CCW)]
    assert PROFILE.decode(0x91, 0x02, 0x40) == [("ENC 3", CW)]
    assert PROFILE.all_leds() == []


def test_bad_filters_are_refused():
    with pytest.raises(ProfileError):
        Profile({"controls": {"B": {"type": "button", "press": [0x90, 1], "release": [0x80, 1], "debounce_ms": 0}}})
    with pytest.raises(ProfileError):
        Profile({"controls": {"E": {"type": "relative", "cw": [0x91, 1], "ccw": [0x81, 1], "accumulate": 0}}})
    with pytest.raises(ProfileError):
        Profile({"controls": {"E": {"type": "relative", "cw": [0x91, 1]}}})


def test_bundled_mapping_is_valid():
    Mapping.load(MAPPING).validate(PROFILE, STATES, ACTIONS)


def test_tap_and_hold_need_long_press():
    bad = Mapping({"device": "arduino_micro", "bindings": [{"control": "BTN 3", "event": "tap", "action": "undo"}]})
    with pytest.raises(MappingError):
        bad.validate(PROFILE, set(), ACTIONS)
    with pytest.raises(MappingError):
        Mapping({"device": "x", "long_press": {"ENC 1": 500}}).validate(PROFILE, set(), ACTIONS)


def test_bounce_gives_one_press_and_one_release():
    # BTN 4 at 09:56:18.114 in the probe: 13 release/press pairs 1-6 ms apart
    raw = [(0, 0x90, 4, 0x40), (33, 0x80, 4, 0), (36, 0x90, 4, 0x40), (55, 0x80, 4, 0),
           (57, 0x90, 4, 0x40), (112, 0x80, 4, 0), (113, 0x90, 4, 0x40), (115, 0x80, 4, 0),
           (116, 0x90, 4, 0x40), (141, 0x80, 4, 0), (141, 0x90, 4, 0x40), (142, 0x80, 4, 0),
           (143, 0x90, 4, 0x40), (162, 0x80, 4, 0)]
    e, fb = engine()
    feed(e, fb, raw)
    assert fb.fired == [("view3d.toggle_xray", {})]
    assert not e._bounce


def test_two_real_presses_both_count():
    e, fb = engine()
    feed(e, fb, [(0, 0x90, 1, 0x40), (240, 0x80, 1, 0), (570, 0x90, 1, 0x40), (800, 0x80, 1, 0)])
    assert [f[0] for f in fb.fired] == ["anim.keyframe_insert"] * 2


def test_encoder_passes_one_step_per_four_net_messages():
    e, fb = engine()
    # slow clockwise turn as probed: mostly 91, a few 81
    seq = "++-+++-++++--++++"  # net +9 -> 2 steps (8), 1 left over
    feed(e, fb, [(i * 5, 0x91 if c == "+" else 0x81, 1, 0x40) for i, c in enumerate(seq)])
    assert fb.fired == [("second_step", {"delta": 1})] * 2


def test_encoder_count_restarts_when_idle():
    e, fb = engine()
    feed(e, fb, [(0, 0x91, 1, 0x40), (5, 0x91, 1, 0x40), (10, 0x91, 1, 0x40),
                 (500, 0x91, 1, 0x40)])  # 3, then idle > 200 ms: start over at 1
    assert fb.fired == []


LONG = Mapping({"device": "arduino_micro", "long_press": {"BTN 2": 500}, "bindings": [
    {"control": "BTN 2", "event": "tap", "action": "undo"}, {"control": "BTN 2", "event": "hold", "action": "redo"}]})


def test_long_press_tap_and_hold():
    e, fb = engine(LONG)
    feed(e, fb, [(0, 0x90, 2, 0x40), (200, 0x80, 2, 0)])
    assert fb.fired == [("undo", {})]
    fb.fired.clear()
    feed(e, fb, [(fb.now + 10, 0x90, 2, 0x40), (fb.now + 900, 0x80, 2, 0)])
    assert fb.fired == [("redo", {})]  # fired once at 500 ms; the release adds no undo


def test_hold_fires_while_still_held():
    e, fb = Engine_for(LONG)
    e.handle(0x90, 2, 0x40)
    fb.now = 499
    e.update()
    assert fb.fired == []
    fb.now = 520
    e.update()
    assert fb.fired == [("redo", {})]


def test_0_1_63_mapping():
    """Rafael 2026-11-29: ENC 1 seconds, ENC 2 markers / push interpolation, ENC 3 frames /
    push marker, BTN 1 key, BTN 2/3 previous/next key, BTN 4 X-Ray, BTN 5 shading."""
    e, fb = engine()
    four = lambda b0, n: [(i, b0, n, 0x40) for i in range(4)]
    for msgs, want in ((four(0x91, 1), ("second_step", {"delta": 1})), (four(0x81, 0), ("marker_step", {"delta": -1})),
                       (four(0x91, 2), ("frame_step", {"delta": 1})),
                       ([(0, 0x90, 0, 0x40), (50, 0x80, 0, 0)], ("interpolation_cycle", {})),
                       ([(0, 0x90, 7, 0x40), (50, 0x80, 7, 0)], ("marker_add", {})),
                       ([(0, 0x90, 2, 0x40), (50, 0x80, 2, 0)], ("keyframe_step", {"next": False})),
                       ([(0, 0x90, 3, 0x40), (50, 0x80, 3, 0)], ("keyframe_step", {"next": True})),
                       ([(0, 0x90, 5, 0x40), (50, 0x80, 5, 0)], ("shading_cycle", {}))):
        fb.fired.clear()
        base = fb.now + 1000
        feed(e, fb, [(base + t, *m) for t, *m in msgs])
        assert fb.fired == [want], (want, fb.fired)
    fb.fired.clear()
    feed(e, fb, [(fb.now + 1000, 0x90, 6, 0x40), (fb.now + 1050, 0x80, 6, 0)])  # ENC 1 push: nothing
    assert fb.fired == []


def test_inactive_engine_runs_nothing():
    e, fb = engine()
    e.set_active(False)
    feed(e, fb, [(0, 0x90, 2, 0x40), (100, 0x80, 2, 0), (200, 0x90, 1, 0x40), (300, 0x80, 1, 0)])
    assert fb.fired == []
