## 17. SMC-PAD state: colours, knob mode, bank and transpose

- **Status:** done (2026-12-03, add-on 0.1.68, branch `17-smc-pad-state`).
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
    - a pad look (off, on, colour, blink) for the 128 slots in the LED driver's style: only the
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
- **Decided (Rafael, 2026-12-03):**
  - Presets: all 8 are Blender's (confirmed). What he saved stays in the
    device, since the writes tried so far were lost at power off.
  - The device in another preset on Connect: the add-on switches it by itself.
    Tested 2026-12-03: writing global 10 changes the preset
    and back, and a colour write in preset 2 changed only that pad (read back). Rafael did not notice the
    white pad in preset 2, so what the LEDs show there is still to be seen.
  - Pads: all banks, not only the 16 on screen. The others can serve as
    indicators or general modifiers (e.g. wireframe on / off; which, task 7).
  - Knob bank 2: some knobs keep the same function in both banks (his example:
    OUT); the others are free (which, task 7).
- **Still open:** how often to re-read the
  globals (proposed: 4 times a second); the cost of colouring 128 pads
  (about 0.3 ms each by the acknowledgements, what the LEDs do not measured).
- **Pre-work (Rafael, hardware):** a yes to each new message type tried.
- **Tests:** pytest: the captured messages are reproduced byte for byte; the
  2026-12-03 dump decodes to the knob modes and colours recorded; pad → slot
  with transpose +3 and bank 5 gives notes 84–86 on pads 14–16; only changed
  pads are written; Disconnect restores. Hardware: Rafael's run. The fixture is
  small pieces of the dump, not the whole file.
- **As built (2026-12-03, 0.1.68):** knobs relative in all 8 presets, preset 1 on
  Connect, one request at a time (8 at once never finished), a tick spends up
  to 4 ms on it. Hardware, through `Session`: ready in 0.43 s; 1024 pads off in
  5.2 s; ticks at most 4.7 ms; Disconnect in 1 s, 0 bytes different after.
  Rafael saw the four rows in their colours and the first and last pads
  blinking. Not checked: closing Blender while connected; several Blenders on
  one SMC-PAD; installed in Blender with its timer (the run called `tick`).
