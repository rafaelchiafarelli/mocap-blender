"""The cutting desk's commands on Blender's timeline (epic direction, task 1).

Shots are timeline markers bound to cameras (`shots.py` holds the rules); these are
the actions and states the mappings name (registered in `blender_glue.ACTIONS` /
`STATES`). Every change of the markers or the scene's range makes one undo step.

The camera in preparation is the SMC-PAD's target when it is a camera: a pin of the
SMC-PAD stored in the .blend (`targets`), read here, never asked of the device, so no
device depends on another's state (multi-device decision D3).
"""

import time

import bpy

from . import shots, targets

PAD_DEVICE = "m_vave_smc_pad"  # whose target is the camera in preparation
FRAME_PULSES = 4               # platter pulses per frame (~390 a turn: ~100 frames)
SHOT_PULSES = 390 / 27         # ~14 pulses per shot, like the menus' items
ARMED_S = 5.0                  # an armed cut delete ends by itself after this
ARM_KEY = "4 R/D"              # the control that arms and confirms it

_frames = shots.Pulses(FRAME_PULSES)
_shot_pulses = shots.Pulses(SHOT_PULSES)
_xfade = shots.Crossfade()     # the crossfader's side (task 3)
_loop = False                  # the shot loop is on (the scene's preview range follows it)
_armed_until = 0.0


def _scene():
    return bpy.context.scene


def bound_markers(sc):
    """(frame, camera name) of the markers bound to a camera."""
    return [(m.frame, m.camera.name) for m in sc.timeline_markers if m.camera is not None]


def current_shots(sc=None):
    sc = sc or _scene()
    if sc is None:
        return []
    return shots.build(bound_markers(sc), sc.frame_start, sc.frame_end)


def _bound_at(sc, frame):
    return next((m for m in sc.timeline_markers if m.camera is not None and m.frame == frame), None)


def _undo(message):
    try:
        bpy.ops.ed.undo_push(message=message)
    except RuntimeError as e:  # no window (blender -b): nothing to undo into
        print(f"control_surface: undo step '{message}': {e}")


def _stop_playback():
    from . import blender_glue
    blender_glue._stop_playback()


def _go(frame):
    sc = _scene()
    sc.frame_set(int(frame))
    follow()


# --- moving on the timeline ---------------------------------------------------------

def frame_jog(pulses):
    """Right platter on deck D: frames, FRAME_PULSES pulses each; stops the playback."""
    n = _frames.add(pulses)
    if n:
        _stop_playback()
        sc = _scene()
        _go(max(sc.frame_start, min(sc.frame_end, sc.frame_current + n)))
    return {"FINISHED"}


def shot_jog(pulses):
    """SHIFT + right platter on deck D: shot by shot, ~14 pulses each."""
    n = _shot_pulses.add(pulses)
    for _ in range(abs(n)):
        shot_step(1 if n > 0 else -1)
    return {"FINISHED"}


def shot_step(delta):
    """1 / 2 on deck D: the previous / next shot's start; nothing past the ends."""
    f = shots.step(current_shots(), _scene().frame_current, delta)
    if f is not None:
        _go(f)
    return {"FINISHED"}


def shot_start_go():
    """CUE on deck D: back to the current shot's start (like a DJ's cue point)."""
    sc = _scene()
    r = shots.loop_range(current_shots(sc), sc.frame_current)
    if r is None:
        raise RuntimeError("no shots: cut first (3 on deck D, or bind a marker to a camera)")
    _go(r[0])
    return {"FINISHED"}


def play_toggle():
    """PLAY/PAUSE on deck D: Blender's play / pause (`screen.animation_play` toggles; a
    stop leaves the frame where it is)."""
    from . import blender_glue
    blender_glue.run_operator("screen.animation_play", {})
    return {"FINISHED"}


# --- editing the shots ----------------------------------------------------------------

def shot_start_here():
    """IN on deck D: the current shot starts at this frame (its marker moves here)."""
    sc = _scene()
    r = shots.start_here(current_shots(sc), sc.frame_current)
    if r is None:
        raise RuntimeError("the shot cannot start here (no shot, or past a neighbour's cut)")
    _bound_at(sc, r[0]).frame = r[1]
    _undo("Shot start")
    follow()
    return {"FINISHED"}


def shot_end_here():
    """OUT on deck D: the current shot ends at this frame (the next cut moves to the
    frame after it; for the last shot, the scene's end frame)."""
    sc = _scene()
    r = shots.end_here(current_shots(sc), sc.frame_current)
    if r is None:
        raise RuntimeError("the shot cannot end here (no shot, before its start, or past the next cut)")
    if r[0] == "scene_end":
        sc.frame_end = r[1]
    else:
        _bound_at(sc, r[1]).frame = r[2]
    _undo("Shot end")
    follow()
    return {"FINISHED"}


def preview_camera():
    """The camera in preparation: the one camera among the SMC-PAD's pinned targets."""
    cams = [o for o in targets.pinned(PAD_DEVICE) if o.type == "CAMERA"]
    return cams[0] if len(cams) == 1 else None


def on_air_camera(sc=None):
    """The camera the current shot shows (the scene camera without shots)."""
    sc = sc or _scene()
    if sc is None:
        return None
    ss = current_shots(sc)
    i = shots.index_at(ss, sc.frame_current)
    if i is None:
        return sc.camera
    return sc.objects.get(ss[i].camera) or bpy.data.objects.get(ss[i].camera)


def cut_here(camera=""):
    """3 on deck D (and the crossfader, task 3): a cut to `camera` (a name; empty = the
    camera in preparation) at this frame. A cut already on this frame is rebound."""
    sc = _scene()
    cam = bpy.data.objects.get(camera) if camera else preview_camera()
    if cam is None or cam.type != "CAMERA":
        raise RuntimeError("no camera in preparation: tap a camera on the SMC-PAD (bank 2)")
    f = sc.frame_current
    m = _bound_at(sc, f) or next((m for m in sc.timeline_markers if m.frame == f), None)
    if m is None:
        m = sc.timeline_markers.new(cam.name, frame=f)
    elif m.camera is None:
        m.name = cam.name
    m.camera = cam
    sc.camera = cam
    _undo("Cut")
    follow()
    return {"FINISHED"}


def crossfade(value):
    """CROSSFADER (task 3): passing the middle cuts to the camera in preparation at the
    current frame; it then is on air (and stays the SMC-PAD's target until another
    camera is tapped)."""
    if not _xfade.feed(value):
        return {"FINISHED"}
    cam = preview_camera()
    if cam is None:
        raise RuntimeError("crossfader: no camera in preparation (tap a camera on the SMC-PAD, bank 2)")
    if cam == on_air_camera():
        raise RuntimeError(f"crossfader: {cam.name} is already on air")
    return cut_here(cam.name)


def cut_armed():
    return time.monotonic() < _armed_until


def cut_delete_arm():
    """4 on deck D, first press: arm the delete of the cut that starts this shot."""
    global _armed_until
    if not current_shots():
        raise RuntimeError("no cut to delete")
    _armed_until = time.monotonic() + ARMED_S
    return {"FINISHED"}


def cut_delete_confirm():
    """4 on deck D, second press: the cut that starts the current shot goes (the shot
    joins the one before)."""
    global _armed_until
    _armed_until = 0.0
    sc = _scene()
    ss = current_shots(sc)
    i = shots.index_at(ss, sc.frame_current)
    if i is None:
        raise RuntimeError("no cut to delete")
    sc.timeline_markers.remove(_bound_at(sc, ss[i].marker))
    _undo("Delete cut")
    follow()
    return {"FINISHED"}


def on_event(cid, event):
    """Any other key disarms the cut delete (as the OUT delete does)."""
    global _armed_until
    if _armed_until and cid.split("+")[0] != ARM_KEY and event in ("press", "tap") and not cid.endswith(" touch"):
        _armed_until = 0.0


# --- the shot loop ----------------------------------------------------------------

def shot_loop():
    sc = _scene()
    return bool(_loop and sc is not None and sc.use_preview_range)


def shot_loop_toggle():
    """RE on deck D: the scene's preview range = the current shot (playback loops in
    it), kept on the shot the frame is in; again: off."""
    global _loop
    sc = _scene()
    if shot_loop():
        _loop = False
        sc.use_preview_range = False
    else:
        if not current_shots(sc):
            raise RuntimeError("no shots to loop: cut first")
        _loop = True
        sc.use_preview_range = True
        follow()
    _undo("Shot loop")
    return {"FINISHED"}


def follow():
    """Keep the preview range on the shot the frame is in (called after every command and
    from the add-on's timer, so a keyboard jump or a moved marker is followed too)."""
    global _loop
    sc = _scene()
    if not _loop or sc is None:
        return
    if not sc.use_preview_range:  # turned off elsewhere (Ctrl+Alt+P, the timeline)
        _loop = False
        return
    r = shots.loop_range(current_shots(sc), sc.frame_current)
    if r is None:
        _loop = False
        sc.use_preview_range = False
        return
    if (sc.frame_preview_start, sc.frame_preview_end) != r:
        if r[0] > sc.frame_preview_end:  # Blender clamps start <= end: move the end first
            sc.frame_preview_end, sc.frame_preview_start = r[1], r[0]
        else:
            sc.frame_preview_start, sc.frame_preview_end = r[0], r[1]


# --- states for the LEDs and the status lines --------------------------------------

def shot_label():
    sc = _scene()
    return shots.label(current_shots(sc), sc.frame_current) if sc else "—"


def shot_range():
    sc = _scene()
    r = shots.loop_range(current_shots(sc), sc.frame_current) if sc else None
    return "—" if r is None else f"{r[0]}–{r[1]}"


def at_shot_start():
    """The frame is a shot's first frame (CUE on deck D lights, like a DJ's cue point)."""
    sc = _scene()
    r = shots.loop_range(current_shots(sc), sc.frame_current) if sc else None
    return r is not None and sc.frame_current == r[0]


def _name(obj):
    return obj.name if obj is not None else "NONE"


STATES = {
    "shot_loop": shot_loop,
    "cut_armed": cut_armed,
    "shot": shot_label,
    "shot_range": shot_range,
    "on_air": lambda: _name(on_air_camera()),
    "preview_camera": lambda: _name(preview_camera()),
    "preview_ready": lambda: preview_camera() is not None,
    "at_shot_start": lambda: at_shot_start(),
}

ACTIONS = {
    "frame_jog": frame_jog, "shot_jog": shot_jog, "shot_step": shot_step,
    "shot_start_go": shot_start_go, "play_toggle": play_toggle,
    "shot_start_here": shot_start_here, "shot_end_here": shot_end_here,
    "cut_here": cut_here, "crossfade": crossfade, "cut_delete_arm": cut_delete_arm, "cut_delete_confirm": cut_delete_confirm,
    "shot_loop_toggle": shot_loop_toggle,
}

LABELS = {
    "frame_jog": "Frame", "shot_jog": "Shot", "shot_step": lambda a: "Next shot" if a.get("delta", 0) > 0 else "Previous shot",
    "shot_start_go": "Shot start", "play_toggle": "Play / pause", "shot_start_here": "Shot starts here",
    "shot_end_here": "Shot ends here", "cut_here": "Cut here", "crossfade": "Cut (crossfader)", "cut_delete_arm": "Delete cut (2×)",
    "cut_delete_confirm": "Delete cut!", "shot_loop_toggle": "Shot loop",
}
