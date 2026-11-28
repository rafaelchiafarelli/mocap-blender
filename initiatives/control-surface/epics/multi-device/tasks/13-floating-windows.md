## 13. A floating window per device, generated from its profile and mapping

- **Status:** planned; low priority.
- **Depends on:** tasks 10 and the devices' mappings (1, 7, 9).
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §8, mockups in
    `../mockups/`): one window per device, laid out like the device,
    showing the current mode / deck / layout and what every control does
    now. For the Arduino it is the only place its state shows.
  - Delivers: windows **generated, not hand-drawn**, from
    `devices/*.json` (controls) + `mappings/*.json` (actions per state) +
    a position per control (new field, contract change of the device
    profile). Base: the 4-Mix window (`menu_window.py`, `oswindow.py`);
    colours (pads, fader bars) with `gpu` / `blf`.
- **Tests:** pytest: the layout built from each bundled profile; windowed
  check per device.
