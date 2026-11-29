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
    st = {"frame": 12, "playing": True, "shading": "SOLID", "xray": False,
          "key_interpolation": "BEZIER", "key_easing": "AUTO", "local_view": False}
    v, _ = view("arduino_micro.json", "arduino_micro.json", st)
    assert v.label("ENC 1") == "Timeline"
    assert v.label("BTN 2") == "Undo · hold: Redo"
    assert v.value("ENC 2") == "Solid" and v.value("ENC 1") == "12"
    assert v.look("ENC 1 push") == "on" and v.look("ENC 2 push") == "off"  # playing / x-ray off
    secs = v.sections()
    assert [s["title"] for s in secs] == ["Encoders: turn / push", "Buttons (left to right)"]
    enc1 = secs[0]["cells"][0]
    assert enc1["name"] == "ENC 1" and [l[1] for l in enc1["lines"]] == ["Timeline", "Play / Pause"]
    assert enc1["look"] == "on" and enc1["value"] == "12 · on"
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
