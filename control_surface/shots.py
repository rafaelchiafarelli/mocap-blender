"""Shots: stretches of frames with one camera (epic direction, task 1).

Pure Python, tested without Blender. A shot is stored the way Blender itself cuts
between cameras: a timeline marker bound to a camera. Blender shows, at a frame, the
camera of the last bound marker at or before it, and before the first one the first
marker's camera; so shot 1 runs from the scene's start (or its marker, if earlier)
and every shot runs to the frame before the next bound marker, the last one to the
scene's end. Markers without a camera are not shots (the Arduino's F_ markers).

`markers` everywhere is a list of (frame, camera name) of the bound markers, in any
order; two on one frame count once (the first).
"""

from collections import namedtuple

Shot = namedtuple("Shot", "index start end camera marker")  # marker = the marker's frame


def build(markers, frame_start, frame_end):
    """The shots, in order."""
    seen, ms = set(), []
    for frame, camera in sorted(markers, key=lambda m: m[0]):
        if frame not in seen:
            seen.add(frame)
            ms.append((frame, camera))
    out = []
    for i, (frame, camera) in enumerate(ms):
        start = min(frame, frame_start) if i == 0 else frame
        end = ms[i + 1][0] - 1 if i + 1 < len(ms) else max(frame_end, frame)
        out.append(Shot(i, start, end, camera, frame))
    return out


def index_at(shots, frame):
    """The index of the shot shown at this frame, or None without shots."""
    if not shots:
        return None
    for s in shots:
        if s.start <= frame <= s.end:
            return s.index
    return 0 if frame < shots[0].start else shots[-1].index


def step(shots, frame, delta):
    """The frame to go to for the previous (-1) / next (+1) shot: its start. None when
    there is no shot that way."""
    i = index_at(shots, frame)
    if i is None:
        return None
    j = i + (1 if delta > 0 else -1)
    if not 0 <= j < len(shots):
        return None
    return shots[j].start


def start_here(shots, frame):
    """Move the current shot's start to this frame: (old marker frame, new frame), or
    None when it cannot (no shot, or it would reach a neighbour's marker)."""
    i = index_at(shots, frame)
    if i is None:
        return None
    s = shots[i]
    low = shots[i - 1].marker + 1 if i > 0 else None
    high = s.end  # past its own end it would swallow the next shot's marker
    if (low is not None and frame < low) or frame > high or frame == s.marker:
        return None
    return s.marker, frame


def end_here(shots, frame):
    """End the current shot at this frame (inclusive): ("marker", old frame, new frame)
    to move the next shot's marker to frame + 1, or ("scene_end", frame) for the last
    shot; None when it cannot (before the shot's start, or past the next shot's end)."""
    i = index_at(shots, frame)
    if i is None:
        return None
    s = shots[i]
    if frame < s.marker:
        return None
    if i + 1 == len(shots):
        return ("scene_end", frame)
    nxt = shots[i + 1]
    if frame + 1 > nxt.end or frame + 1 == nxt.marker:
        return None
    return ("marker", nxt.marker, frame + 1)


def loop_range(shots, frame):
    """(start, end) of the shot at this frame, for the scene's preview range."""
    i = index_at(shots, frame)
    if i is None:
        return None
    return shots[i].start, shots[i].end


def label(shots, frame):
    """"3 / 12" for the status lines; "—" without shots."""
    i = index_at(shots, frame)
    return "—" if i is None else f"{i + 1} / {len(shots)}"


class Pulses:
    """A platter's pulses turned into steps: one step per `per` pulses, the rest kept
    for the next pulses; turning the other way starts the count over."""

    def __init__(self, per):
        self.per = per
        self.rest = 0.0

    def add(self, pulses):
        if (pulses > 0) != (self.rest > 0) and self.rest:
            self.rest = 0.0
        self.rest += pulses
        n = int(self.rest / self.per)
        self.rest -= n * self.per
        return n


class Crossfade:
    """The crossfader as a cut: the fader's travel is two sides with a dead band in the
    middle (`low` < value < `high` belongs to neither), so jitter at rest never cuts.
    `feed(value)` is True when the fader passed from one side to the other. The first
    position seen only tells the side (the device sends nothing until it moves)."""

    def __init__(self, low=54, high=74):
        self.low, self.high = low, high
        self.side = None

    def feed(self, value):
        side = "A" if value <= self.low else "B" if value >= self.high else None
        if side is None:
            return False
        crossed = self.side is not None and side != self.side
        self.side = side
        return crossed
