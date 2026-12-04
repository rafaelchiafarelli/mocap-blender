"""M-VAVE SMC-Mixer (multi-device task 5): the profile on messages from the 2026-12-03 probe."""
from pathlib import Path

import pytest

from control_surface.profile import CCW, CW, PRESS, RELEASE, VALUE, Profile

PROFILE = Profile.load(Path(__file__).resolve().parents[1] / "devices" / "m_vave_smc_mixer.json")


def test_control_counts():
    kinds = [c["type"] for c in PROFILE.controls.values()]
    assert (kinds.count("absolute"), kinds.count("relative"), kinds.count("button")) == (8, 8, 32 + 11)


@pytest.mark.parametrize("message, expected", [
    ((0xE0, 0x00, 0x02), ("FADER 1", (VALUE, 2))), ((0xE7, 0x00, 0x00), ("FADER 8", (VALUE, 0))),
    ((0xB0, 0x10, 0x01), ("KNOB 1", CW)), ((0xB0, 0x17, 0x41), ("KNOB 8", CCW)),
    ((0x90, 0x18, 0x7F), ("SQUARE 1", PRESS)), ((0x90, 0x00, 0x7F), ("R 1", PRESS)),
    ((0x90, 0x08, 0x7F), ("S 1", PRESS)), ((0x90, 0x10, 0x00), ("M 1", RELEASE)),
    ((0x90, 0x1F, 0x7F), ("SQUARE 8", PRESS)), ((0x90, 0x17, 0x7F), ("M 8", PRESS)),
    ((0x90, 0x5E, 0x7F), ("PLAY", PRESS)), ((0x90, 0x5D, 0x7F), ("PAUSE", PRESS)), ((0x90, 0x5F, 0x7F), ("REC", PRESS)),
    ((0x90, 0x5B, 0x7F), ("REWIND", PRESS)), ((0x90, 0x5C, 0x7F), ("FORWARD", PRESS)),
    ((0x90, 0x2E, 0x7F), ("STEP BACK", PRESS)), ((0x90, 0x2F, 0x00), ("STEP FORWARD", RELEASE)),
    ((0x90, 0x60, 0x7F), ("UP", PRESS)), ((0x90, 0x61, 0x7F), ("DOWN", PRESS)),
    ((0x90, 0x62, 0x7F), ("LEFT", PRESS)), ((0x90, 0x63, 0x7F), ("RIGHT", PRESS)),
])
def test_probed_messages(message, expected):
    assert PROFILE.decode(*message) == [expected]


def test_second_bank_decodes_to_nothing():
    for cc in (0x1C, 0x24, 0x2C, 0x1E, 0x28, 0x33, 0x3D):
        assert PROFILE.decode(0xB0, cc, 0x7F) == []


def test_second_bank_ccs_that_meet_the_first_banks_knobs_are_not_steps():
    for cc in (0x14, 0x15, 0x16, 0x17):  # square 1-4 of the second bank = the CCs of knobs 5-8
        assert PROFILE.decode(0xB0, cc, 0x7F) == [] and PROFILE.decode(0xB0, cc, 0x00) == []


def test_leds():
    assert PROFILE.led("R 3") == (0x90, 2) and PROFILE.led("SQUARE 8") == (0x90, 31) and PROFILE.led("PLAY") == (0x90, 94)
    assert PROFILE.led("UP") is None and len(PROFILE.all_leds()) == 32 + 5
