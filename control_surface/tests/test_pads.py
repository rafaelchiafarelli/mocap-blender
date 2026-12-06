"""Pads as objects (multi-device task 7): the rules file, gestures and looks."""
import copy
import json
from pathlib import Path

import pytest

from control_surface import smc_pad as sp
from control_surface.engine import Mapping
from control_surface.pads import Pads, Rules, RulesError
from control_surface.profile import Profile
from control_surface.tests.fake_smc_pad import Device

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "mappings" / "m_vave_smc_pad.json").read_text(encoding="utf-8"))["pads"]


class Rig:
    """Pads on the real SmcPad and a fake device: bank 1, transpose 0, notes 4-19 unless told."""

    def __init__(self, bank=0, transpose=0, data=DATA):
        self.d, self.now, self.did, self.infos = Device(), 1000, [], {}
        self.d.g[6], self.d.g[7] = bank, transpose & 0xFF
        self.smc = sp.SmcPad(self.d.send)
        self.pads = Pads(Rules(data), self.smc, lambda a, s: self.did.append((a, list(s))), self.infos.get)
        self.run(6000)

    def run(self, ms, step=5):
        for _ in range(max(1, ms // step)):
            for _ in range(4):
                self.smc.tick(self.now)
                out, self.d.out = self.d.out, []
                for m in out:
                    self.smc.receive(m)
            self.pads.tick(self.now)
            self.now += step
        return self

    def on(self, note, vel=90):
        assert self.pads.message(0x99, note, vel, self.now)
        return self

    def off(self, note):
        self.pads.message(0x89, note, 0x40, self.now)
        return self

    def tap(self, note, ms=50):
        return self.on(note).run(ms).off(note).run(50)

    def rgb(self, slot):
        a = sp.colour_address(0, slot)
        return bytes(self.d.image[a:a + 3])


def test_bundled_rules_and_mapping_load():
    r = Rules(DATA)
    assert sorted(r.banks) == [0, 1, 2, 3, 4, 5] and r.preset == 0
    m = Mapping.load(ROOT / "mappings" / "m_vave_smc_pad.json")
    m.validate(Profile.load(ROOT / "devices" / f"{m.device}.json"), set())


@pytest.mark.parametrize("change", [
    lambda d: d.update(preset=9), lambda d: d.update(hold_ms="1"), lambda d: d.update(colour={}),
    lambda d: d["colours"].update(camera=[1, 2]), lambda d: d["colours"].update(light=[0, 0, 256]),
    lambda d: d["colours"].pop("object"), lambda d: d["colours"].update(mesh=[1, 1, 1]),
    lambda d: d["levels"].update(target=2), lambda d: d.update(blink_ms=[250]),
    lambda d: d["banks"].update({"9": {}}), lambda d: d["banks"]["1"].update(tap="explode"),
    lambda d: d["banks"]["1"].update(tap="chord_target"), lambda d: d["banks"]["1"].update(chord="target"),
    lambda d: d["banks"]["1"].update(triple="target"), lambda d: d["banks"]["1"].update(accepts="CAMERA")])
def test_a_wrong_rule_is_an_error(change):
    d = copy.deepcopy(DATA)
    change(d)
    with pytest.raises(RulesError):
        Rules(d)


def test_tap_hold_and_a_release_after_hold():
    r = Rig().tap(4)
    assert r.did == [("target", [0])]
    r.did.clear()
    r.on(5).run(700)
    assert r.did == [("store", [1])]
    r.off(5).run(50)
    assert r.did == [("store", [1])]


def test_hold_acts_while_still_held_and_not_before():
    r = Rig()
    r.on(4).run(450)
    assert r.did == []
    r.run(120)
    assert r.did == [("store", [0])]


def test_double_tap_only_where_the_rules_say():
    r = Rig(bank=1).tap(20).tap(20)
    assert r.did == [("target", [16]), ("scene_camera", [16])]
    r = Rig(bank=1).tap(20).run(500).tap(20)
    assert r.did == [("target", [16])] * 2
    r = Rig().tap(4).tap(4)
    assert r.did == [("target", [0])] * 2


def test_two_pads_held_are_both_targets():
    r = Rig().on(4).run(50).on(6).run(50)
    assert r.did == [("chord_target", [0, 2])]
    r.run(800).off(4).off(6).run(50)
    assert r.did == [("chord_target", [0, 2])]


def test_bank_changed_on_the_device_just_before_the_press():
    r = Rig()
    r.d.g[6] = 2  # not read yet
    r.tap(36)
    assert r.did == [("target", [32])]


def test_bank_8_with_the_notes_of_bank_4():
    r = Rig(bank=3)
    for s in range(16):
        r.d.image[sp.PADS_AT + sp.PAD_SIZE * (112 + s) + 2] = 52 + s  # as the factory has it
    r = Rig(bank=3)
    r.tap(52)
    assert r.did == [("target", [48])]
    r = Rig(bank=7).tap(116)
    assert r.did == []  # bank 8 has no rules


def test_transpose_slides_pads_notes_and_slots_together():
    r = Rig(bank=0, transpose=3).tap(4 + 18)  # pad 16 shows slot 18: bank 2
    assert r.did == [("target", [18])]


def test_other_preset_and_other_messages_do_nothing():
    r = Rig()
    r.d.g[10] = 4
    r.tap(4)
    assert r.did == []
    assert not r.pads.message(0xB0, 0x19, 0x7F, r.now)


def test_pad_presses_are_dropped_when_the_device_is_gone():
    r = Rig()
    r.d.mute = True
    r.tap(4)
    r.run(3000)
    r.d.mute = False
    r.run(8000)
    assert r.did == []


def test_looks():
    r = Rules(DATA)
    assert r.look(None) is None
    assert r.look({"kind": "camera", "target": True}) == ("on", (0, 80, 255))
    assert r.look({"kind": "light", "selected": True}) == ("on", (128, 100, 0))
    assert r.look({"kind": "object", "key": True}) == ("blink", (38, 38, 38), 250, 250)
    assert r.look({"kind": "missing", "key": True}) == ("on", (38, 0, 0))


def test_accepts():
    r = Rules(DATA)
    assert r.accepts(0, "MESH") and r.accepts(0, "ARMATURE") and not r.accepts(0, "LIGHT")
    assert r.accepts(16, "CAMERA") and not r.accepts(16, "MESH") and r.accepts(40, "LIGHT")


def test_pads_show_what_they_hold_and_other_banks_keep_their_colours():
    r = Rig()
    assert r.rgb(0) == b"\0\0\0" and r.rgb(95) == b"\0\0\0"
    assert r.rgb(100) == bytes([100, 0, 9]) and r.rgb(127) == bytes([127, 0, 9])
    r.infos[17] = {"kind": "camera", "target": True}
    r.run(600)
    assert r.rgb(17) == bytes([0, 80, 255])
