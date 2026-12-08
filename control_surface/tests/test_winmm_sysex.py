"""SysEx in winmm.py (multi-device task 16), on a fake winmm.dll."""
import ctypes
import threading
import time

import pytest

from control_surface import winmm


class FakeDll:
    def __init__(self):
        self.calls, self.added, self.sent, self.hdrs = [], [], [], {}
        self.proc, self.result, self.take, self.hang = None, 0, True, None

    def __getattr__(self, name):
        if not name.startswith("midi"):
            raise AttributeError(name)

        def call(*a):
            self.calls.append(name)
            return 0
        return call

    def midiInOpen(self, h, index, proc, inst, flags):
        h._obj.value, self.proc = 1, proc
        return 0

    def midiOutOpen(self, h, *a):
        h._obj.value = 1
        return 0

    def midiInAddBuffer(self, h, hdr, size):
        self.hdrs[ctypes.addressof(hdr._obj)] = hdr._obj
        self.added.append(ctypes.addressof(hdr._obj))
        return 0

    def midiOutLongMsg(self, h, hdr, size):
        if self.hang:
            self.hang.wait()
        if self.result:
            return self.result
        self.sent.append(ctypes.string_at(hdr._obj.lpData, hdr._obj.dwBufferLength))
        if self.take:
            hdr._obj.dwFlags |= winmm.MHDR_DONE
        return 0

    def arrive(self, chunk, msg=winmm.MIM_LONGDATA):
        wait(lambda: self.added)
        address = self.added.pop(0)
        hdr = self.hdrs[address]
        ctypes.memmove(hdr.lpData, chunk, len(chunk))
        hdr.dwBytesRecorded = len(chunk)
        self.proc(1, msg, 0, address, 0)


def wait(what, seconds=2):
    end = time.monotonic() + seconds
    while not what():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.002)


@pytest.fixture
def dll(monkeypatch):
    fake = FakeDll()
    monkeypatch.setattr(winmm, "_dll", lambda: fake)
    return fake


def test_whole_and_split_messages_and_shorts(dll):
    got, short = [], []
    p = winmm.MidiIn(0, lambda *m: short.append(m), got.append)
    dll.arrive(b"\xf0\x01\x02\xf7")
    dll.arrive(b"\xf0\x03")
    dll.arrive(b"\x04")
    dll.arrive(b"\x05\xf7")
    dll.proc(1, winmm.MIM_DATA, 0, 0x7F1EB0, 0)
    wait(lambda: len(got) == 2)
    assert got == [b"\xf0\x01\x02\xf7", b"\xf0\x03\x04\x05\xf7"] and short == [(0xB0, 0x1E, 0x7F)]
    p.close()


def test_buffers_come_back_over_100_messages(dll):
    got = []
    p = winmm.MidiIn(0, lambda *m: None, got.append)
    for n in range(100):
        dll.arrive(bytes([0xF0, n, 0xF7]))
    wait(lambda: len(got) == 100 and len(dll.added) == winmm.SYSEX_BUFFERS)
    assert [m[1] for m in got] == list(range(100))
    p.close()


def test_lost_start_error_and_failing_callback(dll):
    got = []

    def on_sysex(m):
        got.append(m)
        if m[1] == 1:
            raise RuntimeError("boom")
    p = winmm.MidiIn(0, lambda *m: None, on_sysex)
    dll.arrive(b"\x09\xf7")                            # no start: dropped
    dll.arrive(b"\xf0\x08")
    dll.arrive(b"\x00", winmm.MIM_LONGERROR)           # drops the unfinished one
    dll.arrive(b"\x08\xf7")
    dll.arrive(b"\xf0\x07")
    dll.arrive(b"\xf0\x01\xf7")                       # a new start drops 07
    dll.arrive(b"\xf0\x02\xf7")
    wait(lambda: len(got) == 2)
    assert got == [b"\xf0\x01\xf7", b"\xf0\x02\xf7"]
    p.close()


def test_without_on_sysex_nothing_is_set_up(dll):
    p = winmm.MidiIn(0, lambda *m: None)
    p.close()
    assert dll.added == [] and "midiInPrepareHeader" not in dll.calls
    assert "midiInClose" in dll.calls


def test_close_releases_buffers_and_stops_callbacks(dll):
    got = []
    p = winmm.MidiIn(0, lambda *m: None, got.append)
    address = dll.added[0]
    p.close()
    assert dll.calls.count("midiInUnprepareHeader") == winmm.SYSEX_BUFFERS
    assert dll.calls.index("midiInReset") < dll.calls.index("midiInUnprepareHeader") < dll.calls.index("midiInClose")
    dll.proc(1, winmm.MIM_LONGDATA, 0, address, 0)
    time.sleep(0.02)
    assert got == []
    p.close()  # twice is fine


def test_send_in_order_and_unprepared(dll):
    o = winmm.MidiOut(0)
    for n in range(5):
        o.send_sysex([0xF0, n, 0xF7])
    wait(lambda: len(dll.sent) == 5)
    o.close()
    assert [m[1] for m in dll.sent] == list(range(5)) and o.sysex_error is None
    assert dll.calls.count("midiOutUnprepareHeader") == 5 and "midiOutClose" in dll.calls


@pytest.mark.parametrize("bad", [b"", b"\xf0\xf7", b"\x01\x02\xf7", b"\xf0\x01\x02", b"\xf0\x80\xf7"])
def test_bad_message_refused(dll, bad):
    with pytest.raises(ValueError):
        winmm.MidiOut(0).send_sysex(bad)


def test_winmm_error_is_named(dll):
    dll.result = 11
    o = winmm.MidiOut(0)
    o.send_sysex(b"\xf0\x01\xf7")
    wait(lambda: o.sysex_error)
    assert "11" in o.sysex_error
    o.close()


def test_not_taken_in_time(dll, monkeypatch):
    monkeypatch.setattr(winmm, "SYSEX_TIMEOUT", 0.05)
    dll.take = False
    o = winmm.MidiOut(0)
    o.send_sysex(b"\xf0\x01\xf7")
    wait(lambda: o.sysex_error)
    assert "in time" in o.sysex_error
    assert dll.calls.count("midiOutUnprepareHeader") == 0  # the driver may still hold the buffer
    o.close()


def test_hung_driver_never_blocks(dll, monkeypatch):
    monkeypatch.setattr(winmm, "SYSEX_TIMEOUT", 0.05)
    dll.hang = threading.Event()
    o = winmm.MidiOut(0)
    t = time.monotonic()
    o.send_sysex(b"\xf0\x01\xf7")
    assert time.monotonic() - t < 0.04
    wait(o.stuck)
    with pytest.raises(winmm.MidiError):
        o.send_sysex(b"\xf0\x02\xf7")
    o.close()
    assert "midiOutClose" not in dll.calls and "left open" in o.sysex_error
    dll.hang.set()
