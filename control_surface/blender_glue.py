"""Blender side: connect/disconnect operators, sidebar panel, the timer.

Incoming MIDI arrives on a WinMM thread and only goes into a queue; a
bpy.app timer (every 20 ms, main thread) drains it into the engine and drives
the LEDs, because bpy must not be called from other threads.
"""

import json
import os
import queue
import tempfile
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from . import add_config, add_menu, adjust, cut_monitor, cutting, grab, grid_sizes, knob_select, menu_window, oswindow, pad_objects, pads, props_menu, smc_pad, snap, surface_windows, targets, tour, trace

grab.END_TOOLS_HOOKS.append(adjust.end)
from .engine import Engine, Mapping
from .profile import Profile

HERE = Path(__file__).resolve().parent
DEFAULT_MAPPING = HERE / "mappings" / "blender_modes.json"
TICK_S = 0.02
MAX_MESSAGES_PER_TICK = 256
PAD_TICK_S = 0.004  # a tick spends at most this long exchanging settings with the device
PAD_RESTORE_S = 2.0  # at most this long to give a device its settings back on Disconnect


def _object_mode():
    obj = bpy.context.view_layer.objects.active
    return obj.mode if obj else "NONE"


def _region_3d():
    place = _view3d()
    return place[1].spaces.active.region_3d if place else None


def _view_perspective():
    """PERSP / ORTHO / CAMERA of the first 3D View, or NONE."""
    rv3d = _region_3d()
    return rv3d.view_perspective if rv3d else "NONE"


# Looking direction of each axis view (Numpad 1/3/7, with Ctrl for the opposite side).
AXIS_VIEWS = {
    "FRONT": (0, 1, 0), "BACK": (0, -1, 0),
    "RIGHT": (-1, 0, 0), "LEFT": (1, 0, 0),
    "TOP": (0, 0, -1), "BOTTOM": (0, 0, 1),
}


def _view_axis():
    """Which axis view the first 3D View looks along, or NONE (also in camera view)."""
    rv3d = _region_3d()
    if rv3d is None or rv3d.view_perspective == "CAMERA":
        return "NONE"
    look = rv3d.view_rotation @ Vector((0.0, 0.0, -1.0))
    for name, d in AXIS_VIEWS.items():
        if look.dot(Vector(d)) > 0.9999:
            return name
    return "NONE"


def _orbit_selection():
    """Preferences → Navigation → Orbit Around Selection."""
    return bool(bpy.context.preferences.inputs.use_rotate_around_active)


def _grab_of(target):
    """The running grab if it moves `target` (SELECTION / CURSOR), else None."""
    g = grab.state()
    return g if g and g["target"] == target else None


def _grab_axis():
    g = _grab_of("SELECTION")
    return g["axis"] if g else "NONE"


def _cursor_axis():
    """The cursor grab's axis (deck A 1-4: FREE / X / Y / Z), else NONE."""
    g = _grab_of("CURSOR")
    return g["axis"] if g else "NONE"


def tool_on():
    """Deck C has a tool on: a grab of the selection runs, or scale/rotate is armed (OUT blinks)."""
    return (_grab_of("SELECTION") is not None or grab.tool_mode("SCALE") != "OFF"
            or grab.tool_mode("ROTATE") != "OFF")


STATES = {
    "grabbing": lambda: _grab_of("SELECTION") is not None,
    "cursor_grabbing": lambda: _grab_of("CURSOR") is not None,
    "grab_changed": lambda: _grab_of("SELECTION") is not None and grab.changed(),
    "cursor_changed": lambda: cursor_changed(),
    "tool_on": lambda: tool_on(),
    "scale_mode": lambda: grab.tool_mode("SCALE"),
    "rotate_mode": lambda: grab.tool_mode("ROTATE"),
    "grab_snap": grab.snap_on,
    "props_menu": props_menu.is_open,
    "props_editing": props_menu.editing,
    "delete_armed": lambda: delete_armed(),
    "adjusting": adjust.adjusting,
    "adjust_active": adjust.active,
    "mesh_select_mode": lambda: _mesh_select_mode(),
    "sync_mode": grab.sync_mode,
    "cage": grab.cage_on,
    "add_menu": add_menu.is_open,
    "add_config": lambda: props_menu.config_open(),
    "grab_axis": _grab_axis,
    "cursor_axis": lambda: _cursor_axis(),
    "cursor_pick": lambda: cursor_pick(),
    "cursor_moving": lambda: cursor_moving(),
    "snap_mode": lambda: snap.mode(),
    "object_mode": _object_mode, "view_perspective": _view_perspective,
    "view_axis": _view_axis, "orbit_selection": _orbit_selection,
    # Arduino Micro (multi-device task 1): shown by the overlay, no LEDs
    "shading": lambda: _shading(), "xray": lambda: _xray(),
    "playing": lambda: _playing(),
    "local_view": lambda: bool(_view3d() and _view3d()[1].spaces.active.local_view),
    "key_interpolation": lambda: _key_interpolation(), "key_easing": lambda: _key_easing(),
    # floating windows and overlay (multi-device tasks 10, 13)
    "frame": lambda: bpy.context.scene.frame_current if bpy.context.scene else 0,
    "marker": lambda: _marker_here(),
    "grid": lambda: grid_sizes.label(grid_size()),
}
STATES.update(cutting.STATES)  # shots, loop, cameras (epic direction)


def read_state(name):
    return STATES[name]()


def camera_move(x=0.0, y=0.0, forward=0.0):
    """Move the scene camera in metres along its own axes: x right, y up,
    forward along its view direction (a dolly; the lens is not touched)."""
    cam = bpy.context.scene.camera
    if cam is None:
        raise RuntimeError("the scene has no camera")
    delta = cam.matrix_world.to_3x3().normalized() @ Vector((x, y, -forward))
    cam.matrix_world = Matrix.Translation(delta) @ cam.matrix_world
    return {"FINISHED"}


def view_move(x=0.0, y=0.0):
    """Move the first 3D View's centre by (x, y) metres along the view's right/up
    (the same directions as view3d.view_pan PANRIGHT/PANUP, but in metres)."""
    rv3d = _region_3d()
    if rv3d is None:
        raise RuntimeError("no 3D View")
    rv3d.view_location += rv3d.view_rotation @ Vector((x, y, 0.0))
    return {"FINISHED"}


def view_projection(type):
    """Set the first 3D View to ORTHO or PERSP (leaves camera view, like Numpad 5)."""
    rv3d = _region_3d()
    if rv3d is None:
        raise RuntimeError("no 3D View")
    rv3d.view_perspective = type
    return {"FINISHED"}


def orbit_selection_toggle():
    """Toggle Preferences → Navigation → Orbit Around Selection.

    wm.context_toggle does the same but always returns {'CANCELLED'}
    (no undo step for preferences), which would show as an error.
    """
    inputs = bpy.context.preferences.inputs
    inputs.use_rotate_around_active = not inputs.use_rotate_around_active
    return {"FINISHED"}


def outliner_objects():
    """Selectable, visible objects of the view layer in Outliner order:
    collections depth first (child collections before objects), objects by name."""
    vl = bpy.context.view_layer
    out, seen = [], set()

    def walk(lc):
        if lc.exclude:
            return
        for child in lc.children:
            walk(child)
        for obj in sorted(lc.collection.objects, key=lambda o: o.name):
            if obj.name not in seen and obj.visible_get(view_layer=vl) and not obj.hide_select:
                seen.add(obj.name)
                out.append(obj)

    walk(vl.layer_collection)
    return out


_knob_anchor = {}  # knob control -> anchor index, set when the knob leaves its centre


def select_by_knob(value, knob="", center=knob_select.CENTER):
    """Select one object (and make it active) by a centre-tap knob's position.

    Leaving the centre anchors on the active selected object (or none); see
    knob_select.pick. Object Mode only.
    """
    if value == center:
        _knob_anchor.pop(knob, None)
        return {"FINISHED"}
    if _object_mode() not in ("OBJECT", "NONE"):
        raise RuntimeError("object selection works in Object Mode only")
    objs = outliner_objects()
    if knob not in _knob_anchor:
        active = bpy.context.view_layer.objects.active
        _knob_anchor[knob] = objs.index(active) if active in objs and active.select_get() else None
    i = knob_select.pick(len(objs), _knob_anchor[knob], value, center)
    if i is None:
        return {"FINISHED"}
    target = objs[i]
    if bpy.context.view_layer.objects.active is not target or len(bpy.context.selected_objects) != 1:
        for o in bpy.context.selected_objects:
            o.select_set(False)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
    return {"FINISHED"}


def grab_start(mode="MOVE", axis="FREE"):
    """Start the add-on's grab/scale (grab.py), invoked in the 3D View."""
    return run_operator("control_surface.grab", {"mode": mode, "axis": axis}, "INVOKE_DEFAULT")


def tool_toggle(mode):
    """RE (SCALE) / IN (ROTATE): off -> the other tools off, this one armed,
    and a free grab of it starts at once; second press -> the cage on (SHIFT +
    platter picks its fixed point); third press -> off (a running grab is
    confirmed)."""
    if grab.tool_mode(mode) != "OFF":
        if not grab.cage_on():  # second press: the cage on
            grab.cage_enable()
        else:                   # third press: off
            grab.end_tools()
        return {"FINISHED"}
    grab.end_tools()
    result = grab_start(mode, "FREE")
    if "RUNNING_MODAL" in result:
        grab.arm(mode)
    return result


# --- 3D cursor (deck A, task 43) ----------------------------------------------



def cursor_to_mouse():
    """1 (deck A): the 3D cursor to the mouse, like Shift + right click."""
    return run_operator("control_surface.cursor_to_mouse", {}, "INVOKE_DEFAULT")


CUP_AGAIN_S = 3.0        # without a session: a second CUP within this enters the vertex pick
CUP_CONTROL = "CUP L/A"  # with a session: while this LED is lit (its flash_ms), task 51
PULSES_PER_VERTEX = 390 / 27  # ~14 platter pulses per vertex, like the menus
_cup_at = None           # when CUP (deck A) last sent the cursor to the active object
_pick = None             # {"points": [Vector], "index": int, "acc": float} while picking a vertex


def _active_vertices():
    """World positions of the active mesh's vertices (Edit Mode: its edit mesh;
    else the evaluated mesh, modifiers included)."""
    import numpy as np
    obj = bpy.context.view_layer.objects.active
    if obj is None or obj.type != "MESH":
        raise RuntimeError("the active object is not a mesh")
    if obj.mode == "EDIT":
        import bmesh
        bm = bmesh.from_edit_mesh(obj.data)
        co = np.array([v.co for v in bm.verts], dtype=np.float64).reshape(-1, 3)
    else:
        me = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        co = np.empty(len(me.vertices) * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
    m = np.array(obj.matrix_world, dtype=np.float64)
    return co @ m[:3, :3].T + m[:3, 3]


def cursor_pick():
    return _pick is not None


def cursor_moving():
    """Deck A moves the 3D cursor: its grab (1-4) or the vertex pick (OUT blinks)."""
    return _grab_of("CURSOR") is not None or _pick is not None


def cursor_changed():
    """SYNC L/A lit (task 57): the cursor grab is away from its record, or the
    vertex pick is on another vertex than the recorded one."""
    if _grab_of("CURSOR") is not None:
        return grab.changed()
    if _pick is not None:
        return (bpy.context.scene.cursor.location - _pick["saved"]).length > 1e-6
    return False


def cursor_grab_start(axis):
    """1/2/3/4 (deck A, task 56): move the 3D cursor like deck C moves an object:
    free (the mouse in the view plane) or along X/Y/Z, mouse + platter; a running
    grab of the selection is confirmed where it is, the vertex pick ends."""
    global _pick, _cup_at
    if grab.state() is not None:
        grab.request("confirm")
    _pick, _cup_at = None, None
    return run_operator("control_surface.grab_cursor", {"mode": "MOVE", "axis": axis}, "INVOKE_DEFAULT")


def cursor_save():
    """SYNC (deck A, task 56): record where the cursor is now; its grab or pick goes on."""
    if _grab_of("CURSOR") is not None:
        return grab.request("save")
    if _pick is not None:
        _pick["saved"] = bpy.context.scene.cursor.location.copy()
    return {"FINISHED"}


def cursor_out():
    """OUT (deck A, task 56): the cursor back where it was last recorded (the
    start, or the last SYNC); its grab or pick ends."""
    global _pick, _cup_at
    if _grab_of("CURSOR") is not None:
        return grab.request("abandon")
    if _pick is not None:
        bpy.context.scene.cursor.location = _pick["saved"]
        _pick, _cup_at = None, None
        _redraw()
    return {"FINISHED"}


def _cursor_grab_end():
    """Another deck A function takes over: the cursor grab ends where it is."""
    if _grab_of("CURSOR") is not None:
        grab.request("confirm")


def _cup_lit(now):
    """The second CUP counts while the first one's LED is still lit (task 51)."""
    s = session_for("dj_tech_4mix")
    if s is not None:
        return s.engine.flashing(CUP_CONTROL)
    return now - _cup_at <= CUP_AGAIN_S


def cursor_cup():
    """CUP (deck A): the 3D cursor to the active object; CUP again while its
    LED is lit: pick one of its vertices with the platter (CUP blinks); SYNC
    records, OUT goes back to the recorded vertex and ends (task 56: CUP no
    longer ends it)."""
    global _cup_at, _pick
    if _pick is not None:
        return {"FINISHED"}
    now = time.monotonic()
    if _cup_at is not None and _cup_lit(now):
        _cup_at = None
        co = _active_vertices()
        order = tour.vertex_tour(co, bpy.context.scene.cursor.location)
        if not order:
            raise RuntimeError("the active object has no vertices")
        _pick = {"points": [Vector(co[i]) for i in order], "index": 0, "acc": 0.0,
                 "saved": bpy.context.scene.cursor.location.copy()}
        bpy.context.scene.cursor.location = _pick["points"][0]
        _redraw()
        return {"FINISHED"}
    _cup_at = now
    return run_operator("view3d.snap_cursor_to_active", {})


def cursor_pick_step(pulses):
    """Left platter (deck A) while picking: the cursor to the next / previous vertex."""
    if _pick is None:
        return {"FINISHED"}
    sign = 1 if pulses > 0 else -1
    if _pick["acc"] * sign < 0:
        _pick["acc"] = 0.0
    _pick["acc"] += sign
    n = int(_pick["acc"] / PULSES_PER_VERTEX)
    if n:
        _pick["acc"] -= n * PULSES_PER_VERTEX
        pts = _pick["points"]
        _pick["index"] = (_pick["index"] + n) % len(pts)
        bpy.context.scene.cursor.location = pts[_pick["index"]]
        _redraw()
    return {"FINISHED"}


# --- Grid size (task 50): S2 VOL sets the 3D Views' grid scale ---------------

_grid_index = None      # index into grid_sizes.SIZES last set from S2 VOL
_grid_note = None       # (text, until monotonic) shown in the viewports
_grid_note_handle = None
GRID_NOTE_S = 1.5


def _view3d_spaces():
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                yield area.spaces.active


def grid_size():
    """The viewport grid (Blender's overlay grid scale) of the 3D View in the
    context, else of the first one; 1 m without a 3D View."""
    space = getattr(bpy.context, "space_data", None)
    if space is None or getattr(space, "type", "") != "VIEW_3D":
        space = next(_view3d_spaces(), None)
    return space.overlay.grid_scale if space is not None else 1.0


def grid_set(value):
    """S2 VOL (value 0..127) → grid scale of every 3D View, from grid_sizes.SIZES."""
    global _grid_index
    current = _grid_index if _grid_index is not None else grid_sizes.nearest(grid_size())
    i = grid_sizes.pick(value, current)
    size = grid_sizes.SIZES[i]
    changed = i != _grid_index or any(abs(sp.overlay.grid_scale - size) > 1e-9
                                      for sp in _view3d_spaces())
    _grid_index = i
    if changed:
        for sp in _view3d_spaces():
            sp.overlay.grid_scale = size
        _grid_note_show(f"grid: {grid_sizes.label(size)}")
    return {"FINISHED"}


def _draw_grid_note():
    import blf
    note = _grid_note
    if note is None or time.monotonic() > note[1]:
        return
    font = 0
    blf.size(font, 16 * bpy.context.preferences.system.ui_scale)
    blf.color(font, 1.0, 0.6, 0.1, 1.0)
    blf.position(font, 20, 44 * bpy.context.preferences.system.ui_scale, 0)
    blf.draw(font, note[0])


def _grid_note_show(text):
    global _grid_note, _grid_note_handle
    _grid_note = (text, time.monotonic() + GRID_NOTE_S)
    if _grid_note_handle is None:
        _grid_note_handle = bpy.types.SpaceView3D.draw_handler_add(_draw_grid_note, (), "WINDOW", "POST_PIXEL")
        bpy.app.timers.register(_grid_note_check, first_interval=0.25)


@trace.traced("glue._grid_note_check")
@oswindow.not_nested
def _grid_note_check():
    global _grid_note, _grid_note_handle
    if _grid_note is not None and time.monotonic() <= _grid_note[1]:
        return 0.25
    _grid_note = None
    if _grid_note_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_grid_note_handle, "WINDOW")
        _grid_note_handle = None
    _redraw()
    return None


def step_value():
    """The `step` scale of the session whose event is running, else of any session that
    has one (the 4-Mix's S1 VOL), else 1 cm. Each device keeps its own step (decision D3)."""
    for s in ([_current] if _current is not None else []) + list(_sessions.values()):
        if "step" in s.engine.scales:
            return s.engine.scales["step"]
    return 0.01


class CONTROLSURFACE_OT_cursor_to_mouse(bpy.types.Operator):
    """The 3D cursor to the mouse (Blender's Shift + right click), from the controller"""
    bl_idname = "control_surface.cursor_to_mouse"
    bl_label = "3D Cursor to Mouse"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        # Invoked from the timer: the event is the window's last known mouse
        # position. Blender's own operator needs the 3D View region under it.
        mx, my = event.mouse_x, event.mouse_y
        for area in context.window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if (region.type == "WINDOW" and region.x <= mx < region.x + region.width
                        and region.y <= my < region.y + region.height):
                    with context.temp_override(area=area, region=region):
                        result = bpy.ops.view3d.cursor3d("INVOKE_DEFAULT")
                    if snap.mode() == "geometry":  # VINYL blinking: onto the vertex/edge/face under the mouse
                        rv3d = area.spaces.active.region_3d
                        xy = (mx - region.x, my - region.y)
                        targets = snap.Targets(context, edit_unselected=True)
                        hit = targets.find(context, region, rv3d, xy, snap.elements())
                        if hit is not None:
                            context.scene.cursor.location = hit[0]
                    return result
        self.report({"WARNING"}, "the mouse is not over a 3D View")
        return {"CANCELLED"}


def move_start(axis):
    """1-4 with no tool armed: a move grab; the other tools go off."""
    grab.end_tools()
    return grab_start("MOVE", axis)


def tool_out():
    """OUT (deck C, task 56): leave and abandon — a running grab of the
    selection goes back to its recorded state (the start, or the last SYNC) —
    and the deck's tool goes off."""
    if _grab_of("SELECTION") is not None:
        grab.request("abandon")
    grab.end_tools()
    return {"FINISHED"}


_delete_armed = None  # (mode, selection) when OUT was pressed once, else None
_delete_armed_at = 0.0
DELETE_ARMED_S = 5.0  # the armed delete ends by itself after this (Rafael, 2026-11-22)


def _selection_key():
    """What a delete would act on: the mode and the selected objects (or, in
    Edit Mode, the selected vertices' count per mesh)."""
    if bpy.context.mode == "EDIT_MESH":
        sel = tuple((o.name, o.data.total_vert_sel) for o in bpy.context.objects_in_mode_unique_data
                    if o.type == "MESH")
    else:
        sel = tuple(sorted(o.name for o in bpy.context.selected_objects))
    return bpy.context.mode, sel


def delete_armed():
    """True while OUT was pressed once and the selection has not changed."""
    global _delete_armed
    if _delete_armed is not None and (_delete_armed != _selection_key()
                                      or time.monotonic() - _delete_armed_at > DELETE_ARMED_S):
        _delete_armed = None
    return _delete_armed is not None


def delete_arm():
    """OUT, first press: arm the delete (OUT blinks); the second press deletes."""
    global _delete_armed, _delete_armed_at
    grab.end_tools()
    _delete_armed = _selection_key()
    _delete_armed_at = time.monotonic()
    return {"FINISHED"}


AXIS_OFF_KEYS = ("CUP L/A", "CUE L/A", "PLAY/PAUSE L/A")  # with or without SHIFT


def on_event(cid, event):
    """Every decoded event of the owning Blender, before its bindings: any key
    other than an OUT of decks A–C (platter touches excepted; deck D's OUT ends a
    shot, epic direction) disarms the delete;
    deck A's CUP / CUE / PLAY/PAUSE end the cursor grab where it is (task 51;
    task 56: the grab, before the axis); deck A's IN (the Add menu) ends it and
    the vertex pick (task 54)."""
    global _pick
    if event == "press" and cid.split("+")[0] in AXIS_OFF_KEYS:
        _cursor_grab_end()
    if event == "press" and cid == "IN L/A":  # the Add menu interrupts the 3D cursor (task 54)
        _cursor_grab_end()
        _pick = None
    if (_delete_armed is not None and event == "press"
            and (not cid.startswith("OUT ") or cid.startswith("OUT R/D"))  # deck D's OUT ends a shot
            and not cid.endswith(" touch")):
        _delete_disarm()
    cutting.on_event(cid, event)  # any other key disarms deck D's cut delete (epic direction)


def _delete_disarm():
    global _delete_armed
    _delete_armed = None


grab.END_TOOLS_HOOKS.append(_delete_disarm)


def delete_confirm():
    """OUT, second press: delete."""
    global _delete_armed
    _delete_armed = None
    return delete_selected()


def delete_selected():
    """Delete the selected objects (no confirmation, like X > Delete); in mesh
    Edit Mode the selected vertices / edges / faces, by the select mode. The
    deck's tools end first: a running grab must not hold deleted data."""
    grab.end_tools()
    if bpy.context.mode == "EDIT_MESH":
        vert, edge, face = bpy.context.tool_settings.mesh_select_mode
        return run_operator("mesh.delete", {"type": "FACE" if face else "EDGE" if edge else "VERT"})
    return run_operator("object.delete", {"use_global": False, "confirm": False})


def add_menu_toggle():
    """Deck A IN: the Add menu (add_menu.py). Running an item ends the deck's tools first."""
    if add_menu.is_open():
        grab.end_tools()
    return add_menu.toggle()


# --- Mesh Edit Mode tools on deck C (task 32) ---------------------------------

def extrude_start():
    """CUP in Edit Mode: extrude the selection, then the add-on's grab along its normal."""
    grab.end_tools()
    result = run_operator("mesh.extrude_region", {})
    if "FINISHED" not in result:
        return result
    return grab_start("MOVE", "NORMAL")


def adjust_start(op, props, main, second=None):
    """Inset / Bevel in Edit Mode: run once, then the platter adjusts `main`
    (and SHIFT + platter `second`)."""
    grab.end_tools()
    return adjust.start(op, props, main, second)


def loopcut_start():
    """SHIFT + CUP in Edit Mode: one loop cut across the ring of the active (or
    first selected) edge; the platter then sets the number of cuts."""
    import bmesh

    grab.end_tools()
    obj = bpy.context.edit_object
    if obj is None or obj.type != "MESH":
        raise RuntimeError("loop cut needs a mesh in Edit Mode")
    bm = bmesh.from_edit_mesh(obj.data)
    act = bm.select_history.active
    edge = act if isinstance(act, bmesh.types.BMEdge) else next((e for e in bm.edges if e.select), None)
    if edge is None:
        raise RuntimeError("select an edge for the loop cut")
    objects = list(bpy.context.objects_in_mode_unique_data)
    return adjust.start("mesh.loopcut", {"number_cuts": 1, "edge_index": edge.index,
                                         "object_index": objects.index(obj) if obj in objects else 0},
                        "number_cuts")


SELECT_MODES = ("VERT", "EDGE", "FACE")


def _mesh_select_mode():
    if bpy.context.mode != "EDIT_MESH":
        return "NONE"
    v, e, f = bpy.context.tool_settings.mesh_select_mode
    return "FACE" if f else "EDGE" if e else "VERT"


def select_mode_cycle():
    """VINYL MODE (deck C) in Edit Mode: vertex -> edge -> face -> vertex."""
    cur = _mesh_select_mode()
    nxt = SELECT_MODES[(SELECT_MODES.index(cur) + 1) % 3] if cur in SELECT_MODES else "VERT"
    return run_operator("mesh.select_mode", {"type": nxt})


LONG_PRESS_S = 0.5
_props_out_at = None  # when OUT (deck B) went down, while the Properties menu is open


def _props_out_down():
    global _props_out_at
    _props_out_at = time.monotonic()
    return {"FINISHED"}


_add_out_at = None  # when OUT (deck A) went down, while the Add menu is open


def _add_out_down():
    global _add_out_at
    _add_out_at = time.monotonic()
    return {"FINISHED"}


def _add_out_up():
    """OUT (deck A) released: held >= 0.5 s closes the Add menu; a short press goes back."""
    global _add_out_at
    held = time.monotonic() - _add_out_at if _add_out_at is not None else 0.0
    _add_out_at = None
    return add_menu.close_all() if held >= LONG_PRESS_S else add_menu.back()


def _props_out_up():
    """OUT released: held >= 0.5 s closes the menu; a short press goes one level back."""
    global _props_out_at
    held = time.monotonic() - _props_out_at if _props_out_at is not None else 0.0
    _props_out_at = None
    return props_menu.close_all() if held >= LONG_PRESS_S else props_menu.cancel()


# --- Arduino Micro: global controls (multi-device task 1) ---------------------

SHADINGS = ("WIREFRAME", "SOLID", "MATERIAL", "RENDERED")
INTERPOLATIONS = ("CONSTANT", "LINEAR", "BEZIER", "SINE", "QUAD", "CUBIC", "QUART", "QUINT",
                  "EXPO", "CIRC", "BACK", "BOUNCE", "ELASTIC")
EASINGS = ("AUTO", "EASE_IN", "EASE_OUT", "EASE_IN_OUT")
KEY_EDITORS = ("GRAPH_EDITOR", "DOPESHEET_EDITOR")


def _shading():
    place = _view3d()
    return place[1].spaces.active.shading.type if place else "NONE"


def _xray():
    place = _view3d()
    if not place:
        return False
    sh = place[1].spaces.active.shading
    return bool(sh.show_xray_wireframe if sh.type == "WIREFRAME" else sh.show_xray)


def shading_step(delta):
    """ENC 2: Wireframe -> Solid -> Material -> Rendered of the first 3D View (stops at the ends)."""
    place = _view3d()
    if not place:
        return {"CANCELLED"}
    sh = place[1].spaces.active.shading
    i = SHADINGS.index(sh.type) if sh.type in SHADINGS else 1
    sh.type = SHADINGS[max(0, min(len(SHADINGS) - 1, i + (1 if delta > 0 else -1)))]
    return {"FINISHED"}


def shading_cycle():
    """BTN 5 (0.1.63): Wireframe -> Solid -> Material -> Rendered -> Wireframe of the first 3D View."""
    place = _view3d()
    if not place:
        return {"CANCELLED"}
    sh = place[1].spaces.active.shading
    i = SHADINGS.index(sh.type) if sh.type in SHADINGS else 0
    sh.type = SHADINGS[(i + 1) % len(SHADINGS)]
    return {"FINISHED"}


def _playing():
    """Playback runs (the timer has no screen in its context: the 3D View's window's)."""
    scr = bpy.context.screen or (_view3d()[0].screen if _view3d() else None)
    return bool(scr is not None and scr.is_animation_playing)


def _stop_playback():
    """Pause a running playback where it is (the frame stays)."""
    scr = bpy.context.screen or (_view3d()[0].screen if _view3d() else None)
    if scr is not None and scr.is_animation_playing:
        run_operator("screen.animation_cancel", {"restore_frame": False})


def frame_step(delta):
    """ENC 3 (0.1.63): pause the playback if it runs, then one frame forward / back."""
    _stop_playback()
    sc = bpy.context.scene
    sc.frame_set(sc.frame_current + (1 if delta > 0 else -1))
    return {"FINISHED"}


def second_step(delta):
    """ENC 1 (0.1.63): one second of frames (the scene's fps) forward / back, kept between
    the scene's start and end frames."""
    sc = bpy.context.scene
    fps = max(1, round(sc.render.fps / (sc.render.fps_base or 1.0)))
    f = sc.frame_current + (fps if delta > 0 else -fps)
    sc.frame_set(max(sc.frame_start, min(sc.frame_end, f)))
    return {"FINISHED"}


def marker_add():
    """ENC 3 push (0.1.63): a timeline marker on the current frame, named like Blender's
    (F_<frame>); nothing if one is already there."""
    sc = bpy.context.scene
    f = sc.frame_current
    if any(m.frame == f for m in sc.timeline_markers):
        return {"FINISHED"}
    sc.timeline_markers.new(f"F_{f:02d}", frame=f)
    return {"FINISHED"}


def marker_step(delta):
    """ENC 2 (0.1.63): to the next / previous marker; with none that way, to the end / start
    frame of the scene."""
    sc = bpy.context.scene
    f = sc.frame_current
    frames = [m.frame for m in sc.timeline_markers]
    if delta > 0:
        later = [x for x in frames if x > f]
        sc.frame_set(min(later) if later else sc.frame_end)
    else:
        earlier = [x for x in frames if x < f]
        sc.frame_set(max(earlier) if earlier else sc.frame_start)
    return {"FINISHED"}


def _marker_here():
    sc = bpy.context.scene
    if sc is None:
        return "NONE"
    return next((m.name for m in sc.timeline_markers if m.frame == sc.frame_current), "NONE")


MAIN_INTERPOLATIONS = ("CONSTANT", "LINEAR", "BEZIER")


def interpolation_cycle():
    """ENC 2 push (0.1.63): the keys' interpolation Constant -> Linear -> Bezier -> Constant."""
    keys = _target_keys()
    if not keys:
        raise RuntimeError("no keyframes (select keys in the Graph Editor / Dope Sheet, or go to a keyed frame)")
    cur = keys[0].interpolation
    new = MAIN_INTERPOLATIONS[(MAIN_INTERPOLATIONS.index(cur) + 1) % 3] if cur in MAIN_INTERPOLATIONS else "CONSTANT"
    for kp in keys:
        kp.interpolation = new
    for area in [a for w in bpy.context.window_manager.windows for a in w.screen.areas]:
        area.tag_redraw()
    return {"FINISHED"}


def keyframe_step(next):
    """BTN 2 / BTN 3 (0.1.63): the playhead to the previous / next keyframe; quietly nothing
    when there is none (Blender's keyframe_jump cancels, which would show as an error)."""
    try:
        run_operator("screen.keyframe_jump", {"next": bool(next)})
    except RuntimeError:
        pass
    return {"FINISHED"}


def _fcurves(obj):
    """The F-curves of an object's action (Blender 4.4+ slotted actions, else the legacy list)."""
    ad = obj.animation_data
    act = ad.action if ad else None
    if act is None:
        return []
    try:
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
    except ImportError:
        return list(getattr(act, "fcurves", ()))
    bag = action_get_channelbag_for_slot(act, ad.action_slot)
    return list(bag.fcurves) if bag else []


def has_key(obj):
    """The object has a keyframe on the current frame."""
    frame = bpy.context.scene.frame_current
    for fc in _fcurves(obj):
        points, low, high = fc.keyframe_points, 0, len(fc.keyframe_points)
        while low < high:  # the keys are sorted; a capture has thousands
            mid = (low + high) // 2
            if points[mid].co.x < frame - 0.5:
                low = mid + 1
            else:
                high = mid
        if low < len(points) and points[low].co.x < frame + 0.5:
            return True
    return False


def _key_editor_open():
    wm = bpy.context.window_manager
    return any(a.type in KEY_EDITORS for w in (wm.windows if wm else ()) for a in w.screen.areas)


def _target_keys():
    """ENC 3's keys: the keys selected in an open Graph Editor / Dope Sheet, else the keys on
    the current frame; of the selected objects (in Pose Mode, of the selected bones only)."""
    ctx = bpy.context
    selected_only = _key_editor_open()
    frame = ctx.scene.frame_current
    keys = []
    for obj in ctx.selected_objects or ([ctx.view_layer.objects.active] if ctx.view_layer.objects.active else []):
        bones = None
        if obj.mode == "POSE":
            bones = {b.name for b in obj.data.bones if b.select} if hasattr(obj.data, "bones") else None
        for fc in _fcurves(obj):
            if bones is not None and fc.data_path.startswith("pose.bones["):
                name = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
                if name not in bones:
                    continue
            for kp in fc.keyframe_points:
                if (kp.select_control_point if selected_only else abs(kp.co.x - frame) < 0.5):
                    keys.append(kp)
    return keys


def _keys_step(attr, values, delta=None):
    keys = _target_keys()
    if not keys:
        raise RuntimeError("no keyframes (select keys in the Graph Editor / Dope Sheet, or go to a keyed frame)")
    cur = getattr(keys[0], attr)
    i = values.index(cur) if cur in values else 0
    if delta is None:  # cycle
        new = values[(i + 1) % len(values)]
    else:  # stop at the ends
        new = values[max(0, min(len(values) - 1, i + (1 if delta > 0 else -1)))]
    for kp in keys:
        setattr(kp, attr, new)
    for fc_area in [a for w in bpy.context.window_manager.windows for a in w.screen.areas]:
        fc_area.tag_redraw()
    _keys_note[0] = f"{attr}: {new} ({len(keys)} keys)"
    return {"FINISHED"}


_keys_note = [""]


def interpolation_step(delta):
    """ENC 3: the keys' interpolation, Constant -> Linear -> Bezier -> Sine -> ... (stops at the ends)."""
    return _keys_step("interpolation", INTERPOLATIONS, delta)


def easing_cycle():
    """ENC 3 push: the keys' easing, Auto -> In -> Out -> In-Out -> Auto."""
    return _keys_step("easing", EASINGS)


def _key_interpolation():
    try:
        keys = _target_keys()
    except Exception:
        return "NONE"
    return keys[0].interpolation if keys else "NONE"


def _key_easing():
    try:
        keys = _target_keys()
    except Exception:
        return "NONE"
    return keys[0].easing if keys else "NONE"


def _end_controller_work():
    global _pick
    """Before Undo/Redo: end everything the controllers hold (a grab, an adjust, the added
    object's settings, the menus, the vertex pick), since Blender's undo replaces the data
    they point at (ed.undo during an adjust crashed Blender, 2026-11-21)."""
    grab.end_tools()
    adjust.end()
    add_config.end()
    if add_menu.is_open():
        add_menu.close_all()
    if props_menu.is_open():
        props_menu.close_all()
    _pick = None
    _delete_disarm()


def _undo(op):
    _end_controller_work()
    place = _view3d()
    fn = getattr(bpy.ops.ed, op)
    if place:
        with bpy.context.temp_override(window=place[0]):
            return fn()
    return fn()


def undo():
    """BTN 2 tap: Blender's Undo (ed.undo from the timer works with nothing held, probed
    2026-11-29)."""
    return _undo("undo")


def redo():
    """BTN 2 held 0.5 s: Blender's Redo."""
    return _undo("redo")


ACTIONS = {
    "props_toggle": lambda: props_menu.toggle(),
    "props_step": lambda pulses, amount=0.01: props_menu.step(pulses, amount),
    "props_cancel": lambda: props_menu.cancel(),
    "props_close": lambda: props_menu.close_all(),
    "props_out_down": lambda: _props_out_down(),
    "props_out_up": lambda: _props_out_up(),
    "extrude_start": extrude_start,
    "adjust_start": adjust_start,
    "adjust_change": lambda which, amount: adjust.change(which, amount),
    "adjust_end": lambda: adjust.end(),
    "loopcut_start": loopcut_start,
    "select_mode_cycle": select_mode_cycle,
    "add_menu_toggle": add_menu_toggle,
    "add_menu_step": lambda pulses: add_menu.step(pulses),
    "add_menu_back": lambda: add_menu.back(),
    "add_menu_cancel": lambda: (add_menu.close(), {"FINISHED"})[1],
    "add_menu_close": lambda: add_menu.close_all(),
    "add_out_down": lambda: _add_out_down(),
    "add_out_up": lambda: _add_out_up(),
    "delete_selected": delete_selected,
    "delete_arm": delete_arm,
    "delete_confirm": delete_confirm,
    "tool_toggle": tool_toggle,
    "move_start": move_start,
    "cursor_to_mouse": cursor_to_mouse,
    "cursor_grab_start": cursor_grab_start,
    "cursor_save": cursor_save,
    "cursor_out": cursor_out,
    "grid_set": grid_set,
    "cursor_cup": cursor_cup,
    "cursor_pick_step": cursor_pick_step,
    "snap_cycle": lambda: snap.cycle(),
    "sync_cycle": lambda: grab.sync_cycle(),
    "cage_step": lambda delta: grab.cage_step(delta),
    "rotate_tip": lambda pulses: grab.rotate_tip(pulses),
    "rotate_snap_on": lambda: grab.rotate_snap_on(),
    "rotate_snap_off": lambda: grab.rotate_snap_off(),
    "grab_save": lambda: grab.request("save"),
    "tool_out": lambda: tool_out(),
    "grab_start": grab_start,
    "grab_confirm": lambda: grab.request("confirm"),
    "grab_axis": lambda axis: grab.request("axis", axis=axis),
    "grab_push": lambda amount, along="right": grab.request("push", amount=amount, along=along),
    "select_by_knob": select_by_knob,
    "camera_move": camera_move, "view_move": view_move,
    "view_projection": view_projection, "orbit_selection_toggle": orbit_selection_toggle,
    "shading_step": shading_step, "interpolation_step": interpolation_step,
    "shading_cycle": shading_cycle, "frame_step": frame_step, "second_step": second_step,
    "marker_add": marker_add, "marker_step": marker_step, "interpolation_cycle": interpolation_cycle,
    "keyframe_step": keyframe_step,
    "easing_cycle": easing_cycle, "undo": undo, "redo": redo,
}
ACTIONS.update(cutting.ACTIONS)  # the cutting desk (epic direction)


def _redraw():
    """Tag every area for redraw: changes made from a timer (selection,
    preferences) send no notifier, so the screen would only update when the
    mouse moves over it."""
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        for area in win.screen.areas:
            area.tag_redraw()


def run_action(name, args):
    try:
        return ACTIONS[name](**args)
    finally:
        _redraw()


def _view3d():
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                for region in area.regions:
                    if region.type == "WINDOW":
                        return win, area, region
    return None


def run_operator(name, args, call="EXEC_DEFAULT", undo=False):
    """Run bpy.ops.<name>(**args) in a 3D View context.

    call is Blender's execution context: EXEC_DEFAULT, or INVOKE_DEFAULT for
    operators that only have an invoke (e.g. view3d.view_pan), which otherwise
    fail with "Invalid operator call".
    undo: bpy.ops' own flag. Without it a call from the timer makes no undo
    step and is not registered as the last operator (Blender's "Adjust Last
    Operation" stays on the one before; task 52).
    """
    module, op_name = name.split(".", 1)
    op = getattr(getattr(bpy.ops, module), op_name)
    place = _view3d()
    if place and undo:
        # No area in the context: a registered operator makes Blender lay out
        # its Adjust Last Operation panel in the context's area at once, which
        # from the timer can have no GPU context (the 4-Mix window had just
        # closed) and crashed in GPU_matrix_ortho_set (2026-11-23, Circle).
        # Without an area the panel is laid out on the next normal redraw.
        with bpy.context.temp_override(window=place[0], area=None, region=None):
            return op(call, undo, **args)
    if place:
        win, area, region = place
        with bpy.context.temp_override(window=win, area=area, region=region):
            return op(call, undo, **args)
    return op(call, undo, **args)  # background / no 3D View


# --- Two Blenders on one controller ------------------------------------------
# Windows MIDI Services lets several programs open the 4-Mix at once (tested
# 2026-11-21), so two connected Blenders would both act and both drive the
# LEDs. The controller belongs to the Blender that was focused last: each one
# writes its pid to a shared file when its window is in the foreground.
OWNER_FILE = os.path.join(tempfile.gettempdir(), "control_surface_owner.txt")  # the 4-Mix's


def owner_file(device):
    """One owner file per device (multi-device task 2); the 4-Mix keeps the old name."""
    if device == "dj_tech_4mix":
        return OWNER_FILE
    return os.path.join(tempfile.gettempdir(), f"control_surface_owner_{device}.txt")
DEBUG_LOG = os.path.join(tempfile.gettempdir(), "control_surface_midi.log")
FAULT_LOG = os.path.join(tempfile.gettempdir(), "control_surface_fault.log")
_fault_file = None  # kept open while connected: faulthandler writes into it on a crash


def _fault_on():
    """On a hard crash (access violation, also in a WinMM callback thread) Python's
    faulthandler writes every thread's Python stack to FAULT_LOG (0.1.64, after the
    crash of 2026-11-29 with two devices: Blender's own crash file had no Python stack)."""
    global _fault_file
    import faulthandler
    if _fault_file is None:
        _fault_file = open(FAULT_LOG, "a", encoding="utf-8")
    _fault_file.write(f"--- faulthandler on, pid {os.getpid()}, {time.strftime('%Y-%m-%d %H:%M:%S')}, "
                      f"devices {sorted(_sessions)}\n")
    _fault_file.flush()
    faulthandler.enable(file=_fault_file, all_threads=True)


def _fault_off():
    global _fault_file
    import faulthandler
    if _fault_file is not None:
        faulthandler.disable()
        _fault_file.close()
        _fault_file = None


def _foreground_is_me():
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value == os.getpid()
    except Exception:  # not Windows: always the owner
        return True


def owner_is_me(path=OWNER_FILE):
    """Claim the controller when focused; True if this Blender owns it."""
    me = str(os.getpid())
    try:
        with open(path, encoding="ascii") as f:
            owner = f.read().strip()
    except OSError:
        owner = ""
    if owner != me and (_foreground_is_me() or not owner):
        try:
            with open(path, "w", encoding="ascii") as f:
                f.write(me)
            owner = me
        except OSError:
            pass
    return owner == me


class Session:
    """One open controller. midi_in/midi_out are injectable for tests."""

    def __init__(self, mapping_path=DEFAULT_MAPPING, midi_in=None, midi_out=None, intro=True):
        self.queue = queue.SimpleQueue()
        mapping = Mapping.load(mapping_path)
        profile = Profile.load(HERE / "devices" / f"{mapping.device}.json")
        mapping.validate(profile, set(STATES), set(ACTIONS))
        rules = None
        if "pads" in mapping.data:  # task 7: checked before any port is opened
            if profile.state != "smc_pad":
                raise pads.RulesError("pads: this device has none")
            rules = pads.Rules(mapping.data["pads"])
        self.port_names = ("", "")
        self.sysex_queue = queue.SimpleQueue()
        if midi_in is None or midi_out is None:
            from . import winmm

            ins, outs = winmm.list_ports()
            accept = None
            if profile.usb_product:  # fix 0000fc: never a look-alike port of another device
                from . import usb_names

                products = usb_names.products()

                def accept(name):
                    return usb_names.accept(name, profile.usb_product, products)
            i = winmm.find_port(ins, profile.port_name_contains, accept)
            o = winmm.find_port(outs, profile.port_name_contains, accept)
            if i is None or o is None:
                if accept is not None:
                    seen = {n: sorted(usb_names.product_of(n, products)) or "unknown"
                            for n in ins + outs if profile.port_name_contains.lower() in n.lower()}
                    raise winmm.MidiError(
                        f"{profile.device} not found: no port of the USB device {profile.usb_product}. "
                        f"Ports with '{profile.port_name_contains}' in the name and their USB device: "
                        f"{seen or 'none'}"
                    )
                raise winmm.MidiError(
                    f"{profile.device} not found. Inputs: {ins or 'none'}; outputs: {outs or 'none'}"
                )
            midi_out = winmm.MidiOut(o)
            try:
                midi_in = winmm.MidiIn(i, lambda *m: self.queue.put(m),
                                       self.sysex_queue.put if profile.state else None)
            except Exception:
                midi_out.close()
                raise
            self.port_names = (ins[i], outs[o])
        self.midi_in, self.midi_out = midi_in, midi_out
        # Injected ports (tests) never share the controller with another Blender.
        self.key = Path(mapping_path).stem  # the session's name: its mapping file
        path = owner_file(mapping.device)
        self.owner = (lambda: owner_is_me(path)) if self.port_names != ("", "") else (lambda: True)

        self.debug = None  # an open log file while debugging
        self._debug_state = None
        self._t0 = time.monotonic()

        def send(*m):  # only the owning Blender drives the LEDs
            if self.engine.active:
                midi_out.send(*m)
            self._log("OUT" if self.engine.active else "out(standby, not sent)", m)

        device = mapping.device

        def run_op(name, args, call="EXEC_DEFAULT"):  # on the device's pins, if any (task 6)
            pick = targets.selecting if name in targets.SELECTION_OPERATORS else targets.acting_on
            with pick(device):
                return run_operator(name, args, call)

        def run_act(name, args):
            with targets.acting_on(device):
                return run_action(name, args)

        self.engine = Engine(
            profile, mapping, send, run_op, read_state,
            lambda: int(time.monotonic() * 1000), run_act,
        )
        self.engine.on_event = on_event
        if intro:
            self.engine.start_intro()
        self.device = profile.device
        self.status = f"Connected: {profile.device}"
        # The device keeps settings (colours, knob modes): task 17.
        self.pad = self.pads = self.board = None
        if profile.state == "smc_pad":
            self.pad = smc_pad.SmcPad(midi_out.send_sysex, rules.preset if rules else 0)
        if rules:
            self.board = pad_objects.Board(device, rules, has_key)
            self.pads = pads.Pads(rules, self.pad, self._pad_do, self.board.info)

    def _log(self, kind, m, extra=""):
        if self.debug is None:
            return
        names = ", ".join(f"{c} {e}" for c, e in self.engine.profile.decode(*m)) if kind == "IN" else ""
        if kind != "IN":
            names = ", ".join(c for c, sp in self.engine.profile.controls.items()
                              if sp.get("led") and tuple(sp["led"]) == (m[0], m[1]) and "+SHIFT" not in c)
        self.debug.write(f"{(time.monotonic() - self._t0) * 1000:9.0f} ms  {kind:<24} "
                         f"{m[0]:02X} {m[1]:02X} {m[2]:02X}  {names}{extra}\n")
        self.debug.flush()

    def set_debug(self, on):
        if on and self.debug is None:
            self.debug = open(DEBUG_LOG, "a", encoding="utf-8")
            self.debug.write(f"--- debug on, pid {os.getpid()}, {time.strftime('%Y-%m-%d %H:%M:%S')}, "
                             f"{self.device} on in {self.port_names[0]!r} / out {self.port_names[1]!r}\n")
            self._debug_state = None
        elif not on and self.debug is not None:
            self.debug.write("--- debug off\n")
            self.debug.close()
            self.debug = None

    def _log_state(self):
        if self.debug is None:
            return
        st = (f"owner={'yes' if self.engine.active else 'no'} sync={grab.sync_mode()} "
              f"scale={grab.tool_mode('SCALE')} rotate={grab.tool_mode('ROTATE')} cage={grab.cage_on()} "
              f"grab={_grab_axis()} layers={self.engine.layers}")
        if st != self._debug_state:
            self._debug_state = st
            self.debug.write(f"{(time.monotonic() - self._t0) * 1000:9.0f} ms  STATE  {st}\n")
            self.debug.flush()

    def tick(self):
        global _current
        _current = self
        try:
            self._tick()
        finally:
            _current = None

    def _tick(self):
        self.engine.set_active(self.owner())
        for _ in range(MAX_MESSAGES_PER_TICK):
            try:
                msg = self.queue.get_nowait()
            except queue.Empty:
                break
            self._log("IN", msg)
            trace.write(f"IN {self.key} {msg[0]:02X} {msg[1]:02X} {msg[2]:02X}")
            if self.pads is not None and self.engine.active:
                self.pads.message(*msg, int(time.monotonic() * 1000))
            self.engine.handle(*msg)
        if self.engine.active:
            try:
                adjust.flush()  # at most one undo + redo per tick
            except Exception as e:
                self.engine.last_error = f"adjust: {e}"
            try:
                add_config.flush()  # the added object's settings: one redo per tick
            except Exception as e:
                self.engine.last_error = f"add settings: {e}"
        self._log_state()
        self.engine.update()
        if self.pad is not None:
            self._pad_tick()
            if self.pads is not None and self.engine.active and bpy.context.scene is not None:
                self.board.refresh()
                self.pads.tick(int(time.monotonic() * 1000))
            self.status = f"Connected: {self.device}" + ("" if self.pad.ready else f" ({self.pad.status})")

    def _pad_do(self, action, slots):
        self.board.do(action, slots)
        self.engine.last_error = self.board.error
        self.board.refresh()

    def _pad_tick(self):
        """The device's settings; on standby it only listens (another Blender owns it)."""
        end = time.monotonic() + PAD_TICK_S
        while True:
            try:
                while True:
                    self.pad.receive(self.sysex_queue.get_nowait())
            except queue.Empty:
                pass
            if not self.engine.active:
                return
            self.pad.tick(int(time.monotonic() * 1000))
            if not self.pad.busy or time.monotonic() >= end:
                return
            time.sleep(0.0002)

    def _pad_restore(self):
        """Give the device back what it had; gives up after PAD_RESTORE_S."""
        self.pad.begin_restore()
        end = time.monotonic() + PAD_RESTORE_S
        while not self.pad.restored and not self.pad.gone and time.monotonic() < end:
            self._pad_tick()
            time.sleep(0.001)

    def close(self):
        self.set_debug(False)
        try:
            if self.pad is not None and self.engine.active:
                self._pad_restore()
        except Exception as e:
            print(f"control_surface: restoring the device: {e}")
        try:
            self.engine.shutdown()
        finally:
            self.midi_in.close()
            self.midi_out.close()


# --- Labels for the overlay and the device windows (multi-device tasks 10, 13) ----

ACTION_LABELS = {
    "tool_toggle": lambda a: a.get("mode", "").capitalize(), "move_start": lambda a: f"Move {a.get('axis', '').lower()}",
    "grab_start": lambda a: f"{a.get('mode', '').capitalize()} {a.get('axis', '').lower()}",
    "grab_axis": lambda a: f"Axis {a.get('axis', '').lower()}", "grab_push": lambda a: "Push",
    "grab_save": "Record", "tool_out": "Leave", "grab_confirm": "Confirm", "sync_cycle": "View move",
    "cage_step": "Cage point", "rotate_snap_on": "90° mode", "rotate_snap_off": "90° off",
    "rotate_tip": "Tip 90°", "delete_arm": "Delete (2×)", "delete_confirm": "Delete!", "delete_selected": "Delete",
    "extrude_start": "Extrude", "adjust_start": lambda a: a.get("op", "").split(".")[-1].replace("_", " ").capitalize(),
    "adjust_change": "Adjust", "adjust_end": "Done", "loopcut_start": "Loop Cut",
    "select_mode_cycle": "Select mode", "add_menu_toggle": "Add menu", "add_menu_step": "Browse",
    "add_menu_back": "Back", "add_menu_cancel": "Close menu", "add_menu_close": "Close menu",
    "add_out_down": "Back / close", "add_out_up": "Back / close",
    "props_toggle": "Properties", "props_step": "Browse / value", "props_cancel": "Back",
    "props_close": "Close menu", "props_out_down": "Back / close", "props_out_up": "Back / close",
    "cursor_grab_start": lambda a: f"Cursor {a.get('axis', '').lower()}", "cursor_save": "Record cursor",
    "cursor_out": "Leave cursor", "cursor_cup": "Cursor to active", "cursor_pick_step": "Vertex",
    "cursor_to_mouse": "Cursor to mouse", "snap_cycle": "Snap", "grid_set": "Grid",
    "select_by_knob": "Select object", "camera_move": "Camera", "view_move": "Pan view",
    "view_projection": lambda a: a.get("type", "").capitalize(), "orbit_selection_toggle": "Orbit selection",
    "shading_step": "Shading", "interpolation_step": "Interpolation", "easing_cycle": "Easing",
    "undo": "Undo", "redo": "Redo", "shading_cycle": "Shading", "frame_step": "Frame",
    "second_step": "1 second", "marker_add": "Add marker", "marker_step": "Marker",
    "interpolation_cycle": "Interpolation", "keyframe_step": lambda a: "Next key" if a.get("next") else "Previous key",
}
ACTION_LABELS.update(cutting.LABELS)


def binding_label(b):
    """A binding's text when it has no `label`: the action's, or the operator's own name."""
    args = b.get("args", {})
    if "action" in b:
        lab = ACTION_LABELS.get(b["action"])
        if callable(lab):
            return lab(args) or b["action"]
        return lab or b["action"].replace("_", " ").capitalize()
    name = b["operator"]
    if name == "object.mode_set":
        return f"{args.get('mode', '').replace('_', ' ').capitalize()} Mode"
    if name == "object.transform_apply":
        return "Apply " + "/".join(k.capitalize() for k in ("location", "rotation", "scale") if args.get(k))
    try:
        module, op = name.split(".", 1)
        text = getattr(getattr(bpy.ops, module), op).get_rna_type().name
    except Exception:
        text = name.split(".")[-1].replace("_", " ").capitalize()
    for key in ("mode", "type", "delta"):
        if key in args and not isinstance(args[key], bool):
            text += f" {args[key]}".replace("_", " ").title() if isinstance(args[key], str) else f" {args[key]:+g}"
    return text


# Several control surfaces at once (multi-device task 2): one Session per
# connected mapping, keyed by the mapping's file name; one timer ticks them all.
MAPPINGS = (HERE / "mappings" / "blender_modes.json", HERE / "mappings" / "arduino_micro.json",
            HERE / "mappings" / "m_vave_smc_pad.json", HERE / "mappings" / "m_vave_smc_mixer.json")
_sessions = {}   # mapping file stem -> Session
_status = {}     # mapping file stem -> status text of a mapping not connected (last error)
_current = None  # the Session whose tick is running (actions read its scales)


def sessions():
    return list(_sessions.values())


def session_for(device):
    """The connected session of a device (mapping `device`, e.g. dj_tech_4mix), or None."""
    return next((s for s in _sessions.values() if s.engine.mapping.device == device), None)


@trace.traced("glue._timer")
@oswindow.not_nested
def _timer():
    if not _sessions:
        return None
    for s in list(_sessions.values()):
        try:
            s.tick()
        except Exception as e:  # keep Blender and the other devices alive; show it in the panel
            s.status = f"Error: {e}"
    try:
        cutting.follow()  # the shot loop stays on the shot the frame is in
    except Exception as e:
        print(f"control_surface: shot loop: {e}")
    try:
        surface_windows.refresh()  # the overlay / windows content, built here, not while drawing
    except Exception as e:
        print(f"control_surface: overlay: {e}")
    return TICK_S


def connect(mapping_path=DEFAULT_MAPPING, **kwargs):
    """Connect one mapping's device; the other connected devices go on."""
    key = Path(mapping_path).stem
    disconnect(key)
    if key == DEFAULT_MAPPING.stem or Mapping.load(mapping_path).device == "dj_tech_4mix":
        _knob_anchor.clear()
    s = Session(mapping_path=mapping_path, **kwargs)
    _sessions[s.key] = s
    _status.pop(s.key, None)
    try:
        _fault_on()
        trace.start(f"connect {s.key} on {s.port_names}, devices {sorted(_sessions)}")
    except Exception as e:  # diagnostics only: never block a connect
        print(f"control_surface: faulthandler / trace: {e}")
    if not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=0.0, persistent=True)
    return s


def disconnect(key=None):
    """Disconnect one session (by mapping file stem), or all of them."""
    keys = list(_sessions) if key is None else [key]
    for k in keys:
        s = _sessions.pop(k, None)
        if s is not None:
            try:
                s.close()
            finally:
                _status[k] = "Disconnected"
            try:
                if surface_windows.is_open(k):
                    surface_windows.close(k)  # its window shows nothing any more (task 13)
            except Exception as e:
                print(f"control_surface: closing the {k} window: {e}")
    if not _sessions and bpy.app.timers.is_registered(_timer):
        bpy.app.timers.unregister(_timer)
    if not _sessions:
        try:
            trace.stop()
            _fault_off()
        except Exception as e:
            print(f"control_surface: faulthandler: {e}")


def connect_all():
    """Connect every bundled mapping whose device is plugged in; returns the errors."""
    errors = []
    for path in MAPPINGS:
        if path.stem in _sessions:
            continue
        try:
            connect(mapping_path=path)
        except Exception as e:
            _status[path.stem] = f"Error: {e}"
            errors.append(f"{path.stem}: {e}")
    return errors


def _mapping_device(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)["device"]
    except (OSError, ValueError, KeyError):
        return path.stem


class CONTROLSURFACE_OT_connect(bpy.types.Operator):
    bl_idname = "control_surface.connect"
    bl_label = "Connect"
    bl_description = "Open the controller's MIDI ports and start its mapping (empty: every plugged-in controller)"

    mapping: bpy.props.StringProperty(default="")  # a mapping file stem; empty = all

    def execute(self, context):
        if not self.mapping:
            errors = connect_all()
            if not _sessions:
                self.report({"ERROR"}, "; ".join(errors) or "no controller")
                return {"CANCELLED"}
            return {"FINISHED"}
        path = next((p for p in MAPPINGS if p.stem == self.mapping), None)
        try:
            connect(mapping_path=path or DEFAULT_MAPPING)
        except Exception as e:
            _status[self.mapping] = f"Error: {e}"
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


class CONTROLSURFACE_OT_disconnect(bpy.types.Operator):
    bl_idname = "control_surface.disconnect"
    bl_label = "Disconnect"
    bl_description = "Turn the LEDs off and release the MIDI ports (empty: every controller)"

    mapping: bpy.props.StringProperty(default="")

    def execute(self, context):
        disconnect(self.mapping or None)
        return {"FINISHED"}


class CONTROLSURFACE_OT_debug(bpy.types.Operator):
    bl_idname = "control_surface.debug"
    bl_label = "Debug log"
    bl_description = "Log every MIDI message in and out, and the tool states, to %TEMP%/control_surface_midi.log"

    mapping: bpy.props.StringProperty(default="")

    def execute(self, context):
        s = _sessions.get(self.mapping)
        if s is not None:
            s.set_debug(s.debug is None)
        return {"FINISHED"}


class CONTROLSURFACE_OT_pin(bpy.types.Operator):
    """Pin the selected objects to this controller: it acts on them, not on the selection (task 6)"""
    bl_idname = "control_surface.pin"
    bl_label = "Pin selection"

    device: bpy.props.StringProperty()
    clear: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        if self.clear:
            targets.clear(self.device)
        elif not targets.pin_selection(self.device):
            self.report({"WARNING"}, "nothing selected to pin")
            return {"CANCELLED"}
        return {"FINISHED"}


class CONTROLSURFACE_OT_device_window(bpy.types.Operator):
    """Open or close this controller's floating window: every control and what it does now (task 13)"""
    bl_idname = "control_surface.device_window"
    bl_label = "Window"

    mapping: bpy.props.StringProperty()

    def execute(self, context):
        try:
            surface_windows.toggle(self.mapping)
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


class CONTROLSURFACE_OT_overlay(bpy.types.Operator):
    """Show or hide the controllers' status lines in the 3D View (task 10)"""
    bl_idname = "control_surface.overlay"
    bl_label = "Overlay"

    def execute(self, context):
        surface_windows.overlay_on = not surface_windows.overlay_on
        surface_windows.refresh(force=True)
        _redraw()
        return {"FINISHED"}


class CONTROLSURFACE_PT_panel(bpy.types.Panel):
    bl_label = "Control Surface"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "DJ-Tech"

    def draw(self, context):
        layout = self.layout
        row = layout.row(align=True)
        row.operator(CONTROLSURFACE_OT_connect.bl_idname, text="Connect all", icon="PLUGIN").mapping = ""
        row.operator(CONTROLSURFACE_OT_disconnect.bl_idname, text="Disconnect all", icon="CANCEL").mapping = ""
        layout.operator(CONTROLSURFACE_OT_overlay.bl_idname, depress=surface_windows.overlay_on,
                        text="Overlay in the 3D View: " + ("on" if surface_windows.overlay_on else "off"),
                        icon="OVERLAY")
        layout.operator(cut_monitor.CONTROLSURFACE_OT_cut_monitor.bl_idname, depress=cut_monitor.is_open(),
                        text="Cut monitor: " + ("open" if cut_monitor.is_open() else "closed"), icon="CAMERA_DATA")
        keys = [p.stem for p in MAPPINGS] + [k for k in _sessions if k not in {p.stem for p in MAPPINGS}]
        for key in keys:
            s = _sessions.get(key)
            box = layout.box()
            col = box.column()
            head = col.row(align=True)
            name = s.device if s else _mapping_device(next((p for p in MAPPINGS if p.stem == key), Path(key)))
            head.label(text=name, icon="LINKED" if s else "UNLINKED")
            if s is None:
                head.operator(CONTROLSURFACE_OT_connect.bl_idname, text="Connect", icon="PLUGIN").mapping = key
                col.label(text=_status.get(key, "Disconnected"))
                continue
            head.operator(CONTROLSURFACE_OT_device_window.bl_idname, text="", icon="WINDOW",
                          depress=surface_windows.is_open(key)).mapping = key
            head.operator(CONTROLSURFACE_OT_disconnect.bl_idname, text="", icon="CANCEL").mapping = key
            col.label(text=s.status)
            if not s.engine.active:
                col.label(text="Standby: another Blender has it (click its window to take it)", icon="PAUSE")
            op = col.operator(CONTROLSURFACE_OT_debug.bl_idname,
                              text="Debug log: ON (click to stop)" if s.debug else "Debug log: off",
                              icon="REC" if s.debug else "TEXT")
            op.mapping = key
            layers = s.engine.layers
            if layers:
                col.label(text="  ".join(f"{k}: {v}" for k, v in layers.items()))
            dev = s.engine.mapping.device
            pins = targets.pinned(dev)
            prow = col.row(align=True)
            prow.label(text=("acts on: " + ", ".join(o.name for o in pins)) if pins else "acts on: the selection",
                       icon="PINNED" if pins else "UNPINNED")
            op = prow.operator(CONTROLSURFACE_OT_pin.bl_idname, text="", icon="PINNED")
            op.device, op.clear = dev, False
            if pins or targets.missing(dev):
                op = prow.operator(CONTROLSURFACE_OT_pin.bl_idname, text="", icon="X")
                op.device, op.clear = dev, True
            if targets.missing(dev):
                col.label(text=f"{targets.missing(dev)} pinned object(s) deleted: skipped", icon="ERROR")
            if s.engine.mapping.device == "dj_tech_4mix":
                col.label(text=(f"sync: {grab.sync_mode()}  scale: {grab.tool_mode('SCALE')}  "
                                f"rotate: {grab.tool_mode('ROTATE')}  cage: {grab.cage_on()}  "
                                f"grab: {_grab_axis()}"))
                col.label(text=f"grid (S2 VOL): {grid_sizes.label(grid_size())}")
            for name, value in s.engine.scales.items():
                col.label(text=f"{name}: {value * 100:.1f} cm")
            if s.engine.last_error:
                col.label(text=s.engine.last_error, icon="ERROR")


CLASSES = grab.CLASSES + menu_window.CLASSES + cut_monitor.CLASSES + (CONTROLSURFACE_OT_cursor_to_mouse, CONTROLSURFACE_OT_debug, CONTROLSURFACE_OT_connect, CONTROLSURFACE_OT_disconnect, CONTROLSURFACE_OT_pin, CONTROLSURFACE_OT_device_window, CONTROLSURFACE_OT_overlay, CONTROLSURFACE_PT_panel)


def register():
    targets.register()
    pad_objects.register()
    for c in CLASSES:
        bpy.utils.register_class(c)
    surface_windows.register()
    cut_monitor.register()


def unregister():
    cut_monitor.unregister()
    surface_windows.unregister()
    disconnect()
    grab.end_tools()
    add_menu.close()
    add_config.end()
    props_menu.close()
    add_config.unregister()
    menu_window.close()  # release the ports, or they stay locked until Blender quits
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    pad_objects.unregister()
    targets.unregister()
