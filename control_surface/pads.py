"""Pads that stand for objects: gestures and looks, from a mapping's `pads` (multi-device task 7).

Pure Python. The rules are data (Rafael changes them while modeling): what each bank
does, the colours, the times. `do(action, slots)` runs an action of the Blender side;
`info(slot)` tells what a slot holds: None (empty) or {"kind", "target", "selected", "key"}.

A pad is found by its note among the 16 slots on the device. The bank may have just
been changed there, so a message waits for a read of the device's globals made after it.
"""

from collections import deque

ACTIONS = ("target", "store", "scene_camera", "chord_target", "none")
GESTURES = ("tap", "hold", "double", "chord")
KINDS = ("camera", "light", "object", "missing")
LEVELS = ("target", "selected", "idle", "missing")
BANKS, PRESETS = 8, 8
LOOKS_MS = 100  # the looks are worked out again this often
STALE_MS = 2000  # a pad message that could not be placed for this long is dropped


class RulesError(ValueError):
    pass


def _int(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise RulesError(f"pads: {what} must be a whole number {low}-{high}")
    return value


class Rules:
    def __init__(self, data):
        if not isinstance(data, dict):
            raise RulesError("pads must be an object")
        known = {"comment", "preset", "hold_ms", "double_ms", "colours", "levels", "blink_ms", "banks"}
        for k in data:
            if k not in known:
                raise RulesError(f"pads: unknown key {k!r}")
        self.preset = _int(data.get("preset", 1), 1, PRESETS, "preset") - 1
        self.hold_ms = _int(data.get("hold_ms", 500), 1, 10000, "hold_ms")
        self.double_ms = _int(data.get("double_ms", 350), 1, 10000, "double_ms")
        blink = data.get("blink_ms", [250, 250])
        if not isinstance(blink, list) or len(blink) != 2:
            raise RulesError("pads: blink_ms must be [on, off]")
        self.blink_ms = tuple(_int(x, 20, 10000, "blink_ms") for x in blink)
        self.colours, self.levels = {}, {}
        colours, levels = data.get("colours", {}), data.get("levels", {})
        for k in KINDS:
            rgb = colours.get(k)
            if not isinstance(rgb, list) or len(rgb) != 3:
                raise RulesError(f"pads: colours.{k} must be [red, green, blue]")
            self.colours[k] = tuple(_int(x, 0, 255, f"colours.{k}") for x in rgb)
        for k in LEVELS:
            v = levels.get(k)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
                raise RulesError(f"pads: levels.{k} must be a number 0-1")
            self.levels[k] = v
        for what, given, names in (("colours", colours, KINDS), ("levels", levels, LEVELS)):
            for k in given:
                if k not in names:
                    raise RulesError(f"pads: unknown {what} {k!r}")
        self.banks = {}
        for number, bank in data.get("banks", {}).items():
            if not (isinstance(number, str) and number.isdigit() and 1 <= int(number) <= BANKS):
                raise RulesError(f"pads: bank {number!r} must be \"1\" to \"{BANKS}\"")
            for k, v in bank.items():
                if k in GESTURES:
                    if v not in ACTIONS:
                        raise RulesError(f"pads: bank {number} {k}: action {v!r} is not one of {ACTIONS}")
                    if (v == "chord_target") != (k == "chord") and v != "none":
                        raise RulesError(f"pads: bank {number}: chord_target goes with chord, and only with it")
                elif k == "accepts":
                    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                        raise RulesError(f"pads: bank {number}: accepts must be a list of object types")
                elif k != "name":
                    raise RulesError(f"pads: bank {number}: unknown key {k!r}")
            self.banks[int(number) - 1] = bank

    def bank_of(self, slot):
        return self.banks.get(slot // 16)

    def action(self, slot, gesture):
        a = (self.bank_of(slot) or {}).get(gesture, "none")
        return None if a == "none" else a

    def accepts(self, slot, object_type):
        """Can this slot hold an object of this Blender type?"""
        wanted = (self.bank_of(slot) or {}).get("accepts", [])
        if not wanted or object_type in wanted:
            return True
        return "OBJECT" in wanted and object_type not in ("CAMERA", "LIGHT")

    def look(self, info):
        if info is None:
            return None
        kind = info["kind"]
        if kind == "missing":
            level = self.levels["missing"]
        else:
            level = self.levels["target" if info.get("target") else "selected" if info.get("selected") else "idle"]
        rgb = tuple(round(x * level) for x in self.colours[kind])
        return ("blink", rgb, *self.blink_ms) if info.get("key") and kind != "missing" else ("on", rgb)


class Pads:
    """smc: the device's SmcPad (its preset, visible(), note(), reads, poll_soon())."""

    def __init__(self, rules, smc, do, info):
        self.rules, self._smc, self._do, self._info = rules, smc, do, info
        self._waiting = deque()  # (pressed, note, now_ms, reads when it arrived)
        self._down = {}          # note -> [slot, since ms, used (its gesture already ran)]
        self._last_tap = None    # (slot, ms)
        self._looks_at = None

    def message(self, b0, b1, b2, now_ms):
        """A MIDI message; True if it is a pad's."""
        if b0 not in (0x99, 0x89):
            return False
        self._waiting.append((b0 == 0x99 and b2 > 0, b1, now_ms, self._smc.reads))
        self._smc.poll_soon()
        return True

    def tick(self, now_ms):
        while self._waiting:
            pressed, note, at, reads = self._waiting[0]
            if self._smc.reads <= reads:  # the bank may have just changed: wait for a fresh read
                if now_ms - at <= STALE_MS:
                    break
                self._waiting.popleft()
                self._down.pop(note, None)
                continue
            self._waiting.popleft()
            self._holds(at)
            self._press(note, at) if pressed else self._release(note, at)
        else:
            self._holds(now_ms)
        if self._smc.ready and (self._looks_at is None or now_ms - self._looks_at >= LOOKS_MS):
            self._looks_at = now_ms
            for bank in self.rules.banks:
                for slot in range(bank * 16, bank * 16 + 16):
                    self._smc.set_look(self.rules.preset, slot, self.rules.look(self._info(slot)), now_ms)

    def refresh(self):
        self._looks_at = None

    def _slot(self, note):
        if not self._smc.ready or self._smc.preset != self.rules.preset:
            return None
        for preset, slot in self._smc.visible():
            if slot is not None and self._smc.note(preset, slot) == note and self.rules.bank_of(slot):
                return slot
        return None

    def _press(self, note, at):
        slot = self._slot(note)
        if slot is None:
            return
        others = [d for d in self._down.values() if d[0] != slot]
        self._down[note] = [slot, at, False]
        if others and self.rules.action(slot, "chord"):
            for d in self._down.values():
                d[2] = True  # no tap or hold for pads of a chord
            self._run(self.rules.action(slot, "chord"), [d[0] for d in self._down.values()])

    def _release(self, note, at):
        d = self._down.pop(note, None)
        if d is None or d[2]:
            return
        slot = d[0]
        last, self._last_tap = self._last_tap, (slot, at)
        double = self.rules.action(slot, "double")
        if double and last is not None and last[0] == slot and at - last[1] <= self.rules.double_ms:
            self._last_tap = None
            self._run(double, [slot])
        else:
            self._run(self.rules.action(slot, "tap"), [slot])

    def _holds(self, now_ms):
        for d in list(self._down.values()):
            if not d[2] and now_ms - d[1] >= self.rules.hold_ms:
                d[2] = True
                self._run(self.rules.action(d[0], "hold"), [d[0]])

    def _run(self, action, slots):
        if action:
            self._do(action, slots)
            self.refresh()
