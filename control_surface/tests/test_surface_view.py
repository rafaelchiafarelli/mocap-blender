"""surface_view (multi-device tasks 10, 13): what the overlay and the floating windows show,
from the profiles' layout and the mappings, with fake Blender states."""
from pathlib import Path

from control_surface.engine import Engine, Mapping
from control_surface.profile import Profile
from control_surface.surface_view import FREE, View, fmt, resolve

ROOT = Path(__file__).resolve().parents[1]


def view(profile, mapping, states, label=lambda b: b.get("operator") or b["action"]):
    p = Profile.load(ROOT / "devices" / profile)
    m = Mapping.load(ROOT / "mappings" / mapping)
    e = Engine(p, m, lambda *x: None, lambda *a: None, lambda n: states.get(n, "NONE"), lambda: 0, lambda *a: None)
    return View(e, label), e


def test_arduino_labels_values_and_looks():
    st = {"frame": 12, "marker": "F_12", "playing": True, "shading": "SOLID", "xray": True,
          "key_interpolation": "BEZIER"}
    v, _ = view("arduino_micro.json", "arduino_micro.json", st)
    assert v.label("ENC 1") == "1 second" and v.label("ENC 1 push") == FREE
    assert v.label("BTN 2") == "Previous key"
    assert v.value("BTN 5") == "Solid" and v.value("ENC 1") == "12" and v.value("ENC 2") == "F_12"
    assert v.look("BTN 4") == "on" and v.look("ENC 3") == "on"  # x-ray on / playing
    secs = v.sections()
    assert [s["title"] for s in secs] == ["Encoders: turn / push", "Buttons (left to right)"]
    enc2 = secs[0]["cells"][1]
    assert enc2["name"] == "ENC 2" and [l[1] for l in enc2["lines"]] == ["Marker", "Interpolation"]
    assert enc2["value"] == "F_12 · Bezier"
    assert dict(v.status())["shading"] == "Solid"


def test_4mix_deck_sections_follow_the_deck_layers():
    st = {"object_mode": "EDIT", "snap_mode": "grid", "grid": "50 cm"}
    v, e = view("dj_tech_4mix.json", "blender_modes.json", dict(st, **{k: False for k in (
        "add_menu", "add_config", "cursor_grabbing", "cursor_moving", "grabbing", "tool_on",
        "delete_armed", "props_menu", "cursor_pick")}))
    secs = v.sections()
    assert secs[1]["title"] == "Deck A (left)"  # UNKNOWN: the layer's first value
    e.layers["deck_left"] = "C"
    secs = v.sections()
    assert secs[1]["title"] == "Deck C (left)"
    assert secs[1]["cells"][0]["lines"][0][0] == "IN L/C"
    cup = next(c for c in secs[1]["cells"] if c["name"] == "CUP")
    assert cup["lines"][0][1] == "extrude_start" and cup["lines"][0][2] == "loopcut_start"  # SHIFT twin
    assert dict(v.status())["mode"] == "Edit" and dict(v.status())["step"] == "1.0 cm"


def test_free_and_scale_controls():
    v, _ = view("dj_tech_4mix.json", "blender_modes.json", {})
    assert v.label("S3 PLAY") == FREE and v.look("S3 PLAY") == "free"
    assert v.label("S1 VOL") == "step"  # a scale's fader shows the scale


def test_resolve_and_fmt():
    layers = {"deck_left": {"values": {"A": "x", "C": "y"}}}
    assert resolve("IN L/{deck_left}", {"deck_left": "UNKNOWN"}, layers) == "IN L/A"
    assert resolve("IN L/{deck_left}", {"deck_left": "C"}, layers) == "IN L/C"
    assert fmt(True) == "on" and fmt("NONE") == "—" and fmt("EASE_IN_OUT") == "Ease in out" and fmt(0.5) == "0.5"


def test_smc_pad_window_pads_show_what_they_hold():
    """Epic direction, task 5: the SMC-PAD's layout and its pad cells."""
    from control_surface.surface_view import apply_pads
    v, _ = view("m_vave_smc_pad.json", "m_vave_smc_pad.json", {})
    secs = v.sections()
    assert [s["title"] for s in secs] == ["Pads", "Knobs", "Buttons"]
    assert secs[0]["pads"] and len(secs[0]["cells"]) == 16 and secs[1]["beside"]
    held = {"PAD 1": {"label": "CAM_05", "role": "cameras", "look": "on", "rgb": (0, 80, 255)},
            "PAD 2": {"label": "empty", "role": "cameras", "look": "off", "rgb": None}}
    apply_pads(secs, held.get)
    p1, p2, p3 = secs[0]["cells"][:3]
    assert (p1["lines"][0][1], p1["value"], p1["look"], p1["rgb"]) == ("CAM_05", "cameras", "on", (0, 80, 255))
    assert (p2["lines"][0][1], p2["look"]) == ("empty", "off")
    assert (p3["lines"][0][1], p3["look"], p3["rgb"]) == (FREE, FREE, None)  # a bank without rules
    assert secs[1]["cells"][0]["lines"][0][1] == FREE  # knobs: task 18


def test_smc_mixer_window_is_laid_out_like_the_device():
    """Epic direction, task 6: one column per channel, then the bottom row; all free until
    the character's channels exist (multi-device tasks 8-12)."""
    v, _ = view("m_vave_smc_mixer.json", "m_vave_smc_mixer.json", {})
    secs = v.sections()
    assert [s["cols"] for s in secs] == [8, 11] and len(secs[0]["cells"]) == 48
    assert [c["name"] for c in secs[0]["cells"][::8]] == ["KNOB 1", "SQUARE 1", "R 1", "S 1", "M 1", "FADER 1"]
    assert secs[1]["cells"][0]["name"] == "PLAY" and secs[1]["cells"][-1]["name"] == "RIGHT"
    assert all(c["look"] == FREE for s in secs for c in s["cells"])


def test_head_lines_wrap_the_status_and_say_what_the_device_acts_on():
    """Epic direction, task 7."""
    from control_surface.surface_view import head_lines
    st = [(f"t{i}", str(i)) for i in range(7)]
    lines = head_lines("DJ-Tech 4-Mix", st, "selection")
    assert lines == ["DJ-Tech 4-Mix   t0: 0   t1: 1   t2: 2   t3: 3   t4: 4   t5: 5",
                     "t6: 6   acts on: selection"]
    assert head_lines("Arduino", [], "Cube", standby=True) == ["Arduino   acts on: Cube   (standby)"]
    # a narrow window wraps by width, never splitting an item
    narrow = head_lines("Arduino Micro", [("frame", "20"), ("interpolation", "Constant")], "Cube", max_chars=30)
    assert narrow == ["Arduino Micro   frame: 20", "interpolation: Constant", "acts on: Cube"]


def test_4mix_status_has_the_cutting_desk_and_the_mixer_the_crossfader():
    st = {"object_mode": "OBJECT", "snap_mode": "off", "grid": "1 m", "on_air": "CAM_02",
          "preview_camera": "CAM_05", "shot": "3 / 12", "shot_range": "168–262", "shot_loop": True}
    v, e = view("dj_tech_4mix.json", "blender_modes.json", st)
    status = dict(v.status())
    assert (status["on air"], status["preparing"], status["shot"], status["range"], status["loop"]) == \
        ("CAM_02", "CAM_05", "3 / 12", "168–262", "on")
    mixer = next(s for s in v.sections() if s["title"] == "Mixer")
    assert mixer["cells"][-1]["name"] == "CROSSFADER" and mixer["cells"][-1]["lines"][0][1] == "crossfade"
    e.layers["deck_right"] = "D"
    deck_d = next(s for s in v.sections() if s["title"] == "Deck D (right)")
    assert [c["lines"][0][1] for c in deck_d["cells"][:4]] == ["shot_start_here", "shot_loop_toggle",
                                                                 "shot_end_here", FREE]


def test_arduino_status_has_xray_and_interpolation():
    st = {"frame": 1, "marker": "NONE", "playing": False, "shading": "SOLID", "xray": False,
          "key_interpolation": "LINEAR"}
    v, _ = view("arduino_micro.json", "arduino_micro.json", st)
    assert dict(v.status())["x-ray"] == "off" and dict(v.status())["interpolation"] == "Linear"
