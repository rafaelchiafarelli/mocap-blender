## 15. SMC-PAD over Bluetooth

- **Status:** planned; not now (Rafael, 2026-12-03).
- **Depends on:** task 4 (profile, done over USB).
- **Contract:**
  - In: the SMC-PAD is meant to be held in the hand, so wireless matters (task 4).
  - Delivers: whether Windows lists it over Bluetooth to WinMM (the add-on's
    only MIDI API), its port names, whether the messages match the USB ones,
    and whether the SysEx colour writes work and how fast; the findings go in
    `devices/m_vave_smc_pad.json` (`notes`, `unverified`).
- **Pre-work (Rafael, hardware):** the device paired with the PC, USB unplugged.
- **Tests:** pytest: the profile still decodes the probe's messages.
