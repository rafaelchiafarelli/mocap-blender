"""Fix 0000fc: a port is opened only if its USB device is the profile's."""

from pathlib import Path

from control_surface import usb_names, winmm
from control_surface.profile import Profile

DEVICES = Path(__file__).resolve().parents[1] / "devices"

# As read on 2026-12-06 (portas-usb2.log), and the clash before: the Mixer named "SMC-PAD" too.
TODAY = {
    "2 - SMC-PAD": {"SMC-PAD"},
    "MIDIIN2 (2 - SMC-PAD)": {"SMC-PAD"},
    "3 - SMC-Mixer": {"SMC-Mixer"},
    "DJ-Tech 4-Mix": {"DJ-Tech 4-Mix"},
}
CLASH = {"SMC-PAD": {"SMC-Mixer"}, "2 - SMC-PAD": {"SMC-PAD"}}


def pick(names, products, contains="SMC-PAD", product="SMC-PAD"):
    return winmm.find_port(names, contains, lambda n: usb_names.accept(n, product, products))


def test_the_pad_is_taken_by_its_usb_device_not_by_name():
    names = ["DJ-Tech 4-Mix", "SMC-PAD", "2 - SMC-PAD"]
    assert winmm.find_port(names, "SMC-PAD") == 1  # by name alone: the Mixer
    assert pick(names, CLASH) == 2


def test_no_port_of_that_device():
    assert pick(["SMC-PAD"], CLASH) is None
    assert pick(["3 - SMC-Mixer"], TODAY) is None


def test_unknown_or_shared_name_is_refused():
    assert pick(["2 - SMC-PAD"], {}) is None
    assert pick(["SMC-PAD"], {"SMC-PAD": {"SMC-PAD", "SMC-Mixer"}}) is None


def test_today_ports():
    names = ["DJ-Tech 4-Mix", "2 - SMC-PAD", "MIDIIN2 (2 - SMC-PAD)", "3 - SMC-Mixer"]
    assert pick(names, TODAY) == 1
    assert pick(names, TODAY, "SMC-Mixer", "SMC-Mixer") == 3


def test_a_cut_winmm_name_matches_the_full_name():
    full = "MIDIOUT2 (12 - Some Long Device Name)"
    cut = full[:usb_names.WINMM_NAME_MAX]
    assert usb_names.product_of(cut, {full: {"X"}}) == {"X"}
    assert usb_names.product_of("short", {"short and more": {"X"}}) == set()


def test_profiles_name_their_usb_product():
    assert Profile.load(DEVICES / "m_vave_smc_pad.json").usb_product == "SMC-PAD"
    assert Profile.load(DEVICES / "m_vave_smc_mixer.json").usb_product == "SMC-Mixer"
    assert Profile.load(DEVICES / "dj_tech_4mix.json").usb_product is None


def test_off_windows_nothing_is_known():
    import sys

    if sys.platform != "win32":
        assert usb_names.products() == {}
