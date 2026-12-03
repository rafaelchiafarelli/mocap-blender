## 4. M-VAVE SMC-PAD: device profile

- **Status:** done over USB (2026-12-03, branch `4-smc-pad-profile`); Bluetooth moved to task 15 (Rafael, 2026-12-03: not now).
- **Depends on:** task 2 (several surfaces at once).
- **Contract:**
  - In: Rafael (2026-11-23): one of the controllers coming is the M-VAVE
    **SMC-PAD** (not the Pocket): 16 RGB velocity/aftertouch pads and 8
    endless (360°) knobs, USB-C, Bluetooth, 3.5 mm MIDI out.
  - Delivers: `devices/m_vave_smc_pad.json` (16 buttons, 8 relative
    controls with their `center`, LED addresses if the pads take colours
    from the computer), unverified entries marked; docs as in task 1. What
    it does in Blender is task 7 (role decided 2026-11-28: the scene's objects,
    `../design-2026-11-28.md` §6).
- **To find with the probe (`tools/probe_echo.py`):** the pads' notes and
  channel; whether the knobs send relative values (endless) or 0–127;
  whether the pads' LEDs follow MIDI from the computer (and which messages
  pick a colour) or only light on touch, set by M-VAVE's MIDI Suite; the
  USB port name on Windows; **how many buttons** besides the pads (PAD
  BANK, KNOB BANK, ◀, ▶ and one more — sources conflict); **over Bluetooth too**: whether Windows hands a
  Bluetooth MIDI device to WinMM at all (the add-on's only MIDI API) — it
  is meant to be held in the hand, so wireless matters.
- **Pre-work (Rafael, hardware):** the device, plugged by USB (not
  Bluetooth) for the probe.
- **Tests:** pytest: the profile loads and decodes the probe's messages.
- **Found so far (2026-12-01 to 03, USB; details in the profile's `notes`):**
  - 10 buttons, 5 of them send (◀ ▶ PLAY PAUSE REC = CC 25–29). PAD BANK,
    KNOB BANK, SHIFT, NOTE REPEAT and BT act inside the device.
  - Pad colours follow SysEx RGB writes, not notes; nothing lit the buttons
    (CC 25–29 tried). Knobs are absolute until mode 3 is written by SysEx.
    Setup writes were lost at power off, so they go on every connect.
  - Sending SysEx from the add-on and following bank / transpose / preset are
    not in this task: to plan before task 7 (Rafael). No version bump: nothing in
    the add-on uses the profile yet.
  - All 16 knobs (8 × 2 banks) of preset 1 checked in mode 3, one by one; the
    profile holds bank 1 (CC 30–37), bank 2 (CC 38–45) is for task 7.
