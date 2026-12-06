"""Pinned targets (multi-device task 6): a device acts on its own objects, not the selection.

A hand-held device (the Arduino now; the SMC-PAD and the VAVE6412 later) can have
objects pinned to it. While it has any, its operators and actions run with a
context override that makes those objects the selected and active ones, so the
real selection and the mode never change (a character's Pose Mode stays on
while the scene is edited). With none it follows the selection, as the 4-Mix
always does. Pins are kept in the scene (`Scene.control_surface_pins`) as
object pointers, so they survive renames and are saved with the .blend; a
deleted object leaves an empty pin, reported in the panel and skipped.
"""

import contextlib

import bpy


class CONTROLSURFACE_PG_pin(bpy.types.PropertyGroup):
    device: bpy.props.StringProperty()  # the mapping's device, e.g. arduino_micro
    object: bpy.props.PointerProperty(type=bpy.types.Object)


def _pins():
    scene = bpy.context.scene
    return getattr(scene, "control_surface_pins", None) if scene else None


def pinned(device):
    """The objects pinned to a device that still exist in the scene, in pin order."""
    pins = _pins()
    if pins is None:
        return []
    scene_objects = bpy.context.scene.objects
    return [p.object for p in pins if p.device == device and p.object is not None
            and p.object.name in scene_objects]


def missing(device):
    """How many of a device's pins point at nothing (the object was deleted)."""
    pins = _pins()
    if pins is None:
        return 0
    scene_objects = bpy.context.scene.objects
    return sum(1 for p in pins if p.device == device
               and (p.object is None or p.object.name not in scene_objects))


def pin_selection(device):
    """Replace a device's pins with the selected objects (the active one first)."""
    ctx = bpy.context
    objs = list(ctx.selected_objects)
    act = ctx.view_layer.objects.active
    if act in objs:
        objs.remove(act)
        objs.insert(0, act)
    return pin(device, objs)


def pin(device, objs):
    """Replace a device's pins with these objects."""
    clear(device)
    for obj in objs:
        p = _pins().add()
        p.device, p.object = device, obj
    return len(objs)


def clear(device):
    pins = _pins()
    if pins is None:
        return
    for i in reversed(range(len(pins))):
        if pins[i].device == device:
            pins.remove(i)


def override(device):
    """temp_override members that make a device's pins the selection, or None (no pins)."""
    objs = pinned(device)
    if not objs:
        return None
    act = objs[0]
    kw = {"active_object": act, "object": act, "selected_objects": objs,
          "selected_editable_objects": [o for o in objs if not o.library],
          "editable_objects": [o for o in objs if not o.library]}
    if act.mode == "POSE" and act.pose is not None:
        bones = [pb for o in objs if o.mode == "POSE" and o.pose for pb in o.pose.bones if pb.bone.select]
        kw["selected_pose_bones"] = bones
        kw["selected_pose_bones_from_active_object"] = [pb for pb in bones if pb.id_data is act]
        kw["active_pose_bone"] = act.pose.bones.get(act.data.bones.active.name) if act.data.bones.active else None
    return kw


@contextlib.contextmanager
def acting_on(device):
    """Run the body with the device's pins as the selection (or unchanged without pins)."""
    kw = override(device) if device else None
    if not kw:
        yield
        return
    with bpy.context.temp_override(**kw):
        yield


# Operators that read the bases' selection flags, not the context (seen 2026-11-29:
# view3d.localview isolated the selected object under a pinned-target override). For these
# the pins are selected for the call and the selection is put back right after.
SELECTION_OPERATORS = {"view3d.localview", "view3d.view_selected", "view3d.snap_cursor_to_selected",
                       "view3d.snap_selected_to_cursor", "view3d.snap_selected_to_grid",
                       "view3d.snap_selected_to_active", "object.delete"}


@contextlib.contextmanager
def selecting(device):
    """Run the body with the device's pins really selected (active first), then restore
    the selection and the active object; unchanged without pins."""
    objs = pinned(device)
    if not objs:
        yield
        return
    vl = bpy.context.view_layer
    before = [o for o in vl.objects if o.select_get()]
    active = vl.objects.active
    try:
        for o in before:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        vl.objects.active = objs[0]
        with bpy.context.temp_override(**override(device)):
            yield
    finally:
        for o in vl.objects:
            o.select_set(False)
        for o in before:
            if o.name in vl.objects:
                o.select_set(True)
        vl.objects.active = active if active is None or active.name in vl.objects else None


CLASSES = (CONTROLSURFACE_PG_pin,)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.control_surface_pins = bpy.props.CollectionProperty(type=CONTROLSURFACE_PG_pin)


def unregister():
    if hasattr(bpy.types.Scene, "control_surface_pins"):
        del bpy.types.Scene.control_surface_pins
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
