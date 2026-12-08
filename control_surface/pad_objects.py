"""The objects stored in a device's pads, and what a pad's action does (multi-device task 7).

Kept in the scene (`Scene.control_surface_pads`) as object pointers, like the pins of
targets.py: saved with the .blend, kept across renames. A deleted object leaves its pad
"missing" until something else is stored there (or it is emptied).
"""

import bpy

from . import targets


class CONTROLSURFACE_PG_pad(bpy.types.PropertyGroup):
    device: bpy.props.StringProperty()  # the mapping's device, e.g. m_vave_smc_pad
    preset: bpy.props.IntProperty()
    slot: bpy.props.IntProperty()
    object: bpy.props.PointerProperty(type=bpy.types.Object)


class PadError(RuntimeError):
    """Told in the panel; nothing was changed."""


def _entries():
    scene = bpy.context.scene
    return getattr(scene, "control_surface_pads", None) if scene else None


def _find(device, preset, slot):
    for i, e in enumerate(_entries() or ()):
        if (e.device, e.preset, e.slot) == (device, preset, slot):
            return i, e
    return None, None


def _alive(obj):
    return obj is not None and obj.name in bpy.context.scene.objects


def stored(device, preset, slot):
    """The object in a pad, or None (empty, or deleted)."""
    e = _find(device, preset, slot)[1]
    return e.object if e is not None and _alive(e.object) else None


def store(device, preset, slot, obj):
    i, e = _find(device, preset, slot)
    if obj is None:
        if e is not None:
            _entries().remove(i)
        return
    if e is None:
        e = _entries().add()
        e.device, e.preset, e.slot = device, preset, slot
    e.object = obj


def slots(device, preset):
    """slot -> object (None: deleted) of the pads in use."""
    return {e.slot: (e.object if _alive(e.object) else None)
            for e in (_entries() or ()) if e.device == device and e.preset == preset}


class Board:
    """What `pads.Pads` asks of Blender, for one device."""

    def __init__(self, device, rules, has_key):
        self.device, self.rules, self._has_key = device, rules, has_key
        self.error = ""
        self._slots, self._targets, self._selected = {}, [], set()

    def refresh(self):
        """Read the scene once for a round of `info`."""
        self._slots = slots(self.device, self.rules.preset)
        self._targets = targets.pinned(self.device)
        self._selected = set(bpy.context.view_layer.objects.selected) if bpy.context.view_layer else set()

    def info(self, slot):
        if slot not in self._slots:
            return None
        obj = self._slots[slot]
        if obj is None:
            return {"kind": "missing"}
        kind = {"CAMERA": "camera", "LIGHT": "light"}.get(obj.type, "object")
        return {"kind": kind, "target": obj in self._targets, "selected": obj in self._selected,
                "key": self._has_key(obj)}

    def do(self, action, where):
        self.error = ""
        try:
            getattr(self, "_" + action)(where)
        except PadError as e:
            self.error = str(e)

    def _objects(self, where):
        found = [stored(self.device, self.rules.preset, s) for s in where]
        found = [o for o in found if o is not None]
        if not found:
            raise PadError("this pad is empty (hold it to store the selected object)")
        return found

    def _target(self, where):
        targets.pin(self.device, self._objects(where))

    _chord_target = _target

    def _scene_camera(self, where):
        obj = self._objects(where)[0]
        if obj.type != "CAMERA":
            raise PadError(f"{obj.name} is not a camera")
        bpy.context.scene.camera = obj

    def _store(self, where):
        obj = bpy.context.view_layer.objects.active
        if obj is not None and not obj.select_get():
            obj = None
        slot = where[0]
        if obj is None:  # nothing selected: the pad is emptied
            store(self.device, self.rules.preset, slot, None)
            return
        if not self.rules.accepts(slot, obj.type):
            bank = self.rules.bank_of(slot)
            raise PadError(f"bank {slot // 16 + 1} ({bank.get('name', '')}) does not take {obj.name} ({obj.type.lower()})")
        store(self.device, self.rules.preset, slot, obj)


CLASSES = (CONTROLSURFACE_PG_pad,)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.control_surface_pads = bpy.props.CollectionProperty(type=CONTROLSURFACE_PG_pad)


def unregister():
    if hasattr(bpy.types.Scene, "control_surface_pads"):
        del bpy.types.Scene.control_surface_pads
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
