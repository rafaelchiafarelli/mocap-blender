## 16. SysEx in the MIDI module

- **Status:** done (2026-12-03, add-on 0.1.67, branch `16-sysex-transport`).
- **Depends on:** task 4 (done over USB).
- **Contract:**
  - In: `winmm.py` handles 3-byte messages only and ignores SysEx; the
    SMC-PAD's colours, knob modes and state are SysEx (task 4, the profile's
    `sysex`).
  - Delivers, in `winmm.py`, for any device:
    - `MidiOut.send_sysex(bytes)`: one complete message (`F0 … F7`), with a
      time limit, an error that names the WinMM result, and never blocking
      Blender's timer;
    - `MidiIn(..., on_sysex=None)`: complete messages handed to the callback,
      joined when WinMM delivers them in parts; the input buffers are given
      back after every message (the 2026-12-02 test script did not, and went
      silent after 24 replies); without `on_sysex`, exactly today's behaviour;
    - clean closing: buffers released, no callback after `close()`.
  - Docs: `CLAUDE.md`, `docs/specification.md`, `doc/architecture.md` if it
    describes the MIDI layer; version bump.
- **Known facts:** replies of 1173 bytes, 29 in a row for a full read;
  acknowledgements 12 bytes. All measured over USB on Rafael's PC.
- **Open:** an SMC-PAD send that hung for good once, with the device being
  used by two of our programs at the same time (2026-12-02, cause unknown):
  the time limit must cover it.
- **Tests:** pytest with a fake WinMM: send, parts joined, buffers returned
  over 100 messages, time limit, close. Hardware (Rafael's PC): the full read
  of the SMC-PAD 10 times in a row, identical, the 4-Mix still working.
- **As built (2026-12-03, 0.1.67):** sending and SysEx reading each have their
  own thread. `send_sysex` returns at once; failures are in `sysex_error`.
  Hardware: 2 runs of 10 full reads of the SMC-PAD, all 20 identical (29 of 29
  replies, about 0.13 s each), closing in 2 ms.
  Then both devices at once for 3 minutes: 550 full reads of the SMC-PAD, no
  failure, all identical, while the 4-Mix sent 3010 messages and its CUE A–D
  LEDs followed the computer (Rafael). Not run: the add-on itself with the
  two devices (no session uses SysEx yet).
