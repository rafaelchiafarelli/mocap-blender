"""SMC-PAD state (multi-device task 17): messages byte for byte, and the state on a fake device."""
import pytest

from control_surface import smc_pad as sp


def h(s):
    return bytes.fromhex(s)


def test_captured_messages_byte_for_byte():
    assert sp.read_message(sp.GLOBALS, 0, 12) == h("f000320d4100000002 00000000400100006f01 f7")
    assert sp.read_message(sp.PRESETS, 1009, 1009) == h("f000320d4100004002 71070000107e00001200 f7")
    assert sp.read_message(sp.PRESETS, 28252, 60) == h("f000320d4100004002 5c5c0100400700007401 f7")
    assert sp.write_message(sp.PRESETS, 115, [3]) == h("f00032094900004002 7300000010000000030602 f7")
    assert sp.write_message(sp.PRESETS, 163, [3]) == h("f00032094900004002 2301000010000000032601 f7")
    assert sp.write_message(sp.PRESETS, 1360, [0xF0, 0, 4]) == h("f00032095900004002 500a000030000000700110700a f7")


def test_captured_globals_reply_and_damage():
    m = h("f000320d2101000002 00000000400100007800482100000001000004000040 0f f7")
    assert sp.parse_reply(m) == (sp.GLOBALS, 0, h("780032040000020000010000"))
    bad = bytearray(m)
    bad[20] ^= 1
    with pytest.raises(sp.SmcPadError):
        sp.parse_reply(bytes(bad))
    assert sp.parse_reply(sp.ACK) is None


@pytest.mark.parametrize("kind, address, data", [
    (sp.GLOBALS, 8, [3]), (sp.GLOBALS, 10, [8]), (sp.PRESETS, 0, [1]), (sp.PRESETS, 116, [3]), (sp.PRESETS, 115, [4]),
    (sp.PRESETS, 211, [1, 2, 3]), (sp.PRESETS, 216, [1]), (sp.PRESETS, sp.IMAGE_SIZE + 5, [1, 2, 3])])
def test_nothing_else_is_ever_written(kind, address, data):
    with pytest.raises(sp.SmcPadError):
        sp.write_message(kind, address, data)


def test_transpose_slides_the_window():
    assert [sp.slot_of(p, 4, 3) for p in (13, 14, 15)] == [80, 81, 82]
    assert sp.slot_of(0, 0, -1) is None and sp.slot_of(15, 7, 1) is None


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


class Rig:
    def __init__(self):
        self.d, self.now = Device(), 1000
        self.before, self.g = bytes(self.d.image), bytes(self.d.g)
        self.pad = sp.SmcPad(self.d.send)

    def run(self, ms=1000, step=10):
        for _ in range(ms // step):
            self.pad.tick(self.now)
            out, self.d.out = self.d.out, []
            for m in out:
                self.pad.receive(m)
            self.now += step
        return self

    def rgb(self, preset, slot):
        a = sp.colour_address(preset, slot)
        return bytes(self.d.image[a:a + 3])


def test_connect_sets_preset_and_knobs_only():
    r = Rig().run(2000)
    assert r.pad.ready and r.pad.preset == 0 and r.d.g[10] == 0
    assert all(r.d.image[sp.knob_address(p, k)] == 3 for p in range(8) for k in range(16))
    changed = [i for i in range(sp.IMAGE_SIZE) if r.d.image[i] != r.before[i]]
    assert len(changed) == 128 and r.rgb(3, 7) == bytes([7, 3, 9])


def test_notes_and_pads_on_screen():
    r = Rig().run(2000)
    assert [r.pad.note(0, s) for _p, s in r.pad.visible()][13:] == [84, 85, 86]


def test_only_changed_pads_are_written():
    r = Rig().run(2000)
    r.d.writes.clear()
    r.pad.set_look(0, 70, ("on", (255, 0, 0)), r.now)
    r.run(300)
    assert r.d.writes == [(sp.PRESETS, sp.colour_address(0, 70), b"\xff\0\0")]
    r.pad.set_look(0, 70, ("on", (255, 0, 0)), r.now)
    r.run(300)
    assert len(r.d.writes) == 1
    r.pad.clear_look(0, 70)
    r.run(300)
    assert r.rgb(0, 70) == bytes([70, 0, 9]) and len(r.d.writes) == 2


def test_every_bank_and_preset_blink_only_on_screen():
    r = Rig().run(2000)
    for p in range(8):
        for s in range(128):
            r.pad.set_look(p, s, None, r.now)
    r.run(15000)
    assert all(r.rgb(p, s) == b"\0\0\0" for p in range(8) for s in range(128))
    for slot in (70, 5):
        r.pad.set_look(0, slot, ("blink", (9, 8, 7), 100, 100), r.now)
    seen, hidden = set(), set()
    for _ in range(60):
        r.run(10)
        seen.add(r.rgb(0, 70))
        hidden.add(r.rgb(0, 5))
    assert seen == {b"\x09\x08\x07", b"\0\0\0"} and r.rgb(0, 5) == b"\x09\x08\x07"


def test_follows_bank_and_transpose_changed_on_the_device():
    r = Rig().run(2000)
    r.d.g[6], r.d.g[7] = 1, 0xFF
    r.run(600)
    assert (r.pad.bank, r.pad.transpose) == (1, -1) and r.pad.visible()[0] == (0, 15)


def test_disconnect_restores_everything():
    r = Rig().run(2000)
    r.pad.set_look(2, 100, ("on", (1, 2, 3)), r.now)
    r.run(500)
    r.pad.begin_restore()
    r.run(2000)
    assert r.pad.restored and bytes(r.d.image) == r.before and bytes(r.d.g) == r.g


def test_lost_answers_are_asked_again():
    r = Rig()
    r.d.drop = 5
    r.run(6000)
    assert r.pad.ready and r.d.g[10] == 0 and all(r.d.image[sp.knob_address(0, k)] == 3 for k in range(16))


def test_device_gone_and_back_after_power_off():
    r = Rig().run(2000)
    r.pad.set_look(0, 70, ("on", (255, 0, 0)), r.now)
    r.run(500)
    r.d.mute = True
    r.run(5000)
    assert r.pad.gone or not r.pad.ready
    r.d.image[:] = r.before  # what power off does: our writes are lost
    r.d.mute = False
    r.run(9000)
    assert r.pad.ready and r.rgb(0, 70) == b"\xff\0\0"
    r.pad.begin_restore()
    r.run(2000)
    assert bytes(r.d.image) == r.before


def test_a_break_without_power_off_keeps_the_true_originals():
    r = Rig().run(2000)
    r.pad.set_look(0, 70, ("on", (255, 0, 0)), r.now)
    r.run(500)
    r.d.mute = True
    r.run(5000)
    r.d.mute = False
    r.run(9000)
    r.pad.begin_restore()
    r.run(2000)
    assert bytes(r.d.image) == r.before


def test_failing_send_means_gone_not_a_crash():
    def boom(m):
        raise RuntimeError("stuck")
    p = sp.SmcPad(boom)
    p.tick(0)
    assert p.gone and "stuck" in p.status


def test_session_wiring():
    from control_surface.profile import Profile
    from pathlib import Path
    root = Path(sp.__file__).parent / "devices"
    assert Profile.load(root / "m_vave_smc_pad.json").state == "smc_pad"
    assert Profile.load(root / "dj_tech_4mix.json").state is None
