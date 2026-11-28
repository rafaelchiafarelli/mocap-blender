## 10. Minimal text overlay in the viewport

- **Status:** planned.
- **Depends on:** task 9 (something to show); usable for every device.
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §8): as soon as the
    VAVE works a minimal text overlay is needed, since it has no display;
    the full floating windows (task 13) stay low priority.
  - Delivers: a viewport text overlay (`blf`, drawn by a `SpaceView3D` draw
    handler) showing, per connected device, its mode / layout / target and
    the 8 VAVE channels (shape, active keys, value). On / off from the panel.
- **Tests:** pytest on the text it builds; windowed check that it draws.
