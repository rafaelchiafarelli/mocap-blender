"""Which USB device a WinMM MIDI port belongs to (fix 0000fc).

The SMC-PAD and the SMC-Mixer share USB 4353:4B4D, and Windows has named both
"SMC-PAD" (2026-12-06), so a port name alone cannot tell them apart. The USB
device itself reports its product ("SMC-PAD", "SMC-Mixer"): Windows keeps it as
the bus-reported device description of the USB interface. Each MIDI port is a
software device (SWD\\MMDEVAPI\\MIDIU_...) whose friendly name is the WinMM
port name; walking up its parents reaches that USB interface.

``products()`` reads the device tree (Windows only, ctypes on cfgmgr32);
``product_of`` and ``accept`` are pure, for the tests.
"""

import sys

WINMM_NAME_MAX = 31  # szPname holds 32 WCHARs: longer names are cut


def product_of(port_name, products):
    """The set of USB products behind a port name (empty: unknown).

    ``products`` maps a device friendly name to its set of USB products. Two
    devices with the same name give a set of two.
    """
    found = set(products.get(port_name, ()))
    if not found and len(port_name) >= WINMM_NAME_MAX:
        for name, p in products.items():
            if name.startswith(port_name):
                found |= set(p)
    return found


def accept(port_name, usb_product, products):
    """True when the port belongs to exactly that USB product and to no other."""
    return product_of(port_name, products) == {usb_product}


def products():
    """friendly name of every present MIDI port device -> set of USB products."""
    if sys.platform != "win32":
        return {}
    import ctypes
    import uuid
    from ctypes import wintypes

    cm = ctypes.WinDLL("cfgmgr32")

    class DEVPROPKEY(ctypes.Structure):
        _fields_ = [("fmtid", ctypes.c_ubyte * 16), ("pid", wintypes.ULONG)]

    def key(guid, pid):
        k = DEVPROPKEY()
        ctypes.memmove(k.fmtid, uuid.UUID(guid).bytes_le, 16)
        k.pid = pid
        return k

    bus_desc = key("540b947e-8b40-45bc-a8a2-6a0b894cbda2", 4)   # DEVPKEY_Device_BusReportedDeviceDesc
    friendly = key("a45c254e-df1c-4efd-8020-67d146a850e0", 14)  # DEVPKEY_Device_FriendlyName

    def prop(node, k):
        kind, size = wintypes.ULONG(), wintypes.ULONG(0)
        cm.CM_Get_DevNode_PropertyW(node, ctypes.byref(k), ctypes.byref(kind), None, ctypes.byref(size), 0)
        if not size.value:
            return None
        buf = ctypes.create_string_buffer(size.value)
        if cm.CM_Get_DevNode_PropertyW(node, ctypes.byref(k), ctypes.byref(kind), buf, ctypes.byref(size), 0):
            return None
        return ctypes.wstring_at(buf)

    flags = 0x1 | 0x100  # CM_GETIDLIST_FILTER_ENUMERATOR | CM_GETIDLIST_FILTER_PRESENT
    size = wintypes.ULONG()
    if cm.CM_Get_Device_ID_List_SizeW(ctypes.byref(size), "SWD", flags) or not size.value:
        return {}
    buf = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_ID_ListW("SWD", buf, size.value, flags):
        return {}
    out = {}
    for device_id in ctypes.wstring_at(buf, size.value).split("\0"):
        if not device_id.upper().startswith("SWD\\MMDEVAPI\\MIDIU_"):
            continue
        node = wintypes.DWORD()
        if cm.CM_Locate_DevNodeW(ctypes.byref(node), device_id, 0):
            continue
        name = prop(node, friendly)
        product = None
        for _ in range(5):  # MMDEVAPI port -> MIDISRV endpoint -> USB interface
            parent = wintypes.DWORD()
            if cm.CM_Get_Parent(ctypes.byref(parent), node, 0):
                break
            node = parent
            product = prop(node, bus_desc)
            if product:
                break
        if name and product:
            out.setdefault(name, set()).add(product)
    return out
