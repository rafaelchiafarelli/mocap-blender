"""M-VAVE SMC-PAD: its settings messages and the state the add-on keeps in it.

Pure Python (no bpy, no MIDI port). Multi-device task 17; the messages are the
ones captured in 2026-12 (``devices/m_vave_smc_pad.json``, ``sysex``), and no
other kind is ever built: read globals / presets, write one knob mode, one pad
colour (3 bytes) or the current preset. Nothing about firmware or saving.

A message is ``F0 00 32``, a head, then address u32, length u24, data and a
checksum, little-endian, cut into 7-bit groups lowest first, then ``F7``.

The colours live in slots: 8 presets x 128 slots; the 16 pads on the device
show ``bank x 16 + transpose`` onwards. A look is ``None`` (off), ``("on", rgb)``
or ``("blink", rgb, on_ms, off_ms)``.
"""

from collections import deque

GLOBALS, PRESETS = "globals", "presets"
SUM = {GLOBALS: 0xFB, PRESETS: 0xFA}
READ = {GLOBALS: bytes.fromhex("F000320D4100000002"), PRESETS: bytes.fromhex("F000320D4100004002")}
WRITE_1 = {GLOBALS: bytes.fromhex("F00032094900000002"), PRESETS: bytes.fromhex("F00032094900004002")}
WRITE_3 = bytes.fromhex("F00032095900004002")
ACK = bytes.fromhex("F000320108000000007F01F7")
REPLY = bytes.fromhex("F000320D")

GLOBALS_SIZE = 12
BANK, TRANSPOSE, CURVE, AFTERTOUCH, PRESET = 6, 7, 8, 9, 10  # offsets in the globals
PRESET_SIZE, PRESET_COUNT = 3539, 8
IMAGE_SIZE = PRESET_SIZE * PRESET_COUNT
CHUNK = 1009  # how Midi Suite reads
KNOBS_AT, KNOB_SIZE, KNOBS = 115, 6, 16
PADS_AT, PAD_SIZE, PADS = 211, 26, 128
RELATIVE = 3

WINDOW = 1          # one request at a time (with 8 at once the device never finished answering, 2026-12-03)
ANSWER_MS = 500     # no answer for this long: asked again
TRIES = 3           # then the device counts as gone
POLL_MS = 250       # the globals are read again this often
RETRY_MS = 2000     # a gone device is tried again this often


class SmcPadError(ValueError):
    pass


def build(head, kind, address, length, data=b""):
    body = address.to_bytes(4, "little") + length.to_bytes(3, "little") + bytes(data)
    body += bytes([(SUM[kind] - sum(body)) & 0xFF])
    value = int.from_bytes(body, "little")
    groups = -(-len(body) * 8 // 7)
    return head + bytes((value >> (7 * i)) & 0x7F for i in range(groups)) + b"\xf7"


def read_message(kind, address, length):
    return build(READ[kind], kind, address, length)


def write_message(kind, address, data):
    data = bytes(data)
    if kind == GLOBALS:
        if address != PRESET or len(data) != 1 or data[0] >= PRESET_COUNT:
            raise SmcPadError("only the current preset is written in the globals")
        return build(WRITE_1[kind], kind, address, 1, data)
    if not 0 <= address < IMAGE_SIZE:
        raise SmcPadError(f"address {address} outside the presets")
    offset = address % PRESET_SIZE
    if len(data) == 1 and KNOBS_AT <= offset < PADS_AT and (offset - KNOBS_AT) % KNOB_SIZE == 0 and data[0] <= 3:
        return build(WRITE_1[kind], kind, address, 1, data)
    if len(data) == 3 and offset >= PADS_AT and (offset - PADS_AT) % PAD_SIZE == 5:
        return build(WRITE_3, kind, address, 3, data)
    raise SmcPadError(f"not a knob mode or a pad colour: address {address}, {len(data)} bytes")


def parse_reply(message):
    """A read reply -> (kind, address, data); None if it is not one, SmcPadError if it is damaged."""
    if message[:4] != REPLY or len(message) < 20 or message[-1] != 0xF7:
        return None
    kind = PRESETS if message[7] == 0x40 else GLOBALS
    groups = message[9:-1]
    value = 0
    for i, g in enumerate(groups):
        value |= g << (7 * i)
    size = len(groups) * 7 // 8
    body = (value & ((1 << (8 * size)) - 1)).to_bytes(size, "little")
    length = int.from_bytes(body[4:7], "little")
    if 7 + length + 1 > size or sum(body[:8 + length]) & 0xFF != SUM[kind]:
        raise SmcPadError("damaged reply")
    return kind, int.from_bytes(body[:4], "little"), body[7:7 + length]


def knob_address(preset, knob):
    return preset * PRESET_SIZE + KNOBS_AT + KNOB_SIZE * knob


def colour_address(preset, slot):
    return preset * PRESET_SIZE + PADS_AT + PAD_SIZE * slot + 5


def slot_of(pad, bank, transpose):
    """Pad 0-15 on the device -> slot, or None past either end."""
    slot = bank * 16 + pad + transpose
    return slot if 0 <= slot < PADS else None


class SmcPad:
    """Keeps the device's settings as asked; ``tick`` and ``receive`` run on one thread."""

    def __init__(self, send, preset=0):
        self._send = send              # send(bytes), returns at once; may raise
        self._preset = preset          # chosen on connect
        self._waiting = deque()        # [kind, address, length, data or None, sent ms, tries]
        self._todo = deque()           # requests to send: (kind, address, length, data or None)
        self._image = None             # the presets as the device has them
        self._parts = {}
        self._original = {}            # address -> bytes, before we touched it
        self._original_preset = None
        self._written = {}             # address -> bytes we last wrote
        self._looks = {}               # (preset, slot) -> (look, since ms)
        self.globals = None
        self.reads = 0  # globals replies so far
        self.ready = False
        self.gone = False
        self.status = "reading"
        self._last_poll = None
        self._retry_at = None
        self._restoring = False
        self._read_all()

    # -- what the rest of the add-on asks for

    def set_look(self, preset, slot, look, now_ms):
        if not (0 <= preset < PRESET_COUNT and 0 <= slot < PADS):
            raise SmcPadError(f"no slot {preset}/{slot}")
        old = self._looks.get((preset, slot))
        if old is None or old[0] != look:
            self._looks[(preset, slot)] = (look, now_ms)

    def clear_look(self, preset, slot):
        """The slot gets back the colour it had before."""
        self._looks.pop((preset, slot), None)

    def visible(self):
        """The (preset, slot or None) of the 16 pads on the device."""
        if self.globals is None:
            return []
        p, b, t = self.preset, self.bank, self.transpose
        return [(p, slot_of(n, b, t)) for n in range(16)]

    def note(self, preset, slot):
        """The note the slot sends, as stored in the device."""
        return self._image[preset * PRESET_SIZE + PADS_AT + PAD_SIZE * slot + 2]

    @property
    def preset(self):
        return self.globals[PRESET]

    @property
    def bank(self):
        return self.globals[BANK]

    @property
    def transpose(self):
        t = self.globals[TRANSPOSE]
        return t - 256 if t > 127 else t

    @property
    def busy(self):
        return bool(self._waiting)

    def poll_soon(self):
        """Read the globals at the next chance (a pad was played: which bank is it?)."""
        self._last_poll = None

    def begin_restore(self):
        """Put back everything read before; ``restored`` says when it is done."""
        self._restoring = True
        self._todo.clear()

    @property
    def restored(self):
        return self._restoring and (self._image is None or (not self._waiting and not self._todo
                                                             and not self._wanted_now()))

    # -- the clock and the port

    def tick(self, now_ms):
        if self.gone:
            if now_ms >= self._retry_at:
                self.gone, self.status = False, "reading"
                self._read_all()
            else:
                return
        if self._waiting and now_ms - self._waiting[0][4] > ANSWER_MS:
            late = list(self._waiting)
            self._waiting.clear()
            if late[0][5] >= TRIES:
                self._lost(now_ms)
                return
            for r in reversed(late):  # asked again, in the same order
                self._todo.appendleft((r[0], r[1], r[2], r[3], r[5] + 1))
        if self.ready and not self._restoring and not self._todo and not self._waiting and (
                self._last_poll is None or now_ms - self._last_poll >= POLL_MS):
            self._last_poll = now_ms
            self._ask(GLOBALS, 0, GLOBALS_SIZE)
        if self.ready:
            for kind, address, data in self._wanted_now(now_ms):
                if len(self._waiting) + len(self._todo) >= WINDOW:
                    break
                if not any(r[0] == kind and r[1] == address for r in list(self._waiting) + list(self._todo)):
                    self._ask(kind, address, len(data), data)
        while self._todo and len(self._waiting) < WINDOW:
            kind, address, length, data, tries = self._todo.popleft()
            message = read_message(kind, address, length) if data is None else write_message(kind, address, data)
            if data is not None and kind == PRESETS:
                self._original.setdefault(address, bytes(self._image[address:address + length]))
                self._written[address] = bytes(data)
            try:
                self._send(message)
            except Exception as e:
                self._lost(now_ms, str(e))
                return
            self._waiting.append([kind, address, length, data, now_ms, tries])

    def receive(self, message):
        if message == ACK:
            for r in self._waiting:
                if r[3] is not None:
                    self._waiting.remove(r)
                    self._acknowledged(r)
                    return
            return
        try:
            reply = parse_reply(message)
        except SmcPadError:
            return  # not answered: it is asked again
        if reply is None:
            return
        kind, address, data = reply
        for r in self._waiting:
            if r[3] is None and (r[0], r[1], r[2]) == (kind, address, len(data)):
                self._waiting.remove(r)
                self._read(kind, address, data)
                return

    # -- inside

    def _ask(self, kind, address, length, data=None):
        self._todo.append((kind, address, length, data, 0))

    def _read_all(self):
        self.ready = False
        self._waiting.clear()
        self._todo.clear()
        self._parts = {}
        self._ask(GLOBALS, 0, GLOBALS_SIZE)
        for address in range(0, IMAGE_SIZE, CHUNK):
            self._ask(PRESETS, address, min(CHUNK, IMAGE_SIZE - address))

    def _read(self, kind, address, data):
        if kind == GLOBALS:
            self.globals = data
            self.reads += 1
            if self._original_preset is None:
                self._original_preset = data[PRESET]
            return
        self._parts[address] = data
        if sum(len(d) for d in self._parts.values()) < IMAGE_SIZE:
            return
        self._image = bytearray(b"".join(self._parts[a] for a in sorted(self._parts)))
        # After a break: what is still our own writing is not the original.
        for a, ours in self._written.items():
            now = bytes(self._image[a:a + len(ours)])
            if now != ours:
                self._original[a] = now
        self._todo_preset = not self._restoring and self.globals is not None and self.globals[PRESET] != self._preset
        self.ready, self.status = True, "ready"

    _todo_preset = False

    def _acknowledged(self, r):
        kind, address, length, data = r[:4]
        if kind == PRESETS:
            self._image[address:address + length] = data
        else:
            g = bytearray(self.globals)
            g[address] = data[0]
            self.globals = bytes(g)
            self._todo_preset = False

    def _lost(self, now_ms, why="no answer"):
        self._waiting.clear()
        self._todo.clear()
        self.ready, self.gone, self.status = False, True, f"the device does not answer ({why})"
        self._retry_at = now_ms + RETRY_MS

    def _desired(self, now_ms):
        """address -> bytes the device should have."""
        if self._restoring:
            return dict(self._original)
        out = {a: v for a, v in self._original.items()}  # back to what it was, unless asked below
        for p in range(PRESET_COUNT):
            for k in range(KNOBS):
                out[knob_address(p, k)] = bytes([RELATIVE])
        shown = set(self.visible())
        for (p, s), (look, since) in self._looks.items():
            out[colour_address(p, s)] = self._rgb(look, now_ms - since, (p, s) in shown)
        return out

    @staticmethod
    def _rgb(look, elapsed, shown):
        if look is None:
            return b"\0\0\0"
        rgb = bytes(look[1])
        if look[0] == "blink" and shown:  # blinking only where it can be seen
            on_ms, off_ms = look[2], look[3]
            return rgb if elapsed % (on_ms + off_ms) < on_ms else b"\0\0\0"
        return rgb

    def _wanted_now(self, now_ms=0):
        if self._image is None:
            return []
        out = [(PRESETS, a, v) for a, v in self._desired(now_ms).items()
               if bytes(self._image[a:a + len(v)]) != v]
        if self._restoring:
            if self._original_preset is not None and self.globals is not None \
                    and self.globals[PRESET] != self._original_preset:
                out.append((GLOBALS, PRESET, bytes([self._original_preset])))
        elif self._todo_preset:
            out.insert(0, (GLOBALS, PRESET, bytes([self._preset])))
        return out
