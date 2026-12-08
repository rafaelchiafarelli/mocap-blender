## 9. VAVE6412 channel engine: knob = shape, 4 keys = controllers, fader = value

- **Status:** planned; waits for the device (task 5).
- **Depends on:** tasks 5 (profile) and 8 (character map).
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §5).
  - Delivers, for each of the 8 channels:
    - **Knob**: scrolls the region's shapes (~14 pulses per item); holding a
      modifier + knob jumps between categories.
    - **4 keys**: the shape's controllers; holding several moves them
      together.
    - **Fader**: 0–100 % mapped to the controller's own range (task 8).
      **Pickup**: the fader acts only after passing the current value (the
      same idea as the center tap); fader lights hint up / down if the
      probe shows they can be driven.
    - Acts on the pinned character (task 6), never on the selection.
    - Docs: `docs/specification.md` (channels), mapping table, version
      bump.
- **Gate:** not usable without the minimal overlay (task 10) — the VAVE
  has no display.
- **Tests:** pytest with a fake port: knob pulses step the shape, pickup
  ignores the fader until it crosses the value, range mapping per kind.
