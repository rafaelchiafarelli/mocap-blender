## 10. Minimal text overlay in the viewport

- **Status:** done (2026-11-29, spike `spike-multi-device`, add-on 0.1.62),
  for the devices there are: the 4-Mix and the Arduino; the VAVE's channels
  join it with task 9.
- **Depends on:** task 9 (something to show); usable for every device.
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §8): as soon as the
    VAVE works a minimal text overlay is needed, since it has no display;
    the full floating windows (task 13) stay low priority.
  - Delivers: a viewport text overlay (`blf`, drawn by a `SpaceView3D` draw
    handler) showing, per connected device, its mode / layout / target and
    the 8 VAVE channels (shape, active keys, value). On / off from the panel.
- **Tests:** pytest on the text it builds; windowed check that it draws.
- **As built:** `surface_windows.overlay_lines` / `_draw_overlay`, the
  status from `surface_view.View.status` (the mapping's `status` + scales) and
  the pins; panel toggle "Overlay in the 3D View". Headless test of the lines
  in the smoke test; the drawing is in the windowed check of the spike.
