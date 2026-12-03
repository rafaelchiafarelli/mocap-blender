## 17. SMC-PAD state: colours, knob mode, bank and transpose

- **Status:** planned (2026-12-03).
- **Depends on:** tasks 4 and 16. Task 7 (mapping) depends on this one.
- **Contract:**
  - In: the messages in `devices/m_vave_smc_pad.json` (`sysex`, `notes`).
  - Delivers:
    - `smc_pad.py`, pure Python: build and read the messages (7-bit packing,
      checksum), decode the 12 globals and the pad / knob records; a message
      with a bad checksum or address is refused;
    - on Connect: read the globals and the records to be changed, **keep them**,
      then set the knobs to relative and the colours; on Disconnect, put back
      what was read (also when Blender closes, if it can);
    - a pad → slot function: slot = bank × 16 + pad + transpose (bank from 0);
      the globals are re-read while connected, so a bank, transpose or preset
      changed on the device redraws the pads;
    - a pad look (off, on, colour, blink) in the LED driver's style: only the
      pads that changed are written;
    - the device gone (unplugged, no answer): the session says so and
      never blocks.
  - Never sends a message type that was not seen in the 2026-12 captures, and
    nothing about firmware, saving or factory reset. Midi Suite must be closed.
  - Docs: `CLAUDE.md`, `docs/specification.md`, `README.md`; version bump.
- **Known facts (2026-12-01 to 03):** writes not saved by power off (globals
  were not all checked); a write is acknowledged in about 0.3 ms, but the
  acknowledgement does not show what the LED does; Rafael saw the pads blink
  (rounds at 2, 5 and 10 a second sent; the 10 was not judged apart).
  The 12th global is not identified. Only preset 1 was ever written.
- **Open decisions (Rafael):**
  - Which preset is Blender's: preset 8 reserved (recommended in the session),
    which needs a first test of writing outside preset 1, or preset 1.
  - If the device is in another preset on Connect: switch it (writing global
    10 was never seen: needs a test, with his yes) or show a warning?
  - Pads in banks other than the one on screen: coloured too, or only 16?
  - Knob bank 2 (CC 38–45): same controls as bank 1, or others?
  - How often to re-read the globals (proposed: 4 times a second).
- **Pre-work (Rafael, hardware):** a yes to each new message type tried.
- **Tests:** pytest: the captured messages are reproduced byte for byte; the
  2026-12-03 dump decodes to the knob modes and colours recorded; pad → slot
  with transpose +3 and bank 5 gives notes 84–86 on pads 14–16; only changed
  pads are written; Disconnect restores. Hardware: Rafael's run. The fixture is
  small pieces of the dump, not the whole file.
