"""A trace of the add-on's timers and window calls, for an intermittent crash (0.1.66).

Blender crashed inside BLI_timer_execute (its loop over bpy.app.timers) reading
0xFFFFFFFFFFFFFFFF, with no Python frame (2026-11-29, Rafael's sessions with the 4-Mix and
the Arduino; the windowed check reproduced it once in six runs). Each traced function
writes "> name" when it starts and "< name" when it ends to %TEMP%/control_surface_trace.log
(flushed at once, so the last lines before a crash survive). On while a device is
connected; the file starts over at each first connect and when it passes MAX_BYTES.
"""

import functools
import os
import tempfile
import time

PATH = os.path.join(tempfile.gettempdir(), "control_surface_trace.log")
MAX_BYTES = 20_000_000
_f = None
_t0 = time.monotonic()


def start(header):
    global _f
    if _f is None:
        _f = open(PATH, "w", encoding="utf-8")
    write(f"--- {header}, pid {os.getpid()}, {time.strftime('%Y-%m-%d %H:%M:%S')}")


def stop():
    global _f
    if _f is not None:
        write("--- trace off")
        _f.close()
        _f = None


def write(line):
    global _f
    if _f is None:
        return
    try:
        if _f.tell() > MAX_BYTES:
            _f.seek(0)
            _f.truncate()
        _f.write(f"{(time.monotonic() - _t0) * 1000:10.0f} {line}\n")
        _f.flush()
    except (OSError, ValueError):
        pass


def traced(name):
    """Decorator: "> name" before, "< name" after (also on an exception)."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **k):
            if _f is None:
                return fn(*a, **k)
            write("> " + name)
            try:
                return fn(*a, **k)
            finally:
                write("< " + name)
        return wrapper
    return deco
