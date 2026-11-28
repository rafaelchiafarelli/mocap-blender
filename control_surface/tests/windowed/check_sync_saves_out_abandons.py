"""Windowed check (task 56). SYNC records, OUT leaves at the recorded state, the 90° mode is
relative, and deck A's 1-4 move the 3D cursor like an object, through a real Session with fake
MIDI ports (the real mouse rests over the 3D View and is not moved, so only the platter acts):
- rotate: IN, 2, 2 -> the cube has not moved; a quarter platter turn -> exactly 90° on X;
- rotate: IN, 2, 7 pushes (7°), 2 -> back to 0°; a quarter turn -> 90°;
- rotate: IN, 2, 7°, SYNC, 5 more, OUT -> 7°, the grab and the tool off;
- rotate: IN, 2, 7°, SYNC, 2, a quarter turn -> 97° (the 90° base is the last SYNC);
- scale: RE, 3, 5 pushes, SYNC, 5 more, OUT -> the scale recorded at SYNC;
- move: 4, 5 pushes, 4 again -> still grabbing; OUT -> back to the start;
- deck A: 2, 10 pushes, SYNC, 10 more, OUT -> the cursor at the SYNC, no longer moving;
- deck A: 1 -> the free cursor grab (cursor_axis FREE); OUT -> back where it was;
- deck A: CUP, CUP (vertex pick), platter, SYNC, platter, OUT -> the vertex recorded at SYNC.
Task 57: every line also shows grab_changed / cursor_changed (SYNC lit only away from the record).
Writes sync.json.

Run from WSL (do not use the PC meanwhile):
    ./run.sh check_sync_saves_out_abandons.py
"""
import ctypes
import json
import math
import os
import sys
from ctypes import wintypes

import bpy

root, out = sys.argv[sys.argv.index("--") + 1:][:2]
sys.path.insert(0, root)
import control_surface  # noqa: E402

control_surface.register()
from control_surface import blender_glue as g, grab, oswindow  # noqa: E402

u = ctypes.windll.user32
log, st = [], {}
C, A = 0x93, 0x91
OUT, IN, RE, SYNC, CUP = 0x03, 0x02, 0x04, 0x05, 0x0A
NUM = {1: 0x06, 2: 0x07, 3: 0x08, 4: 0x09}
QUARTER = round(grab.PULSES_PER_TIP) + 1   # pulses of a quarter platter turn


class FakeIn:
    def close(self): pass


class FakeOut:
    def send(self, *m): pass
    def close(self): pass


def press(b0, b1):
    st["s"].queue.put((b0, b1, 0x7F)); st["s"].queue.put((b0, b1, 0x00))


def platter(b0, n):
    for _ in range(abs(n)):
        st["s"].queue.put((b0, 0x0F, 0x41 if n > 0 else 0x3F))


def cube():
    return bpy.data.objects["Cube"]


def r3(v):
    return [round(c, 4) for c in v]


def xdeg():
    return round(math.degrees(cube().rotation_euler.x), 2)


def reset():
    grab.end_tools()
    cube().rotation_euler = (0, 0, 0)
    cube().scale = (1, 1, 1)
    cube().location = (0, 0, 0)
    bpy.context.scene.cursor.location = (0, 0, 0)


def note(*items):
    log.append(list(items) + ["SYNC lit: grab_changed", g.read_state("grab_changed"),
                              "cursor_changed", g.read_state("cursor_changed"),
                              "error", st["s"].engine.last_error])
    st["s"].engine.last_error = None


def s0():
    st["main"] = next(iter(oswindow.process_windows()))
    u.keybd_event(0x12, 0, 0, 0); u.keybd_event(0x12, 0, 2, 0); oswindow.focus(st["main"])
    u.keybd_event(0x1B, 0, 0, 0); u.keybd_event(0x1B, 0, 2, 0)
    pt = wintypes.POINT(0, 0); u.ClientToScreen(st["main"], ctypes.byref(pt))
    win = bpy.context.window_manager.windows[0]
    u.SetCursorPos(pt.x + win.width // 3, pt.y + win.height // 2)
    st["s"] = g.connect(midi_in=FakeIn(), midi_out=FakeOut(), intro=False)
    press(C, IN); press(C, NUM[2]); press(C, NUM[2])          # IN, 2, 2


def s1():
    note("IN 2 2: x (0)", xdeg(), "90° mode", g.read_state("grab_snap"))
    platter(0xB3, QUARTER)


def s2():
    note("+ quarter turn: x (90)", xdeg())
    reset()
    press(C, IN); press(C, NUM[2]); platter(0xB3, 7)


def s3():
    note("IN 2 +7: x (7)", xdeg())
    press(C, NUM[2])


def s4():
    note("then 2: x (0)", xdeg())
    platter(0xB3, QUARTER)


def s5():
    note("+ quarter turn: x (90)", xdeg())
    reset()
    press(C, IN); press(C, NUM[2]); platter(0xB3, 7)


def s6():
    press(C, SYNC); platter(0xB3, 5)


def s7():
    note("SYNC at 7, +5: x (12)", xdeg(), "OUT blinks: tool_on", g.read_state("tool_on"))
    press(C, OUT)


def s8():
    note("OUT: x (7)", xdeg(), "grabbing (False)", g.read_state("grabbing"),
         "rotate_mode (OFF)", g.read_state("rotate_mode"), "tool_on (False)", g.read_state("tool_on"))
    reset()
    press(C, IN); press(C, NUM[2]); platter(0xB3, 7)


def s9():
    press(C, SYNC); press(C, NUM[2])


def s10():
    note("SYNC at 7, then 2: x (7)", xdeg())
    platter(0xB3, QUARTER)


def s11():
    note("+ quarter turn: x (97)", xdeg())
    reset()
    press(C, RE); press(C, NUM[3]); platter(0xB3, 5)


def s12():
    st["scale"] = r3(cube().scale)
    press(C, SYNC); platter(0xB3, 5)


def s13():
    note("scale at SYNC", st["scale"], "after +5", r3(cube().scale))
    press(C, OUT)


def s14():
    note("OUT: scale back to the SYNC one", r3(cube().scale) == st["scale"], r3(cube().scale),
         "scale_mode (OFF)", g.read_state("scale_mode"))
    reset()
    press(C, NUM[4]); platter(0xB3, 5)


def s15():
    st["z"] = r3(cube().location)
    press(C, NUM[4])


def s16():
    note("move +5 on Z", st["z"], "4 again: grabbing (True)", g.read_state("grabbing"))
    press(C, OUT)


def s17():
    note("OUT: location (0,0,0)", r3(cube().location), "grabbing (False)", g.read_state("grabbing"))
    reset()
    press(A, NUM[2]); platter(0xB1, 10)


def s18():
    st["c1"] = r3(bpy.context.scene.cursor.location)
    note("deck A 2 +10: cursor", st["c1"], "cursor_axis (X)", g.read_state("cursor_axis"),
         "cursor_moving", g.read_state("cursor_moving"), "deck C grabbing (False)", g.read_state("grabbing"))
    press(A, SYNC); platter(0xB1, 10)


def s19():
    note("after SYNC +10: cursor", r3(bpy.context.scene.cursor.location))
    press(A, OUT)


def s20():
    note("OUT: cursor at the SYNC", r3(bpy.context.scene.cursor.location) == st["c1"],
         r3(bpy.context.scene.cursor.location), "cursor_moving (False)", g.read_state("cursor_moving"))
    press(A, NUM[1])


def s21():
    note("deck A 1: cursor_axis (FREE)", g.read_state("cursor_axis"))
    platter(0xB1, 10)


def s22():
    note("free + 10 (view right): cursor", r3(bpy.context.scene.cursor.location))
    press(A, OUT)


def s23():
    note("OUT: cursor back", r3(bpy.context.scene.cursor.location) == st["c1"],
         r3(bpy.context.scene.cursor.location))
    press(A, CUP)


def s24():
    press(A, CUP)                                             # vertex pick


def s25():
    platter(0xB1, 15)


def s26():
    st["c2"] = r3(bpy.context.scene.cursor.location)
    press(A, SYNC); platter(0xB1, 15)


def s27():
    note("pick: at SYNC", st["c2"], "after +15", r3(bpy.context.scene.cursor.location),
         "pick", g.cursor_pick())
    press(A, OUT)


def s28():
    note("OUT: the SYNC vertex", r3(bpy.context.scene.cursor.location) == st["c2"],
         "pick (False)", g.cursor_pick())


seq = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19,
       s20, s21, s22, s23, s24, s25, s26, s27, s28]


def run():
    if not seq:
        json.dump(log, open(os.path.join(out, "sync.json"), "w"), default=str)
        g.disconnect(); bpy.ops.wm.quit_blender(); return None
    f = seq.pop(0)
    try:
        f()
    except Exception:
        import traceback
        log.append(["error", f.__name__, traceback.format_exc()[-600:]])
    return 0.6 if seq else 0.5


bpy.app.timers.register(run, first_interval=2.0)
