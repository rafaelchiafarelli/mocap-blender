## 13. A floating window per device, generated from its profile and mapping

- **Status:** done (2026-11-29, spike `spike-multi-device`, add-on 0.1.62)
  for the 4-Mix and the Arduino; moved up by Rafael (2026-11-29).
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
- **Decided in the spike:** the window is a Blender window with an empty
  Text Editor drawn with `gpu`/`blf` (not the 4-Mix window's NLA sidebar:
  Python cannot size a sidebar, and the 4-Mix needs 8 columns); the
  positions are a profile `layout` of sections and cells (grid order, not
  x/y), with `{layer}` templates so a deck section follows its switch;
  labels from a binding's optional `label`, else `binding_label`; devices
  without LEDs light a cell from the mapping's `show` states. Display only:
  the mouse does nothing in it yet. Colours from the mockups.
- **As built:** `surface_view.py` (pure, tested), `surface_windows.py`,
  `Engine.look`, `Profile.layout`, the window button per device.
