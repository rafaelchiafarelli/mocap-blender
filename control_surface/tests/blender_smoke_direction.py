"""Run inside Blender: blender -b --factory-startup --python blender_smoke_direction.py -- <repo root>

The cutting desk's commands (epic direction) on a real scene, headless: shots from
camera markers, cut, start / end, delete, loop, the camera in preparation.
Exits non-zero on failure (with --python-exit-code).
"""

import sys

root = sys.argv[sys.argv.index("--") + 1]
sys.path.insert(0, root)

import bpy  # noqa: E402

import control_surface  # noqa: E402

control_surface.register()
from control_surface import blender_glue, cutting, targets  # noqa: E402

sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, 250
cams = []
for name in ("CAM_01", "CAM_02", "CAM_03"):
    o = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(o)
    cams.append(o)
c1, c2, c3 = cams
cube = bpy.data.objects.new("Box", bpy.data.meshes.new("Box"))
sc.collection.objects.link(cube)
sc.timeline_markers.new("F_10", frame=10)  # an unbound marker is no shot


def act(name, **args):
    return blender_glue.run_action(name, args)


def shots():
    return [(s.start, s.end, s.camera) for s in cutting.current_shots()]


assert shots() == [] and blender_glue.read_state("shot") == "—"
# no camera in preparation: a cut is refused
try:
    act("cut_here")
    raise AssertionError("a cut without a camera in preparation")
except RuntimeError as e:
    assert "no camera in preparation" in str(e)
assert blender_glue.read_state("preview_camera") == "NONE"

# the SMC-PAD's target is the camera in preparation
targets.pin(cutting.PAD_DEVICE, [c1])
assert blender_glue.read_state("preview_camera") == "CAM_01"
sc.frame_set(1)
act("cut_here")
sc.frame_set(80)
act("cut_here", camera="CAM_03")
sc.frame_set(170)
targets.pin(cutting.PAD_DEVICE, [c2, cube])  # one camera among the targets
act("cut_here")
assert shots() == [(1, 79, "CAM_01"), (80, 169, "CAM_03"), (170, 250, "CAM_02")], shots()
assert sc.camera == c2 and blender_glue.read_state("on_air") == "CAM_02"
sc.frame_set(10)
act("cut_here", camera="CAM_02")  # the unbound marker on 10 is bound, not doubled
assert len(sc.timeline_markers) == 4 and shots()[1] == (10, 79, "CAM_02")
act("cut_delete_arm")
assert blender_glue.read_state("cut_armed") is True
act("cut_delete_confirm")
assert len(sc.timeline_markers) == 3 and shots()[0] == (1, 79, "CAM_01")
assert blender_glue.read_state("cut_armed") is False
cutting.cut_delete_arm()
cutting.on_event("1 R/D", "press")  # another key disarms
assert not cutting.cut_armed()

# navigation
sc.frame_set(100)
assert blender_glue.read_state("shot") == "2 / 3" and blender_glue.read_state("shot_range") == "80–169"
act("shot_step", delta=1)
assert sc.frame_current == 170
act("shot_step", delta=1)  # past the last: nothing
assert sc.frame_current == 170
act("shot_step", delta=-1)
assert sc.frame_current == 80
sc.frame_set(120)
act("shot_start_go")
assert sc.frame_current == 80
act("frame_jog", pulses=8)
assert sc.frame_current == 82
act("shot_jog", pulses=15)
assert sc.frame_current == 170

# start / end here
sc.frame_set(100)
act("shot_start_here")
assert shots()[1] == (100, 169, "CAM_03"), shots()
sc.frame_set(150)
act("shot_end_here")
assert shots()[1] == (100, 150, "CAM_03") and shots()[2][0] == 151
sc.frame_set(200)
act("shot_end_here")
assert sc.frame_end == 200
try:
    sc.frame_set(150)
    sc.frame_set(150)
    act("shot_end_here")  # the next cut is already on 151
    raise AssertionError("an end on the next cut")
except RuntimeError:
    pass

# the loop follows the shot
sc.frame_set(120)
act("shot_loop_toggle")
assert blender_glue.read_state("shot_loop") is True
assert (sc.use_preview_range, sc.frame_preview_start, sc.frame_preview_end) == (True, 100, 150)
sc.frame_set(180)
cutting.follow()
assert (sc.frame_preview_start, sc.frame_preview_end) == (151, 200)
act("shot_step", delta=-1)
assert (sc.frame_preview_start, sc.frame_preview_end) == (100, 150)
act("shot_loop_toggle")
assert not sc.use_preview_range and blender_glue.read_state("shot_loop") is False
act("shot_loop_toggle")
sc.use_preview_range = False  # turned off elsewhere
cutting.follow()
assert blender_glue.read_state("shot_loop") is False

# the crossfader cuts to the camera in preparation when it crosses the middle (task 3)
sc.frame_set(60)
targets.pin(cutting.PAD_DEVICE, [c3])
n = len(sc.timeline_markers)
act("crossfade", value=0)      # first position: no cut
act("crossfade", value=64)
assert len(sc.timeline_markers) == n
act("crossfade", value=127)    # crossed: cut to CAM_03 on 60
assert len(sc.timeline_markers) == n + 1 and blender_glue.read_state("on_air") == "CAM_03"
try:
    act("crossfade", value=0)  # back: CAM_03 is already on air
    raise AssertionError("a cut to the camera on air")
except RuntimeError as e:
    assert "already on air" in str(e)
targets.clear(cutting.PAD_DEVICE)
try:
    act("crossfade", value=127)
    raise AssertionError("a cut without a camera in preparation")
except RuntimeError as e:
    assert "no camera in preparation" in str(e)

# the cut monitor's labels (task 4; the window itself needs a windowed Blender)
from control_surface import cut_monitor  # noqa: E402
c1.data.dof.use_dof = True
c1.data.dof.focus_distance = 3.2
c1.data.dof.aperture_fstop = 2.8
assert cut_monitor._camera_info(c1, sc) == "CAM_01 · 50 mm · f/2.8 · focus 3.2 m", cut_monitor._camera_info(c1, sc)
assert not cut_monitor.is_open()

# labels for the windows
assert blender_glue.binding_label({"action": "shot_step", "args": {"delta": 1}}) == "Next shot"
assert blender_glue.binding_label({"action": "cut_here"}) == "Cut here"

# fix 0000fd: inside a Windows call every add-on timer skips and stays registered
from control_surface import menu_window, oswindow, surface_windows  # noqa: E402
with oswindow._os_call():
    for f in (blender_glue._timer, blender_glue._grid_note_check, cut_monitor._tick, menu_window._settle,
              menu_window._fit, menu_window._watch, surface_windows._tick):
        assert f() == oswindow.NESTED_RETRY_S, f
assert not oswindow.in_os_call()

control_surface.unregister()
print("DIRECTION SMOKE OK")
