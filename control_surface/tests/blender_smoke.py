"""Run inside Blender: blender -b --factory-startup --python blender_smoke.py -- <repo root>

Exits non-zero on failure (with --python-exit-code). Uses fake MIDI ports and
a test mapping (bundled bindings + mode LEDs on CUE A-D) for the round trip,
and the real WinMM only to list ports and to check that a missing controller
gives a clear error.
"""

import sys
from pathlib import Path

root = sys.argv[sys.argv.index("--") + 1]
sys.path.insert(0, root)

import bpy  # noqa: E402

import control_surface  # noqa: E402
from control_surface import blender_glue, winmm  # noqa: E402

CUE = Path(__file__).resolve().parent / "data" / "modes_cue_leds.json"
CUE_A, CUE_B, CUE_C, CUE_D = 0x27, 0x28, 0x26, 0x29


class FakeIn:
    closed = False

    def close(self):
        self.closed = True


class FakeOut:
    def __init__(self):
        self.sent = []
        self.closed = False

    def send(self, *m):
        self.sent.append(m)

    def close(self):
        self.closed = True


def press(s, note):
    s.queue.put((0x90, note, 0x7F))
    s.tick()


control_surface.register()
assert hasattr(bpy.types, "CONTROLSURFACE_PT_panel")

bpy.ops.mesh.primitive_cube_add()
cube = bpy.context.view_layer.objects.active
assert cube.mode == "OBJECT"

fin, fout = FakeIn(), FakeOut()
s = blender_glue.connect(mapping_path=CUE, midi_in=fin, midi_out=fout, intro=False)
press(s, 0x2A)  # A
assert cube.mode == "EDIT", cube.mode
assert (0x90, CUE_A, 127) in fout.sent, fout.sent
press(s, 0x2B)  # B
assert cube.mode == "OBJECT", cube.mode
assert fout.sent[-2:] in ([(0x90, CUE_A, 0), (0x90, CUE_B, 127)], [(0x90, CUE_B, 127), (0x90, CUE_A, 0)]), fout.sent
bpy.ops.object.mode_set(mode="EDIT")  # changed outside the controller
s.tick()
assert set(fout.sent[-2:]) == {(0x90, CUE_A, 127), (0x90, CUE_B, 0)}, fout.sent
bpy.ops.object.mode_set(mode="OBJECT")
press(s, 0x2C)  # C
assert cube.mode == "VERTEX_PAINT", cube.mode
press(s, 0x2B)  # B
assert cube.mode == "OBJECT", cube.mode
press(s, 0x2D)  # D on a mesh: Pose fails, kept as an error
assert cube.mode == "OBJECT" and "D press" in s.engine.last_error, s.engine.last_error
bpy.ops.object.armature_add()
rig = bpy.context.view_layer.objects.active
press(s, 0x2D)  # D on an armature
assert rig.mode == "POSE", rig.mode
assert (0x90, CUE_D, 127) in fout.sent[-4:], fout.sent

control_surface.unregister()  # must release the ports and turn LEDs off
assert fin.closed and fout.closed
assert set(fout.sent[-4:]) == {(0x90, n, 0) for n in (CUE_A, CUE_B, CUE_C, CUE_D)}, fout.sent

# Arduino Micro (multi-device task 1): encoder 1 steps the frame (4 messages a step),
# BTN 1 keys the selection, encoder 3 steps the keys' interpolation, its push the easing.
import time  # noqa: E402

control_surface.register()
bpy.ops.wm.read_homefile(use_empty=False)
cube = bpy.data.objects["Cube"]
bpy.context.view_layer.objects.active = cube
cube.select_set(True)
fin, fout = FakeIn(), FakeOut()
s = blender_glue.connect(mapping_path=blender_glue.HERE / "mappings" / "arduino_micro.json",
                         midi_in=fin, midi_out=fout, intro=False)


def arduino(*m):
    s.queue.put(m)
    s.tick()


def key(note):
    arduino(0x90, note, 0x40)
    arduino(0x80, note, 0x00)
    time.sleep(0.05)  # past debounce_ms
    s.tick()


sc = bpy.context.scene
sc.frame_set(10)
for _ in range(8):
    arduino(0x91, 0x01, 0x40)  # ENC 1: 2 seconds (2 x fps)
assert sc.frame_current == 10 + 2 * sc.render.fps, sc.frame_current
for _ in range(400):
    arduino(0x91, 0x01, 0x40)  # ENC 1: stops at the end
assert sc.frame_current == sc.frame_end, sc.frame_current
sc.frame_set(20)
key(0x01)  # BTN 1: keyframe at 20
assert blender_glue._fcurves(cube), s.engine.last_error
key(0x00)  # ENC 2 push: interpolation Bezier -> Constant
assert blender_glue._key_interpolation() == "CONSTANT", (blender_glue._key_interpolation(), s.engine.last_error)
key(0x07)  # ENC 3 push: a marker at 20
assert [m.frame for m in sc.timeline_markers] == [20], list(sc.timeline_markers)
for _ in range(4):
    arduino(0x91, 0x02, 0x40)  # ENC 3: one frame on
assert sc.frame_current == 21, sc.frame_current
for _ in range(4):
    arduino(0x81, 0x00, 0x40)  # ENC 2 ccw: to the marker at 20
assert sc.frame_current == 20, sc.frame_current
for _ in range(4):
    arduino(0x81, 0x00, 0x40)  # ENC 2 ccw: no marker before -> the start
assert sc.frame_current == sc.frame_start, sc.frame_current
key(0x02)  # BTN 2 with no key before: nothing, no error
assert s.engine.last_error == "", s.engine.last_error

# Several devices at once (multi-device task 2): the 4-Mix (test mapping) joins the
# Arduino; both act, the 4-Mix drives its LEDs; disconnecting one leaves the other.
fin4, fout4 = FakeIn(), FakeOut()
s4 = blender_glue.connect(mapping_path=CUE, midi_in=fin4, midi_out=fout4, intro=False)
assert set(blender_glue._sessions) == {"arduino_micro", "modes_cue_leds"}, blender_glue._sessions
assert blender_glue.session_for("arduino_micro") is s and blender_glue.session_for("dj_tech_4mix") is s4
blender_glue._timer()
s4.queue.put((0x90, 0x2A, 0x7F))  # A: Edit Mode
bpy.context.scene.frame_set(40)
f1 = bpy.context.scene.frame_current
for _ in range(4):
    s.queue.put((0x81, 0x02, 0x40))  # ENC 3 ccw: one frame back
blender_glue._timer()
assert cube.mode == "EDIT" and bpy.context.scene.frame_current == f1 - 1, (cube.mode, bpy.context.scene.frame_current)
blender_glue._timer()
assert (0x90, CUE_A, 127) in fout4.sent, fout4.sent
blender_glue.disconnect("modes_cue_leds")
assert fin4.closed and fout4.closed and not fin.closed
assert list(blender_glue._sessions) == ["arduino_micro"]
for _ in range(4):
    s.queue.put((0x91, 0x02, 0x40))
blender_glue._timer()
assert bpy.context.scene.frame_current == f1, bpy.context.scene.frame_current
bpy.ops.object.mode_set(mode="OBJECT")

# What the overlay and the device windows show (multi-device tasks 10, 13), headless.
from control_surface import surface_view, surface_windows  # noqa: E402

fin4, fout4 = FakeIn(), FakeOut()
s4 = blender_glue.connect(mapping_path=blender_glue.DEFAULT_MAPPING, midi_in=fin4, midi_out=fout4, intro=False)
for sess in (s, s4):
    secs = surface_view.View(sess.engine, blender_glue.binding_label).sections({})
    assert secs and all(c["lines"] for sec in secs for c in sec["cells"]), sess.key
    assert surface_windows.layout_size(secs)[0] > 300
lines = surface_windows.overlay_lines()
assert len(lines) == 2 and lines[0].startswith("Arduino Micro: frame") and "DJ-Tech 4-Mix: mode Object" in lines[1], lines
assert blender_glue.binding_label({"operator": "object.mode_set", "args": {"mode": "EDIT"}}) == "Edit Mode"
assert blender_glue.binding_label({"operator": "view3d.view_all"}) == "Frame All"
blender_glue.disconnect(s4.key)

# Pinned targets (multi-device task 6): the Arduino acts on its pinned object, not on the
# selection; the selection and the active object stay as they are.
from control_surface import targets  # noqa: E402

bpy.ops.object.select_all(action="DESELECT")
cube.select_set(True)
bpy.context.view_layer.objects.active = cube
assert targets.pin_selection("arduino_micro") == 1 and targets.pinned("arduino_micro") == [cube]
bpy.ops.mesh.primitive_monkey_add(location=(3, 0, 0))
monkey = bpy.context.view_layer.objects.active
assert monkey.select_get() and not cube.select_get()
cube.animation_data_clear()
key(0x01)  # BTN 1: keys the pinned cube
assert blender_glue._fcurves(cube) and not blender_glue._fcurves(monkey), s.engine.last_error
assert bpy.context.view_layer.objects.active is monkey and monkey.select_get() and not cube.select_get()
cube.name = "Pinned"
assert targets.pinned("arduino_micro") == [cube]  # survives a rename
targets.clear("arduino_micro")
key(0x01)  # no pins: follows the selection again
assert blender_glue._fcurves(monkey), s.engine.last_error
targets.pin_selection("arduino_micro")
bpy.data.objects.remove(monkey)
assert targets.pinned("arduino_micro") == [] and targets.missing("arduino_micro") == 1

# The SMC-PAD's pads (multi-device task 7) on a fake device: store, target, camera, missing.
import time  # noqa: E402

from control_surface import pad_objects  # noqa: E402
from control_surface.tests.fake_smc_pad import Device  # noqa: E402


class PadOut(FakeOut):
    def __init__(self):
        super().__init__()
        self.dev = Device()
        self.dev.g[6], self.dev.g[7] = 0, 0

    def send_sysex(self, m):
        self.dev.send(m)
        while self.dev.out:
            sp_session[0].sysex_queue.put(self.dev.out.pop(0)) if sp_session else None


PAD = "m_vave_smc_pad"
sp_session, pout, pin_ = [], PadOut(), FakeIn()
ps = blender_glue.connect(mapping_path=blender_glue.HERE / "mappings" / "m_vave_smc_pad.json",
                          midi_in=pin_, midi_out=pout, intro=False)
sp_session.append(ps)


def pump(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        ps.tick()
        time.sleep(0.002)


def pad(note, held=0.05):
    ps.queue.put((0x99, note, 80))
    pump(held)
    ps.queue.put((0x89, note, 64))
    pump(0.1)


pump(3)
assert ps.pad.ready and ps.pad.preset == 0, ps.status
bpy.ops.object.select_all(action="DESELECT")
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam2 = bpy.data.objects.new("Cam2", bpy.data.cameras.new("Cam2"))
for o in (cam, cam2):
    bpy.context.collection.objects.link(o)
cube.select_set(True)
bpy.context.view_layer.objects.active = cube
pad(4, 0.7)  # hold: store the cube in bank 1, pad 1
assert pad_objects.stored(PAD, 0, 0) == cube, ps.engine.last_error
bpy.ops.object.select_all(action="DESELECT")
pad(5)  # an empty pad says so
assert "empty" in ps.engine.last_error
pad(4)
assert targets.pinned(PAD) == [cube] and not cube.select_get()  # the target, not the selection
# the SMC-PAD window's pad cells (epic direction, task 5): pad 1 shows the cube, full white as the
# target (blinking if it has a key on this frame)
from control_surface import surface_view, surface_windows  # noqa: E402
ps.board.refresh()
_secs = surface_view.apply_pads(surface_windows._view(ps).sections({}), surface_windows._pad_of(ps))
_p1 = _secs[0]["cells"][0]
assert (_p1["lines"][0][1], _p1["value"]) == (cube.name, "objects") and _p1["look"] in ("on", "blink"), _p1
assert _p1["rgb"] == (255, 255, 255), _p1
assert dict(surface_windows._pad_status(ps))["bank"].startswith("1 (objects)"), surface_windows._pad_status(ps)
pout.dev.g[6] = 1  # the cameras' bank
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
pad(20, 0.7)
assert pad_objects.stored(PAD, 0, 16) == cam
cam.select_set(False)
cube.select_set(True)
bpy.context.view_layer.objects.active = cube
pad(21, 0.7)  # a mesh is refused in the cameras' bank
assert "does not take" in ps.engine.last_error and pad_objects.stored(PAD, 0, 17) is None
bpy.context.scene.camera = cam2
pad(20)
pad(20)  # double tap: the scene's camera
assert bpy.context.scene.camera == cam and targets.pinned(PAD) == [cam]
cam.keyframe_insert("location", frame=bpy.context.scene.frame_current)
assert blender_glue.has_key(cam)
bpy.context.scene.frame_set(bpy.context.scene.frame_current + 1)
assert not blender_glue.has_key(cam)
bpy.data.objects.remove(cam)
pump(0.3)
assert ps.board.info(16) == {"kind": "missing"} and pad_objects.stored(PAD, 0, 16) is None
pad(20)
assert "empty" in ps.engine.last_error
bpy.ops.object.select_all(action="DESELECT")
pad(20, 0.7)  # nothing selected: emptied
assert ps.board.info(16) is None
blender_glue.disconnect(ps.key)
assert bytes(pout.dev.image) == bytes(Device().image) and pout.dev.g[10] == 2, "not given back"
assert pin_.closed and pout.closed
control_surface.unregister()
assert fin.closed and fout.closed and not blender_glue._sessions

ins, outs = winmm.list_ports()
print("WinMM ports:", ins, outs)
if not any("4-mix" in n.lower() for n in ins):
    try:
        blender_glue.Session()
        raise AssertionError("expected MidiError without the controller")
    except winmm.MidiError as e:
        assert "not found" in str(e), e
# tour.vertex_tour (numpy, Blender's Python): nearest-neighbour walk (task 49)
import numpy as np  # noqa: E402
from control_surface.tour import TOUR_MAX, vertex_tour  # noqa: E402
_co = np.array([[0, 0, 0], [10, 0, 0], [1, 0, 0], [9, 0, 0], [2, 0, 0]], dtype=float)
assert vertex_tour(_co, (0.1, 0, 0)) == [0, 2, 4, 3, 1], vertex_tour(_co, (0.1, 0, 0))
assert sorted(vertex_tour(np.random.default_rng(1).random((200, 3)), (0, 0, 0))) == list(range(200))
assert vertex_tour(np.empty((0, 3)), (0, 0, 0)) == []
assert vertex_tour(np.zeros((TOUR_MAX + 1, 3)), (0, 0, 0)) == list(range(TOUR_MAX + 1))

print("SMOKE OK")
