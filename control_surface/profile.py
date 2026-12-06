"""Device profile: control names <-> MIDI bytes for one controller.

Pure Python (no bpy, no MIDI port), so it is tested outside Blender.

A profile JSON holds ``controls``: id -> one of
  {"type": "button",   "press": [b0,b1,b2], "release": [b0,b1,b2], "led": [b0,b1] | null}
  {"type": "button",   "press": [b0,b1], "release": [b0,b1]} -> any velocity: press = note-on
                                                    with b2 > 0, release = note-off or b2 == 0
       optional "debounce_ms": n  -> the engine ignores contact bounce (a release
                                     followed by a press within n ms is no release)
  {"type": "absolute", "cc": [b0,b1]}                  -> event ("value", b2)
  {"type": "relative", "cc": [b0,b1], "center": 64}   -> "cw" above center, "ccw" below
  {"type": "relative", "cc": [b0,b1], "cw": n, "ccw": m} -> "cw" / "ccw" on exact values
  {"type": "relative", "cw": [b0,b1], "ccw": [b0,b1]}  -> the direction is in the status
                                                    byte (e.g. note-on cw, note-off ccw)
       optional "accumulate": n, "idle_ms": t -> the engine passes one cw/ccw for every
                                     n net steps; the count restarts after t ms idle
  {"type": "light",    "led": [b0,b1]}                -> output only (e.g. a PEAK LED)
  {"type": "meter",    "cc": [b0,b1]}                 -> output only (a level bar, value 0-127)
Extra keys (``row``) are ignored.
"""

import json

PRESS = "press"
RELEASE = "release"
VALUE = "value"
CW = "cw"
CCW = "ccw"


class ProfileError(ValueError):
    pass


class Profile:
    def __init__(self, data):
        self.device = data.get("device", "")
        self.port_name_contains = data.get("port_name_contains", "")
        # The product the USB device reports; when set, a port is opened only if
        # it belongs to that product (usb_names, fix 0000fc).
        self.usb_product = data.get("usb_product")
        self.controls = data["controls"]
        self.state = data.get("state")  # the module that keeps the device's settings, e.g. "smc_pad"
        self.layout = data.get("layout", {})  # how a floating window draws it (surface_view)
        # (b0, b1) -> list of (control id, spec); a button is indexed by its
        # press pair and also by its release pair when that differs.
        self._by_pair = {}
        for cid, spec in self.controls.items():
            kind = spec.get("type")
            if kind == "button":
                pairs = {tuple(spec["press"][:2]), tuple(spec["release"][:2])}
                db = spec.get("debounce_ms")
                if db is not None and (not isinstance(db, int) or db <= 0):
                    raise ProfileError(f"control {cid!r}: debounce_ms must be an int > 0")
            elif kind == "relative" and isinstance(spec.get("cw"), list):
                if not isinstance(spec.get("ccw"), list) or "cc" in spec:
                    raise ProfileError(f"control {cid!r}: status-byte directions need cw and ccw pairs, no cc")
                pairs = {tuple(spec["cw"]), tuple(spec["ccw"])}
            elif kind in ("absolute", "relative"):
                pairs = {tuple(spec["cc"])}
                tap = spec.get("center_tap")
                if tap is not None and (kind != "absolute" or not isinstance(tap, int) or not 0 <= tap <= 127):
                    raise ProfileError(f"control {cid!r}: center_tap must be 0..127 on an absolute control")
            elif kind in ("light", "meter"):
                continue  # output only: nothing to decode
            else:
                raise ProfileError(f"control {cid!r}: unknown type {kind!r}")
            if kind == "relative":
                acc = spec.get("accumulate")
                if acc is not None and (not isinstance(acc, int) or acc < 1
                                        or not isinstance(spec.get("idle_ms", 1), int)):
                    raise ProfileError(f"control {cid!r}: accumulate must be an int >= 1 (idle_ms an int)")
            for pair in pairs:
                self._by_pair.setdefault(pair, []).append((cid, spec))
        # Layers: the controller's internal state, followed by the engine.
        #   {"type": "select", "values": {value: control}} -> value of the last pressed control
        #       optional "channels": {value: [status bytes]} -> any message with one of
        #       these status bytes also selects the value (a deck known from its channel)
        #   {"type": "hold", "controls": [control, ...]}   -> true while any of them is held
        self.layers = data.get("layers", {})
        for name, layer in self.layers.items():
            kind = layer.get("type")
            if kind == "select":
                used = list(layer["values"].values())
                for value, statuses in layer.get("channels", {}).items():
                    if value not in layer["values"] or not all(isinstance(x, int) for x in statuses):
                        raise ProfileError(f"layer {name!r}: bad channels for {value!r}")
            elif kind == "hold":
                used = list(layer["controls"])
            else:
                raise ProfileError(f"layer {name!r}: unknown type {kind!r}")
            for cid in used:
                if self.controls.get(cid, {}).get("type") != "button":
                    raise ProfileError(f"layer {name!r}: {cid!r} is not a button")

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def decode(self, b0, b1, b2):
        """Incoming message -> list of (control id, event).

        event is "press", "release", "cw", "ccw" or ("value", b2).
        A note-on with velocity 0 counts as a release (MIDI running-status
        convention), as does a matching note-off (0x8n).
        """
        out = []
        pairs = [(b0, b1)]
        if 0x80 <= b0 <= 0x8F:  # note-off: look up as the note-on of the same channel
            pairs.append((b0 + 0x10, b1))
        seen = set()
        for pair in pairs:
            for cid, spec in self._by_pair.get(pair, ()):
                if cid in seen:  # a note-off control also found through its note-on pair
                    continue
                ev = self._event(spec, b0, b1, b2)
                if ev is not None:
                    seen.add(cid)
                    out.append((cid, ev))
        return out

    @staticmethod
    def _event(spec, b0, b1, b2):
        kind = spec["type"]
        if kind == "button":
            if len(spec["press"]) == 2:  # any velocity
                if [b0, b1] == list(spec["press"]) and 0x90 <= b0 <= 0x9F and b2 > 0:
                    return PRESS
                if 0x80 <= b0 <= 0x8F or (0x90 <= b0 <= 0x9F and b2 == 0):
                    return RELEASE
                return None
            if [b0, b1, b2] == list(spec["press"]):
                return PRESS
            if [b0, b1, b2] == list(spec["release"]):
                return RELEASE
            if 0x80 <= b0 <= 0x8F or (0x90 <= b0 <= 0x9F and b2 == 0):
                return RELEASE
            return None
        if kind == "absolute":
            return (VALUE, b2)
        if isinstance(spec.get("cw"), list):  # direction in the status byte
            if [b0, b1] == list(spec["cw"]):
                return CW
            if [b0, b1] == list(spec["ccw"]):
                return CCW
            return None
        if "center" in spec:
            if b2 == spec["center"]:
                return None
            return CW if b2 > spec["center"] else CCW
        if b2 == spec.get("cw"):
            return CW
        if b2 == spec.get("ccw"):
            return CCW
        return None

    def all_leds(self):
        """Every LED address of the profile (buttons and lights), in file order, no repeats."""
        out = []
        for spec in self.controls.values():
            led = spec.get("led") if spec["type"] in ("button", "light") else None
            if led and tuple(led) not in out:
                out.append(tuple(led))
        return out

    def meters(self):
        """(b0, b1) of every level meter."""
        return [tuple(s["cc"]) for s in self.controls.values() if s["type"] == "meter"]

    def led(self, control):
        """(b0, b1) to light this control's LED, or None if it has none."""
        spec = self.controls.get(control)
        if spec is None:
            raise ProfileError(f"unknown control {control!r}")
        led = spec.get("led") if spec["type"] in ("button", "light") else None
        return tuple(led) if led else None
