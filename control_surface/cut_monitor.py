"""The cut monitor (epic direction, task 4): a Blender window like a vision mixer's.

Two 3D Views side by side, each locked to a camera with the 3D View's local camera
(`SpaceView3D.camera` + `use_local_camera`, in camera view): left the camera on air
(red), right the camera in preparation (green, the SMC-PAD's camera target). Under
them a strip of the shots (one block per shot, as long as the shot), the playhead and
the loop. Display only: it follows whatever changed the shots (any device, the
keyboard, a script).

Built from a copy of the main window's 3D View (`screen.area_dupli`), then split with
`screen.area_split` (strip below, the two views above); sized and placed once, the
position remembered in Blender's config folder. Like the device windows, the draw
handlers only paint what the timer (`_tick`) prepared.
"""

import json
import os

import blf
import bpy
import gpu
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader

from . import cutting, monitor_view, oswindow, trace

SCREEN_NAME = "Cut monitor (control surface)"
REDRAW_S = 0.1
SIZE = (1280, 760)       # client px at ui_scale 1, first opening
STRIP_FACTOR = 0.2       # the strip's share of the window's height
RED = (0.78, 0.22, 0.18, 1.0)
GREEN = (0.25, 0.60, 0.30, 1.0)
ORANGE = (0.91, 0.588, 0.235, 1.0)
BG = (0.114, 0.114, 0.114, 1.0)
BLOCK = (0.17, 0.17, 0.17, 1.0)
BLOCK_AIR = (0.23, 0.14, 0.13, 1.0)
TEXT = (0.9, 0.9, 0.9, 1.0)
DIM = (0.6, 0.6, 0.6, 1.0)
GRID = (1.0, 1.0, 1.0, 0.25)

_hwnd = None
_stage = 0               # 0 just opened, 1 placed and split, 2 views fitted
_areas = {}              # "air" / "prep" / "strip" -> area.as_pointer()
_data = {}               # what the draw handlers paint, built by _tick
_cams = {}               # "air" / "prep" -> camera name shown (refit on a change)
_handle_view = None
_handle_strip = None


def window():
    wm = bpy.context.window_manager
    return next((w for w in (wm.windows if wm else ()) if w.screen.name == SCREEN_NAME), None)


def is_open():
    return window() is not None


def toggle():
    if is_open():
        close()
    else:
        open_monitor()


@trace.traced("cut_monitor.open")
def open_monitor():
    global _hwnd, _stage
    wm = bpy.context.window_manager
    main = wm.windows[0]
    area = next((a for a in main.screen.areas if a.type == "VIEW_3D"), None)
    if area is None:
        raise RuntimeError("the cut monitor needs a 3D View in the main window")
    region = next(r for r in area.regions if r.type == "WINDOW")
    before = oswindow.process_windows()
    with bpy.context.temp_override(window=main, area=area, region=region):
        bpy.ops.screen.area_dupli("INVOKE_DEFAULT")
    new = wm.windows[-1]
    new.screen.name = SCREEN_NAME
    fresh = oswindow.process_windows() - before
    _hwnd = next(iter(fresh)) if len(fresh) == 1 else None
    _stage = 0
    _areas.clear()
    _cams.clear()
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=REDRAW_S)


@trace.traced("cut_monitor.close")
def close():
    global _hwnd
    win = window()
    _save_position()
    if win is not None:
        try:
            with bpy.context.temp_override(window=win):
                bpy.ops.wm.window_close()
        except RuntimeError as e:
            print(f"control_surface: closing the cut monitor: {e}")
    _hwnd = None
    _areas.clear()
    _data.clear()


def _config_file():
    return os.path.join(bpy.utils.user_resource("CONFIG"), "control_surface_cut_monitor.json")


def _position():
    try:
        with open(_config_file(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _save_position():
    r = oswindow.rect(_hwnd)
    if not r:
        return
    try:
        with open(_config_file(), "w", encoding="utf-8") as f:
            json.dump({"x": r[0], "y": r[1], "w": r[2], "h": r[3]}, f)
    except OSError:
        pass


def _area(win, key):
    p = _areas.get(key)
    return next((a for a in win.screen.areas if a.as_pointer() == p), None)


def _place():
    k = bpy.context.preferences.system.ui_scale
    pos = _position()
    if pos:
        frame = oswindow.frame(_hwnd) if _hwnd else (0, 0)
        oswindow.place(_hwnd, pos["x"], pos["y"], pos["w"] - frame[0], pos["h"] - frame[1], on_top=False)
        return
    main = oswindow.rect(next(iter(oswindow.process_windows() - {_hwnd}), None))
    x, y = (main[0] + 60, main[1] + 60) if main else (80, 80)
    oswindow.place(_hwnd, x, y, int(SIZE[0] * k), int(SIZE[1] * k), on_top=False)


def _split(win):
    """The copied 3D View becomes: the strip below, two camera views above."""
    screen = win.screen
    first = screen.areas[0]
    with bpy.context.temp_override(window=win, screen=screen, area=first):
        bpy.ops.screen.area_split(direction="HORIZONTAL", factor=STRIP_FACTOR)
    strip = min(screen.areas, key=lambda a: a.height)
    top = max(screen.areas, key=lambda a: a.height)
    with bpy.context.temp_override(window=win, screen=screen, area=top):
        bpy.ops.screen.area_split(direction="VERTICAL", factor=0.5)
    strip.type = "TEXT_EDITOR"
    space = strip.spaces.active
    space.text = None
    for name in ("show_region_header", "show_region_footer", "show_region_ui"):
        if hasattr(space, name):
            setattr(space, name, False)
    views = [a for a in screen.areas if a.type == "VIEW_3D"]
    if len(views) != 2:
        raise RuntimeError(f"cut monitor: expected 2 views after the split, found {len(views)}")
    for a in views:
        _setup_view(a)
    _areas["strip"] = strip.as_pointer()


def _sides(win):
    """Left = on air, right = in preparation. Called a tick after the split: right after
    `area_split` both views still report the same `x` (Blender lays them out on the next
    redraw), so sorting then put them either way round."""
    views = sorted((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.x)
    _areas.update(air=views[0].as_pointer(), prep=views[1].as_pointer())


def _setup_view(area):
    space = area.spaces.active
    space.use_local_camera = True
    for name in ("show_region_header", "show_region_toolbar", "show_region_ui", "show_region_tool_header",
                 "show_gizmo"):
        if hasattr(space, name):
            setattr(space, name, False)
    ov = space.overlay
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_axis_z", "show_cursor", "show_text",
                 "show_stats", "show_annotation"):
        if hasattr(ov, name):
            setattr(ov, name, False)
    space.region_3d.view_perspective = "CAMERA"


def _fit(win, area):
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if region is None:
        return
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.view3d.view_center_camera()


def _camera_info(cam, sc):
    if cam is None:
        return None
    d = cam.data
    focus = None
    if d.dof.use_dof:
        if d.dof.focus_object is not None:
            focus = (d.dof.focus_object.matrix_world.translation - cam.matrix_world.translation).length
        else:
            focus = d.dof.focus_distance
    return monitor_view.camera_line(cam.name, d.lens if d.type == "PERSP" else None,
                                    d.dof.aperture_fstop if d.dof.use_dof else None, focus, d.type == "ORTHO")


def _frame_points(cam, sc, region, rv3d):
    corners = cam.data.view_frame(scene=sc)
    return [view3d_utils.location_3d_to_region_2d(region, rv3d, cam.matrix_world @ c) for c in corners]


@trace.traced("cut_monitor._tick")
@oswindow.not_nested
def _tick():
    global _stage
    win = window()
    if win is None:
        _areas.clear()
        _data.clear()
        return None
    try:
        if _stage == 0:
            _place()
            _split(win)
            _stage = 1
            return REDRAW_S  # let Blender lay the new areas out before fitting
        if _stage == 1:
            _sides(win)
        sc = bpy.context.scene
        cams = {"air": cutting.on_air_camera(sc), "prep": cutting.preview_camera()}
        for key, cam in cams.items():
            area = _area(win, key)
            if area is None:
                continue
            space = area.spaces.active
            name = cam.name if cam is not None else ""
            if cam is not None and space.camera != cam:
                space.camera = cam
            if space.region_3d.view_perspective != "CAMERA":
                space.region_3d.view_perspective = "CAMERA"
            if _stage == 1 or _cams.get(key) != name:
                _fit(win, area)
            _cams[key] = name
            region = next(r for r in area.regions if r.type == "WINDOW")
            rect = monitor_view.frame_rect(_frame_points(cam, sc, region, space.region_3d)) if cam else None
            _data[key] = {"line": _camera_info(cam, sc), "rect": rect,
                          "title": "ON AIR" if key == "air" else "IN PREPARATION",
                          "color": RED if key == "air" else GREEN}
            area.tag_redraw()
        _stage = 2
        strip = _area(win, "strip")
        if strip is not None:
            k = bpy.context.preferences.system.ui_scale
            ss = cutting.current_shots(sc)
            _data["strip"] = monitor_view.strip(ss, sc.frame_start, sc.frame_end, sc.frame_current,
                                                strip.width - 20 * k, cutting.shot_loop())
            _data["strip"]["head"] = (f"frame {sc.frame_current}   shot {cutting.shot_label()}   "
                                      f"{cutting.shot_range()}" + ("   loop" if cutting.shot_loop() else ""))
            strip.tag_redraw()
    except Exception as e:  # keep Blender alive; say it in the strip
        _data["error"] = str(e)
        print(f"control_surface: cut monitor: {e}")
    return REDRAW_S


# --- drawing (paints only what _tick prepared) -----------------------------------------

def _rect(shader, x, y, w, h, color):
    batch = batch_for_shader(shader, "TRIS", {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]},
                             indices=[(0, 1, 2), (0, 2, 3)])
    shader.uniform_float("color", color)
    batch.draw(shader)


def _lines(shader, segs, color, width):
    if not segs:
        return
    pos = []
    for x0, y0, x1, y1 in segs:
        pos += [(x0, y0), (x1, y1)]
    gpu.state.line_width_set(width)
    shader.uniform_float("color", color)
    batch_for_shader(shader, "LINES", {"pos": pos}).draw(shader)
    gpu.state.line_width_set(1.0)


def _box(shader, rect, color, width):
    x, y, w, h = rect
    _lines(shader, [(x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)],
           color, width)


def _text(x, y, s, color, size):
    blf.size(0, size)
    blf.color(0, *color)
    blf.position(0, x, y, 0)
    blf.draw(0, s)


def _key_of(area):
    p = area.as_pointer()
    return next((k for k, v in _areas.items() if v == p), None)


def _draw_view():
    screen = bpy.context.screen
    if screen is None or screen.name != SCREEN_NAME or bpy.context.area is None:
        return
    key = _key_of(bpy.context.area)
    d = _data.get(key)
    if d is None:
        return
    region = bpy.context.region
    k = bpy.context.preferences.system.ui_scale
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    if d["rect"] is not None:
        _lines(shader, monitor_view.thirds(d["rect"]), GRID, 1.0)
        _box(shader, d["rect"], d["color"], 3.0)
    else:
        _box(shader, (2, 2, region.width - 4, region.height - 4), d["color"], 3.0)
    bar = 26 * k
    _rect(shader, 0, region.height - bar, region.width, bar, (0.0, 0.0, 0.0, 0.6))
    _rect(shader, 6 * k, region.height - bar + 4 * k, 118 * k, bar - 8 * k, d["color"])
    _text(12 * k, region.height - bar + 9 * k, d["title"], (1, 1, 1, 1), 12 * k)
    _text(134 * k, region.height - bar + 9 * k, d["line"] or "no camera in preparation: tap a camera on the SMC-PAD",
          TEXT, 12 * k)
    gpu.state.blend_set("NONE")


def _draw_strip():
    screen = bpy.context.screen
    if screen is None or screen.name != SCREEN_NAME or bpy.context.area is None or _key_of(bpy.context.area) != "strip":
        return
    region = bpy.context.region
    k = bpy.context.preferences.system.ui_scale
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    _rect(shader, 0, 0, region.width, region.height, BG)
    d = _data.get("strip")
    x0, top = 10 * k, region.height - 8 * k
    if _data.get("error"):
        _text(x0, 8 * k, "error: " + _data["error"], RED, 11 * k)
    if d is None:
        gpu.state.blend_set("NONE")
        return
    _text(x0, top - 12 * k, d["head"], DIM, 11 * k)
    y, h = 14 * k, max(20 * k, top - 34 * k - 14 * k)
    if not d["blocks"]:
        _text(x0, y + h / 2, "no shots yet: 3 on deck D cuts to the camera in preparation", DIM, 12 * k)
    for b in d["blocks"]:
        bx, bw = x0 + b["x"], max(1.0, b["w"] - 2 * k)
        _rect(shader, bx, y, bw, h, BLOCK_AIR if b["on_air"] else BLOCK)
        if b["on_air"]:
            _box(shader, (bx, y, bw, h), RED, 2.0)
        if b["loop"]:
            _box(shader, (bx + 3 * k, y + 3 * k, bw - 6 * k, h - 6 * k), ORANGE, 1.0)
        if bw > 40 * k:
            _text(bx + 4 * k, y + h - 14 * k, b["title"], DIM, 10 * k)
            _text(bx + 4 * k, y + h - 30 * k, b["camera"], TEXT, 12 * k)
    if d["playhead"] is not None:
        px = x0 + d["playhead"]
        _lines(shader, [(px, y - 4 * k, px, y + h + 4 * k)], ORANGE, 2.0)
    gpu.state.blend_set("NONE")


class CONTROLSURFACE_OT_cut_monitor(bpy.types.Operator):
    """Open or close the cut monitor: the camera on air and the camera in preparation side
    by side, and the shots (epic direction)"""
    bl_idname = "control_surface.cut_monitor"
    bl_label = "Cut monitor"

    def execute(self, context):
        try:
            toggle()
        except RuntimeError as e:
            self.report({"WARNING"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


CLASSES = (CONTROLSURFACE_OT_cut_monitor,)


def register():
    global _handle_view, _handle_strip
    if _handle_view is None:
        _handle_view = bpy.types.SpaceView3D.draw_handler_add(_draw_view, (), "WINDOW", "POST_PIXEL")
    if _handle_strip is None:
        _handle_strip = bpy.types.SpaceTextEditor.draw_handler_add(_draw_strip, (), "WINDOW", "POST_PIXEL")


def unregister():
    global _handle_view, _handle_strip
    try:
        if is_open():
            close()
    except Exception as e:
        print(f"control_surface: closing the cut monitor: {e}")
    if _handle_view is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle_view, "WINDOW")
        _handle_view = None
    if _handle_strip is not None:
        bpy.types.SpaceTextEditor.draw_handler_remove(_handle_strip, "WINDOW")
        _handle_strip = None
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
