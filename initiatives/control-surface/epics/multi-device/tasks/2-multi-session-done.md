## 2. Several control surfaces at once

- **Status:** done (2026-11-29, add-on 0.1.62, branch `2-multi-session`;
  done before the spike because the Arduino is used next to the 4-Mix, and
  task 6 depends on it).
- **Depends on:** task 1 (a second real device; the code itself is tested
  with fake ports).
- **Contract:**
  - In: Rafael (2026-11-23): more controllers are coming; the add-on must
    drive several at once, each with its own role.
  - Delivers:
    - One `Session` per connected device, each with its own profile, mapping,
      engine, LEDs and MIDI ports. Before, one module-level `_session` was
      also read by the actions (the CUP window, `step_value`); those reads go
      to the session whose event is running.
    - A device list: which profile goes with which mapping, and which port
      (by name; for two identical devices, by order or a chosen port,
      decision D2), saved in Blender's config folder like the 4-Mix window
      position.
    - The DJ-Tech panel becomes a list: one row per device with Connect /
      Disconnect, status, owner and last error; Connect all.
    - Shared Blender state stays shared: a tool started on one device and
      seen by another (e.g. a grab) is the same Blender state; each device's
      LEDs show it through its own mapping.
    - Ownership between two Blenders (dj-tech task 22) per device.
    - Docs as in task 1; `docs/diagrams` 01/02/05 updated.
- **Open decisions (Rafael):**
  - **D2** Two identical devices: told apart by the order Windows lists
    them (fragile across replugging) or chosen in the panel per port.
    Proposed: chosen in the panel, remembered by port name. (The conboard
    solved this on Linux, `conboard/NOTES.md:445`, by its own means.)
  - **D3** — **decided (Rafael, 2026-11-28): no.** No device depends on
    another's state, so each hand-held device has its own step (no S1 VOL
    from the 4-Mix).
- **Tests:** pytest with two fake port pairs: both decode, both drive LEDs,
  disconnecting one leaves the other; the current suite unchanged with one
  device.
- **As built (2026-11-29):** `_sessions` keyed by the mapping's file stem,
  `MAPPINGS` = the bundled mappings as the panel's rows (no saved device list
  yet: one row per bundled mapping is enough for one 4-Mix and one Arduino;
  the saved list comes with D2, two identical devices), `connect_all()`,
  `disconnect(key)`, owner file per device, `_current` for the running
  session, a panel box per device. Tested in the Blender smoke test with two
  fake port pairs. D2 still open (not needed with one of each device).
