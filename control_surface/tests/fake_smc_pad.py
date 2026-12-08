"""A fake SMC-PAD for the tests (pytest and the Blender smoke test): answers like the device."""
from control_surface import smc_pad as sp


def h(s):
    return bytes.fromhex(s)


class Device:
    """Answers like the SMC-PAD, from an image of its own."""

    def __init__(self):
        self.g = bytearray(h("780032040000040300010200"))  # bank 5, transpose +3, preset 3
        self.image = bytearray(sp.IMAGE_SIZE)
        for p in range(8):
            for s in range(128):
                self.image[p * sp.PRESET_SIZE + sp.PADS_AT + sp.PAD_SIZE * s + 2] = (4 + s) & 0x7F
                a = sp.colour_address(p, s)
                self.image[a:a + 3] = bytes([s, p, 9])
        self.out, self.writes, self.mute, self.drop = [], [], False, 0

    def send(self, m):
        if self.mute:
            return
        if self.drop:
            self.drop -= 1
            return
        kind = sp.PRESETS if m[7] == 0x40 else sp.GLOBALS
        value = sum(g << (7 * i) for i, g in enumerate(m[9:-1]))
        b = value.to_bytes(len(m), "little")
        address, length = int.from_bytes(b[:4], "little"), int.from_bytes(b[4:7], "little")
        store = self.image if kind == sp.PRESETS else self.g
        if m[3] == 0x0D:
            head = h("f000320d493f004002") if kind == sp.PRESETS else h("f000320d2101000002")
            self.out.append(sp.build(head, kind, address, length, store[address:address + length]))
        else:
            data = b[7:7 + length]
            self.writes.append((kind, address, data))
            store[address:address + length] = data
            self.out.append(sp.ACK)
