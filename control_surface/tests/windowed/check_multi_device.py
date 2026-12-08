"""Windowed check (multi-device tasks 1, 2, 6, 10, 13): the 4-Mix and the Arduino Micro connected
at once (fake ports), in a windowed Blender:
1. the Arduino's BTN 4 / BTN 5 (X-Ray, shading) and ENC 1 (one second) (mapping 0.1.63);
2. pinned targets: the cube pinned to the Arduino, the monkey selected; Local View through
   the session (selection-flag operator: the pins selected for the call) isolates the cube,
   BTN 1 keys the cube; the selection stays;
3. ENC 3 push (marker), ENC 3 (+1 frame), ENC 2 ccw (to the marker), ENC 2 push (interpolation);
4. the crash of 2026-11-29: overlay on, deck A IN opens the Add menu / 4-Mix window, 5 times;
5. both device windows open, sized from their layouts and kept on top; the 4-Mix window
   follows a deck switch and Edit Mode (S2 PLAY blinks); screenshots of both and of the
   overlay; disconnecting the Arduino closes its window.
Writes multi_device.json and PNGs.

Run from WSL (a Blender window opens for some seconds; do not use the PC meanwhile):
    ./run.sh check_multi_device.py
"""
import json
import os
import sys
import time

import bpy

root, out = sys.argv[sys.argv.index("--") + 1:][:2]
sys.path.insert(0, root)
import control_surface  # noqa: E402

control_surface.register()
from control_surface import blender_glue as g, oswindow, surface_view, surface_windows, targets  # noqa: E402

log = []
st = {}


class FakeIn:
    def close(self): pass


class FakeOut:
    def __init__(self): self.sent = []
    def send(self, *m): self.sent.append(m)
    def close(self): pass


def ard(*m):
    st["a"].queue.put(m)


def key(note):
    ard(0x90, note, 0x40)
    ard(0x80, note, 0x00)


def cube():
    return bpy.data.objects.get("Cube")


def screenshot(name, win=None):
    win = win or bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=win):
        bpy.ops.screen.screenshot(filepath=os.path.join(out, name))


def s0():
    main = next(iter(oswindow.process_windows()))
    oswindow.focus(main)
    st["a"] = g.connect(mapping_path=g.HERE / "mappings" / "arduino_micro.json",
                        midi_in=FakeIn(), midi_out=FakeOut(), intro=False)
    st["fo4"] = FakeOut()
    st["m"] = g.connect(midi_in=FakeIn(), midi_out=st["fo4"], intro=False)
    log.append(["sessions", sorted(g._sessions)])
    c = cube()
    c.location.x = 0.0
    bpy.ops.ed.undo_push(message="x0")
    c.location.x = 2.0
    bpy.ops.ed.undo_push(message="x2")


def s1():
    key(0x04)  # BTN 4: X-Ray
    key(0x05)  # BTN 5: shading Solid -> Material


def s2():
    log.append(["BTN 4 x-ray on, BTN 5 shading", g._xray(), g._shading(), st["a"].engine.last_error])
    key(0x04)


def s3():
    sc = bpy.context.scene
    sc.frame_set(10)
    for _ in range(4):
        ard(0x91, 0x01, 0x40)  # ENC 1: one second on


def s4():
    sc = bpy.context.scene
    log.append(["ENC 1 one second", sc.frame_current - 10, "fps", sc.render.fps])
    c = cube()
    bpy.ops.object.select_all(action="DESELECT")
    c.select_set(True)
    bpy.context.view_layer.objects.active = c
    targets.pin_selection("arduino_micro")
    bpy.ops.mesh.primitive_monkey_add(location=(4, 0, 0))
    st["monkey"] = bpy.context.view_layer.objects.active
    st["a"].engine._run("view3d.localview", {}, "EXEC_DEFAULT")  # a selection-flag operator on the pins


def s5():
    place = g._view3d()
    sp = place[1].spaces.active
    log.append(["local view on the pinned cube (selection swap)", bool(sp.local_view), cube().local_view_get(sp),
                st["monkey"].local_view_get(sp)])
    log.append(["selection unchanged", bpy.context.view_layer.objects.active.name,
                [o.name for o in bpy.context.selected_objects]])
    screenshot("local-view-pinned.png")
    st["a"].engine._run("view3d.localview", {}, "EXEC_DEFAULT")
    cube().animation_data_clear()
    bpy.context.scene.frame_set(20)
    key(0x01)  # BTN 1: keyframe on the pinned cube


def s6():
    log.append(["BTN 1 keys the pinned cube", bool(g._fcurves(cube())), bool(g._fcurves(st["monkey"])),
                st["a"].engine.last_error])
    key(0x07)  # ENC 3 push: marker at 20
    for _ in range(4):
        ard(0x91, 0x02, 0x40)  # ENC 3: 21


def s7():
    sc = bpy.context.scene
    log.append(["ENC 3 push marker, ENC 3 +1", [m.frame for m in sc.timeline_markers], sc.frame_current])
    for _ in range(4):
        ard(0x81, 0x00, 0x40)  # ENC 2 ccw: back to the marker at 20
    key(0x00)  # ENC 2 push: interpolation of the pinned cube's key at 20


def s8():
    with targets.acting_on("arduino_micro"):
        log.append(["ENC 2 ccw to the marker, ENC 2 push interpolation", bpy.context.scene.frame_current,
                    g._key_interpolation(), st["a"].engine.last_error])
    st["a"].engine.last_error = ""
    for k in ("arduino_micro", "blender_modes"):
        surface_windows.open_window(k)


def s9():
    res = {}
    for k in ("arduino_micro", "blender_modes"):
        h = surface_windows._hwnds.get(k)
        res[k] = {"open": surface_windows.is_open(k), "rect": oswindow.rect(h), "topmost": oswindow.topmost(h),
                  "want": surface_windows.layout_size(surface_view.View(g._sessions[k].engine, g.binding_label)
                                                      .sections({}), surface_windows._scale(),
                                                      len(surface_windows._views.get(k, {}).get("head", [""])))}
    log.append(["device windows", res])
    screenshot("window-arduino.png", surface_windows.window_of("arduino_micro"))
    screenshot("window-4mix-object.png", surface_windows.window_of("blender_modes"))
    st["m"].queue.put((0x90, 0x3A, 0x00))
    st["m"].queue.put((0x90, 0x3B, 0x7F))  # deck switch A/C to C (old note 00, new 7F)
    st["m"].queue.put((0x90, 0x23, 0x7F))  # S2 PLAY: Edit Mode
    st["m"].queue.put((0x90, 0x23, 0x00))


def s10():
    v = surface_view.View(st["m"].engine, g.binding_label)
    secs = v.sections({})
    cup = next(c for c in secs[1]["cells"] if c["name"] == "CUP")
    s2 = next(c for c in secs[0]["cells"] if c["name"] == "S2 PLAY")
    log.append(["4-Mix window follows: deck title, CUP in Edit, S2 PLAY look", secs[1]["title"],
                cup["lines"][0][1], s2["look"]])
    screenshot("window-4mix-edit-deck-c.png", surface_windows.window_of("blender_modes"))
    screenshot("overlay.png")
    log.append(["overlay lines", surface_windows.overlay_lines()])
    bpy.ops.object.mode_set(mode="OBJECT")
    g.disconnect("arduino_micro")


def btn4(b0, b1):
    st["m"].queue.put((b0, b1, 0x7F))
    st["m"].queue.put((b0, b1, 0x00))


def s10b():
    """The crash of 2026-11-29 (0.1.64): overlay on + deck A IN opening the Add menu (the
    4-Mix window built from a 3D View). Here: IN opens, OUT held closes, five times."""
    surface_windows.overlay_on = True
    st["m"].queue.put((0x90, 0x3B, 0x00))
    st["m"].queue.put((0x90, 0x3A, 0x7F))  # deck A/C to A
    btn4(0x91, 0x02)  # IN L/A: Add menu (opens the 4-Mix window)
    st["in"] = st.get("in", 0) + 1


def s10c():
    from control_surface import add_menu, menu_window
    log.append([f"IN #{st['in']}: Add menu open, 4-Mix window open, overlay lines", add_menu.is_open(),
                menu_window.is_open(), len(surface_windows._lines)])
    if st["in"] == 1:
        screenshot("add-menu-overlay-on.png")
    add_menu.close_all()


def s11():
    log.append(["Arduino disconnected: its window closed", surface_windows.is_open("arduino_micro"),
                "4-Mix window open", surface_windows.is_open("blender_modes")])
    g.disconnect()


def s12():
    log.append(["all disconnected: windows closed", [w.screen.name for w in bpy.context.window_manager.windows]])


steps = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10] + [s10b, s10c] * 5 + [s11, s12]
waits = {}


def run():
    i = st.get("i", 0)
    try:
        if i < len(steps):
            log.append(["step", i, steps[i].__name__])
            with open(os.path.join(out, "multi_device.progress.json"), "w") as f:
                json.dump(log, f, default=str)  # a crash shows where
            steps[i]()
            st["i"] = i + 1
            return waits.get(i, 0.8)
    except Exception:
        import traceback
        log.append(["error in step", i, traceback.format_exc()[-1500:]])
    with open(os.path.join(out, "multi_device.json"), "w") as f:
        json.dump(log, f, indent=1, default=str)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(run, first_interval=2.0, persistent=True)
