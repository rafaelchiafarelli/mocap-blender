"""Windows MIDI ports through WinMM (winmm.dll) with ctypes: nothing to install.

Short messages (3 bytes) go straight through. SysEx (multi-device task 16) is
optional: ``MidiOut.send_sysex`` sends from its own thread, so a driver that
hangs never blocks Blender, and ``MidiIn`` hands whole messages to ``on_sysex``
if it is given. Windows MIDI ports are exclusive: while Blender holds the controller, no other program can
open it (and vice versa: MMSYSERR_ALLOCATED).
"""

import ctypes
import queue
import threading
import time
from ctypes import wintypes

CALLBACK_FUNCTION = 0x00030000
MIM_DATA = 0x3C3
MIM_LONGDATA = 0x3C4
MIM_LONGERROR = 0x3C6
MHDR_DONE = 1
SYSEX_BUFFERS = 8  # input buffers per port, given back after every message
SYSEX_BUFFER_SIZE = 4096
SYSEX_MAX = 65536  # an unfinished message longer than this is dropped
SYSEX_TIMEOUT = 2.0  # seconds for the driver to take one message
MMSYSERR_NOERROR = 0
MMSYSERR_ALLOCATED = 4

# WINFUNCTYPE exists only on Windows; the fallback lets the module import elsewhere.
_MidiInProc = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
    None, ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t
)


class _MIDIINCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("dwSupport", wintypes.DWORD),
    ]


class _MIDIOUTCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("wTechnology", wintypes.WORD),
        ("wVoices", wintypes.WORD),
        ("wNotes", wintypes.WORD),
        ("wChannelMask", wintypes.WORD),
        ("dwSupport", wintypes.DWORD),
    ]


class _MIDIHDR(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_void_p),
        ("dwBufferLength", wintypes.DWORD),
        ("dwBytesRecorded", wintypes.DWORD),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", wintypes.DWORD),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
        ("dwOffset", wintypes.DWORD),
        ("dwReserved", ctypes.c_size_t * 8),
    ]


class MidiError(RuntimeError):
    pass


def _dll():
    try:
        w = ctypes.WinDLL("winmm")
    except (AttributeError, OSError) as e:  # not Windows
        raise MidiError("WinMM is only available on Windows") from e
    h = ctypes.c_void_p
    w.midiInGetNumDevs.restype = wintypes.UINT
    w.midiOutGetNumDevs.restype = wintypes.UINT
    w.midiInGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.c_void_p, wintypes.UINT]
    w.midiOutGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.c_void_p, wintypes.UINT]
    w.midiInOpen.argtypes = [ctypes.POINTER(h), wintypes.UINT, _MidiInProc, ctypes.c_size_t, wintypes.DWORD]
    w.midiOutOpen.argtypes = [ctypes.POINTER(h), wintypes.UINT, ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
    for name in ("midiInStart", "midiInStop", "midiInReset", "midiInClose", "midiOutReset", "midiOutClose"):
        getattr(w, name).argtypes = [h]
    w.midiOutShortMsg.argtypes = [h, wintypes.DWORD]
    for name in ("midiInPrepareHeader", "midiInAddBuffer", "midiInUnprepareHeader",
                 "midiOutPrepareHeader", "midiOutLongMsg", "midiOutUnprepareHeader"):
        getattr(w, name).argtypes = [h, ctypes.POINTER(_MIDIHDR), wintypes.UINT]
        getattr(w, name).restype = wintypes.UINT
    for name in ("midiInOpen", "midiOutOpen", "midiInStart", "midiInStop", "midiInReset",
                 "midiInClose", "midiOutShortMsg", "midiOutReset", "midiOutClose"):
        getattr(w, name).restype = wintypes.UINT
    return w


def _check(result, what):
    if result == MMSYSERR_ALLOCATED:
        raise MidiError(f"{what}: port in use by another program")
    if result != MMSYSERR_NOERROR:
        raise MidiError(f"{what}: WinMM error {result}")


def list_ports():
    """(inputs, outputs): lists of port names, index = WinMM device id."""
    w = _dll()
    ins, outs = [], []
    for i in range(w.midiInGetNumDevs()):
        c = _MIDIINCAPSW()
        if w.midiInGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == MMSYSERR_NOERROR:
            ins.append(c.szPname)
    for i in range(w.midiOutGetNumDevs()):
        c = _MIDIOUTCAPSW()
        if w.midiOutGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == MMSYSERR_NOERROR:
            outs.append(c.szPname)
    return ins, outs


def find_port(names, contains, accept=None):
    """Index of the first name containing `contains` (case-insensitive) that
    `accept(name)` also takes (when given), or None."""
    needle = contains.lower()
    for i, n in enumerate(names):
        if needle in n.lower() and (accept is None or accept(n)):
            return i
    return None


def _header(data):
    return _MIDIHDR(lpData=ctypes.cast(data, ctypes.c_void_p), dwBufferLength=ctypes.sizeof(data))


class MidiIn:
    """Calls on_message(b0, b1, b2) from a WinMM thread: keep it short (queue it).

    With on_sysex, also calls on_sysex(bytes) with each whole F0 .. F7 message,
    from this port's own thread (WinMM forbids giving a buffer back inside its
    callback). Without it nothing about SysEx is set up.
    """

    def __init__(self, index, on_message, on_sysex=None):
        self._w = _dll()
        self._h = ctypes.c_void_p()
        self._on_sysex = on_sysex
        self._buffers = {}  # header address -> (data, header)
        self._done = queue.SimpleQueue()  # (header address, error) or None to stop
        self._closing = False
        self._thread = None

        def proc(_h, msg, _inst, p1, _p2):
            if msg == MIM_DATA:
                on_message(p1 & 0xFF, (p1 >> 8) & 0x7F, (p1 >> 16) & 0x7F)
            elif msg in (MIM_LONGDATA, MIM_LONGERROR) and p1 in self._buffers:
                self._done.put((p1, msg == MIM_LONGERROR))

        self._proc = _MidiInProc(proc)  # keep a reference while the port is open
        _check(self._w.midiInOpen(ctypes.byref(self._h), index, self._proc, 0, CALLBACK_FUNCTION), "open input")
        try:
            if on_sysex is not None:
                self._start_sysex()
            _check(self._w.midiInStart(self._h), "start input")
        except Exception:
            self.close()
            raise

    def _start_sysex(self):
        for _ in range(SYSEX_BUFFERS):
            data = ctypes.create_string_buffer(SYSEX_BUFFER_SIZE)
            hdr = _header(data)
            _check(self._w.midiInPrepareHeader(self._h, ctypes.byref(hdr), ctypes.sizeof(hdr)), "prepare input buffer")
            self._buffers[ctypes.addressof(hdr)] = (data, hdr)
            _check(self._w.midiInAddBuffer(self._h, ctypes.byref(hdr), ctypes.sizeof(hdr)), "add input buffer")
        self._thread = threading.Thread(target=self._run_sysex, name="control_surface SysEx in", daemon=True)
        self._thread.start()

    def _run_sysex(self):
        part = bytearray()
        while True:
            item = self._done.get()
            if item is None or self._closing:
                return
            address, error = item
            data, hdr = self._buffers[address]
            chunk = ctypes.string_at(hdr.lpData, hdr.dwBytesRecorded)
            hdr.dwBytesRecorded = 0
            if self._w.midiInAddBuffer(self._h, ctypes.byref(hdr), ctypes.sizeof(hdr)) != MMSYSERR_NOERROR:
                if self._closing:
                    return
            if error:
                part.clear()
                continue
            if chunk[:1] == b"\xf0":
                part.clear()  # a new message: an unfinished one is lost
            elif not part:
                continue  # the middle of a message whose start was lost
            part += chunk
            if len(part) > SYSEX_MAX:
                part.clear()
            elif part[-1:] == b"\xf7":
                message = bytes(part)
                part.clear()
                if not self._closing:
                    try:
                        self._on_sysex(message)
                    except Exception as e:  # the callback's fault must not end the reading
                        print("control_surface: on_sysex failed:", e)

    def close(self):
        if not self._h:
            return
        self._closing = True
        self._w.midiInStop(self._h)
        self._w.midiInReset(self._h)  # gives every buffer back
        self._done.put(None)
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(1.0)
        for _data, hdr in self._buffers.values():
            self._w.midiInUnprepareHeader(self._h, ctypes.byref(hdr), ctypes.sizeof(hdr))
        self._w.midiInClose(self._h)
        self._h = ctypes.c_void_p()


class MidiOut:
    def __init__(self, index):
        self._w = _dll()
        self._h = ctypes.c_void_p()
        self._jobs = queue.SimpleQueue()
        self._thread = None
        self._busy_since = None  # monotonic time of the message being sent
        self._kept = []  # buffers the driver may still hold
        self.sysex_error = None  # the last SysEx failure, as text
        _check(self._w.midiOutOpen(ctypes.byref(self._h), index, 0, 0, 0), "open output")

    def send(self, b0, b1, b2):
        if self._h:
            _check(self._w.midiOutShortMsg(self._h, b0 | (b1 << 8) | (b2 << 16)), "send")

    def send_sysex(self, message):
        """Queue one whole SysEx message (F0 .. F7) and return at once.

        Messages go out in order. A failure is in ``sysex_error`` afterwards; a
        driver that has not taken a message in SYSEX_TIMEOUT raises here.
        """
        message = bytes(message)
        if len(message) < 3 or message[0] != 0xF0 or message[-1] != 0xF7 or max(message[1:-1]) > 0x7F:
            raise ValueError("a SysEx message is F0, data bytes 00-7F, F7")
        if not self._h:
            return
        if self.stuck():
            raise MidiError("send SysEx: the device is not taking messages")
        if self._thread is None:
            self._thread = threading.Thread(target=self._run_sysex, name="control_surface SysEx out", daemon=True)
            self._thread.start()
        self._jobs.put(message)

    def stuck(self):
        """The driver has held one message for longer than SYSEX_TIMEOUT."""
        since = self._busy_since
        return since is not None and time.monotonic() - since > SYSEX_TIMEOUT

    def _run_sysex(self):
        while True:
            message = self._jobs.get()
            if message is None:
                return
            self._busy_since = time.monotonic()
            try:
                self._send_long(message)
            except MidiError as e:
                self.sysex_error = str(e)
            finally:
                self._busy_since = None

    def _send_long(self, message):
        data = ctypes.create_string_buffer(message, len(message))
        hdr = _header(data)
        size = ctypes.sizeof(hdr)
        _check(self._w.midiOutPrepareHeader(self._h, ctypes.byref(hdr), size), "prepare SysEx")
        try:
            _check(self._w.midiOutLongMsg(self._h, ctypes.byref(hdr), size), "send SysEx")
            end = time.monotonic() + SYSEX_TIMEOUT
            while not hdr.dwFlags & MHDR_DONE:
                if time.monotonic() > end:
                    self._kept.append((data, hdr))
                    raise MidiError("send SysEx: not taken in time")
                time.sleep(0.001)
        finally:
            if not any(h is hdr for _d, h in self._kept):
                self._w.midiOutUnprepareHeader(self._h, ctypes.byref(hdr), size)

    def close(self):
        if not self._h:
            return
        if self._thread is not None:
            self._jobs.put(None)
            self._thread.join(SYSEX_TIMEOUT)
            if self._thread.is_alive():  # held by the driver: closing would hang Blender too
                self.sysex_error = "close: the device is not taking messages, port left open"
                return
        self._w.midiOutReset(self._h)
        self._w.midiOutClose(self._h)
        self._h = ctypes.c_void_p()
