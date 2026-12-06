"""What a control surface shows, built from its profile and mapping (multi-device tasks 10, 13).

Pure Python (the Blender side passes the engine and a labeller), so it is tested
without Blender.

Profile `layout` (optional; the floating window lays the device out like this):
  {"sections": [{"title": "Deck {deck_left}", "cols": 4,
                 "cells": [{"name": "IN", "controls": ["IN L/{deck_left}"]}, ...]}]}
  - `{layer}` in a title or a control id is replaced by that layer's current value
    (its first value while UNKNOWN), so a deck section follows the deck switch;
  - `"beside": true` puts a section to the right of the one before (decks and mixer
    side by side, as on the device);
  - a cell's `controls` are shown one per line (e.g. an encoder's turn and push); a
    button's `+SHIFT` twin, if the profile has one, is shown as its second label.
Mapping keys read here (the engine ignores them):
  - a binding's optional `label`: its text (else the Blender side names it);
  - `show`: {control: state} — a value shown in the control's cell (devices without
    LEDs); a true boolean lights the cell;
  - `status`: [[text, state], ...] — the device's status line (overlay, window header).
"""

BUTTON_EVENTS = ("press", "tap")
FREE = "free"  # a control with no binding at all


def resolve(text, layers, profile_layers):
    """Replace {layer} by the layer's value (its first value while UNKNOWN)."""
    for name, layer in profile_layers.items():
        key = "{" + name + "}"
        if key in text:
            values = list(layer.get("values", {}))
            v = layers.get(name)
            if v not in values:
                v = values[0] if values else ""
            text = text.replace(key, str(v))
    return text


class View:
    """engine: a control_surface.engine.Engine; label_of(binding) -> str."""

    def __init__(self, engine, label_of):
        self.e = engine
        self.label_of = label_of
        self._bound = {b["control"] for b in engine.mapping.bindings}
        self._data = getattr(engine.mapping, "data", {})

    # --- one control ---------------------------------------------------------

    def current(self, cid, event, cache=None):
        """The binding that would run now for (control, event), or None."""
        for b in self.e.mapping.bindings:
            if b["control"] == cid and b["event"] == event and self.e._when_ok(b, cache):
                return b
        return None

    def _label(self, b):
        if b is None:
            return ""
        return b.get("label") or self.label_of(b)

    def label(self, cid, cache=None):
        """What the control does now, in a few words ("" = nothing now, FREE = never)."""
        if cid not in self.e.profile.controls:
            return FREE
        kind = self.e.profile.controls[cid]["type"]
        if cid not in self._bound:
            scale = next((n for n, sc in self.e.mapping.scales.items() if sc["control"] == cid), None)
            return scale if scale else FREE
        if kind == "relative":
            cw, ccw = self._label(self.current(cid, "cw", cache)), self._label(self.current(cid, "ccw", cache))
            return cw if cw == ccw or not ccw else (ccw if not cw else f"{cw} / {ccw}")
        if kind == "absolute":
            return self._label(self.current(cid, "value", cache))
        press = self._label(self.current(cid, "press", cache))
        if press:
            return press
        tap, hold = self._label(self.current(cid, "tap", cache)), self._label(self.current(cid, "hold", cache))
        if tap and hold:
            return f"{tap} · hold: {hold}"
        return tap or hold

    def look(self, cid, cache=None):
        """"on", "blink", "off" or "free" for the cell (LED look, else the shown state)."""
        if self.label(cid, cache) == FREE:
            return FREE
        led = self.e.look(cid, cache)
        if led is not None:
            return led[0]
        state = self.shown_state(cid)
        if state is not None and self.e.state(state, cache) is True:
            return "on"
        return "off"

    def shown_state(self, cid):
        return self._data.get("show", {}).get(cid)

    def value(self, cid, cache=None):
        state = self.shown_state(cid)
        if state is None:
            return ""
        v = self.e.state(state, cache)
        return fmt(v)

    # --- the whole device ----------------------------------------------------

    def status(self, cache=None):
        """[(text, value)] of the mapping's `status`, then the scales."""
        out = []
        for text, state in self._data.get("status", []):
            out.append((text, fmt(self.e.state(state, cache))))
        for name in self.e.mapping.scales:
            out.append((name, f"{self.e.scales[name] * 100:.1f} cm"))
        return out

    def sections(self, cache=None):
        """The layout with the current labels: [{"title", "cols", "beside", "cells": [{"name",
        "lines": [(control, label, shift_label)], "look", "value"}]}]."""
        layout = self.e.profile.layout if hasattr(self.e.profile, "layout") else {}
        layers, players = self.e.layers, self.e.profile.layers
        out = []
        for sec in layout.get("sections", []):
            cells = []
            for cell in sec.get("cells", []):
                cids = [resolve(c, layers, players) for c in cell.get("controls", [])]
                lines, looks, values = [], [], []
                for cid in cids:
                    shift = cid + "+SHIFT"
                    shift_label = self.label(shift, cache) if shift in self.e.profile.controls else FREE
                    lines.append((cid, self.label(cid, cache), "" if shift_label == FREE else shift_label))
                    looks.append(self.look(cid, cache))
                    values.append(self.value(cid, cache))
                look = next((x for x in ("on", "blink") if x in looks), None)
                if look is None:
                    look = "free" if looks and all(x == "free" for x in looks) else "off"
                cells.append({"name": resolve(cell.get("name", cids[0] if cids else ""), layers, players),
                              "lines": lines, "look": look, "value": " · ".join(v for v in values if v)})
            out.append({"title": resolve(sec.get("title", ""), layers, players),
                        "cols": int(sec.get("cols", 4)), "cells": cells, "beside": bool(sec.get("beside")),
                        "pads": bool(sec.get("pads"))})
        return out


def apply_pads(sections, pad_of):
    """Pad cells show what the pad holds (epic direction, task 5): in a section with
    `"pads": true`, each cell whose control `pad_of(cid)` knows ({"label", "role",
    "look", "rgb"} or None for a pad outside the rules) gets that label, the bank's role
    as its second line, the look ("on" / "blink" / "free") and the colour (r, g, b
    0-255, or None)."""
    for sec in sections:
        if not sec.get("pads"):
            continue
        for cell in sec["cells"]:
            if not cell["lines"]:
                continue
            cid = cell["lines"][0][0]
            p = pad_of(cid)
            if p is None:
                cell.update(lines=[(cid, FREE, "")], look=FREE, value="", rgb=None)
                continue
            cell.update(lines=[(cid, p["label"], "")], look=p["look"], value=p["role"], rgb=p["rgb"])
    return sections


def head_lines(device, status, acts_on, standby=False, per_line=6, max_chars=None):
    """The window header (epic direction, task 7): the device and its status, then what
    it acts on (pinned objects or "selection"); a new line after `per_line` items or
    before a line would pass `max_chars` (the window's width; an item is never split)."""
    items = [f"{t}: {v}" for t, v in status] + [f"acts on: {acts_on}"]
    if standby:
        items.append("(standby)")
    lines, cur, n = [], device, 0
    for it in items:
        if n and (n >= per_line or (max_chars and len(cur) + 3 + len(it) > max_chars)):
            lines.append(cur)
            cur, n = it, 0
        else:
            cur += "   " + it
        n += 1
    lines.append(cur)
    return lines


def fmt(v):
    """A state value for people: True/False -> on/off, NONE -> —, ENUM_NAME -> Enum name."""
    if v is True:
        return "on"
    if v is False:
        return "off"
    if v is None or v == "NONE" or v == "UNKNOWN":
        return "—"
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, str) and v and all(c.isupper() or c == "_" for c in v):  # an enum, not a name
        return v.replace("_", " ").capitalize()
    return str(v)
