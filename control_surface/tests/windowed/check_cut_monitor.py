"""Windowed check (epic direction, task 4): the cut monitor.

A scene with three cameras and three cuts; the SMC-PAD's target = CAM_03 (pinned, no
device needed). Opens the monitor from the panel's operator and checks:
1. the window opens, is split in two 3D Views (left / right) and a strip below;
2. each view is in camera view, locked to its camera (on air / in preparation);
3. after a cut to the camera in preparation the left view follows; after another target,
   the right one;
4. the strip has one block per shot; screenshots of the monitor at each stage;
5. closing it closes the window.
Writes cut_monitor.json and PNGs.

Run from WSL (a Blender window opens for some seconds; do not use the PC meanwhile):
    ./run.sh check_cut_monitor.py
"""
import json
import os
import sys

import bpy

root, out = sys.argv[sys.argv.index("--") + 1:][:2]
sys.path.insert(0, root)
import control_surface  # noqa: E402

control_surface.register()
from control_surface import blender_glue as g, cut_monitor, cutting, targets  # noqa: E402

log = []
st = {}


def screenshot(name, win):
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=os.path.join(out, name))


def views():
    win = cut_monitor.window()
    out_ = {}
    for key in ("air", "prep"):
        a = cut_monitor._area(win, key)
        sp = a.spaces.active if a else None
        out_[key] = None if sp is None else [sp.use_local_camera, sp.camera.name if sp.camera else None,
                                             sp.region_3d.view_perspective, a.width, a.height]
    air, prep = cut_monitor._area(win, "air"), cut_monitor._area(win, "prep")
    out_["air left of prep"] = bool(air and prep and air.x < prep.x)
    s = cut_monitor._area(win, "strip")
    out_["strip"] = None if s is None else [s.type, s.width, s.height]
    return out_


def s0():
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 120
    cams = []
    for i, name in enumerate(("CAM_01", "CAM_02", "CAM_03")):
        o = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        o.location = (6 * (i - 1), -8, 2)
        o.rotation_euler = (1.35, 0, 0.0)
        sc.collection.objects.link(o)
        cams.append(o)
    for f, c in ((1, "CAM_01"), (40, "CAM_02"), (80, "CAM_01")):
        sc.frame_set(f)
        cutting.cut_here(c)
    sc.frame_set(50)
    targets.pin(cutting.PAD_DEVICE, [cams[2]])
    bpy.ops.control_surface.cut_monitor()
    log.append(["opened", cut_monitor.is_open()])


def s1():
    log.append(["views after opening", views()])
    screenshot("cut-monitor-1-open.png", cut_monitor.window())


def s2():
    cutting.cut_here()  # to CAM_03 at frame 50
    targets.pin(cutting.PAD_DEVICE, [bpy.data.objects["CAM_01"]])


def s3():
    log.append(["after a cut to CAM_03 and target CAM_01", views(),
                "strip blocks", [b["camera"] for b in cut_monitor._data.get("strip", {}).get("blocks", [])]])
    screenshot("cut-monitor-2-after-cut.png", cut_monitor.window())
    cutting.shot_loop_toggle()


def s4():
    screenshot("cut-monitor-3-loop.png", cut_monitor.window())
    bpy.ops.control_surface.cut_monitor()


def s5():
    log.append(["closed", not cut_monitor.is_open(), [w.screen.name for w in bpy.context.window_manager.windows]])


steps = [s0, s1, s2, s3, s4, s5]


def run():
    i = st.get("i", 0)
    try:
        if i < len(steps):
            log.append(["step", i, steps[i].__name__])
            steps[i]()
            st["i"] = i + 1
            return 1.0
    except Exception:
        import traceback
        log.append(["error in step", i, traceback.format_exc()[-1500:]])
    with open(os.path.join(out, "cut_monitor.json"), "w") as f:
        json.dump(log, f, indent=1, default=str)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(run, first_interval=2.0, persistent=True)
