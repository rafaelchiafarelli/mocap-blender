"""What the cut monitor shows (epic direction, task 4). Pure Python, tested without Blender.

- `strip(...)`: the strip of shots under the two views: one block per shot, as wide as
  its length, and the playhead;
- `camera_line(...)`: a view's label (camera, lens, f-stop, focus);
- `thirds(rect)`: the rule-of-thirds lines inside the camera frame.
"""

MIN_BLOCK = 2  # px: a one-frame shot stays visible


def strip(shots, frame_start, frame_end, frame, width, loop):
    """{"blocks": [{"x", "w", "title", "camera", "on_air", "loop"}], "playhead": x or None}.

    The strip spans the scene's range (widened to the shots'); a block's `on_air` is the
    shot the frame is in, `loop` the same shot while the shot loop is on."""
    lo = min([frame_start] + [s.start for s in shots])
    hi = max([frame_end] + [s.end for s in shots])
    span = max(1, hi - lo + 1)
    k = width / span
    current = None
    for s in shots:
        if s.start <= frame <= s.end:
            current = s.index
    if current is None and shots:
        current = 0 if frame < shots[0].start else shots[-1].index
    blocks = []
    for s in shots:
        x = (s.start - lo) * k
        w = max(MIN_BLOCK, (s.end - s.start + 1) * k)
        blocks.append({"x": x, "w": w, "title": f"{s.index + 1} · {s.start}–{s.end}", "camera": s.camera,
                       "on_air": s.index == current, "loop": bool(loop) and s.index == current})
    playhead = (min(max(frame, lo), hi) - lo + 0.5) * k if width > 0 else None
    return {"blocks": blocks, "playhead": playhead}


def camera_line(name, lens_mm=None, fstop=None, focus_m=None, ortho=False):
    """"CAM_02 · 35 mm · f/2.8 · focus 3.2 m" (parts left out when unknown)."""
    if not name:
        return "—"
    parts = [name]
    if ortho:
        parts.append("ortho")
    elif lens_mm is not None:
        parts.append(f"{lens_mm:g} mm")
    if fstop is not None:
        parts.append(f"f/{fstop:g}")
    if focus_m is not None:
        parts.append(f"focus {focus_m:.1f} m")
    return " · ".join(parts)


def thirds(rect):
    """The four lines (x0, y0, x1, y1) that cut rect (x, y, w, h) in thirds."""
    x, y, w, h = rect
    return [(x + w * i / 3, y, x + w * i / 3, y + h) for i in (1, 2)] + \
           [(x, y + h * i / 3, x + w, y + h * i / 3) for i in (1, 2)]


def frame_rect(points):
    """The box (x, y, w, h) around the camera frame's corners on screen; None if a corner
    is behind the view."""
    if not points or any(p is None for p in points):
        return None
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
