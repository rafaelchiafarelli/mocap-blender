"""What the control surfaces show inside Blender (multi-device tasks 10 and 13).

- **Overlay** (task 10): a few lines of text in every 3D View, bottom right, one per
  connected device: its status (`surface_view.View.status`) and what it acts on
  (pinned targets, task 6). On by default; the panel turns it off.
- **Device window** (task 13): one floating Blender window per device, laid out like
  the device (the profile's `layout`), showing what every control does now and its
  light (LED look, or the state it shows), drawn with `gpu`/`blf` over an empty Text
  Editor (its main region is plain and as large as the window; a sidebar, like the
  4-Mix window's, cannot be sized from Python). Sized from the layout, kept on top
  of other programs, position remembered per device in Blender's config folder.

Everything here is generated from `devices/*.json` + `mappings/*.json`; nothing is
drawn by hand per device.
"""

import json
import os
import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

from . import trace, oswindow
from .surface_view import FREE, View, apply_pads, head_lines

SCREEN_PREFIX = "Control surface: "   # + the session key (mapping file stem)
REDRAW_S = 0.1                        # the windows follow Blender's state this often
BLINK_MS = 400                        # one blink period in the windows
CELL_W, LINE_H, PAD = 104, 14, 5      # px at ui_scale 1
GAP = 14                              # between sections side by side
TITLE_H, HEADER_H = 20, 22
HEAD_CHAR_W = 8                        # px a character of the 12 px header text, generous: the header wraps by it
COLORS = {  # from the claude.ai mockups (multi-device/mockups)
    "bg": (0.114, 0.114, 0.114, 1.0), "header": (0.169, 0.169, 0.169, 1.0),
    "on": (0.91, 0.588, 0.235, 1.0), "on_text": (0.114, 0.114, 0.114, 1.0),
    "blink": (0.18, 0.165, 0.141, 1.0), "blink_border": (0.91, 0.588, 0.235, 1.0),
    "off": (0.2, 0.2, 0.2, 1.0), "off_text": (0.84, 0.84, 0.84, 1.0),
    "free": (0.15, 0.15, 0.15, 1.0), "free_text": (0.42, 0.42, 0.42, 1.0),
    "shift": (0.94, 0.76, 0.48, 1.0), "dim": (0.6, 0.6, 0.6, 1.0), "title": (0.9, 0.9, 0.9, 1.0),
}

_overlay_handle = None
_window_handle = None
overlay_on = True
_hwnds = {}       # session key -> OS window handle
# What the draw handlers show, built by refresh() from the timer (0.1.65). The draw
# handlers only paint these: reading Blender's state while drawing crashed Blender when
# the 4-Mix window was being opened (deck A IN, 2026-11-29: overlay on = crash, off = no
# crash; the crash was in C on the main thread, no Python frame).
_lines = []        # overlay lines
_views = {}        # session key -> {"device", "head" (lines), "sections"}
REFRESH_S = 0.15
_refreshed = 0.0
_settled = set()  # session keys whose window was sized and placed


def _sessions():
    from . import blender_glue
    return blender_glue._sessions


def _view(session):
    from . import blender_glue
    return View(session.engine, blender_glue.binding_label)


def _scale():
    return bpy.context.preferences.system.ui_scale


# --- Overlay (task 10) --------------------------------------------------------

def overlay_lines():
    """One line per connected device: name, status, what it acts on."""
    from . import targets
    lines = []
    for s in list(_sessions().values()):
        cache = {}
        try:
            with targets.acting_on(s.engine.mapping.device):  # its states as it sees them (pins)
                parts = [f"{t} {v}" for t, v in _view(s).status(cache)]
        except Exception as e:  # a state that cannot be read now
            parts = [f"({e})"]
        pins = targets.pinned(s.engine.mapping.device)
        if pins:
            parts.append("acts on " + ", ".join(o.name for o in pins))
        if not s.engine.active:
            parts.append("standby")
        lines.append(f"{s.device}: " + " · ".join(parts))
    return lines


@trace.traced("surface_windows.refresh")
def refresh(force=False):
    """Build the overlay lines and the open windows' contents (call from the timer, never
    from a draw handler); at most every REFRESH_S."""
    global _lines, _refreshed
    now = time.monotonic()
    if not force and now - _refreshed < REFRESH_S:
        return
    _refreshed = now
    from . import targets
    _lines = overlay_lines() if overlay_on else []
    sessions = _sessions()
    for key in list(_views):
        if key not in sessions or not is_open(key):
            del _views[key]
    for key, session in sessions.items():
        if not is_open(key):
            continue
        view = _view(session)
        cache = {}
        try:
            with targets.acting_on(session.engine.mapping.device):
                sections = view.sections(cache)
                status = view.status(cache)
            if getattr(session, "pads", None) is not None:  # the SMC-PAD (epic direction, task 5)
                apply_pads(sections, _pad_of(session))
                status = _pad_status(session) + status
            pins = targets.pinned(session.engine.mapping.device)
            head = head_lines(session.device, status, ", ".join(o.name for o in pins) if pins else "selection",
                              not session.engine.active,
                              max_chars=int((layout_size(sections)[0] - 2 * PAD) / HEAD_CHAR_W))
            _views[key] = {"device": session.device, "head": head, "sections": sections}
        except Exception as e:
            _views[key] = {"device": session.device, "head": [f"{session.device}: {e}"], "sections": []}


def _pad_of(session):
    """pad control id -> what its cell shows (surface_view.apply_pads), from the slots
    visible on the device and the objects stored in them."""
    from . import pad_objects
    smc, rules, board = session.pad, session.pads.rules, session.board
    visible = smc.visible() if smc is not None and smc.ready else []
    device = session.engine.mapping.device

    def pad_of(cid):
        if not cid.startswith("PAD "):
            return None
        n = int(cid.split()[1]) - 1
        if n >= len(visible):
            return None
        preset, slot = visible[n]
        bank = rules.bank_of(slot) if slot is not None else None
        if bank is None or preset != rules.preset:
            return None
        info = board.info(slot)
        if info is None:
            return {"label": "empty", "role": bank.get("name", ""), "look": "off", "rgb": None}
        obj = pad_objects.stored(device, preset, slot)
        look = rules.look(info)
        return {"label": obj.name if obj is not None else "deleted", "role": bank.get("name", ""),
                "look": look[0], "rgb": look[1]}
    return pad_of


def _pad_status(session):
    smc, rules = session.pad, session.pads.rules
    if smc is None or not smc.ready:
        return [("pads", "reading the device…")]
    bank = rules.banks.get(smc.bank, {}).get("name", "not used") if smc.preset == rules.preset else "another preset"
    return [("preset", str(smc.preset + 1)), ("bank", f"{smc.bank + 1} ({bank})")]


def _main_window():
    wm = bpy.context.window_manager
    return wm.windows[0] if wm and len(wm.windows) else None


def _draw_overlay():
    """Paint the lines refresh() built; only in the main window's 3D Views (not in the
    4-Mix window while area_dupli builds it from a 3D View, nor in a device window)."""
    if not overlay_on or not _lines:
        return
    win = bpy.context.window
    if win is None or win != _main_window() or bpy.context.area is None or bpy.context.area.type != "VIEW_3D":
        return
    region = bpy.context.region
    font = 0
    k = _scale()
    blf.size(font, 11 * k)
    lines = list(_lines)
    y = 14 * k
    for line in reversed(lines):
        w, _ = blf.dimensions(font, line)
        x = region.width - w - 20 * k
        blf.color(font, 0, 0, 0, 0.7)
        blf.position(font, x + 1, y - 1, 0)
        blf.draw(font, line)
        blf.color(font, 0.95, 0.75, 0.45, 1.0)
        blf.position(font, x, y, 0)
        blf.draw(font, line)
        y += 15 * k


# --- Device windows (task 13) -----------------------------------------------------

def window_of(key):
    wm = bpy.context.window_manager
    return next((w for w in (wm.windows if wm else ()) if w.screen.name == SCREEN_PREFIX + key), None)


def is_open(key):
    return window_of(key) is not None


def rows_of(sections):
    """Sections grouped in rows: one with `beside` joins the row before."""
    rows = []
    for sec in sections:
        if sec.get("beside") and rows:
            rows[-1].append(sec)
        else:
            rows.append([sec])
    return rows


def _sec_w(sec):
    return sec["cols"] * (CELL_W + PAD)


def _sec_h(sec):
    n = (len(sec["cells"]) + sec["cols"] - 1) // sec["cols"]
    cell_h = max([_cell_h(c) for c in sec["cells"]] + [LINE_H])
    return TITLE_H + n * (cell_h + PAD)


def layout_size(sections, k=1.0, head=1):
    """Client size (w, h) in px of a device window for these sections and `head` header lines."""
    rows = rows_of(sections)
    w = max([PAD + sum(_sec_w(s) for s in row) + GAP * (len(row) - 1) for row in rows] + [300])
    h = HEADER_H * head + PAD + sum(max(_sec_h(s) for s in row) for row in rows)
    return int(w * k), int((h + PAD) * k)


def _cell_h(cell):
    n = 1 + len(cell["lines"]) + sum(1 for l in cell["lines"] if l[2]) + (1 if cell["value"] else 0)
    return n * LINE_H + PAD


def toggle(key):
    win = window_of(key)
    if win is not None:
        close(key)
    else:
        open_window(key)


@trace.traced("surface_windows.open_window")
def open_window(key):
    wm = bpy.context.window_manager
    main = wm.windows[0]
    area = next((a for a in main.screen.areas if a.type == "VIEW_3D"), main.screen.areas[0])
    region = next(r for r in area.regions if r.type == "WINDOW")
    before = oswindow.process_windows()
    with bpy.context.temp_override(window=main, area=area, region=region):
        bpy.ops.screen.area_dupli("INVOKE_DEFAULT")
    new = wm.windows[-1]
    new.screen.name = SCREEN_PREFIX + key
    target = new.screen.areas[0]
    target.type = "TEXT_EDITOR"
    space = target.spaces.active
    space.text = None
    for name in ("show_region_header", "show_region_footer", "show_region_ui"):
        if hasattr(space, name):
            setattr(space, name, False)
    fresh = oswindow.process_windows() - before
    _hwnds[key] = next(iter(fresh)) if len(fresh) == 1 else None
    _settled.discard(key)
    _ensure_timer()


@trace.traced("surface_windows.close")
def close(key):
    win = window_of(key)
    _save_position(key)
    if win is not None:
        try:
            with bpy.context.temp_override(window=win):
                bpy.ops.wm.window_close()
        except RuntimeError as e:
            print(f"control_surface: closing the {key} window: {e}")
    _hwnds.pop(key, None)
    _settled.discard(key)


def close_all():
    for key in list(_hwnds) + [w.screen.name[len(SCREEN_PREFIX):] for w in bpy.context.window_manager.windows
                               if w.screen.name.startswith(SCREEN_PREFIX)]:
        if is_open(key):
            close(key)


def _config_file():
    return os.path.join(bpy.utils.user_resource("CONFIG"), "control_surface_device_windows.json")


def _positions():
    try:
        with open(_config_file(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_position(key):
    r = oswindow.rect(_hwnds.get(key))
    if not r:
        return
    p = _positions()
    p[key] = [r[0], r[1]]
    try:
        with open(_config_file(), "w", encoding="utf-8") as f:
            json.dump(p, f)
    except OSError:
        pass


def _ensure_timer():
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=REDRAW_S)


@trace.traced("surface_windows._tick")
@oswindow.not_nested
def _tick():
    """Size/place new windows, close the ones whose device left, redraw the rest."""
    sessions = _sessions()
    wm = bpy.context.window_manager
    open_keys = [w.screen.name[len(SCREEN_PREFIX):] for w in (wm.windows if wm else ())
                 if w.screen.name.startswith(SCREEN_PREFIX)]
    for key in open_keys:
        if key not in sessions:
            close(key)
            continue
        win = window_of(key)
        if key not in _settled:
            refresh(force=True)
            _settle(key, sessions[key])
        for area in win.screen.areas:
            area.tag_redraw()
    return REDRAW_S if open_keys else None


@trace.traced("surface_windows._settle")
def _settle(key, session):
    hwnd = _hwnds.get(key)
    try:
        w, h = layout_size(_view(session).sections({}), _scale(), len(_views.get(key, {}).get("head", [""])))
    except Exception as e:
        print(f"control_surface: {key} window size: {e}")
        w, h = 600, 300
    pos = _positions().get(key)
    if pos is None:
        main = oswindow.rect(next(iter(oswindow.process_windows() - set(_hwnds.values())), None))
        pos = [main[0] + 80, main[1] + 120] if main else [120, 120]
    oswindow.place(hwnd, int(pos[0]), int(pos[1]), w, h)
    _settled.add(key)


def _rect(shader, x, y, w, h, color):
    batch = batch_for_shader(shader, "TRIS", {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]},
                             indices=[(0, 1, 2), (0, 2, 3)])
    shader.uniform_float("color", color)
    batch.draw(shader)


def _text(font, x, y, s, color, size):
    blf.size(font, size)
    blf.color(font, *color)
    blf.position(font, x, y, 0)
    blf.draw(font, s)


def _fit(font, s, width):
    """Cut a label to the cell's width."""
    if blf.dimensions(font, s)[0] <= width:
        return s
    while s and blf.dimensions(font, s + "…")[0] > width:
        s = s[:-1]
    return s + "…"


def _draw_window():
    screen = bpy.context.screen
    if screen is None or not screen.name.startswith(SCREEN_PREFIX):
        return
    key = screen.name[len(SCREEN_PREFIX):]
    data = _views.get(key)
    region = bpy.context.region
    k = _scale()
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    _rect(shader, 0, 0, region.width, region.height, COLORS["bg"])
    font = 0
    top = region.height
    if data is None:
        _text(font, 10 * k, top - 20 * k, f"{key}: …", COLORS["dim"], 12 * k)
        gpu.state.blend_set("NONE")
        return
    sections = data["sections"]
    blink_on = (int(time.monotonic() * 1000) // (BLINK_MS // 2)) % 2 == 0
    # header: the device and its status
    n = len(data["head"])
    _rect(shader, 0, top - HEADER_H * n * k, region.width, HEADER_H * n * k, COLORS["header"])
    for i, line in enumerate(data["head"]):
        blf.size(font, 12 * k)
        _text(font, PAD * k, top - (HEADER_H * (i + 1) - 6) * k, _fit(font, line, region.width - 2 * PAD * k),
              COLORS["title"], 12 * k)
    y = top - (HEADER_H * n + PAD) * k
    for row in rows_of(sections):
        x0 = PAD * k
        for sec in row:
            _draw_section(shader, font, sec, x0, y, k, blink_on)
            x0 += (_sec_w(sec) + GAP) * k
        y -= max(_sec_h(s) for s in row) * k
    gpu.state.blend_set("NONE")


def _draw_section(shader, font, sec, x0, y, k, blink_on):
    """One section: its title, then its cells in a grid, from (x0, y) downwards."""
    y -= TITLE_H * k
    _text(font, x0, y + 5 * k, sec["title"], COLORS["dim"], 11 * k)
    cell_h = max([_cell_h(c) for c in sec["cells"]] + [LINE_H])
    for i, cell in enumerate(sec["cells"]):
        col, row = i % sec["cols"], i // sec["cols"]
        x = x0 + col * (CELL_W + PAD) * k
        cy = y - (row + 1) * (cell_h + PAD) * k + PAD * k
        _draw_cell(shader, font, cell, x, cy, CELL_W * k, cell_h * k, k, blink_on)


def _draw_cell(shader, font, cell, x, y, w, h, k, blink_on):
    look = cell["look"]
    rgb = cell.get("rgb")
    if rgb is not None and look in ("on", "blink"):  # a pad: its own colour (epic direction, task 5)
        lit = look == "on" or blink_on
        r, g, b = (c / 255 * (1.0 if lit else 0.35) for c in rgb)
        _rect(shader, x, y, w, h, (r, g, b, 1.0))
        text = COLORS["on_text"] if 0.299 * r + 0.587 * g + 0.114 * b > 0.5 else COLORS["off_text"]
        ty = y + h - (LINE_H - 2) * k
        _text(font, x + 4 * k, ty, cell["name"], text, 9 * k)
        for _cid, label, _shift in cell["lines"]:
            ty -= LINE_H * k
            blf.size(font, 10 * k)
            _text(font, x + 4 * k, ty, _fit(font, label, w - 8 * k), text, 10 * k)
        if cell["value"]:
            ty -= LINE_H * k
            blf.size(font, 10 * k)
            _text(font, x + 4 * k, ty, _fit(font, cell["value"], w - 8 * k), text, 10 * k)
        return
    if look == "blink":
        look = "on" if blink_on else "blink"
    if look == "blink":
        _rect(shader, x, y, w, h, COLORS["blink_border"])
        _rect(shader, x + 2 * k, y + 2 * k, w - 4 * k, h - 4 * k, COLORS["blink"])
        text = COLORS["shift"]
    else:
        _rect(shader, x, y, w, h, COLORS.get(look, COLORS["off"]))
        text = COLORS["on_text"] if look == "on" else COLORS["free_text"] if look == FREE else COLORS["off_text"]
    ty = y + h - (LINE_H - 2) * k
    _text(font, x + 4 * k, ty, cell["name"], text, 9 * k)
    for cid, label, shift in cell["lines"]:
        ty -= LINE_H * k
        shown = "free" if label == FREE else (label or "—")
        blf.size(font, 10 * k)
        _text(font, x + 4 * k, ty, _fit(font, shown, w - 8 * k), text, 10 * k)
        if shift:
            ty -= LINE_H * k
            blf.size(font, 10 * k)
            _text(font, x + 4 * k, ty, _fit(font, "⇧ " + shift, w - 8 * k), COLORS["shift"] if look != "on" else text, 10 * k)
    if cell["value"]:
        ty -= LINE_H * k
        blf.size(font, 10 * k)
        _text(font, x + 4 * k, ty, _fit(font, cell["value"], w - 8 * k), text if look == "on" else COLORS["shift"], 10 * k)


# --- register ---------------------------------------------------------------------

def register():
    global _overlay_handle, _window_handle
    if _overlay_handle is None:
        _overlay_handle = bpy.types.SpaceView3D.draw_handler_add(_draw_overlay, (), "WINDOW", "POST_PIXEL")
    if _window_handle is None:
        _window_handle = bpy.types.SpaceTextEditor.draw_handler_add(_draw_window, (), "WINDOW", "POST_PIXEL")


def unregister():
    global _overlay_handle, _window_handle
    try:
        close_all()
    except Exception as e:
        print(f"control_surface: closing the device windows: {e}")
    if _overlay_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_overlay_handle, "WINDOW")
        _overlay_handle = None
    if _window_handle is not None:
        bpy.types.SpaceTextEditor.draw_handler_remove(_window_handle, "WINDOW")
        _window_handle = None
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
