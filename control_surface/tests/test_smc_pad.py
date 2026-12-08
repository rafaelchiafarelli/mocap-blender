"""M-VAVE SMC-PAD (multi-device task 4): the profile on messages from the 2026-12 probes."""
import json
from pathlib import Path

import pytest

from control_surface.profile import CCW, CW, PRESS, RELEASE, Profile

PATH = Path(__file__).resolve().parents[1] / "devices" / "m_vave_smc_pad.json"
PROFILE = Profile.load(PATH)


def test_control_counts():
    kinds = [c["type"] for c in PROFILE.controls.values()]
    assert kinds.count("button") == 16 + 5 and kinds.count("relative") == 8 and len(kinds) == 29


@pytest.mark.parametrize("message, expected", [
    ((0x99, 0x24, 0x7F), ("PAD 1", PRESS)), ((0x89, 0x24, 0x40), ("PAD 1", RELEASE)),
    ((0x99, 0x30, 0x09), ("PAD 13", PRESS)), ((0x89, 0x33, 0x40), ("PAD 16", RELEASE)),
    ((0xB0, 0x19, 0x7F), ("LEFT", PRESS)), ((0xB0, 0x1A, 0x00), ("RIGHT", RELEASE)),
    ((0xB0, 0x1B, 0x7F), ("PLAY", PRESS)), ((0xB0, 0x1C, 0x7F), ("PAUSE", PRESS)),
    ((0xB0, 0x1D, 0x7F), ("REC", PRESS)),
    ((0xB0, 0x1E, 0x7F), ("KNOB 1", CW)), ((0xB0, 0x1E, 0x00), ("KNOB 1", CCW)),
])
def test_probed_messages(message, expected):
    assert PROFILE.decode(*message) == [expected]


def test_other_bank_pressure_and_absolute_knob_decode_to_nothing():
    for m in ((0x99, 0x34, 0x51), (0xD9, 0x6B, 0x00), (0xB0, 0x1E, 0x40), (0xB0, 0x26, 0x05)):
        assert PROFILE.decode(*m) == []


def test_no_note_leds_and_unverified_listed():
    assert PROFILE.all_leds() == []
    assert any("Bluetooth" in x for x in json.loads(PATH.read_text(encoding="utf-8"))["unverified"])
